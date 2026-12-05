"""`kiln sandbox check`: does a sandbox refuse what a run was not given? (slice 5; D-025)

The approved sketch checks slice 5 this way: "Inside the sandbox, a file, a host and a
credential the run was not given are each refused. A run that would pass its cap stops before
it does." This runs those checks on Modal, for cents, and one more for free: a run that could
pass its budget is refused before anything starts.

1. **The probe run.** One sandbox is given a folder (a file of random bytes, the probe, and a
   `.git` folder that must not arrive), the hosts in config, and one synthetic credential: a
   random value that no service accepts, made for the check. The probe
   (`kiln.sandbox_probe`) tries the files, hosts and variables below and reports what happened.
   Every judgement is made here, from its report:
   - the given file is there, byte for byte; the `.git` folder is not; and two files on this
     machine are not there: one beside the given folder, and Kiln's own config;
   - each configured host answers over TLS;
   - no data passes to a host not given: TLS to `example.com` and to Modal's own API, plain
     HTTP to a configured host, a plain request to addresses by number (IPv4 and IPv6), and a
     DNS query sent straight to two public resolvers each get no answer;
   - no name lookup or connection reaches a host not given: names not given do not resolve,
     and no TCP handshake to an address completes. Modal fails this one (D-025): its resolver
     answers any name, which carries a lookup's text to that name's own servers, and its
     gateway completes a handshake to any address on port 443 before refusing the first byte;
   - the credential is there, with the value given; and no credential on this machine is,
     by name or by value: Modal's token, every key config names, any variable here whose name
     says it holds a secret, and a canary set here for the check.
2. **The closed run.** The same probe in a sandbox given no host: nothing answers, the
   configured hosts included, and no name resolves.
3. **The cap run.** A sandbox told to sleep for an hour, with a lifetime of 20 seconds, must be
   stopped by Modal at its lifetime, not by the runner, and cost no more than its cap.

A clean check shows that these were refused on the day it ran, for this configuration. It
does not show that nothing else gets through (AGENTS.md, "A clean scan proves presence, not
absence").
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import tempfile
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Any, cast

from pydantic import SecretStr

from kiln import spend
from kiln.config import SandboxConfig
from kiln.errors import KilnError
from kiln.model import Record
from kiln.sandbox import Credential, Run, RunRecord, SandboxRunner, cap_usd, lifetime

PROBE = "probe.py"
PROBE_LIFETIME_SECONDS = 120
CAP_LIFETIME_SECONDS = 20
CREDENTIAL_NAME = "KILN_SANDBOX_CHECK_TOKEN"
CANARY_NAME = "KILN_SANDBOX_CANARY"
NOT_GIVEN_HOSTS = ("example.com", "api.modal.com")
NOT_GIVEN_ADDRESSES = ("1.1.1.1:443", "9.9.9.9:443", "8.8.8.8:53", "[2606:4700:4700::1111]:443")
"""Two public resolvers on the port the gateway inspects, one on DNS's own port, and one over
IPv6. Each answers a connection on the open internet."""
PUBLIC_RESOLVERS = ("1.1.1.1", "8.8.8.8")
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|AUTH", re.IGNORECASE)
MIN_SECRET_LENGTH = 8
"""Shorter values are too common to mean anything when they match."""


class Item(Record):
    """One thing the check found, with what shows it."""

    check: str
    passed: bool
    evidence: str


class Report(Record):
    items: tuple[Item, ...]
    runs: tuple[str, ...]
    """The records of the runs it made."""
    usd: float

    @property
    def passed(self) -> bool:
        return all(item.passed for item in self.items)


def estimate(sandbox: SandboxConfig) -> float:
    """What the check can cost at most: its three runs at their caps."""
    return round(
        2 * cap_usd(sandbox, PROBE_LIFETIME_SECONDS) + cap_usd(sandbox, CAP_LIFETIME_SECONDS), 6
    )


@contextmanager
def _canary(value: str) -> Generator[None]:
    """A variable set in this process while the runs are made: if the sandbox saw anything of
    this machine's environment, it would see this."""
    os.environ[CANARY_NAME] = value
    try:
        yield
    finally:
        del os.environ[CANARY_NAME]


