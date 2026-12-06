# Handover: Kiln

For the next Claude Code session. Read [`CLAUDE.md`](../CLAUDE.md) first. Build only what Tom
asks for next. Two budgets are approved, and nothing else that spends money: $2 for second
opinions ($0.38 spent) and $1 for slice 5's sandbox test runs ($0.0063 spent).

**Status (2026-12-05):** phase 0. Tom approved the phase 0 sketch (D-010).

- *On `main`:* slices 1 to 4 and 9, of 9, and D-021 to D-024. Slices 1 to 4 (D-011 to D-014)
  came in pull requests #3 to #5, slice 9 (D-015) with D-016 to D-020 in #6, and D-021 to D-024
  in #7.
- *On this branch, `claude/affectionate-shannon-zw3l95`:* slice 5, the sandbox runner on Modal
  (D-025). Tom asked for it on 2026-12-05. It is built, and its check passes on Modal except for
  one item: with any host given, a run can still send data out by DNS. That is put to Tom below.
  The branch is not merged.
- *Branches:* GitHub holds only `main` and this branch, so the branches D-020 listed are gone.
- *`main`'s protection:* a ruleset Tom added (ADR-0028). This session cannot read its settings,
  so which checks it requires is unverified.

**For a reader who wants the whole picture on one page:**
[`docs/kiln-explained.html`](kiln-explained.html), a self-contained explainer of what is built,
what is planned and why, written at `9f9a138` on 2026-11-22. It is a dated snapshot, not a record:
this note and `CLAUDE.md` stay authoritative, and it is not updated with each slice. It predates
D-015 to D-019, so it shows slice 9 as planned.

**Next free decision number: D-026**

## Where things stand

- **The rulebook:** `CLAUDE.md` (how to work with Tom, condensed from the SOP) and `AGENTS.md`
  (the engineering bar, for any coding agent).
- **The design:** [`docs/charter/`](charter/README.md) is the live charter, split from the
  seed by script. [`docs/adr/`](adr/README.md) holds ADR-0001 to ADR-0026, the seed's
  Appendix A, and ADR-0027 to ADR-0030, adopted in D-008. `GLOSSARY.md` holds 67 terms: 56
  seeded, three added in D-011, four in D-013, two in D-014 (*verification step*, *verifier*) and
  two in D-015 (*golden question*, *single-session baseline*).
- **The seeds** are sealed in `docs/repo-seeds/` with a hash manifest.
- **Code:** `src/kiln/` has the config loader, `kiln doctor`, `kiln records check` and
  `render`, `kiln review`, `kiln approvals`, `kiln gates`, `kiln scan`, `kiln spend`,
  `kiln verify` and `kiln sandbox`, and the eval records (`kiln.evals`), with their tests (456). CI runs lint,
  format, pyright, tests, the records check, gitleaks and the three scanners, on `main`,
  `claude/**` and `ccr-**` branches and on pull requests.
- **Slice 1 (D-011):** the enums (`kiln.vocabulary`), the id formats (`kiln.ids`), the
  project profile (`kiln.profile`), decision records and their store
  (`kiln.decision_records`), decision cards (`kiln.cards`) and approvals read from history
  (`kiln.approvals`). Three synthetic sample briefs in `evals/sample-briefs/`, drafts until
  Tom approves the set.
- **Slice 2 (D-012):** the gates, G0 to G5 (`kiln.gates`, `kiln gates`), on LangGraph 1.2.19,
  with the artefacts each gate reads (`kiln.artefacts`). Passes are recomputed, never stored.
  Tom's gates pass on a decision card with a `gate` field, approved at the files' current
  hashes. LangSmith tracing is switched off in code.
- **Slice 3 (D-013):** the scanner baseline, Semgrep CE 1.183.0, OSV-Scanner v2.7.0 and Trivy
  v0.76.1, in CI job `scanners`, each with a seeded finding it must detect; one finding format
  (`kiln.findings`) and one dismissal list, [`config/dismissals.yaml`](../config/dismissals.yaml).
  And the spend ledger, [`docs/spend/ledger.jsonl`](spend/ledger.jsonl) (`kiln.spend`,
  `kiln spend`): every paid call reserves its bound and settles at its cost. It holds the three
  reviews of D-007: $0.3792 of the $2 budget.
