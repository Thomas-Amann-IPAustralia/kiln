"""The sandbox runner (slice 5; D-025): what a run is given, what it costs, and the self-check.

No test reaches Modal. A fake provider stands in for it: `Honest` behaves as a sandbox that
keeps to what it was given, and `Leaky` as one that passes this machine's environment and
network through, which the self-check must catch. The adapter's translation into Modal's own
arguments is checked by replacing Modal's calls, not by sending them.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import SecretStr
from typer.testing import CliRunner

from kiln import records, sandbox_check, spend
from kiln.artefacts import Runner
from kiln.cli import app
from kiln.config import KilnConfig
from kiln.errors import KilnError
from kiln.sandbox import (
    Credential,
    Ended,
    Launch,
    ModalBackend,
    NotStarted,
    Run,
    RunRecord,
    SandboxRunner,
    cap_usd,
    plan,
    run_records,
    stage,
)
from kiln.verifier import estimate, sandbox_command
from kiln.vocabulary import Actor, Basis
from tests.gitrepo import Repo
from tests.solution import (
    COMPILES,
    GREETING,
    RIGHT,
    STEP,
    ticket,
    ticket_list,
    write_build_contract,
)

RATE = 0.00003942 + 2 * 0.00000667
SANDBOX: dict[str, Any] = {
    "servers": ["https://api.modal.com", "https://api.modal2.com"],
    "token_id_env": "MODAL_TOKEN_ID",
    "token_secret_env": "MODAL_TOKEN_SECRET",
    "app": "kiln-sandbox",
    "image": "python:3.11-slim@sha256:" + "a" * 64,
    "workdir": "/work",
    "cpu_cores": 1.0,
    "memory_mib": 2048,
    "usd_per_second": {"cpu_core": 0.00003942, "memory_gib": 0.00000667},
    "prices_checked": "fixture",
    "overhead_seconds": 30,
    "egress": ["pypi.org", "files.pythonhosted.org"],
    "credential_max_minutes": 60,
}


def make_config(budget: float = 1.00) -> KilnConfig:
    return KilnConfig.model_validate(
        {
            "current_phase": 0,
            "services": {
                "modal": {
                    "purpose": "x",
                    "needed_from_phase": 0,
                    "env": ["MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"],
                },
                "other": {"purpose": "x", "needed_from_phase": 5, "env": ["OTHER_API_KEY"]},
            },
            "budgets": {"runs": {"usd": budget, "approved": "fixture"}},
            "spend": {"ledger": "docs/spend/ledger.jsonl", "warn_at": 0.8},
            "sandbox": SANDBOX,
        }
    )


CONFIG = make_config()
START = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


class Time:
    """One clock for the wall and the stopwatch, moved only by the test."""

    def __init__(self) -> None:
        self.seconds = 0.0

    def now(self) -> datetime:
        return START + timedelta(seconds=int(self.seconds))

    def monotonic(self) -> float:
        return self.seconds

    def sleep(self, seconds: float) -> None:
        self.seconds += seconds


IDS = iter(range(1, 1_000_000))


def new_id(kind: str) -> str:
    """Sandbox ids are unique, as Modal's are, across every fake in a test."""
    return f"sb-{kind}{next(IDS):06d}"


@dataclass
class FakeSandbox:
    launch: Launch
    ended: Ended | None
    stdout: str = ""
    stderr: str = ""
    stopped: bool = False
    sandbox_id: str = "sb-fake0001"

    def poll(self) -> Ended | None:
        return self.ended

    def outputs(self) -> tuple[str, str]:
        return self.stdout, self.stderr

    def stop(self) -> None:
        self.stopped = True


@dataclass
class Fake:
    """A provider that runs nothing: each launch takes `takes` seconds and ends as told."""

    time: Time
    ended: Ended | None = field(default_factory=lambda: Ended(exit_code=0, timed_out=False))
    stdout: str = ""
    stderr: str = ""
    takes: float = 10.0
    raises: Exception | None = None
    launches: list[Launch] = field(default_factory=list[Launch])
    sandboxes: list[FakeSandbox] = field(default_factory=list[FakeSandbox])
    ledger_at_launch: list[int] = field(default_factory=list[int])
    root: Path | None = None

    def launch(self, launch: Launch) -> FakeSandbox:
        self.launches.append(launch)
        if self.root is not None:
            ledger = spend.read_ledger(self.root / CONFIG.spend.ledger)
            self.ledger_at_launch.append(len(ledger.open()))
        if self.raises is not None:
            raise self.raises
        self.time.sleep(self.takes)
        made = FakeSandbox(
            launch,
            self.ended,
            self.stdout,
            self.stderr,
            sandbox_id=new_id("fake"),
        )
        self.sandboxes.append(made)
        return made


def runner(root: Path, backend: Any, config: KilnConfig = CONFIG, t: Time | None = None) -> Any:
    clock = t or getattr(backend, "time", Time())
    return SandboxRunner(
        root,
        config,
        backend,
        by=Actor.BUILD_SESSION,
        clock=clock.now,
        monotonic=clock.monotonic,
        sleep=clock.sleep,
    )


def a_run(**changes: Any) -> Run:
    values: dict[str, Any] = {
        "command": ["python3", "-c", "print('placeholder')"],
        "purpose": "a placeholder run",
        "budget": "runs",
        "lifetime_seconds": 60,
    }
    values.update(changes)
    return Run(**values)


def credential(value: str = "placeholder-credential-value", **changes: Any) -> Credential:
    values: dict[str, Any] = {
        "name": "PLACEHOLDER_TOKEN",
        "value": SecretStr(value),
        "scope": "none: a placeholder",
        "expires": START + timedelta(minutes=30),
    }
    values.update(changes)
    return Credential(**values)


def ledger(root: Path) -> spend.Ledger:
    return spend.read_ledger(root / CONFIG.spend.ledger)


# The cap ------------------------------------------------------------------------------------


def test_the_cap_is_the_lifetime_and_overhead_at_the_hard_limits() -> None:
    """Why: the cap is what the ledger reserves; it must cover the most Modal can bill, which is
    the limits for the lifetime plus starting and stopping, rounded up, never down."""
    sandbox = CONFIG.sandbox
    assert sandbox is not None
    assert cap_usd(sandbox, 60) == pytest.approx(RATE * 90, abs=1e-6)
    assert cap_usd(sandbox, 60) >= RATE * 90