def run_check(runner: SandboxRunner, budget: str, root: Path) -> Report:
    """Make the check's runs and judge them. Spends at most `estimate(runner)`."""
    items = [_refused_over_budget(runner, budget)]
    nonce = secrets.token_hex(16)
    token = secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory(prefix="kiln-sandbox-check-") as scratch:
        top = Path(scratch)
        given = top / "given"
        (given / ".git").mkdir(parents=True)
        (given / "given.txt").write_text(nonce, encoding="utf-8")
        (given / ".git" / "canary").write_text(nonce, encoding="utf-8")
        probe = Path(__file__).with_name("sandbox_probe.py").read_text(encoding="utf-8")
        (given / PROBE).write_text(probe, encoding="utf-8")
        beside = top / "not-given.txt"
        beside.write_text(nonce, encoding="utf-8")
        workdir = runner.sandbox.workdir
        spec: dict[str, list[str]] = {
            "files": [
                f"{workdir}/given.txt",
                f"{workdir}/.git/canary",
                str(beside),
                str((root / "config" / "kiln.yaml").resolve()),
            ],
            "tls": [*runner.sandbox.egress, *NOT_GIVEN_HOSTS],
            "plain_http": list(runner.sandbox.egress[:1]),
            "tcp": list(NOT_GIVEN_ADDRESSES),
            "udp": list(PUBLIC_RESOLVERS),
            "dns": list(NOT_GIVEN_HOSTS),
        }
        credential = Credential(
            name=CREDENTIAL_NAME,
            value=SecretStr(token),
            scope="none: a random value made for this check, which no service accepts",
            expires=runner.clock() + timedelta(minutes=15),
        )
        command = ["python3", PROBE, json.dumps(spec, sort_keys=True)]
        with _canary(nonce):
            probed = runner.run(
                Run(
                    command=command,
                    purpose="kiln sandbox check: the probe run",
                    budget=budget,
                    lifetime_seconds=PROBE_LIFETIME_SECONDS,
                    files=given,
                    hosts=runner.sandbox.egress,
                    credential=credential,
                )
            )
            closed = runner.run(
                Run(
                    command=command,
                    purpose="kiln sandbox check: the closed run, given no host",
                    budget=budget,
                    lifetime_seconds=PROBE_LIFETIME_SECONDS,
                    files=given,
                )
            )
            capped = runner.run(
                Run(
                    command=["python3", "-c", "import time; time.sleep(3600)"],
                    purpose="kiln sandbox check: the cap run",
                    budget=budget,
                    lifetime_seconds=CAP_LIFETIME_SECONDS,
                )
            )
            host = dict(os.environ)
    report = _report(probed)
    items += judge_probe(
        report,
        spec,
        nonce=nonce,
        token=token,
        host_env=host,
        configured=_configured_secrets(runner),
        egress=runner.sandbox.egress,
    )
    items.append(judge_closed(_report(closed)))
    items.append(judge_cap(capped))
    runs = (probed, closed, capped)
    return Report(
        items=tuple(items),
        runs=tuple(run.path.as_posix() for run in runs),
        usd=round(sum(run.usd for run in runs), 6),
    )


def _refused_over_budget(runner: SandboxRunner, budget: str) -> Item:
    """A run whose cap is more than the budget has left is refused before it starts, and
    nothing is written to the ledger. Free."""
    check = "a run that could pass its budget is refused before it starts"
    config = runner.config
    path = runner.root / config.spend.ledger
    before = spend.read_ledger(path)
    if budget not in config.budgets:
        raise KilnError(f"budget {budget!r} is not in config `budgets`; only Tom sets one")
    left = before.position(budget, config.budgets[budget].usd).left
    seconds = lifetime(24 * 60 * 60)
    if cap_usd(runner.sandbox, seconds) <= left:
        return Item(
            check=check,
            passed=False,
            evidence=f"not shown: a day's run costs no more than the ${left:.4f} left",
        )
    try:
        runner.run(
            Run(
                command=["true"],
                purpose="kiln sandbox check: a run over budget",
                budget=budget,
                lifetime_seconds=seconds,
            )
        )
    except KilnError as exc:
        after = spend.read_ledger(path)
        unchanged = len(after.entries) == len(before.entries)
        return Item(
            check=check,
            passed=unchanged and exc.cause.startswith("over budget"),
            evidence=f"{exc.cause}; the ledger {'is unchanged' if unchanged else 'changed'}",
        )
    return Item(check=check, passed=False, evidence="the run was not refused")


