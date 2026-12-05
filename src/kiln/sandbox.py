"""The sandbox runner: agent-written code runs only here (ADR-0007), on Modal (slice 5; D-025).

A **run** is one command in one fresh Modal sandbox. It is given exactly four things, and
nothing from the machine that starts it:

1. **Files:** one local folder, copied to the sandbox's working folder. Only regular files are
   copied, `.git` folders are left out (history is not what a run is given), and a link to
   anything outside the folder is refused. Modal's upload follows links, so a checkout holding a
   link to a file on this machine would otherwise carry that file into the sandbox.
2. **Hosts:** data passes only over TLS on port 443 to each named host: Modal matches the name
   in the TLS handshake and resolves it itself. With no host, the network is blocked outright,
   name lookups included. With hosts, a run can still look up any name and open a handshake to
   any address on port 443 (the first limit below).
3. **At most one credential,** scoped and short-lived: it must say what it can do and expire
   within `credential_max_minutes` of the run's start. It is one environment variable in the
   sandbox, through a Modal secret made for the run. Its value is never recorded: it is struck
   out of the run's output before anything is written.
4. **A cap:** the run's lifetime, priced at the sandbox's hard CPU and memory limits at Modal's
   sandbox rates, plus `overhead_seconds`. The cap is reserved in the spend ledger before the
   sandbox exists, and a run that could pass its budget is refused there. Modal stops the
   sandbox when its lifetime ends, so a run cannot pass its cap; the runner stops it too if
   Modal has not, a little later.

Each run is settled at its lifetime as this machine measured it (from the request to create
it until it was seen to finish), at the hard limits: an upper bound, recorded as `inferred`.
Modal bills `max(request, use)`, which the limits bound. The run's record, with its output, is
written to `docs/sandbox/runs/<sandbox id>.json` and settles its reservation.

**Limits, stated plainly.**

- *With hosts, name lookups and handshakes leave the sandbox* (observed 2026-12-05; D-025).
  Modal's resolver answers any name, so a lookup's text reaches that name's own servers and
  their answer comes back: a run given any host can send data to, and read it from, anyone who
  runs a domain. A TCP handshake to any address on port 443 also completes before the first
  byte is refused. Neither is open to a run given no host.
- *Domain fronting.* Modal's own page says a TLS route can be reached with an allowed name in
  the handshake and another host behind it. The allowlist narrows where a run's traffic goes; it
  does not stop a determined workload from reaching a host that shares a front.
- *Package hosts carry anything.* Allowing PyPI allows downloading any package on it, and
  uploading one with a token. The run holds no PyPI token.
- *The image is trusted.* It is a registry image pinned by digest; what is in it is not checked.
- *Modal is trusted* to enforce the lifetime, the limits and the network policy. `kiln sandbox
  check` observes that it does, for one run, on the day it is run.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import shutil
import stat
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, Protocol

from pydantic import Field, SecretStr, TypeAdapter, ValidationError

from kiln import spend
from kiln.config import EnvName, Host, KilnConfig, SandboxConfig, SandboxPrices
from kiln.errors import KilnError
from kiln.model import Record, Text
from kiln.recordfile import write_atomic
from kiln.spend import BudgetName, Clock, UtcTime, now_utc
from kiln.vocabulary import Actor, Basis

if TYPE_CHECKING:
    import modal

RUNS_DIR = Path("docs/sandbox/runs")
MAX_LIFETIME_SECONDS = 24 * 60 * 60
"""Modal's own limit on a sandbox's lifetime."""
OUTPUT_CHARS = 64_000
"""How much of each output stream a run's record keeps: its end, where failures show."""
STOP_GRACE_SECONDS = 60.0
"""How long past its lifetime and overhead the runner waits for Modal before stopping a sandbox
itself."""
POLL_SECONDS = 1.0
REDACTED = "[credential {name}]"