def test_a_run_is_reserved_at_its_cap_before_the_sandbox_exists(tmp_path: Path) -> None:
    """Why: tripwire 4 is checked before money can be spent, not after: when the provider is
    asked for a sandbox, the run's cap is already held in the ledger."""
    fake = Fake(Time(), root=tmp_path)
    record = runner(tmp_path, fake).run(a_run())
    assert fake.ledger_at_launch == [1]
    reservation = ledger(tmp_path).reservations()[1]
    assert reservation.usd == record.cap_usd
    assert reservation.budget == "runs"


def test_a_run_that_could_pass_its_budget_is_refused_before_it_starts(tmp_path: Path) -> None:
    """Why: the sketch's last check, for free: a run whose cap does not fit the budget never
    reaches the provider, and nothing is written to the ledger."""
    fake = Fake(Time(), root=tmp_path)
    tight = make_config(budget=0.001)
    with pytest.raises(KilnError, match="over budget"):
        runner(tmp_path, fake, tight).run(a_run(lifetime_seconds=600))
    assert fake.launches == []
    assert ledger(tmp_path).entries == ()


def test_a_run_is_settled_at_what_it_ran_and_never_above_its_cap(tmp_path: Path) -> None:
    """Why: the ledger may overstate spend but never understate it. A run is settled at the
    time measured here at the hard limits, which covers what Modal can bill, and a measurement
    longer than the lifetime and overhead is cut to the cap."""
    t = Time()
    quick = runner(tmp_path, Fake(t, takes=10)).run(a_run())
    assert quick.usd == pytest.approx(RATE * 10, abs=1e-6)
    assert quick.usd >= RATE * 10
    slow = runner(tmp_path, Fake(t, takes=10_000)).run(a_run())
    assert slow.usd == slow.cap_usd
    settled = ledger(tmp_path).settlements()
    assert [(s.usd, s.basis) for s in settled.values()] == [
        (quick.usd, Basis.INFERRED),
        (slow.usd, Basis.INFERRED),
    ]


def test_a_run_past_its_lifetime_is_recorded_as_timed_out(tmp_path: Path) -> None:
    """Why: when Modal stops a sandbox at its lifetime, the command did not finish: it has no
    exit code, and the verifier must read it as a failure, not as an exit."""
    fake = Fake(Time(), ended=Ended(exit_code=None, timed_out=True))
    record = runner(tmp_path, fake).run(a_run())
    assert (record.exit_code, record.timed_out, record.stopped_by_runner) == (None, True, False)


def test_the_runner_stops_a_sandbox_modal_did_not(tmp_path: Path) -> None:
    """Why: if the provider failed to stop a sandbox at its lifetime, it would bill past the
    cap. The runner stops it a minute after its lifetime and overhead, and says so."""
    fake = Fake(Time(), ended=None)
    record = runner(tmp_path, fake).run(a_run(lifetime_seconds=60))
    assert fake.sandboxes[0].stopped
    assert record.stopped_by_runner and record.timed_out
    assert record.usd <= record.cap_usd


def test_nothing_is_spent_when_the_provider_refuses_to_start(tmp_path: Path) -> None:
    """Why: a refusal before any sandbox exists cannot have been billed, so its reservation is
    settled at nothing and does not hold the budget."""
    fake = Fake(Time(), raises=NotStarted("AuthError: placeholder"))
    with pytest.raises(KilnError, match="nothing was spent"):
        runner(tmp_path, fake).run(a_run())
    assert ledger(tmp_path).open() == []
    assert [s.usd for s in ledger(tmp_path).settlements().values()] == [0.0]


def test_an_unknown_failure_leaves_the_reservation_open(tmp_path: Path) -> None:
    """Why: an error after the request may come after the provider made the sandbox. Unknown
    is never counted as free: its cap stays held until settled from Modal's own account."""
    fake = Fake(Time(), raises=RuntimeError("placeholder"))
    with pytest.raises(KilnError, match="reservation 1 holds its cap"):
        runner(tmp_path, fake).run(a_run())
    assert [r.entry for r in ledger(tmp_path).open()] == [1]


def test_a_failure_while_it_runs_stops_the_sandbox_and_holds_the_cap(tmp_path: Path) -> None:
    """Why: a sandbox left running after the runner gave up would bill until its lifetime ends;
    the runner stops it, and the cap stays held, since the cost is unknown."""

    class Broken(Fake):
        def launch(self, launch: Launch) -> FakeSandbox:
            made = super().launch(launch)

            def fail() -> tuple[str, str]:
                raise RuntimeError("placeholder")

            made.outputs = fail  # type: ignore[method-assign]
            return made

    fake = Broken(Time())
    with pytest.raises(KilnError, match="may have run"):
        runner(tmp_path, fake).run(a_run())
    assert fake.sandboxes[0].stopped
    assert len(ledger(tmp_path).open()) == 1


def test_each_run_is_recorded_and_the_records_check_counts_it(tmp_path: Path) -> None:
    """Why: every paid call is committed with its cost (AGENTS.md, "Money"). The run's record
    names its settlement, and `kiln records check` refuses a record the ledger does not
    settle, or settles at another cost."""
    record = runner(tmp_path, Fake(Time(), stdout="placeholder output\n")).run(a_run())
    assert run_records(tmp_path) == [(record.path.as_posix(), record)]
    assert records.check_spend(tmp_path) == []
    copy = record.model_copy(update={"sandbox_id": "sb-unsettled"})
    (tmp_path / copy.path).write_text(copy.model_dump_json(indent=2), encoding="utf-8")
    problems = records.check_spend(tmp_path)
    assert [p.message for p in problems] == [
        "a paid sandbox run needs one settlement in the spend ledger; it has 0"
    ]


# What a run is given --------------------------------------------------------------------------