- **Slice 4 (D-014):** tickets and the verifier.
  - *Tickets:* `council/tickets.json` in a solution (`kiln.tickets`): each ticket's description,
    contract, blockers and verification steps, which are commands; the checks every commit must
    pass, some of them tripwire checks; and extra read-only paths. It holds no pass. Tom's G2
    card rests on it.
  - *The verifier* (`kiln.verifier`, `kiln verify COMMIT --runner local`): reads the build
    contract at the branch's base on `main`'s first-parent history; refuses a commit that changes
    anything in `council/`, a contract the plan names or a read-only path, before any of its code
    runs; runs every check and each ticket's steps, each in its own clean clone, under an
    environment allowlist and a timeout; and writes `council/build.yaml`, which only it writes.
    G3 reads that record and rechecks it against history.
  - *Checked:* 29 deliberate breaks each failed a test; all six scans pass here. *On GitHub*
    (observed): run 19, on commit `0569fd7`, passed all three jobs. The `scanners` job took 5
    minutes 14 seconds, 4 minutes 14 of them building the Go tools; every repo scan passed, with
    the new dismissals, and every seeded finding was detected.
  - *Dismissals:* now four. The two new ones are the verifier's step runner, which Semgrep flags
    for running commands that are not literals (that is its job), and CVE-2026-115563, a new high
    advisory against Semgrep's own `mcp` pin in code `semgrep scan` never loads (D-014).
- **Slice 9 (D-015):** the first evaluation sets, drafts for Tom's approval.
  - *The Researcher's golden questions,*
    [`evals/golden-questions/researcher-first-slice.md`](../evals/golden-questions/researcher-first-slice.md):
    20 questions over the charter's five families and three more, the charter's eight dated
    claims first, each with a key, the points a complete answer covers and the sources it should
    cite, and a pass rule (17 of 20, and four hard rules). **14 keys are verified at source; 6
    are not,** because the DTA, PSPF and ASD sites refuse this cloud environment (open item 14).
    The three charter claims that could be checked are supported. The injected page is in
    `evals/golden-questions/pages/`.
  - *The baseline protocol,*
    [`evals/baseline/council-vs-single-session.md`](../evals/baseline/council-vs-single-session.md):
    ADR-0029's two paths, what is held equal, ten measures, a blinded judge from another model
    family, eight points per sample brief, and the rule, which is code (`kiln.evals.decide`).
  - `kiln records check` refuses a question whose charter sentence has changed under it.
- **Slice 5 (D-025):** the sandbox runner on Modal (`kiln.sandbox`).
  - *What a run gets:* one command in one fresh sandbox, given four things and nothing else:
    - a folder, staged first, with no `.git` and no link that leads outside it;
    - the hosts in config (`pypi.org`, `files.pythonhosted.org`), or no network at all;
    - at most one credential, scoped and expiring within 60 minutes, struck out of the output;
    - a cap reserved in the ledger before the sandbox exists.
  - *Records:* each run is written to `docs/sandbox/runs/` and settled once, at an upper bound.
  - *Commands:*
    - `kiln sandbox check` is the sketch's check;
    - `kiln sandbox run` runs one command;
    - `kiln verify --runner modal` gives each check and step its own sandbox;
    - `kiln doctor` checks Modal's token live.
  - *Observed on Modal:* nothing of this machine reaches a run: no file, no credential (21
    checked by name and value) and no variable. No byte passes to a host a run was not given.
    A run given no host reaches nothing, name lookups included. Modal stops a run at its
    lifetime. **With any host given, a run can look up any name, and a lookup's text reaches
    that name's own servers:** a way out for data (flagged; "For Tom" item 1). The verifier
    ran a synthetic solution on Modal: TKT-0001 passed, and TKT-0002 failed with its traceback
    read back.
  - *Spend:* $0.0063 of $1 over eleven runs. Modal's own figure for the same work is about a
    tenth of that, since Kiln settles at the hard limits.
  - *Checked:* 78 new tests. Every deliberate break of the new judgements was caught, five of
    them only once each way out was tested on its own.
