"""The `kiln` command line. Every command exits 0 on success and 2 on a failure to act on."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

import httpx
import typer

from kiln import approvals as approvals_module
from kiln import cards as cards_module
from kiln import doctor as doctor_module
from kiln import evals as evals_module
from kiln import findings as findings_module
from kiln import gates as gates_module
from kiln import records as records_module
from kiln import review as review_module
from kiln import sandbox as sandbox_module
from kiln import sandbox_check as sandbox_check_module
from kiln import scanners as scanners_module
from kiln import spend as spend_module
from kiln import verifier as verifier_module
from kiln.artefacts import COUNCIL_DIR, Runner
from kiln.config import DEFAULT_CONFIG_PATH, KilnConfig, load_config
from kiln.errors import EXIT_FAILURE, KilnError
from kiln.vocabulary import Actor, Basis

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Kiln: the software factory.")
records_app = typer.Typer(no_args_is_help=True, help="The repo's records.")
app.add_typer(records_app, name="records")
spend_app = typer.Typer(help="The spend ledger: every paid call against a budget Tom set.")
app.add_typer(spend_app, name="spend")
sandbox_app = typer.Typer(
    no_args_is_help=True,
    help="The sandbox runner: agent-written code runs only in a sandbox (ADR-0007).",
)
app.add_typer(sandbox_app, name="sandbox")


def _fail(message: str) -> typer.Exit:
    typer.echo(f"error: {message}", err=True)
    return typer.Exit(EXIT_FAILURE)


@app.command()
def doctor(
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
    phase: Annotated[
        int | None, typer.Option(help="Check readiness for this phase, not the current one.")
    ] = None,
) -> None:
    """Check that every service the current build phase needs answers. Free; spends nothing."""
    try:
        config = load_config(config_path)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    target = config.current_phase if phase is None else phase
    live: dict[str, doctor_module.LiveCheck] = {}
    if config.sandbox is not None:
        settings = config.sandbox

        def modal(env: Mapping[str, str]) -> tuple[doctor_module.Status, str]:
            status, detail = sandbox_module.modal_check(settings, env)
            return doctor_module.Status(status), detail

        live["modal"] = modal
    with doctor_module.make_client(config.probe_timeout_seconds) as client:
        checks = doctor_module.run_checks(config, os.environ, client, live)
    typer.echo(doctor_module.render(checks, target))
    if doctor_module.blocking(checks, target):
        raise typer.Exit(EXIT_FAILURE)


@app.command()
def review(
    spec: Annotated[Path, typer.Argument(help="The review spec (YAML), committed first.")],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Build the request and estimate it. Sends nothing.")
    ] = False,
    confirm: Annotated[
        bool, typer.Option("--confirm", help="Send the request. Spends money.")
    ] = False,
    print_request: Annotated[
        bool, typer.Option("--print-request", help="With --dry-run: print the exact body.")
    ] = False,
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Ask another provider's model for a second opinion on documents. Paid."""
    if dry_run == confirm:
        raise _fail("pass exactly one of --dry-run (free) or --confirm (spends money)")
    root = Path()
    try:
        config = load_config(config_path)
        the_plan = review_module.plan(spec, config, root)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    left = the_plan.budget_usd - the_plan.spent_usd
    typer.echo(
        f"{spec}: request sha256:{the_plan.request_sha256[:12]}, "
        f"{len(the_plan.request['input']):,} characters of input\n"
        f"Estimate: up to ${the_plan.estimate.usd_bound:.4f} "
        f"({the_plan.estimate.input_tokens_bound:,} input and "
        f"{the_plan.estimate.output_tokens_bound:,} output tokens at most; assumes "
        f"{the_plan.estimate.assumes})\n"
        f"Budget {the_plan.budget!r}: ${the_plan.spent_usd:.4f} committed of "
        f"${the_plan.budget_usd:.2f}, ${left:.4f} left (kiln spend shows the ledger)"
        + ("\nCached: re-running costs nothing." if the_plan.cached else "")
    )
    if the_plan.warning:
        typer.echo(the_plan.warning, err=True)
    if dry_run:
        if print_request:
            typer.echo(json.dumps(the_plan.request, indent=2, ensure_ascii=False))
        return
    with httpx.Client(follow_redirects=False, trust_env=True) as client:
        try:
            record = review_module.run(the_plan, config, root, client)
        except KilnError as exc:
            raise _fail(exc.one_line()) from exc
    page = spec.with_suffix(".md")
    page.write_text(review_module.render(record), encoding="utf-8")
    typer.echo(f"Status {record.status}; cost ${record.usd:.4f}. Wrote {page}.")
    if record.status != "completed":
        raise _fail(
            f"the review did not complete ({record.incomplete_reason or record.status}); "
            "its cost is recorded | see: " + str(page)
        )