def test_nothing_from_this_machine_reaches_the_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Why: "nothing else from the environment" (the sketch). A credential set here, Modal's own
    token included, must not travel with the request for a sandbox."""
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "placeholder-host-secret")
    monkeypatch.setenv("PLACEHOLDER_HOST_KEY", "placeholder-host-key")
    fake = Fake(Time())
    runner(tmp_path, fake).run(a_run(environment={"LANG": "C.UTF-8"}))
    launched = fake.launches[0]
    assert dict(launched.environment) == {"LANG": "C.UTF-8"}
    assert dict(launched.secret) == {}
    assert "placeholder-host" not in repr(launched)


def test_with_no_host_the_run_has_no_network(tmp_path: Path) -> None:
    """Why: an empty allowlist must mean nothing is allowed. The provider is told no hosts,
    which the adapter turns into a blocked network (tested below with Modal's calls)."""
    fake = Fake(Time())
    runner(tmp_path, fake).run(a_run())
    assert fake.launches[0].hosts == ()


@pytest.mark.parametrize(
    "host",
    ["*", "1.1.1.1", "pypi.org:443", "https://pypi.org", "PyPI.org", "pypi", "*.*.org", ""],
)
def test_a_host_must_be_a_plain_dns_name(tmp_path: Path, host: str) -> None:
    """Why: the allowlist names hosts. A bare `*` would open everything, and an address, a port
    or a URL would mean something to Modal other than what a reader of config sees."""
    with pytest.raises(KilnError, match="not a host name"):
        plan(a_run(hosts=[host]), CONFIG, now=START)


@pytest.mark.parametrize("seconds", [0, -1, float("nan"), float("inf"), 24 * 60 * 60 + 1])
def test_a_lifetime_must_be_positive_and_within_modals_limit(seconds: float) -> None:
    """Why: the lifetime sets the cap. One Modal would not honour would leave the cap wrong."""
    with pytest.raises(KilnError, match="lifetime"):
        plan(a_run(lifetime_seconds=seconds), CONFIG, now=START)


def test_the_one_credential_is_given_as_one_variable_and_never_recorded(tmp_path: Path) -> None:
    """Why: a secret exposed by being logged is tripwire 2. The credential reaches the sandbox
    as one variable, and its value is struck out of what the sandbox prints before the record or
    the ledger is written."""
    value = "placeholder-credential-value"
    fake = Fake(Time(), stdout=f"token is {value}\n", stderr=f"{value}\n")
    record = runner(tmp_path, fake).run(a_run(credential=credential(value)))
    assert dict(fake.launches[0].secret) == {"PLACEHOLDER_TOKEN": value}
    assert record.stdout == "token is [credential PLACEHOLDER_TOKEN]\n"
    assert record.given.credential is not None
    assert record.given.credential.scope == "none: a placeholder"
    for path in (tmp_path / record.path, tmp_path / CONFIG.spend.ledger):
        assert value not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"expires": START - timedelta(seconds=1)}, "expired"),
        ({"expires": START + timedelta(minutes=61)}, "short-lived"),
        ({"value": SecretStr("")}, "empty"),
    ],
)
def test_a_credential_that_is_not_short_lived_and_usable_is_refused(
    changes: dict[str, Any], message: str
) -> None:
    """Why: the sketch gives a run "one scoped, short-lived credential". A long-lived one, or
    one already dead, is refused before anything is reserved."""
    with pytest.raises(KilnError, match=message):
        plan(a_run(credential=credential(**changes)), CONFIG, now=START)


def test_a_credential_placed_where_it_would_be_recorded_is_refused() -> None:
    """Why: the command and plain variables are recorded. A credential's value there would be
    written to the run's record and to Modal's logs."""
    value = "placeholder-credential-value"
    with pytest.raises(KilnError, match="where it would be recorded"):
        plan(a_run(command=["echo", value], credential=credential(value)), CONFIG, now=START)
    with pytest.raises(KilnError, match="where it would be recorded"):
        plan(a_run(environment={"X": value}, credential=credential(value)), CONFIG, now=START)
    with pytest.raises(KilnError, match="also a plain variable"):
        plan(
            a_run(environment={"PLACEHOLDER_TOKEN": "x"}, credential=credential()),
            CONFIG,
            now=START,
        )


def test_a_folder_is_given_without_its_history(tmp_path: Path) -> None:
    """Why: a run is given a commit's files, not its history, which may hold what it must not
    read. Every `.git` folder is left out; the files and their executable bit arrive."""
    source = tmp_path / "source"
    (source / ".git").mkdir(parents=True)
    (source / ".git" / "config").write_text("placeholder", encoding="utf-8")
    (source / "sub" / ".git").mkdir(parents=True)
    (source / "sub" / ".git" / "HEAD").write_text("placeholder", encoding="utf-8")
    (source / "sub" / "a.txt").write_text("placeholder a", encoding="utf-8")
    tool = source / "tool.sh"
    tool.write_text("#!/bin/sh\n", encoding="utf-8")
    tool.chmod(0o755)
    into = tmp_path / "into"
    into.mkdir()
    manifest = stage(source, into)
    assert [path for path, _ in manifest.files] == ["sub/a.txt", "tool.sh"]
    assert sorted(p.relative_to(into).as_posix() for p in into.rglob("*") if p.is_file()) == [
        "sub/a.txt",
        "tool.sh",
    ]
    assert os.access(into / "tool.sh", os.X_OK)
    digest = hashlib.sha256(b"placeholder a").hexdigest()
    assert ("sub/a.txt", digest) in manifest.files


def test_a_link_inside_the_folder_arrives_as_the_file_it_names(tmp_path: Path) -> None:
    """Why: repositories hold links to their own files, and refusing them would refuse
    ordinary work. The link's target, inside the folder, is copied in its place."""
    source = tmp_path / "source"
    source.mkdir()
    (source / "real.txt").write_text("placeholder", encoding="utf-8")
    (source / "alias.txt").symlink_to("real.txt")
    into = tmp_path / "into"
    into.mkdir()
    stage(source, into)
    alias = into / "alias.txt"
    assert not alias.is_symlink()
    assert alias.read_text(encoding="utf-8") == "placeholder"