_HOSTS: TypeAdapter[tuple[Host, ...]] = TypeAdapter(tuple[Host, ...])
_ENV_NAME: TypeAdapter[EnvName] = TypeAdapter(EnvName)


class Credential(Record):
    """The one credential a run may be given. Its value is never written anywhere."""

    name: EnvName
    """The environment variable it is given as."""
    value: SecretStr
    scope: Text
    """What it can do, such as `contents:write on one repository`."""
    expires: UtcTime


class GivenCredential(Record):
    """A credential as a run's record names it: everything but the value."""

    name: EnvName
    scope: Text
    expires: UtcTime


@dataclass(frozen=True)
class Run:
    """What a run is given. Anything not here, it does not get."""

    command: Sequence[str]
    purpose: str
    """Why it runs, in a few words; recorded with it."""
    budget: str
    lifetime_seconds: float
    """Modal stops the sandbox this long after it starts. Rounded up to whole seconds."""
    files: Path | None = None
    hosts: Sequence[str] = ()
    credential: Credential | None = None
    environment: Mapping[str, str] = field(default_factory=dict[str, str])
    """Plain variables, never credentials: their names are recorded, their values are not."""


class Manifest(Record):
    """The files a run was given, as copied: each path with the hash of its bytes."""

    files: tuple[tuple[str, str], ...]
    """Each `(relative path, sha256)`, in path order."""

    @property
    def sha256(self) -> str:
        lines = "".join(f"{path}\t{digest}\n" for path, digest in self.files)
        return hashlib.sha256(lines.encode("utf-8")).hexdigest()


class Given(Record):
    """What a run was given, as its record keeps it."""

    files: int
    files_sha256: str | None
    """The manifest's hash: one line per file, `path<TAB>sha256`, in path order."""
    hosts: tuple[Host, ...]
    credential: GivenCredential | None
    environment: tuple[EnvName, ...]


class RunRecord(Record):
    """One sandbox run: what it was given, what it did and what it cost."""

    version: Literal[1] = 1
    sandbox_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]+$")]
    by: Actor
    purpose: Text
    budget: BudgetName
    reservation: Annotated[int, Field(ge=1)]
    started: UtcTime
    finished: UtcTime
    elapsed_seconds: Annotated[float, Field(ge=0)]
    """From the request to create the sandbox until it was seen to finish, on this machine."""
    app: Text
    image: Text
    command: tuple[Text, ...]
    cpu_cores: float
    memory_mib: int
    usd_per_second: SandboxPrices
    lifetime_seconds: Annotated[int, Field(ge=1)]
    overhead_seconds: float
    cap_usd: Annotated[float, Field(ge=0)]
    given: Given
    exit_code: int | None
    timed_out: bool
    """Modal stopped it at the end of its lifetime."""
    stopped_by_runner: bool
    """Modal had not stopped it in time, so the runner did."""
    stdout: str
    stderr: str
    truncated: bool
    usd: Annotated[float, Field(ge=0)]
    basis: Basis

    @property
    def path(self) -> Path:
        return RUNS_DIR / f"{self.sandbox_id}.json"


def run_records(root: Path) -> list[tuple[str, RunRecord]]:
    """Every run's record, with its repo path, in path order."""
    directory = root / RUNS_DIR
    if not directory.is_dir():
        return []
    records: list[tuple[str, RunRecord]] = []
    for path in sorted(directory.glob("*.json")):
        relative = (RUNS_DIR / path.name).as_posix()
        try:
            records.append(
                (relative, RunRecord.model_validate_json(path.read_text(encoding="utf-8")))
            )
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(part) for part in first["loc"]) or "(record)"
            raise KilnError(
                f"invalid sandbox run record; first: {where}: {first['msg']}", item=relative
            ) from exc
    return records


def settings(config: KilnConfig) -> SandboxConfig:
    if config.sandbox is None:
        raise KilnError("config has no `sandbox` section", see="config/kiln.yaml")
    return config.sandbox