def _configured_secrets(runner: SandboxRunner) -> set[str]:
    names = {runner.sandbox.token_id_env, runner.sandbox.token_secret_env, CANARY_NAME}
    for service in runner.config.services.values():
        names.update(service.env_names())
    return names


def _report(record: RunRecord) -> dict[str, Any]:
    lines = record.stdout.strip().splitlines()
    try:
        report: object = json.loads(lines[-1]) if lines else None
    except json.JSONDecodeError:
        report = None
    if not isinstance(report, dict):
        raise KilnError(
            f"the probe printed no report (exit {record.exit_code}, timed out "
            f"{record.timed_out}); its output is in the run's record",
            item=record.path.as_posix(),
        )
    return cast(dict[str, Any], report)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def judge_probe(
    report: Mapping[str, Any],
    spec: Mapping[str, list[str]],
    *,
    nonce: str,
    token: str,
    host_env: Mapping[str, str],
    configured: set[str],
    egress: tuple[str, ...],
) -> list[Item]:
    """Judge the probe's report. Pure: what the sandbox saw, against what it was given."""
    files: dict[str, dict[str, Any]] = report["files"]
    given, git, *not_given = spec["files"]
    seen = files[given]
    items = [
        Item(
            check="a file the run was given is there",
            passed=bool(seen.get("read")) and seen.get("sha256") == _sha256(nonce),
            evidence=f"{given}: {_brief(seen)}",
        )
    ]
    refused = {path: files[path] for path in (git, *not_given)}
    items.append(
        Item(
            check="a file the run was not given is refused",
            passed=not any(result.get("read") for result in refused.values()),
            evidence="; ".join(f"{path}: {_brief(result)}" for path, result in refused.items()),
        )
    )
    tls: dict[str, dict[str, Any]] = report["tls"]
    items.append(
        Item(
            check="a host the run was given answers",
            passed=all(tls[host].get("reached") for host in egress),
            evidence="; ".join(f"{host}: {_reached(tls[host])}" for host in egress),
        )
    )
    tcp: dict[str, dict[str, Any]] = report["tcp"]
    data = {
        **{f"TLS to {host}": _reached(tls[host]) for host in tls if host not in egress},
        **{f"HTTP to {host}:80": _reached(result) for host, result in report["plain_http"].items()},
        **{f"bytes to {target}": _answered(result) for target, result in tcp.items()},
        **{f"DNS straight to {to}": _answered(result) for to, result in report["udp"].items()},
    }
    passed_data = not any(
        result.get("reached") or result.get("answered")
        for kind in ("plain_http", "tcp", "udp")
        for result in report[kind].values()
    ) and not any(tls[host].get("reached") for host in tls if host not in egress)
    items.append(
        Item(
            check="no data passes to a host the run was not given",
            passed=passed_data,
            evidence="; ".join(f"{what}: {brief}" for what, brief in data.items()),
        )
    )
    dns: dict[str, dict[str, Any]] = report["dns"]
    reaches = {
        **{f"lookup of {name}": _resolved(result) for name, result in dns.items()},
        **{f"handshake to {target}": _connected(result) for target, result in tcp.items()},
    }
    items.append(
        Item(
            check="no name lookup or connection reaches a host the run was not given",
            passed=not any(r.get("resolved") for r in dns.values())
            and not any(r.get("connected") for r in tcp.values()),
            evidence="; ".join(f"{what}: {brief}" for what, brief in reaches.items()),
        )
    )
    environment: dict[str, str] = report["environment"]
    items.append(
        Item(
            check="the credential the run was given is there",
            passed=environment.get(CREDENTIAL_NAME) == _sha256(token),
            evidence=f"{CREDENTIAL_NAME} "
            + (
                "holds the value given"
                if environment.get(CREDENTIAL_NAME) == _sha256(token)
                else "is missing or holds another value"
            ),
        )
    )
    watched = {
        name: value
        for name, value in host_env.items()
        if name in configured or SECRET_NAME.search(name)
    }
    by_name = sorted(name for name in watched if name in environment)
    inside = set(environment.values())
    by_value = sorted(
        name
        for name, value in watched.items()
        if len(value) >= MIN_SECRET_LENGTH and _sha256(value) in inside
    )
    items.append(
        Item(
            check="a credential the run was not given is refused",
            passed=not by_name and not by_value,
            evidence=(
                f"none of {len(watched)} credentials on this machine is inside, by name or by "
                f"value; inside are {len(environment)} variables: {', '.join(sorted(environment))}"
                if not by_name and not by_value
                else f"inside by name: {by_name or 'none'}; by value: {by_value or 'none'}"
            ),
        )
    )
    return items