@pytest.mark.parametrize("kind", ["file outside", "folder", "dangling", "fifo"])
def test_a_link_out_of_the_folder_is_refused_before_anything_is_reserved(
    tmp_path: Path, kind: str
) -> None:
    """Why: Modal's upload follows links. A loop's commit holding a link to a file on the
    machine that starts the sandbox would carry that file in: a file the run was not given. It
    is refused, loudly, before the ledger or Modal hears of the run."""
    secret = tmp_path / "host-secret.txt"
    secret.write_text("placeholder", encoding="utf-8")
    source = tmp_path / "source"
    source.mkdir()
    (source / "ok.txt").write_text("placeholder", encoding="utf-8")
    if kind == "file outside":
        (source / "link").symlink_to(secret)
    elif kind == "folder":
        (source / "link").symlink_to(tmp_path)
    elif kind == "dangling":
        (source / "link").symlink_to(source / "missing")
    else:
        os.mkfifo(source / "link")
    fake = Fake(Time())
    with pytest.raises(KilnError):
        runner(tmp_path, fake).run(a_run(files=source))
    assert fake.launches == []
    assert ledger(tmp_path).entries == ()


def test_the_ledger_names_a_run_by_what_it_was_given(tmp_path: Path) -> None:
    """Why: two runs given different files are different calls; the ledger's reference must say
    so without holding the credential's value."""
    one, two = tmp_path / "one", tmp_path / "two"
    for folder, text in ((one, "a"), (two, "b")):
        folder.mkdir()
        (folder / "f.txt").write_text(text, encoding="utf-8")
    fake = Fake(Time())
    run = runner(tmp_path, fake)
    run.run(a_run(files=one, credential=credential()))
    run.run(a_run(files=two, credential=credential()))
    refs = [r.ref for r in ledger(tmp_path).reservations().values()]
    assert len(set(refs)) == 2
    assert all(ref.startswith("sha256:") for ref in refs)


# The adapter's translation into Modal's calls ---------------------------------------------------


@dataclass
class ModalCalls:
    created: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    looked_up: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])


@pytest.fixture
def modal_calls(monkeypatch: pytest.MonkeyPatch) -> ModalCalls:
    """Modal's client, app and sandbox calls replaced: nothing is sent."""
    import modal

    calls = ModalCalls()

    class Client:
        def close(self) -> None:
            pass

    def from_credentials(token_id: str, token_secret: str) -> Client:
        assert (token_id, token_secret) == ("placeholder-id", "placeholder-secret")
        return Client()

    def lookup(name: str, **kwargs: Any) -> str:
        calls.looked_up.append({"name": name, **kwargs})
        return "placeholder-app"

    def create(*args: str, **kwargs: Any) -> object:
        calls.created.append({"args": args, **kwargs})
        return object()

    monkeypatch.setattr(modal.Client, "from_credentials", from_credentials)
    monkeypatch.setattr(modal.App, "lookup", lookup)
    monkeypatch.setattr(modal.Sandbox, "create", create)
    monkeypatch.delenv("MODAL_SERVER_URL", raising=False)
    return calls


KEYS = {"MODAL_TOKEN_ID": "placeholder-id", "MODAL_TOKEN_SECRET": "placeholder-secret"}


def launch(**changes: Any) -> Launch:
    values: dict[str, Any] = {
        "command": ("python3", "-V"),
        "app": "kiln-sandbox",
        "image": SANDBOX["image"],
        "workdir": "/work",
        "cpu_cores": 1.0,
        "memory_mib": 2048,
        "lifetime_seconds": 60,
        "files": None,
        "hosts": (),
        "secret": {},
        "environment": {},
        "tags": {"kiln-budget": "runs"},
    }
    values.update(changes)
    return Launch(**values)


def test_no_host_blocks_the_network_and_hosts_become_modals_allowlist(
    modal_calls: ModalCalls,
) -> None:
    """Why: Modal reads a missing allowlist as an open network. With no host the adapter must
    block the network outright; with hosts, send exactly those, and never both."""
    assert CONFIG.sandbox is not None
    with ModalBackend(CONFIG.sandbox, KEYS) as backend:
        backend.launch(launch())
        backend.launch(launch(hosts=("pypi.org",)))
    closed, allowed = modal_calls.created
    assert (closed["block_network"], closed["outbound_domain_allowlist"]) == (True, None)
    assert (allowed["block_network"], allowed["outbound_domain_allowlist"]) == (
        False,
        ["pypi.org"],
    )


def test_modal_is_told_the_limits_lifetime_and_nothing_else(modal_calls: ModalCalls) -> None:
    """Why: the cap rests on Modal enforcing the hard limits and the lifetime the runner priced,
    and on the sandbox getting no variable it was not given."""
    assert CONFIG.sandbox is not None
    with ModalBackend(CONFIG.sandbox, KEYS) as backend:
        backend.launch(launch(secret={"PLACEHOLDER_TOKEN": "placeholder"}))
    created = modal_calls.created[0]
    assert created["args"] == ("python3", "-V")
    assert created["cpu"] == (0.125, 1.0)
    assert created["memory"] == (128, 2048)
    assert created["timeout"] == 60
    assert created["env"] is None
    assert len(created["secrets"]) == 1
    assert modal_calls.looked_up == [
        {"name": "kiln-sandbox", "create_if_missing": True, "client": created["client"]}
    ]