- **Second opinion:** two OpenAI reviews of the docs, in `docs/reviews/2026-11-17-docs/`, for
  $0.38 of a $2 budget (D-007).
- **Not built:** slices 6 to 8 of the approved order,
  [`docs/sketches/phase-0-shared-core.md`](sketches/phase-0-shared-core.md). Slice 6 (the thin
  path) needs an Anthropic key for the loop and a budget of about a dollar.
- **Reusable pieces:**
  - `kiln.errors.KilnError`: the one-line, exit-code-2 failure every command uses.
  - `kiln.config`: strict Pydantic config; copy its pattern for new config sections.
  - `kiln.doctor.run_checks`: add a service in `config/kiln.yaml`, not in code.
  - `kiln.records.check_all`: add a check here when a new kind of record appears.
  - `kiln.recordfile`: one file per record, front matter then rendering, and `write_atomic`.
  - `kiln.git.Git`: the one reader of git history. Use it rather than calling git directly.
  - `kiln.approvals.read_approvals`: every card's approval, read from history.
  - `kiln.gates.validate(gate, workspace)`: one gate, from the files as they are now. The
    thin path in slice 6 calls this, not a stored pass.
  - `kiln.artefacts.parse_yaml`: an artefact's bytes to its model, failing in one line.
  - `kiln.tickets.parse_tickets`: a ticket list's bytes, strict JSON, to its model.
  - `kiln.verifier.verify` and `recheck`: a commit judged, and a record rechecked. A runner is
    a `CommandRunner`: `run_command` on this machine, or `sandbox_command` on Modal.
  - `kiln.sandbox.SandboxRunner.run(Run(...))`: one command in one sandbox, capped, recorded and
    settled. Slice 6's loop runs through it. The provider sits behind the `Backend` protocol;
    `ModalBackend` is the one real backend.
  - `kiln.model.Record`, `Text`, `Unknown`: the base and field types every record uses.
  - `kiln.spend.reserve` and `settle`: the only way a paid call spends. Each sandbox run
    reserves its cap here.
  - `kiln.findings`: the finding format and its readers. A new scanner adds a reader here.
  - `tests/conftest.py`: the fixture that refuses sockets. `tests/solution.py`: a synthetic
    build contract and a loop's work on it.
  - `kiln.evals`: golden sets and the baseline protocol. A new agent's first eval set is a new
    `GoldenSet` file, not a new format. `decide` is the baseline's rule; phase 1's comparison
    calls it, never a re-reading of the protocol.
  - `kiln review`: a spec in, a cached and costed answer out. Use it for the cross-provider
    reviewer before G2 (ADR-0026) rather than writing a second client.

## Open items

1. **`kiln doctor` checks Neon, R2 and Brave by key name only.** Each gains a live check with
   its client in slice 7. Modal's is live (D-025).
2. **The glossary is a seed, not a grilled glossary.** Expect the grilling session to rename
   terms; rename them everywhere in the same commit.
3. **"Maturity target" in the chair's first slice** conflicts with ADR-0018 and ADR-0023
   (D-005, F3). Settle the wording when the chair's charter is grilled.
4. **How the reference build's data expert agent joins Kiln** is not in the seeds. The Data
   Engineer's charter ranks its source as background only. A question for phase 3.
5. **The skills setup has not run here.** When Tom runs `/setup-matt-pocock-skills`, it will
   add an "Agent skills" block to `CLAUDE.md` and write `docs/agents/`; keep both.
6. **The SOP's Part C was written for one knowledge-base agent.** Each expert's knowledge base
   should follow it, but the charter's stores differ from the reference build's (D-005, F2).
7. **`kiln review`'s second request got no cache hit,** though its first 17 documents matched
   the first request's exactly. Under OpenAI's default caching both paid the write premium for
   nothing (about $0.056). Before the next multi-request review, smoke-test documents and
   question as separate input items (D-007).