def lifetime(seconds: float) -> int:
    """A run's lifetime in whole seconds, as Modal takes it, or a `KilnError`."""
    if not math.isfinite(seconds) or seconds <= 0:
        raise KilnError(f"a run's lifetime must be a positive number of seconds, not {seconds}")
    whole = math.ceil(seconds)
    if whole > MAX_LIFETIME_SECONDS:
        raise KilnError(
            f"a run's lifetime may be at most {MAX_LIFETIME_SECONDS} seconds, Modal's limit; "
            f"{whole} asked"
        )
    return whole


def cap_usd(sandbox: SandboxConfig, lifetime_seconds: int) -> float:
    """The most a run of this lifetime can cost: its lifetime and the overhead, at the hard
    limits. Rounded up to the micro-dollar, so a bound never rounds down."""
    usd = sandbox.usd_per_run_second() * (lifetime_seconds + sandbox.overhead_seconds)
    return math.ceil(round(usd * 1_000_000, 3)) / 1_000_000


def settled_usd(sandbox: SandboxConfig, lifetime_seconds: int, elapsed: float) -> float:
    """What a run is settled at: what it ran, as measured here, at the hard limits, and never
    more than its cap."""
    billed = min(elapsed, lifetime_seconds + sandbox.overhead_seconds)
    usd = math.ceil(round(sandbox.usd_per_run_second() * billed * 1_000_000, 3)) / 1_000_000
    return min(usd, cap_usd(sandbox, lifetime_seconds))


# The adapter: what the runner needs from a sandbox provider, and nothing more.


@dataclass(frozen=True)
class Launch:
    """Everything a provider is told about one sandbox."""

    command: tuple[str, ...]
    app: str
    image: str
    workdir: str
    cpu_cores: float
    memory_mib: int
    lifetime_seconds: int
    files: Path | None
    """A folder holding only what the run was given."""
    hosts: tuple[str, ...]
    """Empty means the network is blocked."""
    secret: Mapping[str, str]
    """At most one variable: the credential."""
    environment: Mapping[str, str]
    tags: Mapping[str, str]


@dataclass(frozen=True)
class Ended:
    exit_code: int | None
    timed_out: bool


class Launched(Protocol):
    """A sandbox that has been created."""

    @property
    def sandbox_id(self) -> str: ...

    def poll(self) -> Ended | None:
        """How it ended, or `None` while it runs."""
        ...

    def outputs(self) -> tuple[str, str]:
        """Its stdout and stderr, once it has ended."""
        ...

    def stop(self) -> None:
        """Stop it now. Nothing if it has already ended."""
        ...


class NotStarted(Exception):  # noqa: N818 -- a fact about the sandbox, not an error class name
    """The provider refused before any sandbox existed, so nothing can have been billed."""


class Backend(Protocol):
    def launch(self, launch: Launch) -> Launched:
        """Create the sandbox and start its command. Raises `NotStarted` when nothing was
        created; any other exception may come after the provider created it."""
        ...


# The runner.