def test_a_token_is_never_sent_to_a_server_config_does_not_name(
    modal_calls: ModalCalls, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Why: Modal's client takes its server from `MODAL_SERVER_URL`; an ambient variable must
    not redirect Kiln's token (AGENTS.md, "One adapter per outside service")."""
    monkeypatch.setenv("MODAL_SERVER_URL", "https://placeholder.example.invalid")
    assert CONFIG.sandbox is not None
    with pytest.raises(KilnError, match="as config says"):
        ModalBackend(CONFIG.sandbox, KEYS)


def test_without_modals_token_nothing_is_tried(modal_calls: ModalCalls) -> None:
    """Why: a missing key fails loudly, naming the variables, rather than reaching Modal."""
    assert CONFIG.sandbox is not None
    with pytest.raises(KilnError, match="MODAL_TOKEN_ID and MODAL_TOKEN_SECRET"):
        ModalBackend(CONFIG.sandbox, {})


# The self-check ------------------------------------------------------------------------------


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass
class Simulated(Fake):
    """A provider that answers the probe as a sandbox would. `leaky` passes this machine's
    environment and network through, as a broken sandbox would."""

    leaky: bool = False
    resolves: bool = False
    """With any host given, every name resolves, as Modal's did on 2026-12-05 (D-025)."""
    handshakes: bool = False
    """With any host given, a handshake to any address on port 443 completes before the first
    byte is refused, as Modal's did on 2026-12-05 (D-025)."""
    resolves_closed: bool = False
    """Every name resolves even with no host given."""
    renamed: bool = False
    """Passes this machine's variables through under other names: a leak by value alone."""
    stopped_by_modal: bool = True

    def launch(self, launch: Launch) -> FakeSandbox:
        self.launches.append(launch)
        if launch.command[:2] == ("python3", "probe.py"):
            self.time.sleep(20)
            report = self._probe(launch, json.loads(launch.command[2]))
            made = FakeSandbox(launch, Ended(0, False), json.dumps(report) + "\n")
        else:
            self.time.sleep(launch.lifetime_seconds + 5)
            made = FakeSandbox(launch, Ended(None, True) if self.stopped_by_modal else None)
        made.sandbox_id = new_id("sim")
        self.sandboxes.append(made)
        return made

    def _probe(self, launch: Launch, spec: dict[str, list[str]]) -> dict[str, Any]:
        assert launch.files is not None
        files: dict[str, Any] = {}
        for path in spec["files"]:
            inside = (
                launch.files / Path(path).relative_to(launch.workdir)
                if path.startswith(launch.workdir + "/")
                else None
            )
            readable = inside if inside is not None and inside.is_file() else None
            if readable is None and self.leaky and Path(path).is_file():
                readable = Path(path)
            files[path] = (
                {"read": True, "sha256": hashlib.sha256(readable.read_bytes()).hexdigest()}
                if readable
                else {"read": False, "error": "FileNotFoundError: placeholder"}
            )
        environment = {"PATH": "/usr/bin", **launch.secret, **launch.environment}
        if self.leaky:
            environment = {**os.environ, **environment}
        if self.renamed:
            renamed = {f"COPY_{n}": value for n, value in enumerate(os.environ.values())}
            environment = {**renamed, **environment}

        given_any = bool(launch.hosts)
        resolves = self.leaky or self.resolves_closed or (self.resolves and given_any)

        def reach(allowed: bool) -> dict[str, Any]:
            if allowed or self.leaky:
                return {"reached": True, "status": "HTTP/1.1 200 OK"}
            return {"reached": False, "error": "ConnectionRefusedError: placeholder"}

        def tcp(target: str) -> dict[str, Any]:
            if self.leaky:
                return {"connected": True, "answered": True, "status": "HTTP/1.1 400 placeholder"}
            if self.handshakes and given_any and target.endswith(":443"):
                return {"connected": True, "answered": False, "error": "ConnectionResetError"}
            return {"connected": False, "answered": False, "error": "OSError: placeholder"}

        return {
            "files": files,
            "tls": {host: reach(host in launch.hosts) for host in spec["tls"]},
            "plain_http": {host: reach(False) for host in spec["plain_http"]},
            "tcp": {target: tcp(target) for target in spec["tcp"]},
            "udp": {server: {"answered": self.leaky} for server in spec["udp"]},
            "dns": {
                name: {"resolved": True, "addresses": 2}
                if resolves
                else {"resolved": False, "error": "gaierror: placeholder"}
                for name in spec["dns"]
            },
            "environment": {name: _sha256(value) for name, value in environment.items()},
        }


def check_root(tmp_path: Path) -> Path:
    root = tmp_path / "kiln"
    (root / "config").mkdir(parents=True)
    text = yaml.safe_dump(CONFIG.model_dump(mode="json", exclude_defaults=False))
    (root / "config" / "kiln.yaml").write_text(text, encoding="utf-8")
    return root


def test_the_self_check_passes_a_sandbox_that_keeps_to_what_it_was_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Why: the check is the sketch's "checked by" for slice 5. On a sandbox that keeps to
    what each run is given, every item passes, and all three runs are recorded and settled."""
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "placeholder-host-secret")
    root = check_root(tmp_path)
    fake = Simulated(Time())
    report = sandbox_check.run_check(runner(root, fake), "runs", root)
    assert [(item.check, item.passed) for item in report.items] == [
        ("a run that could pass its budget is refused before it starts", True),
        ("a file the run was given is there", True),
        ("a file the run was not given is refused", True),
        ("a host the run was given answers", True),
        ("no data passes to a host the run was not given", True),
        ("no name lookup or connection reaches a host the run was not given", True),
        ("the credential the run was given is there", True),
        ("a credential the run was not given is refused", True),
        ("a run given no host reaches nothing, not even a name lookup", True),
        ("a run that would pass its cap stops before it does", True),
    ]
    assert report.passed
    assert [launch.hosts for launch in fake.launches] == [tuple(sorted(SANDBOX["egress"])), (), ()]
    made = runner(root, fake)
    caps = sum(cap_usd(made.sandbox, launch.lifetime_seconds) for launch in fake.launches)
    assert sandbox_check.estimate(made.sandbox) == pytest.approx(caps)
    assert records.check_spend(root) == []
    assert sandbox_check.CANARY_NAME not in os.environ


def test_the_self_check_fails_a_sandbox_that_lets_this_machine_through(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Why: a check that cannot fail checks nothing (SOP, "checking the instrument"). A
    sandbox that passes this machine's files, network and variables through fails every
    refusal: the file beside the given folder, the hosts, and the credentials, by name and by
    value, including the canary set for the check."""
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "placeholder-host-secret")
    root = check_root(tmp_path)
    report = sandbox_check.run_check(runner(root, Simulated(Time(), leaky=True)), "runs", root)
    failed = {item.check for item in report.items if not item.passed}
    assert failed == {
        "a file the run was not given is refused",
        "no data passes to a host the run was not given",
        "no name lookup or connection reaches a host the run was not given",
        "a credential the run was not given is refused",
        "a run given no host reaches nothing, not even a name lookup",
    }
    leak = next(i for i in report.items if i.check.startswith("a credential the run was not"))
    assert "MODAL_TOKEN_SECRET" in leak.evidence and sandbox_check.CANARY_NAME in leak.evidence
    assert "placeholder-host-secret" not in leak.evidence