@records_app.command("render")
def records_render(
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
) -> None:
    """Rewrite each decision card and eval record as its canonical rendering, after editing its
    front matter."""
    try:
        changed = cards_module.render_cards(root) + evals_module.render_evals(root)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    for path in changed:
        typer.echo(f"rendered {path}")
    if not changed:
        typer.echo("Every card and eval record is already its rendering.")


@app.command()
def approvals(
    ref: Annotated[
        str, typer.Option(help="The branch Tom merges into. Fetch it first.")
    ] = approvals_module.DEFAULT_REF,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
) -> None:
    """List each decision card: open, awaiting Tom's merge, approved, lapsed or superseded.
    Exits 2 if an approval has lapsed, or a change here would lapse one. Free."""
    try:
        results = approvals_module.read_approvals(root, ref)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(approvals_module.render(results, ref))
    flagged = [result.card_id or result.path for result in results if result.needs_action]
    if flagged:
        raise _fail(
            f"{len(flagged)} card(s) need a new card or a fix: {', '.join(flagged)} | "
            "see: docs/adr/0028-only-tom-approves-or-merges.md"
        )


@app.command()
def gates(
    council: Annotated[Path, typer.Option(help="The solution's council folder.")] = COUNCIL_DIR,
    ref: Annotated[
        str, typer.Option(help="The branch Tom merges into. Fetch it first.")
    ] = approvals_module.DEFAULT_REF,
    root: Annotated[Path, typer.Option(help="The solution's repo root.")] = Path(),
) -> None:
    """Walk a solution's gates, G0 to G5, from its files and history as they are now.
    Exits 2 if a gate failed; waiting for work or for Tom is not a failure. Free."""
    try:
        outcomes = gates_module.run_gates(root, council, ref)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(gates_module.render(outcomes))
    failed = [o.gate.value for o in outcomes if o.status is gates_module.GateStatus.FAILED]
    if failed:
        raise _fail(f"{', '.join(failed)} failed | see: src/kiln/gates.py")