@dataclass(frozen=True)
class Planned:
    """A run checked and priced, before anything is reserved or sent."""

    run: Run
    command: tuple[str, ...]
    lifetime_seconds: int
    cap_usd: float
    hosts: tuple[str, ...]
    environment: tuple[str, ...]

    def ref(self, manifest: Manifest | None) -> str:
        """What the run is, as the ledger names it: the hash of everything it is given except
        the credential's value."""
        credential = self.run.credential
        described = {
            "command": list(self.command),
            "lifetime_seconds": self.lifetime_seconds,
            "files_sha256": manifest.sha256 if manifest else None,
            "hosts": list(self.hosts),
            "credential": None
            if credential is None
            else [credential.name, credential.scope, credential.expires.isoformat()],
            "environment": list(self.environment),
        }
        text = json.dumps(described, sort_keys=True, ensure_ascii=False)
        return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def plan(run: Run, config: KilnConfig, *, now: datetime) -> Planned:
    """Check what a run is given, and price it. Free; reserves and sends nothing."""
    sandbox = settings(config)
    command = tuple(run.command)
    if not command or not all(command):
        raise KilnError("a run needs a command: a list of non-empty arguments")
    if not run.purpose.strip():
        raise KilnError("a run needs a purpose, recorded with it")
    if run.budget not in config.budgets:
        raise KilnError(
            f"budget {run.budget!r} is not in config `budgets`; only Tom sets one",
            see="config/kiln.yaml, budgets",
        )
    seconds = lifetime(run.lifetime_seconds)
    try:
        hosts = tuple(sorted(set(_HOSTS.validate_python(tuple(run.hosts)))))
        names = tuple(sorted(_ENV_NAME.validate_python(name) for name in run.environment))
    except ValidationError as exc:
        first = exc.errors()[0]
        raise KilnError(
            f"{first['input']!r} is not a host name or variable name a run can be given: "
            f"{first['msg']}",
            see="src/kiln/config.py, Host",
        ) from exc
    if run.files is not None and not run.files.is_dir():
        raise KilnError("a run's files are one folder, and this is not one", item=str(run.files))
    credential = run.credential
    if credential is not None:
        value = credential.value.get_secret_value()
        if not value:
            raise KilnError("the credential is empty", item=credential.name)
        if credential.expires <= now:
            raise KilnError("the credential has expired", item=credential.name)
        latest = now + timedelta(minutes=sandbox.credential_max_minutes)
        if credential.expires > latest:
            raise KilnError(
                f"the credential expires at {credential.expires.isoformat()}, more than "
                f"{sandbox.credential_max_minutes} minutes after the run starts; a run is given "
                "only a short-lived credential",
                item=credential.name,
                see="config/kiln.yaml, sandbox.credential_max_minutes",
            )
        if credential.name in run.environment:
            raise KilnError("the credential's name is also a plain variable", item=credential.name)
        if any(value in part for part in command) or value in run.environment.values():
            raise KilnError(
                "the credential's value is in the command or a plain variable, where it would be "
                "recorded; give it only as the credential",
                item=credential.name,
            )
    return Planned(
        run=run,
        command=command,
        lifetime_seconds=seconds,
        cap_usd=cap_usd(sandbox, seconds),
        hosts=hosts,
        environment=names,
    )


def stage(source: Path, into: Path) -> Manifest:
    """Copy the regular files under `source` into the empty folder `into`, leaving out every
    `.git` folder, and return what was copied.

    A link is followed only to a file inside `source`; one that leads outside it, or to a
    folder, a device or nothing, is refused. Nothing else is skipped."""
    top = source.resolve()
    files: list[tuple[str, str]] = []
    for folder, dirs, names in os.walk(top, followlinks=False):
        here = Path(folder)
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in dirs:
            if (here / name).is_symlink():
                raise KilnError(
                    "the run's folder holds a link to a folder; only files are given to a run",
                    item=str((here / name).relative_to(top)),
                )
        for name in sorted(names):
            path = here / name
            relative = path.relative_to(top).as_posix()
            target = path.resolve() if path.is_symlink() else path
            if path.is_symlink() and not target.is_relative_to(top):
                raise KilnError(
                    "the run's folder holds a link to something outside it, which would carry "
                    "a file the run was not given into the sandbox",
                    item=relative,
                )
            mode = target.stat().st_mode if target.exists() else 0
            if not stat.S_ISREG(mode):
                raise KilnError(
                    "the run's folder holds something that is not a regular file", item=relative
                )
            destination = into / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(target, destination)
            destination.chmod(0o755 if mode & 0o111 else 0o644)
            files.append((relative, hashlib.sha256(destination.read_bytes()).hexdigest()))
    return Manifest(files=tuple(sorted(files)))


def _redact(text: str, credential: Credential | None) -> str:
    if credential is None:
        return text
    return text.replace(credential.value.get_secret_value(), REDACTED.format(name=credential.name))