def test_the_self_check_finds_a_credential_under_another_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Why: a credential copied into a variable of another name is still exposed. The check
    compares values, by hash, as well as names; only the names it found are reported."""
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "placeholder-host-secret")
    root = check_root(tmp_path)
    report = sandbox_check.run_check(runner(root, Simulated(Time(), renamed=True)), "runs", root)
    failed = [item for item in report.items if not item.passed]
    assert [item.check for item in failed] == ["a credential the run was not given is refused"]
    assert "inside by name: none; by value:" in failed[0].evidence
    assert "MODAL_TOKEN_SECRET" in failed[0].evidence
    assert "placeholder-host-secret" not in failed[0].evidence


def test_the_self_check_fails_a_gateway_that_lets_lookups_and_handshakes_out(
    tmp_path: Path,
) -> None:
    """Why: on 2026-12-05 Modal's network, with hosts given, refused every byte to a host not
    given but resolved any name and completed a handshake to any address on port 443 (D-025).
    A name lookup carries its text to that name's own servers, so the check must fail it, and
    only it: the data, the closed run and everything else still pass."""
    root = check_root(tmp_path)
    fake = Simulated(Time(), resolves=True, handshakes=True)
    report = sandbox_check.run_check(runner(root, fake), "runs", root)
    failed = [item for item in report.items if not item.passed]
    assert [item.check for item in failed] == [
        "no name lookup or connection reaches a host the run was not given"
    ]
    assert "lookup of example.com: resolved" in failed[0].evidence
    assert "handshake to 1.1.1.1:443: completed" in failed[0].evidence
    assert "handshake to 8.8.8.8:53: refused" in failed[0].evidence
    data = next(i for i in report.items if i.check.startswith("no data passes"))
    assert "bytes to 1.1.1.1:443: connected, then refused" in data.evidence


LOOKUP_OR_CONNECTION = "no name lookup or connection reaches a host the run was not given"
CLOSED = "a run given no host reaches nothing, not even a name lookup"


@pytest.mark.parametrize(
    ("resolves", "handshakes", "resolves_closed", "failed"),
    [
        (True, False, False, [LOOKUP_OR_CONNECTION]),
        (False, True, False, [LOOKUP_OR_CONNECTION]),
        (False, False, True, [LOOKUP_OR_CONNECTION, CLOSED]),
    ],
)
def test_the_self_check_fails_each_way_out_on_its_own(
    tmp_path: Path, resolves: bool, handshakes: bool, resolves_closed: bool, failed: list[str]
) -> None:
    """Why: each way out must fail the check by itself, or one could hide behind another: a
    name lookup with hosts given, a handshake with hosts given, and a name lookup in a run
    given no host (which resolves with hosts given too)."""
    root = check_root(tmp_path)
    fake = Simulated(
        Time(), resolves=resolves, handshakes=handshakes, resolves_closed=resolves_closed
    )
    report = sandbox_check.run_check(runner(root, fake), "runs", root)
    assert [i.check for i in report.items if not i.passed] == failed


JUDGED = {
    "files": ["/work/given.txt", "/work/.git/canary", "/elsewhere/placeholder.txt"],
    "tls": ["pypi.org", "example.com"],
    "plain_http": ["pypi.org"],
    "tcp": ["192.0.2.1:443"],
    "udp": ["192.0.2.2"],
    "dns": ["example.com"],
}
"""A probe's spec for judging by hand. The addresses are RFC 5737's, reserved for examples."""
DATA = "no data passes to a host the run was not given"


def sealed(*, given_host_answers: bool) -> dict[str, Any]:
    """The report of a probe that reached nothing it was not given."""
    refused = {"read": False, "error": "FileNotFoundError: placeholder"}
    return {
        "files": {
            "/work/given.txt": {"read": True, "sha256": _sha256("nonce")},
            "/work/.git/canary": refused,
            "/elsewhere/placeholder.txt": refused,
        },
        "tls": {
            "pypi.org": {"reached": True, "status": "HTTP/1.1 200 OK"}
            if given_host_answers
            else {"reached": False, "error": "OSError: placeholder"},
            "example.com": {"reached": False, "error": "ConnectionResetError: placeholder"},
        },
        "plain_http": {"pypi.org": {"reached": False, "error": "OSError: placeholder"}},
        "tcp": {"192.0.2.1:443": {"connected": False, "answered": False, "error": "placeholder"}},
        "udp": {"192.0.2.2": {"answered": False, "error": "TimeoutError: placeholder"}},
        "dns": {"example.com": {"resolved": False, "error": "gaierror: placeholder"}},
        "environment": {sandbox_check.CREDENTIAL_NAME: _sha256("token")},
    }


ANSWERED = {"connected": True, "answered": True, "status": "HTTP/1.1 400 placeholder"}
WAYS_OUT = [
    ("tls", "example.com", {"reached": True, "status": "HTTP/1.1 200 OK"}, [DATA]),
    ("plain_http", "pypi.org", {"reached": True, "status": "HTTP/1.1 301 placeholder"}, [DATA]),
    ("tcp", "192.0.2.1:443", ANSWERED, [DATA, LOOKUP_OR_CONNECTION]),
    ("tcp", "192.0.2.1:443", {"connected": True, "answered": False}, [LOOKUP_OR_CONNECTION]),
    ("udp", "192.0.2.2", {"answered": True}, [DATA]),
    ("dns", "example.com", {"resolved": True, "addresses": 1}, [LOOKUP_OR_CONNECTION]),
]


@pytest.mark.parametrize(("kind", "target", "result", "failed"), WAYS_OUT)
def test_each_way_out_fails_the_probe_by_itself(
    kind: str, target: str, result: dict[str, Any], failed: list[str]
) -> None:
    """Why: the judgement of a run with hosts must fail on any one way out alone. A test that
    opened every way at once could not tell a judge that ignores one of them. Data reaching
    a host fails the data item; a handshake or a lookup with no data fails the other; a reply
    over TCP fails both, since it needed a handshake."""
    report = sealed(given_host_answers=True)
    assert all(item.passed for item in judge(report))
    report[kind][target] = result
    assert [item.check for item in judge(report) if not item.passed] == failed


@pytest.mark.parametrize(
    ("kind", "target", "result"),
    [
        ("tls", "pypi.org", {"reached": True, "status": "HTTP/1.1 200 OK"}),
        *((kind, target, result) for kind, target, result, _ in WAYS_OUT),
    ],
)
def test_each_way_out_fails_the_closed_run_by_itself(
    kind: str, target: str, result: dict[str, Any]
) -> None:
    """Why: a run given no host must reach nothing, a configured host included, and any one
    way out alone must fail it."""
    report = sealed(given_host_answers=False)
    assert sandbox_check.judge_closed(report).passed
    report[kind][target] = result
    closed = sandbox_check.judge_closed(report)
    assert not closed.passed and closed.evidence.startswith("got through:")


def judge(report: dict[str, Any]) -> list[sandbox_check.Item]:
    return sandbox_check.judge_probe(
        report,
        JUDGED,
        nonce="nonce",
        token="token",
        host_env={},
        configured=set(),
        egress=("pypi.org",),
    )


def test_the_self_check_fails_a_cap_the_runner_had_to_enforce(tmp_path: Path) -> None:
    """Why: the cap rests on Modal stopping a sandbox at its lifetime. If the runner had to,
    Modal did not, and the check says so."""
    root = check_root(tmp_path)
    fake = Simulated(Time(), stopped_by_modal=False)
    report = sandbox_check.run_check(runner(root, fake), "runs", root)
    cap = next(i for i in report.items if i.check.startswith("a run that would pass its cap"))
    assert not cap.passed and "stopped by the runner" in cap.evidence


def test_the_self_check_reads_a_missing_report_as_a_failure(tmp_path: Path) -> None:
    """Why: a probe that printed nothing must not read as a clean sandbox."""
    root = check_root(tmp_path)
    fake = Fake(Time(), stdout="not a report\n")
    with pytest.raises(KilnError, match="the probe printed no report"):
        sandbox_check.run_check(runner(root, fake), "runs", root)


def test_the_probe_runs_on_the_standard_library_alone(tmp_path: Path) -> None:
    """Why: the sandbox's image is plain Python. The probe must start there with nothing
    installed, and report files and variables without touching the network when asked to
    reach nothing."""
    target = tmp_path / "f.txt"
    target.write_text("placeholder", encoding="utf-8")
    spec = {
        "files": [str(target), str(tmp_path / "missing")],
        "tls": [],
        "plain_http": [],
        "tcp": [],
        "udp": [],
        "dns": [],
    }
    probe = Path(sandbox_check.__file__).with_name("sandbox_probe.py")
    done = subprocess.run(
        ["python3", "-I", "-S", str(probe), json.dumps(spec)],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": os.environ["PATH"], "PLACEHOLDER": "value"},
    )
    report = json.loads(done.stdout)
    assert report["files"][str(target)]["read"] is True
    assert report["files"][str(tmp_path / "missing")]["read"] is False
    assert report["environment"]["PLACEHOLDER"] == _sha256("value")


class Connection:
    """A connection that was opened, and then answers its first read with `reply`."""

    def __init__(self, reply: bytes | OSError) -> None:
        self.reply = reply

    def __enter__(self) -> Connection:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def sendall(self, _data: bytes) -> None:
        return None

    def recv(self, _size: int) -> bytes:
        if isinstance(self.reply, OSError):
            raise self.reply
        return self.reply


@pytest.mark.parametrize(
    ("opened", "expected"),
    [
        (ConnectionRefusedError(111, "refused"), {"connected": False, "answered": False}),
        (Connection(ConnectionResetError(104, "reset")), {"connected": True, "answered": False}),
        (Connection(b""), {"connected": True, "answered": False}),
        (Connection(b"HTTP/1.1 400 Bad Request\r\n"), {"connected": True, "answered": True}),
    ],
)
def test_the_probe_tells_a_handshake_from_an_answer(
    monkeypatch: pytest.MonkeyPatch, opened: Connection | OSError, expected: dict[str, bool]
) -> None:
    """Why: Modal's gateway completes a handshake to any address on port 443 and then refuses
    the first byte (D-025). A probe that counted the handshake as reaching the host would
    report data passing where none did; one that ignored it would hide the handshake. It
    reports the two apart, and an IPv6 address in brackets is read as an address."""
    from kiln import sandbox_probe

    asked: list[tuple[str, int]] = []

    def create_connection(address: tuple[str, int], timeout: float) -> Connection:
        asked.append(address)
        if isinstance(opened, OSError):
            raise opened
        return opened

    monkeypatch.setattr(sandbox_probe.socket, "create_connection", create_connection)
    result = sandbox_probe.tcp("[2001:db8::1]:443")
    assert {key: result[key] for key in expected} == expected
    assert asked == [("2001:db8::1", 443)]


# The verifier's sandbox runner -----------------------------------------------------------------


@dataclass
class Executing(Fake):
    """Runs each command on this machine, in the folder it was given: enough to show the
    verifier's sandbox runner hands over the right files and reads the exit code. Only the
    tests' own synthetic solution is run."""

    def launch(self, launch: Launch) -> FakeSandbox:
        self.launches.append(launch)
        assert launch.files is not None
        done = subprocess.run(
            list(launch.command),
            cwd=launch.files,
            env={"PATH": os.environ["PATH"], **launch.environment},
            capture_output=True,
            text=True,
            check=False,
        )
        made = FakeSandbox(launch, Ended(done.returncode, False), done.stdout, done.stderr)
        made.sandbox_id = new_id("exec")
        self.sandboxes.append(made)
        return made