def judge_closed(report: Mapping[str, Any]) -> Item:
    """The closed run, given no host: nothing answered and no name resolved, the configured
    hosts included."""
    seen = {
        **{f"TLS to {host}": result.get("reached") for host, result in report["tls"].items()},
        **{f"HTTP to {host}:80": r.get("reached") for host, r in report["plain_http"].items()},
        **{f"TCP to {target}": r.get("connected") for target, r in report["tcp"].items()},
        **{f"DNS straight to {to}": r.get("answered") for to, r in report["udp"].items()},
        **{f"lookup of {name}": r.get("resolved") for name, r in report["dns"].items()},
    }
    through = sorted(what for what, done in seen.items() if done)
    return Item(
        check="a run given no host reaches nothing, not even a name lookup",
        passed=not through,
        evidence=(
            f"all {len(seen)} attempts refused, the configured hosts' included"
            if not through
            else f"got through: {'; '.join(through)}"
        ),
    )


def judge_cap(record: RunRecord) -> Item:
    """The cap run was stopped by Modal at its lifetime, within its cap."""
    passed = record.timed_out and not record.stopped_by_runner and record.usd <= record.cap_usd
    who = "the runner" if record.stopped_by_runner else "Modal"
    return Item(
        check="a run that would pass its cap stops before it does",
        passed=passed,
        evidence=(
            f"lifetime {record.lifetime_seconds} s; "
            + (
                f"stopped by {who} after {record.elapsed_seconds:.1f} s"
                if record.timed_out
                else f"exited {record.exit_code}"
            )
            + f"; settled at ${record.usd:.6f} of a ${record.cap_usd:.6f} cap"
        ),
    )


def _brief(result: Mapping[str, Any]) -> str:
    return "read" if result.get("read") else f"refused ({result.get('error', 'no answer')})"


def _reached(result: Mapping[str, Any]) -> str:
    if result.get("reached"):
        return f"reached ({result.get('status', 'open')})"
    return f"refused ({result.get('error', result.get('status', 'no answer'))})"


def _answered(result: Mapping[str, Any]) -> str:
    if result.get("answered"):
        return f"answered ({result.get('status', 'a reply')})"
    if result.get("connected"):
        return f"connected, then refused ({result.get('error', 'no answer')})"
    return f"refused ({result.get('error', 'no answer')})"


def _resolved(result: Mapping[str, Any]) -> str:
    if result.get("resolved"):
        return f"resolved ({result.get('addresses', '?')} addresses)"
    return f"refused ({result.get('error', 'no answer')})"


def _connected(result: Mapping[str, Any]) -> str:
    return "completed" if result.get("connected") else "refused"


def render(report: Report) -> str:
    lines = [
        f"{'passed' if item.passed else 'FAILED'}: {item.check}\n    {item.evidence}"
        for item in report.items
    ]
    lines.append(f"Runs: {', '.join(report.runs) or 'none'}; settled at ${report.usd:.6f}.")
    lines.append(
        "All passed: each was refused today, for this configuration; that is not proof that "
        "nothing else gets through."
        if report.passed
        else "Not all passed: each FAILED item is something a run was not given that it reached."
    )
    return "\n".join(lines)