def _tail(text: str) -> tuple[str, bool]:
    if len(text) <= OUTPUT_CHARS:
        return text, False
    return text[-OUTPUT_CHARS:], True


class SandboxRunner:
    """Runs commands in sandboxes, each reserved, recorded and settled in Kiln's repo at `root`.

    `by` is who asks for the runs: a build session, or the verifier."""

    def __init__(
        self,
        root: Path,
        config: KilnConfig,
        backend: Backend,
        *,
        by: Actor,
        clock: Clock = now_utc,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.root, self.config, self.sandbox = root, config, settings(config)
        self.backend, self.by = backend, by
        self.clock, self.monotonic, self.sleep = clock, monotonic, sleep

    def run(self, run: Run) -> RunRecord:
        """Run one command in a fresh sandbox, and return its record, written and settled."""
        planned = plan(run, self.config, now=self.clock())
        with tempfile.TemporaryDirectory(prefix="kiln-sandbox-") as scratch:
            staged: Path | None = None
            manifest: Manifest | None = None
            if run.files is not None:
                staged = Path(scratch) / "files"
                staged.mkdir()
                manifest = stage(run.files, staged)
            held = spend.reserve(
                self.root,
                self.config,
                budget=run.budget,
                usd=planned.cap_usd,
                command="kiln sandbox",
                ref=planned.ref(manifest),
                by=self.by,
                now=self.clock,
            )
            reservation = held.reservation.entry
            started, begun = self.clock(), self.monotonic()
            try:
                launched = self.backend.launch(self._launch(planned, staged, reservation))
            except NotStarted as exc:
                self._settle(reservation, 0.0, f"not started: {exc}", Basis.OBSERVED, None)
                raise KilnError(
                    f"Modal did not start the sandbox ({exc}); nothing was spent",
                    see="kiln doctor",
                ) from exc
            except Exception as exc:
                raise self._open(reservation, planned, f"{type(exc).__name__}: {exc}") from exc
            try:
                ended, stopped = self._await(launched, planned.lifetime_seconds, begun)
                stdout, stderr = launched.outputs()
            except Exception as exc:
                # Modal stops it at the end of its lifetime regardless; this only ends it sooner.
                with contextlib.suppress(Exception):
                    launched.stop()
                raise self._open(
                    reservation, planned, f"{type(exc).__name__} while it ran: {exc}"
                ) from exc
            elapsed = round(self.monotonic() - begun, 3)
            record = self._record(
                planned,
                manifest,
                launched.sandbox_id,
                reservation,
                started,
                elapsed,
                ended,
                stopped,
                (stdout, stderr),
            )
        write_atomic(
            self.root / record.path, record.model_dump_json(indent=2) + "\n", exclusive=True
        )
        outcome = "timed out" if record.timed_out else f"exited {record.exit_code}"
        self._settle(reservation, record.usd, outcome, Basis.INFERRED, record.path.as_posix())
        return record

    def _launch(self, planned: Planned, staged: Path | None, reservation: int) -> Launch:
        credential = planned.run.credential
        return Launch(
            command=planned.command,
            app=self.sandbox.app,
            image=self.sandbox.image,
            workdir=self.sandbox.workdir,
            cpu_cores=self.sandbox.cpu_cores,
            memory_mib=self.sandbox.memory_mib,
            lifetime_seconds=planned.lifetime_seconds,
            files=staged,
            hosts=planned.hosts,
            secret={}
            if credential is None
            else {credential.name: credential.value.get_secret_value()},
            environment=dict(planned.run.environment),
            tags={"kiln-budget": planned.run.budget, "kiln-reservation": str(reservation)},
        )

    def _await(self, launched: Launched, lifetime_seconds: int, begun: float) -> tuple[Ended, bool]:
        """Wait for the sandbox to end. If Modal has not stopped it a minute after its lifetime
        and overhead, stop it here."""
        deadline = begun + lifetime_seconds + self.sandbox.overhead_seconds + STOP_GRACE_SECONDS
        while True:
            ended = launched.poll()
            if ended is not None:
                return ended, False
            if self.monotonic() >= deadline:
                launched.stop()
                return Ended(exit_code=None, timed_out=True), True
            self.sleep(POLL_SECONDS)

    def _record(
        self,
        planned: Planned,
        manifest: Manifest | None,
        sandbox_id: str,
        reservation: int,
        started: datetime,
        elapsed: float,
        ended: Ended,
        stopped: bool,
        outputs: tuple[str, str],
    ) -> RunRecord:
        run, credential = planned.run, planned.run.credential
        stdout, cut_out = _tail(_redact(outputs[0], credential))
        stderr, cut_err = _tail(_redact(outputs[1], credential))
        return RunRecord(
            sandbox_id=sandbox_id,
            by=self.by,
            purpose=run.purpose,
            budget=run.budget,
            reservation=reservation,
            started=started,
            finished=max(started, self.clock()),
            elapsed_seconds=elapsed,
            app=self.sandbox.app,
            image=self.sandbox.image,
            command=planned.command,
            cpu_cores=self.sandbox.cpu_cores,
            memory_mib=self.sandbox.memory_mib,
            usd_per_second=self.sandbox.usd_per_second,
            lifetime_seconds=planned.lifetime_seconds,
            overhead_seconds=self.sandbox.overhead_seconds,
            cap_usd=planned.cap_usd,
            given=Given(
                files=len(manifest.files) if manifest else 0,
                files_sha256=manifest.sha256 if manifest else None,
                hosts=planned.hosts,
                credential=None
                if credential is None
                else GivenCredential(
                    name=credential.name, scope=credential.scope, expires=credential.expires
                ),
                environment=planned.environment,
            ),
            exit_code=None if ended.timed_out else ended.exit_code,
            timed_out=ended.timed_out,
            stopped_by_runner=stopped,
            stdout=stdout,
            stderr=stderr,
            truncated=cut_out or cut_err,
            usd=settled_usd(self.sandbox, planned.lifetime_seconds, elapsed),
            basis=Basis.INFERRED,
        )

    def _settle(
        self, reservation: int, usd: float, outcome: str, basis: Basis, record: str | None
    ) -> None:
        spend.settle(
            self.root,
            self.config,
            reservation,
            usd=usd,
            outcome=outcome,
            basis=basis,
            by=self.by,
            record=record,
            now=self.clock,
        )

    def _open(self, reservation: int, planned: Planned, what: str) -> KilnError:
        return KilnError(
            f"the sandbox may have run ({what[:200]}), so it may have been billed; ledger "
            f"reservation {reservation} holds its cap of ${planned.cap_usd:.4f} until it is "
            "settled from Modal's usage page with `kiln spend settle`",
            see="kiln spend",
        )


# Modal, the one provider. Imported only when a run is made, so the rest of Kiln never loads it.

MIN_CPU_CORES = 0.125
MIN_MEMORY_MIB = 128
"""What a sandbox reserves: Modal's minimum. It bursts to the limits in config, which bound the
bill, since Modal bills `max(request, use)`."""


def _keys(sandbox: SandboxConfig, env: Mapping[str, str]) -> tuple[str, str]:
    token_id, token_secret = env.get(sandbox.token_id_env), env.get(sandbox.token_secret_env)
    if not token_id or not token_secret:
        raise KilnError(
            f"Modal's token is not set: {sandbox.token_id_env} and {sandbox.token_secret_env}",
            see=".env.example",
        )
    return token_id, token_secret


def _server_url_is(sandbox: SandboxConfig) -> None:
    """Modal's client reads its server from `MODAL_SERVER_URL` or a profile file. Refuse to
    send a token anywhere but the server config names."""
    from modal.config import config as modal_settings

    found = modal_settings.get("server_url")
    if found != sandbox.server_url:
        raise KilnError(
            f"Modal's client would connect to {found!r}, not {sandbox.server_url!r} as config "
            "says; unset MODAL_SERVER_URL or the profile that sets it",
            see="config/kiln.yaml, sandbox.servers",
        )


def modal_check(
    sandbox: SandboxConfig, env: Mapping[str, str]
) -> tuple[Literal["ok", "unauthorised", "unreachable"], str]:
    """A free, read-only call that shows Modal answers with the token in the environment, and a
    line saying so. Raises `KilnError` if the token is not set."""
    import modal
    from modal import exception as modal_exception

    token = _keys(sandbox, env)
    try:
        modal.Client.verify(sandbox.server_url, token)
    except modal_exception.AuthError:
        return "unauthorised", "Modal refused the token"
    except modal_exception.ConnectionError as exc:
        return "unreachable", f"cannot reach {sandbox.servers[0]}: {exc}"
    return "ok", f"{sandbox.servers[0]} accepts the token, through Modal's client"


class _ModalSandbox:
    def __init__(self, sandbox: modal.Sandbox) -> None:
        self._sandbox = sandbox

    @property
    def sandbox_id(self) -> str:
        return self._sandbox.object_id

    def poll(self) -> Ended | None:
        from modal import exception as modal_exception

        code = self._sandbox.poll()
        if code is None:
            return None
        try:
            self._sandbox.wait(raise_on_termination=False)
        except modal_exception.SandboxTimeoutError:
            return Ended(exit_code=None, timed_out=True)
        return Ended(exit_code=code, timed_out=False)

    def outputs(self) -> tuple[str, str]:
        return self._sandbox.stdout.read(), self._sandbox.stderr.read()

    def stop(self) -> None:
        self._sandbox.terminate()


class ModalBackend:
    """Creates sandboxes on Modal with the token named in config, at the server config names.

    Use it as a context manager: the connection is closed at the end."""

    def __init__(self, sandbox: SandboxConfig, env: Mapping[str, str]) -> None:
        import modal

        _server_url_is(sandbox)
        self._client = modal.Client.from_credentials(*_keys(sandbox, env))

    def __enter__(self) -> ModalBackend:
        return self

    def __exit__(self, *_: object) -> None:
        self._client.close()

    def launch(self, launch: Launch) -> Launched:
        import modal
        from modal import exception as modal_exception

        refused = (
            modal_exception.AuthError,
            modal_exception.ConnectionError,
            modal_exception.InvalidError,
            modal_exception.NotFoundError,
        )
        try:
            app = modal.App.lookup(launch.app, create_if_missing=True, client=self._client)
        except refused as exc:
            raise NotStarted(f"{type(exc).__name__}: {exc}") from exc
        # Modal types its `**kwargs` as unknown; nothing is passed through them here.
        image = modal.Image.from_registry(launch.image)  # pyright: ignore[reportUnknownMemberType]
        if launch.files is not None:
            image = image.add_local_dir(launch.files, launch.workdir)
        secrets = [modal.Secret.from_dict(dict(launch.secret))] if launch.secret else []
        try:
            created = modal.Sandbox.create(
                *launch.command,
                app=app,
                image=image,
                env=dict(launch.environment) or None,
                secrets=secrets,
                timeout=launch.lifetime_seconds,
                workdir=launch.workdir if launch.files is not None else None,
                cpu=(MIN_CPU_CORES, launch.cpu_cores),
                memory=(MIN_MEMORY_MIB, launch.memory_mib),
                tags=dict(launch.tags),
                client=self._client,
                # No host: no network at all. An empty allowlist is never sent: Modal reads
                # `None` as open, and an empty list is too easily turned into `None`.
                block_network=not launch.hosts,
                outbound_domain_allowlist=list(launch.hosts) if launch.hosts else None,
            )
        except (modal_exception.AuthError, modal_exception.InvalidError) as exc:
            raise NotStarted(f"{type(exc).__name__}: {exc}") from exc
        return _ModalSandbox(created)