@app.command()
def verify(
    commit: Annotated[str, typer.Argument(help="The loop's commit.")],
    runner: Annotated[
        Runner,
        typer.Option(
            help="Where the commit's code runs. `local` is this machine, not a sandbox: use it "
            "only on code no agent wrote, or from inside a sandbox (ADR-0007).",
        ),
    ],
    ticket: Annotated[
        list[str] | None,
        typer.Option("--ticket", help="Run only this ticket's steps; repeat for more."),
    ] = None,
    budget: Annotated[
        str | None,
        typer.Option(help="With --runner modal: the budget Tom set that the sandboxes spend."),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="With --runner modal: estimate the runs. Runs nothing."),
    ] = False,
    confirm: Annotated[
        bool, typer.Option("--confirm", help="With --runner modal: run. Spends money.")
    ] = False,
    ref: Annotated[
        str, typer.Option(help="The branch Tom merges into. Fetch it first.")
    ] = approvals_module.DEFAULT_REF,
    council: Annotated[Path, typer.Option(help="The solution's council folder.")] = COUNCIL_DIR,
    root: Annotated[Path, typer.Option(help="The solution's repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Verify a loop's commit and write each ticket's pass to council/build.yaml (ADR-0027).
    Runs the commit's code: `--runner modal` in a fresh sandbox per command, which is paid;
    `--runner local` on this machine, which is free. Exits 2 if the commit is refused or a ticket
    does not pass."""
    paid = runner is Runner.MODAL
    if paid and (dry_run == confirm or budget is None):
        raise _fail("--runner modal needs --budget and exactly one of --dry-run or --confirm")
    if not paid and (dry_run or confirm or budget is not None):
        raise _fail("--runner local is free; --budget, --dry-run and --confirm are for modal")
    try:
        config = load_config(config_path)
        if config.verifier is None:
            raise KilnError("config has no `verifier` section", see="config/kiln.yaml")
        if not paid:
            environment = verifier_module.environment_for(config.verifier.environment, os.environ)
            record = verifier_module.verify(
                root,
                commit,
                environment=environment,
                ref=ref,
                council=council,
                ticket_ids=ticket or [],
                runner=runner,
            )
        else:
            assert budget is not None
            settings = sandbox_module.settings(config)
            timeouts = verifier_module.estimate(
                root, commit, ref=ref, council=council, ticket_ids=ticket or []
            )
            bound = round(
                sum(sandbox_module.cap_usd(settings, sandbox_module.lifetime(t)) for t in timeouts),
                6,
            )
            typer.echo(f"{len(timeouts)} command(s), each in its own sandbox; up to ${bound:.4f}.")
            _budget_fits(config, budget, bound, Path())
            if dry_run:
                return
            with sandbox_module.ModalBackend(settings, os.environ) as backend:
                sandboxes = sandbox_module.SandboxRunner(Path(), config, backend, by=Actor.VERIFIER)
                record = verifier_module.verify(
                    root,
                    commit,
                    environment={},
                    ref=ref,
                    council=council,
                    ticket_ids=ticket or [],
                    runner=runner,
                    run=verifier_module.sandbox_command(sandboxes, budget),
                )
        path = verifier_module.write_record(root, record, council)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(verifier_module.render(record))
    typer.echo(f"Wrote {path}.")
    if record.refused:
        raise _fail(
            f"refused {record.commit[:12]}: it changes what judges it, so none of its code ran | "
            "see: docs/adr/0027-an-independent-verifier-sets-a-pass.md"
        )
    failing = [t.id for t in record.tickets if not t.passes]
    if failing:
        raise _fail(f"{', '.join(failing)} did not pass at {record.commit[:12]} | see: {path}")


@app.command()
def scan(
    scanner: Annotated[findings_module.Scanner, typer.Argument(help="The scanner to run.")],
    seeded: Annotated[
        bool,
        typer.Option(
            "--seeded",
            help="Scan the planted finding instead, and succeed only if it is found.",
        ),
    ] = False,
    rules: Annotated[
        Path | None,
        typer.Option(help="Semgrep only: a checkout of the pinned rules commit."),
    ] = None,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Run one pinned scanner and report its findings in Kiln's one format. Exits 2 on an open
    finding at a blocking severity, or if the scanner did not run as pinned. Free."""
    try:
        config = load_config(config_path)
        report = scanners_module.scan(config, scanner, root, seeded=seeded, rules_dir=rules)
        assert config.scanners is not None  # scan() refuses a config without them
        dismissals = findings_module.load_dismissals(root / config.scanners.dismissals)
        assessment = findings_module.assess(report, dismissals, config.scanners.blocking)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(findings_module.render(assessment))
    if seeded:
        found = scanners_module.seeded_finding(report, config.scanners)
        if found is None:
            raise _fail(
                f"{scanner.value} did not report its seeded finding at a blocking severity, so "
                f"it is not detecting what it should | item: {report.target} | "
                "see: config/kiln.yaml, scanners"
            )
        typer.echo(
            f"Seeded finding detected: {found.rule} ({found.severity.value}) at "
            f"{found.location.where()}. {scanner.value} detects, and a finding like it fails CI."
        )
        return
    blocking = assessment.open_blocking
    if blocking:
        raise _fail(
            f"{len(blocking)} open finding(s) at a blocking severity from {scanner.value}; "
            "fix each, or dismiss it with a reason | see: config/dismissals.yaml"
        )


def _budget_fits(config: KilnConfig, budget: str, usd: float, root: Path) -> None:
    """Show where `budget` stands in the ledger of Kiln's repo at `root`, and refuse if `usd`
    more could pass it. Free."""
    if budget not in config.budgets:
        raise KilnError(f"budget {budget!r} is not in config `budgets`; only Tom sets one")
    ledger = spend_module.read_ledger(root / config.spend.ledger)
    position = ledger.position(budget, config.budgets[budget].usd)
    warning = spend_module.check(position, usd, config.spend.warn_at)
    typer.echo(
        f"Budget {budget!r}: ${position.committed:.4f} committed of ${position.cap:.2f}, "
        f"${position.left:.4f} left (kiln spend shows the ledger)."
    )
    if warning:
        typer.echo(warning, err=True)


def _paid(dry_run: bool, confirm: bool) -> None:
    if dry_run == confirm:
        raise _fail("pass exactly one of --dry-run (free) or --confirm (spends money)")


@sandbox_app.command("check")
def sandbox_check(
    budget: Annotated[str, typer.Option(help="The budget Tom set that the check spends.")],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Estimate the check. Runs nothing.")
    ] = False,
    confirm: Annotated[bool, typer.Option("--confirm", help="Run it. Spends money.")] = False,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Check that a sandbox refuses a file, a host and a credential a run was not given, and
    stops a run at its cap; and that a run over budget is refused. Paid: cents. Exits 2 unless
    every check passes."""
    _paid(dry_run, confirm)
    try:
        config = load_config(root / config_path)
        settings = sandbox_module.settings(config)
        bound = round(
            sandbox_module.cap_usd(settings, sandbox_check_module.PROBE_LIFETIME_SECONDS)
            + sandbox_module.cap_usd(settings, sandbox_check_module.CAP_LIFETIME_SECONDS),
            6,
        )
        typer.echo(f"Three sandboxes, up to ${bound:.4f} in all.")
        _budget_fits(config, budget, bound, root)
        if dry_run:
            return
        with sandbox_module.ModalBackend(settings, os.environ) as backend:
            runner = sandbox_module.SandboxRunner(root, config, backend, by=Actor.BUILD_SESSION)
            report = sandbox_check_module.run_check(runner, budget, root)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(sandbox_check_module.render(report))
    if not report.passed:
        raise _fail("the sandbox let through what it should refuse | see: " + report.runs[0])


@sandbox_app.command(
    "run", context_settings={"allow_extra_args": True, "ignore_unknown_options": True}
)
def sandbox_run(
    command: Annotated[list[str], typer.Argument(help="The command, after `--`.")],
    budget: Annotated[str, typer.Option(help="The budget Tom set that the run spends.")],
    purpose: Annotated[str, typer.Option(help="What the run is for; recorded with it.")],
    lifetime: Annotated[
        float, typer.Option(help="Seconds until Modal stops the sandbox. Sets its cap.")
    ],
    files: Annotated[
        Path | None, typer.Option(help="A folder to give the run, without its .git.")
    ] = None,
    allow: Annotated[
        list[str] | None,
        typer.Option(
            "--allow",
            help="A host the run may reach over TLS; repeat for more. Without one, the hosts in "
            "config.",
        ),
    ] = None,
    no_network: Annotated[
        bool, typer.Option("--no-network", help="Give the run no host at all.")
    ] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Check and price the run. Runs nothing.")
    ] = False,
    confirm: Annotated[bool, typer.Option("--confirm", help="Run it. Spends money.")] = False,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Run one command in a fresh sandbox, and record what it did and cost. Paid. Exits 2 if it
    did not exit 0."""
    _paid(dry_run, confirm)
    if allow and no_network:
        raise _fail("pass --allow or --no-network, not both")
    try:
        config = load_config(root / config_path)
        settings = sandbox_module.settings(config)
        hosts = () if no_network else tuple(allow or settings.egress)
        the_run = sandbox_module.Run(
            command=command,
            purpose=purpose,
            budget=budget,
            lifetime_seconds=lifetime,
            files=files,
            hosts=hosts,
        )
        planned = sandbox_module.plan(the_run, config, now=spend_module.now_utc())
        typer.echo(
            f"One sandbox for up to {planned.lifetime_seconds} s, capped at "
            f"${planned.cap_usd:.4f}; hosts: {', '.join(planned.hosts) or 'none'}."
        )
        _budget_fits(config, budget, planned.cap_usd, root)
        if dry_run:
            return
        with sandbox_module.ModalBackend(settings, os.environ) as backend:
            runner = sandbox_module.SandboxRunner(root, config, backend, by=Actor.BUILD_SESSION)
            record = runner.run(the_run)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    if record.stdout:
        typer.echo(record.stdout.rstrip("\n"))
    if record.stderr:
        typer.echo(record.stderr.rstrip("\n"), err=True)
    ended = "timed out" if record.timed_out else f"exited {record.exit_code}"
    typer.echo(
        f"Sandbox {record.sandbox_id} {ended} after {record.elapsed_seconds:.1f} s; settled at "
        f"${record.usd:.6f}. Wrote {record.path}."
    )
    if record.exit_code != 0:
        raise _fail(f"the run {ended} | see: {record.path}")


@spend_app.callback(invoke_without_command=True)
def spend_report(
    ctx: typer.Context,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Show where each budget stands, and any reservation still open. Exits 2 if tripwire 4
    (spend over budget) has tripped. Free."""
    if ctx.invoked_subcommand is not None:
        return
    try:
        config = load_config(config_path)
        ledger = spend_module.read_ledger(root / config.spend.ledger)
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(spend_module.render(config, ledger))
    tripped = [p.budget for p in spend_module.positions(config, ledger) if p.tripped]
    if tripped:
        raise _fail(
            f"tripwire 4: spend is over budget on {', '.join(tripped)}; stop and ask Tom | "
            "see: AGENTS.md, 'Authority and money'"
        )


@spend_app.command("settle")
def spend_settle(
    reservation: Annotated[int, typer.Argument(help="The open reservation's entry number.")],
    usd: Annotated[float, typer.Option(help="What the call really cost, in US dollars.")],
    outcome: Annotated[str, typer.Option(help="What happened to the call.")],
    note: Annotated[str, typer.Option(help="Where the cost was read, such as a usage page.")],
    basis: Annotated[Basis, typer.Option(help="How the cost is known.")] = Basis.OBSERVED,
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
    config_path: Annotated[
        Path, typer.Option("--config", help="Config file.")
    ] = DEFAULT_CONFIG_PATH,
) -> None:
    """Settle a reservation a paid command left open, such as a call that timed out after it
    was sent, from the provider's own record of the cost. Free."""
    try:
        config = load_config(config_path)
        settled = spend_module.settle(
            root,
            config,
            reservation,
            usd=usd,
            outcome=outcome,
            basis=basis,
            by=Actor.BUILD_SESSION,
            note=note,
        )
    except KilnError as exc:
        raise _fail(exc.one_line()) from exc
    typer.echo(f"Settled reservation {reservation} at ${settled.usd:.4f} (entry {settled.entry}).")


@records_app.command("check")
def records_check(
    root: Annotated[Path, typer.Option(help="Repo root.")] = Path(),
) -> None:
    """Check the decision log, the ADRs, the handover, the sealed seeds, the cards, the eval
    records, the spend ledger and the docs' links."""
    problems = records_module.check_all(root)
    for problem in problems:
        typer.echo(problem.one_line(), err=True)
    if problems:
        raise _fail(f"{len(problems)} problem(s) in the records | see: CLAUDE.md, 'Records'")
    typer.echo("Records agree.")