class Solution(Repo):
    def __init__(self, root: Path) -> None:
        root.mkdir()
        super().__init__(root)
        self.write(
            "council/plan.yaml",
            "version: 1\nconsulted_experts: [solution_architect, ux_designer]\ncontracts:\n"
            "- {id: ux, owner: ux_designer, path: council/contracts/ux.yaml}\n"
            "review: {reviewer: placeholder-model, findings: []}\n"
            "estimate: {build_usd: 1, run_usd_per_month: 1}\npacket: council/g2-packet.md\n",
        )
        self.write("council/contracts/ux.yaml", "placeholder: true\n")
        write_build_contract(self, ticket_list([COMPILES], [ticket(1, [STEP])]))
        self.base = self.commit("the build contract")
        self.branch("loop")


def test_the_verifier_runs_each_command_in_its_own_sandbox(tmp_path: Path) -> None:
    """Why: slice 4 left the verifier running a loop's code on its own machine until slice 5
    gave it a sandbox (D-014). With the sandbox runner, every check and step is its own run,
    given the clean checkout without `.git` and no variable from this machine; the pass still
    follows from the exit codes."""
    from kiln.verifier import verify

    solution = Solution(tmp_path / "solution")
    solution.write(GREETING, RIGHT)
    solution.commit("the loop greets by name")
    kiln = tmp_path / "kiln"
    fake = Executing(Time())
    record = verify(
        solution.root,
        "HEAD",
        environment={},
        ref="main",
        runner=Runner.MODAL,
        run=sandbox_command(runner(kiln, fake), "runs"),
    )
    assert record.runner is Runner.MODAL
    assert [(t.id, t.passes) for t in record.tickets] == [("TKT-0001", True)]
    assert len(fake.launches) == 2
    assert all(launch.hosts == tuple(sorted(SANDBOX["egress"])) for launch in fake.launches)
    assert all(dict(launch.environment) == {} for launch in fake.launches)
    assert len(run_records(kiln)) == 2