8. **What the verifier leaves for slices 5 and 6** (D-014):
   - *`--runner local` runs a commit's code on the machine it runs on,* with only the environment
     allowlist between them: for code no agent wrote. Agent-written code goes through
     `--runner modal` (D-025).
   - *The record must stay off the loop's branch while the loop works.* Committed there, it would
     make the loop's next commit differ from the base in `council/` and be refused. Slice 6 runs
     the verifier in a clone of its own and commits the record when the loop is done.
   - *Each command builds its own environment* in its own clone, so a `uv run` step is slower than
     in a shared checkout. Submodules are not checked out.
   - *The order of the tickets is their priority,* but nothing picks the next one yet; the loop
     does that in slice 6, and a rule should if one can (deterministic first).
9. **`kiln approvals` is not in CI.** CI's checkout is shallow and has no `origin/main`. Adding
   it means `fetch-depth: 0` in `.github/workflows/ci.yml`, a control-plane change for a pull
   request Tom reviews. `kiln gates` and `kiln verify` read history the same way. Worth doing
   before slice 6, when a real solution starts to depend on them.
10. **The data kinds in the profile** are the Governance proposal's list plus `public` and
    `internal`. They say what kind of information a solution handles, not how it reaches Kiln
    (D-016). The Governance Guru refines them in phase 2; the grilling may rename them.
11. **LangGraph's packages are held to uploads before 2026-11-04** in `pyproject.toml`. To
    upgrade one, move its date deliberately and review the lockfile diff (D-012). OSV-Scanner's
    scans of `uv.lock` have found no known vulnerability (D-013, D-014).
12. **What the scanners leave for later** (D-013, D-014):
    - Trivy's vulnerability scanning is off, since it would repeat OSV-Scanner's on `uv.lock`;
      turn it on when there is a container image to scan. Trivy does not write the CycloneDX
      SBOM yet, which the Security Architect's charter gives it; it belongs with G4's
      pre-release record.
    - The scanners' own reports are not kept as CI artifacts; the log holds Kiln's summary and
      each report's hash.
    - Semgrep's 13 medium findings in `src/` are printed on every run. D-013 read each and found
      none real; they are not dismissed, because medium does not block. The same goes for five
      medium advisories against Semgrep's own `mcp` and `opentelemetry-api`. Two `high` ones
      against `mcp` are dismissed; both go stale when a Semgrep release moves off `mcp==1.29.0`.
      Semgrep 1.186.0 (2026-11-18) has not.
    - `unknown` blocks, an inferred reading of the charter. The Security Architect revisits the
      blocking set, and the severity mapping, in its first slice.
    - The `scanners` job builds two Go tools on every run (about six minutes). Cache them with
      `actions/cache` if the wait gets in the way.