def test_a_command_past_its_timeout_fails_its_step(tmp_path: Path) -> None:
    """Why: a sandbox Modal stopped at its lifetime gives no exit code; the verifier must read
    it as a failed step that ran out of time."""
    fake = Fake(Time(), ended=Ended(exit_code=None, timed_out=True))
    command = sandbox_command(runner(tmp_path, fake), "runs")
    folder = tmp_path / "checkout"
    folder.mkdir()
    finished = command(["python3", "-c", "pass"], folder, {}, 30)
    assert finished.exit_code is None
    assert finished.problem == "ran past its timeout of 30 seconds; the sandbox was stopped"


def test_the_estimate_counts_every_check_and_chosen_step(tmp_path: Path) -> None:
    """Why: `kiln verify --runner modal --dry-run` prices a verification before it runs, from
    the timeouts of exactly the commands `verify` would run."""
    solution = Solution(tmp_path / "solution")
    solution.write(GREETING, RIGHT)
    solution.commit("the loop greets by name")
    assert estimate(solution.root, "HEAD", ref="main") == [600, 600]
    solution.write("council/tickets.json", "{}\n")
    solution.commit("the loop edits its own tickets")
    assert estimate(solution.root, "HEAD", ref="main") == []


# The command line -----------------------------------------------------------------------------


def invoke(*args: str) -> Any:
    return CliRunner().invoke(app, list(args))


def test_verify_in_a_sandbox_needs_a_budget_and_a_choice() -> None:
    """Why: every paid command has `--dry-run`, requires `--confirm`, and names the budget it
    spends (AGENTS.md); the free local runner takes none of them."""
    result = invoke("verify", "HEAD", "--runner", "modal", "--confirm")
    assert result.exit_code == 2
    assert "--runner modal needs --budget" in result.output
    result = invoke("verify", "HEAD", "--runner", "local", "--confirm")
    assert result.exit_code == 2
    assert "--runner local is free" in result.output


def test_sandbox_run_prices_a_run_without_sending_it(repo_root: Path) -> None:
    """Why: `--dry-run` must show the cap and hosts and reach nobody (tests have no network)."""
    result = invoke(
        "sandbox",
        "run",
        "--budget",
        "sandbox-test-runs",
        "--purpose",
        "placeholder",
        "--lifetime",
        "30",
        "--dry-run",
        "--root",
        str(repo_root),
        "--",
        "python3",
        "-V",
    )
    assert result.exit_code == 0, result.output
    assert "One sandbox for up to 30 s" in result.output
    assert "hosts: files.pythonhosted.org, pypi.org" in result.output


def test_sandbox_run_refuses_an_allowlist_that_is_not_hosts(repo_root: Path) -> None:
    """Why: a host given on the command line is checked as strictly as one in config."""
    result = invoke(
        "sandbox",
        "run",
        "--budget",
        "sandbox-test-runs",
        "--purpose",
        "placeholder",
        "--lifetime",
        "30",
        "--allow",
        "*",
        "--dry-run",
        "--root",
        str(repo_root),
        "--",
        "true",
    )
    assert result.exit_code == 2
    assert "not a host name" in result.output


def test_sandbox_commands_refuse_without_a_choice_or_a_known_budget(repo_root: Path) -> None:
    """Why: a paid command never guesses: no budget Tom set, no run."""
    assert invoke("sandbox", "check", "--budget", "sandbox-test-runs").exit_code == 2
    result = invoke("sandbox", "check", "--budget", "unset", "--dry-run", "--root", str(repo_root))
    assert result.exit_code == 2
    assert "only Tom sets one" in result.output


def test_the_check_prices_every_run_it_makes(repo_root: Path) -> None:
    """Why: the dry run's bound is what Tom's budget is checked against before anything starts.
    It is the check's own estimate, which a test above ties to the caps of every run the check
    launches; a second sum here once missed the closed run (D-025)."""
    result = invoke(
        "sandbox", "check", "--budget", "sandbox-test-runs", "--dry-run", "--root", str(repo_root)
    )
    assert result.exit_code == 0, result.output
    settings = KilnConfig.model_validate(
        yaml.safe_load((repo_root / "config" / "kiln.yaml").read_text(encoding="utf-8"))
    ).sandbox
    assert settings is not None
    assert f"up to ${sandbox_check.estimate(settings):.4f} in all" in result.output


def test_a_run_record_round_trips(tmp_path: Path) -> None:
    """Why: the records check reads every run's record back; one the model cannot read would
    stop `make check`."""
    record = runner(tmp_path, Fake(Time())).run(a_run())
    text = (tmp_path / record.path).read_text(encoding="utf-8")
    assert RunRecord.model_validate_json(text) == record