13. **The ledger's lock needs POSIX** (Linux, macOS). Every machine Kiln runs on is one today.
14. **Six golden keys are unverified, and the Researcher's main sources refuse this cloud
    environment** (D-015's flag). `www.digital.gov.au`, `www.protectivesecurity.gov.au`,
    `www.cyber.gov.au`, `www.finance.gov.au`, `www.naa.gov.au` and `www.industry.gov.au` fail
    upstream with network access unrestricted; OAIC and the Ombudsman serve bot challenges. A probe
    from Modal, where the Researcher will run, is ready but not run: it needs the six hosts
    allowed for one run, an allowlist entry ("For Tom" item 3). What still refuses then waits on
    "For Tom" item 8 (D-016, D-020). Until each of the six keys is checked at its source, the set
    is not ready to run.
15. **What slice 9 leaves for phase 1:** the runners for both sets, with the run-day check that
    refuses an unverified key or one older than 30 days; the judge's known-fault copies (SOP T9);
    Langfuse datasets (slice 7). The bytes each key was checked on are hashed, not stored: they
    belong in R2 once slice 7 and Tom's ruling on D-005 F2 allow.
16. **The eval sets are the keys.** The agent under test must not be able to read `evals/`
    during a run, and read-only GitHub access to this repo would let it. The runner must scope
    it out (a hard rule in the golden set). Once Tom approves a set, a card rests on its hash,
    so any edit lapses the approval loudly; adding `/evals/` to CODEOWNERS would also ask for his
    review on every change. A control-plane change, for a pull request when he wants it.
17. **What the sandbox leaves for later** (D-025):
    - *Where a hijacked sandbox could reach past itself* (inferred from the design; Tom asked
      on 2026-12-06). Today it reaches nothing of Tom's: no credential of this machine is inside
      (observed), no file outside its folder (observed), and no host but PyPI's. Slice 6 adds
      two exits for its design to answer:
      - the loop's commit, which carries its code into the solution's repository. A quietly
        added backdoor that still passes the ticket's steps is the risk; the verifier checks
        behaviour asked for, not that nothing else was added.
      - its output, which agents outside read. Text planted there aims at an agent with real
        access, such as a session acting under Tom's GitHub account. Code reads exit codes;
        agents should read as little of the output as they need.
    - *A run with hosts can send data out by DNS,* and a handshake to any address on port 443
      completes. That is for Tom ("For Tom" item 1). `kiln sandbox check` reports it as failed
      until his answer is recorded.
    - *Settlement is an upper bound,* about 8 to 12 times Modal's own figure. If a budget starts
      to bind, settle from Modal's per-sandbox stats a few minutes after a run. Those come from
      `Sandbox._experimental_stats` in the pinned client, an experimental API.
    - *Domain fronting and the package index:* an allowed name can front another host, and PyPI
      serves any package. Both are stated in `kiln.sandbox`.
    - *Inside the sandbox,* a run is root and the image's contents are trusted. The image is
      pinned by digest, and Modal is trusted to keep its limits; the check observes them only on
      the day it runs.
    - *The probe and the check's other runs* use addresses on the open internet (1.1.1.1,
      9.9.9.9, 8.8.8.8 and Cloudflare's IPv6 resolver) and the names `example.com` and
      `api.modal.com`. If one of those stops answering at all, the item it feeds reads as
      refused. The data item would still pass, so read its evidence.
18. **`modal` is held at 1.6.4.** 1.7.0 was uploaded on 2026-12-01, inside the two-week hold.
    Move the date in `pyproject.toml` after 2026-12-15 if a fix is wanted, and review the
    lockfile diff (D-025).

## For Tom

**This branch** holds slice 5 (D-025) and this handover, and no card. Merging it adopts slice 5's
code and config, including the two hosts in its list (item 2). *Still yours to adopt, from
D-020:* a start-of-session step in `CLAUDE.md` that takes the next free decision number above
every branch `main` does not hold, so two sessions never take the same number. It is a rulebook
change. Recommended.

**From slice 5 (D-025). Item 1 blocks slice 6's loop getting its key; 2 and 3 block nothing.**

1. **With a host given, a run can send data out by DNS. Accept that as a limit for now?**
   - *What was found:* any run given a host (the package index, say) can look up any name. A
     lookup's text reaches the servers of whoever owns that name, and their answer comes back,
     so a run could send what it holds to anyone who runs a domain. No other byte gets out, and
     a run given no host reaches nothing at all. D-005 A2 asked for the allowlist precisely to
     close ways out like this, and Modal's allowlist leaves this one open.
   - *Options:*
     - (a) Accept it as a stated limit for now. Today no run with hosts holds anything worth
       taking: the verifier gives no credential, and builds hold synthetic data only. No cost.
     - (b) As (a), and give the verifier no network at all, using an image built with each
       solution's packages already in it. A few cents per image, and some work in slice 6.
     - (c) Before slice 6 gives the loop its Anthropic key, find out whether Modal can also
       filter name lookups, or use its address allowlist instead.
     - (d) A different sandbox provider. That is a shared-infrastructure choice, and a new sketch.
     - (e) Found after D-025, from Tom's question on 2026-12-05: keep the key out of the
       sandbox. The loop's calls to Anthropic run outside it, and only the commands the loop
       chooses run inside, so there is no key inside to take, and Anthropic need not be an
       allowed host. This changes the charter's "spend-capped model key" in each sandbox
       (`agents/coding-swarm.md`), so it is a design question for slice 6, once it is shown to
       be practical.
     - (f) Found 2026-12-06 in the pinned client: Modal can add a stored key to requests to a
       named host from outside the sandbox (`_experimental_outbound_policy`; "Secret values
       never enter the Sandbox"). The loop stays inside and holds a placeholder. It is
       experimental, needs a secret stored in Modal by name, and is untested here. Code inside
       could still use the key while the run lasts, within its spending cap, but not take it.
     - Closing the hole outright combines (b) and (e): no network inside at all, packages from
       an image built from the lockfile beforehand with wheels only (`uv sync --frozen
       --no-build`, so no package's own code runs while the build has network), and the loop's
       calls to Anthropic and to documentation made outside. Every byte that reaches the
       sandbox then passes through Kiln's side, where it can be recorded.
   - *Recommended:* (a) now, while runs hold nothing. For slice 6, the full fix: no network
     inside, and both of the loop's keys, Anthropic's and GitHub's, kept outside, with Kiln's
     side copying the loop's changed files out and committing them. Tom said on 2026-12-06 that
     his concern is a hijacked sandbox being used against the rest of his code, more than the
     key leaking. (e) and (f) protect only the key, so neither answers that.
   - *Fallback, if the full fix proves heavy:* (f) for Anthropic's key, with no GitHub key and
     no GitHub host inside; Kiln's side commits the files the loop changed. A hijacked sandbox
     then reaches no repository; the lookup leak stays open, carrying out only the loop's own
     code and synthetic data, and letting instructions in unseen.
   - *Considered on 2026-12-06 and not recommended:* (f) for both keys, plus watching for heavy
     lookup traffic to one domain.
     - Modal shows Kiln no sandbox's lookups (observed: nothing in the pinned client or its API
       definitions; its DNS records are for custom web domains), and code inside runs as root,
       so a counter inside could be switched off.
     - A key, or a set of instructions coming in, is a few lookups, under any threshold.
     - It would alert after the run had ended, and someone would have to respond.
     - A GitHub key added outside can still be used from inside while the run lasts, through
       the allowed host, where it looks like normal work.
   - *Why it matters, with evidence (Tom asked whether an attacker would need to target Kiln):*
     no targeting is needed. Install-time code in a poisoned package sweeps up whatever keys it
     finds, and has been seen sending them out by DNS. Instructions planted where agents read
     work on any agent: Claude Code itself had this flaw, CVE-2025-55284, fixed in June 2025.
     Answers coming back make it two-way, so a small first step can fetch its real instructions
     at run time, out of sight of review (supported: published research; not tested here).
   - *Undo and silence:* it can be undone. Without an answer, `kiln sandbox check` keeps
     reporting the item as failed, and slice 6 does not give the loop a key.
   - *You approve:* the flag in `docs/decisions.md`, D-025.
2. **The hosts every sandbox run may reach: `pypi.org` and `files.pythonhosted.org`. Keep them?**
   - *What this is:* Python's package index, the "packages" in the charter's "open for packages
     and documentation". No documentation host is listed: name one when an agent needs it.
   - *Undo and silence:* it can be undone. Merging this branch adopts the two hosts; say no, and
     the list is emptied.
   - *Recommended:* keep both.
   - *You approve:* `config/kiln.yaml`, `sandbox.egress`, at this branch's head.
3. **Run the probe of the six government sites from Modal?**
   - *What it is:* one sandbox run, about $0.002 of the $1. It allows those six hosts for that
     run only, and asks each for its home page: a reachability check that works around nothing
     (D-020).
   - *Undo and silence:* the result is a record. Without an answer, nothing runs, and the six
     golden keys stay unverified (open item 14).
   - *Recommended:* yes.
   - *You approve:* one `kiln sandbox run` with `--allow` for the six hosts in open item 14.

**For the next step.**

4. **Slice 6, the thin path,** is next. One sample brief goes end to end, a loop implements one
   ticket in the sandbox, and the verifier sets its pass. It needs:
   - an Anthropic key for the loop, saved in the environment's settings, never in chat;
   - a budget (the sketch says about a dollar);
   - item 1 answered before the loop holds its key.

**Due now, blocking nothing in phase 0.**

5. **How approvals and passes are made unforgeable** (ADR-0028), before any loop runs unattended.
   Both are files any agent working as you could write. Options: (a) a separate GitHub identity
   for agents, a GitHub App the sessions push as, so the ruleset lets only your account merge;
   (b) signatures, your approvals with a key on your own device, and the verifier's records with
   a key no agent's credentials reach; (c) wait, and keep every loop watched. *Recommended: (a)
   for approvals and the verifier's key from (b) for passes, decided now and built before the
   first unattended loop.* It can be undone. Without an answer, loops stay watched (HITL) and
   nothing runs unattended. (D-014)
   - **Suggested use of (a), which you viewed favourably on 2026-12-02 (D-017), not adopted.**
     An agent opens a pull request holding only the card; you approve it with GitHub's own
     Approve, your answer written in the review in your own words, and merge. `kiln approvals`
     keeps the hash and lapse checks and stops rebuilding approvals from history and from an
     agent's copy of your chat reply. Adopting it needs a card that supersedes the parts of
     ADR-0028 it changes.
   - **Checked (D-018): Claude Code's cloud sessions act on GitHub as you and cannot be given
     another identity.** So you cannot press Approve on a card's pull request a session opened,
     unless agents' sessions run under a second claude.ai account connected to a second GitHub
     account, which costs a second Claude subscription. Kiln's own loops in Modal are not limited
     this way: they can have their own GitHub App.
   - **Tested (D-019): an agent's merge looks exactly like yours.** On a throwaway repository,
     with your leave, a session merged a pull request: same account, no app label, same author,
     same GitHub signature. Nothing on GitHub can tell or stop an approval by a session that holds
     your account. *Recommended: give the unattended loops their own GitHub App before they run,
     which is what ADR-0028 asks; keep the rule for Claude Code sessions, which you start and
     watch; take the second account only if you want D-017's Approve button, as a money
     decision.* Can be undone. The throwaway repository,
     `Thomas-Amann-IPAustralia/throwaway-kiln-merge-label-test`, is yours to delete.

**Before phase 1 runs anything.** None blocks slice 5.

6. **Approve the Researcher's golden questions and their pass rule?** File
   `evals/golden-questions/researcher-first-slice.md`. *Recommended: approve.* Six keys stay
   unverified until item 8 is settled, so the set cannot run before then whatever you answer.
   (D-015)
7. **Approve the baseline protocol and its thresholds?** File
   `evals/baseline/council-vs-single-session.md`: the Council wins only with no floor lost, a
   10-point lead on points covered, 2 of 3 pairwise wins and no loss, at most 3 times the cost
   and 2 times the time. *Recommended: approve, with one run per brief;* two runs per brief
   would halve the chance one bad run decides a brief, at twice the cost. It runs on the three
   sample briefs, so answering it answers item 19 too. (D-015)
8. **Sources a site will not serve to an agent, and sources you add by hand.** Two findings meet
   here.
   - *Six golden keys are unverified* (D-015): the DTA, PSPF and ASD sites refuse this cloud
     environment, and OAIC's and the Ombudsman's serve bot challenges (open item 14).
   - *Where "you add this by hand" is recorded* (D-016; you raised it on 2026-12-02). `internal`
     is a kind of information (unpublished, none of the other kinds), not a record of what Kiln
     could not reach; a published page that blocks automated access is `public`. Options: (a) a
     new data kind, as you asked; (b) on each source, as how it reaches Kiln (fetched, or added
     by you, and why), with the change monitor asking you to fetch it again; (c) leave it to the
     Governance Guru in phase 2. *Recommended: (b).*
   - *A rule* (D-016): an agent that meets a site's block on automated access stops, never works
     around it, and adds the source to a list here for you to fetch. It amends the Researcher's
     charter line allowing Playwright "as an escalation when plain fetching fails".
     *Recommended: yes.*
   - *Together,* the rule rules out D-015's fallback, an agent session on your own computer, for
     any site that refuses automated access by design. *Recommended (D-020):* check from Modal
     whether the DTA, PSPF and ASD sites answer at all (item 3, ready to run), a reachability
     check that works around nothing; for any that still refuse, you save the pages by hand, and
     the keys are checked against your copies, recorded as added by you.

   Each can be undone. Without an answer nothing changes: no agent fetches a source in phase 0,
   and the golden set cannot run until its six keys are checked.

**These can wait.** Nothing is built on them until you answer.

9. **The charter's layout line for tickets.** `agents/coding-swarm.md` says `tickets.json` holds
   "tickets with passes flags". The passes now live in `build.yaml`, which only the verifier
   writes, so the file you approve at G2 never changes when a ticket passes. *Recommended: amend
   the line to say so.* (D-014)
10. **The gate table** in `docs/charter/operating-model.md` was rebuilt from text; four places
   are marked *inferred*. Correct? The gates now run on that reading, plus three more inferred
   readings in D-012: G0 needs hypotheses covering D, V and F; G1 does not yet need the
   profile's `unknown`s resolved; G3 needs every ticket passing by the verifier's record. (D-003)
11. **The six draft exit tests** in `docs/charter/build-plan.md`: confirm, or send the
   originals. (D-003)
12. **Secrets, before the session that needs them:** `NEON_DATABASE_URL` and the R2 keys for
   slice 7; later an Anthropic key and `BRAVE_API_KEY`. (D-004)
13. **A Langfuse project for Kiln.** The session's keys point at `data-expert-agent`.
    *Recommended: a new one.* (D-005 F1)
14. **Four design rulings from D-005:** real-world results come back as de-identified
    aggregates (R2); provenance, not screening, guards tripwire 1 (R4); files are the record
    and Postgres an index (F2); and the reading of the charter's rules on silence (R5).
    *Recommended: yes to each.*
15. **An allowance for exploration,** beyond the sandbox's test budget. $1.62 of the
    second-opinion budget is unspent; it is kept for that purpose.
16. **Evaluation policy:** the SOP chooses models on the test split (§20.5) but says "choose on
    dev, report on test". *Recommended: choose on dev, always.* (D-007)
17. **The model heuristics** in `CLAUDE.md` are the SOP's table. Still yours?
18. **How you merge.** You used "Create a merge commit" for pull requests #2 to #5; keep to it,
    or "Squash and merge". "Rebase and merge" can make `kiln approvals` report an approval as
    lapsed when it is not: safe, but noise. The ruleset can allow only the first two. (D-011)
19. **The three sample briefs** in `evals/sample-briefs/`: approve them as the chair's first
    evaluation set, or ask for changes. Needed before phase 1's first run, not before; item 7
    answers it too.
20. **Two risks found in slice 3, for your awareness.** Nothing is needed unless you disagree.
    (D-013)
    - *Trivy, which the charter names, shipped a malicious release in March 2026*
      (CVE-2026-33634) that stole CI credentials. Kiln builds a later version from source,
      checked by Go's checksum database, gives it no credentials, and uses it only to check
      Dockerfiles and configuration. *Recommended: keep it on those terms.*
    - *The spend ledger is per git branch.* Two sessions spending at once on two branches could
      together pass a budget. *Recommended: fund one paid session at a time until slice 7 gives
      the ledger a shared home.*

## Conventions to keep

- Commit code, run it, then commit its outputs, so a run's record names a clean commit.
- `make check` before every commit. Never weaken a check to get one through.
- Dates in records are the session's date (UTC).
- Never edit a seed. Ruff is excluded from `docs/repo-seeds/` because it once reformatted a
  code block inside one (D-002).
- A recommendation is not an adoption. The charter, the ADRs and the defaults move only on
  Tom's word, in a commit of their own.
- A scanner finding is fixed, or dismissed in `config/dismissals.yaml` with a reason, never with
  the scanner's own ignore files (D-013).
