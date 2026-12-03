# Handover: Kiln

For the next Claude Code session. Read [`CLAUDE.md`](../CLAUDE.md) first. Build only what Tom
asks for next; nothing that spends money is approved beyond the $2 second-opinion budget.

**Status (2026-12-03):** phase 0. Tom approved the phase 0 sketch (D-010). Slices 1 to 4, and
9, of 9 are built and on `main`: slices 1 to 4 (D-011 to D-014) in pull requests #3 to #5, and
slice 9 (D-015) with D-016 to D-020 and the explainer in pull request #6, which Tom merged on
2026-12-03. The six old branches D-020 lists, and #6's own, are still on GitHub, to delete as Tom
directed in D-020. Tom chose slice 9 before slice 5 because he had no time yet to set up Modal,
which slice 5 needs; slice 5 is next. This branch, `ccr-77a9a92f-9p2zam`, holds D-021 only: Tom's
questions on over-governance and ADR-0029, answered with two recommendations, nothing adopted. `main` is protected by a ruleset Tom added (ADR-0028); this
session cannot read its settings, so which checks it requires is unverified.

**For a reader who wants the whole picture on one page:**
[`docs/kiln-explained.html`](kiln-explained.html), a self-contained explainer of what is built,
what is planned and why, written at `9f9a138` on 2026-11-22. It is a dated snapshot, not a record:
this note and `CLAUDE.md` stay authoritative, and it is not updated with each slice. It predates
D-015 to D-019, so it shows slice 9 as planned.

**Next free decision number: D-022**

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
  `render`, `kiln review`, `kiln approvals`, `kiln gates`, `kiln scan`, `kiln spend` and
  `kiln verify`, and the eval records (`kiln.evals`), with their tests (378). CI runs lint,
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
- **Second opinion:** two OpenAI reviews of the docs, in `docs/reviews/2026-11-17-docs/`, for
  $0.38 of a $2 budget (D-007).
- **Not built:** slices 5 to 8 of the approved order,
  [`docs/sketches/phase-0-shared-core.md`](sketches/phase-0-shared-core.md). Slice 5 (the
  sandbox) needs Modal's secrets and a budget of cents; slices 6 to 8 follow it in turn.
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
    a `CommandRunner`; slice 5's sandbox is a second one beside `run_command`.
  - `kiln.model.Record`, `Text`, `Unknown`: the base and field types every record uses.
  - `kiln.spend.reserve` and `settle`: the only way a paid call spends. Slice 5's sandbox
    reserves each run's cap here.
  - `kiln.findings`: the finding format and its readers. A new scanner adds a reader here.
  - `tests/conftest.py`: the fixture that refuses sockets. `tests/solution.py`: a synthetic
    build contract and a loop's work on it.
  - `kiln.evals`: golden sets and the baseline protocol. A new agent's first eval set is a new
    `GoldenSet` file, not a new format. `decide` is the baseline's rule; phase 1's comparison
    calls it, never a re-reading of the protocol.
  - `kiln review`: a spec in, a cached and costed answer out. Use it for the cross-provider
    reviewer before G2 (ADR-0026) rather than writing a second client.

## Open items

1. **`kiln doctor` checks Neon, R2, Modal and Brave by key name only.** Each gains a live
   check with its client, in slice 5 or 7 of the sketch.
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
   - *It runs a commit's code on the machine it runs on.* `--runner local` is for code no agent
     wrote until slice 5's sandbox is a second runner. Only the environment allowlist stands
     between the code and the machine.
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
    upstream with network access unrestricted; OAIC and the Ombudsman serve bot challenges. In
    slice 5, probe them from Modal, where the Researcher will run; what still refuses waits on
    Tom's answer to "For Tom" item 5 (D-016, D-020). Until each of the six keys is checked at its
    source, the set is not ready to run.
15. **What slice 9 leaves for phase 1:** the runners for both sets, with the run-day check that
    refuses an unverified key or one older than 30 days; the judge's known-fault copies (SOP T9);
    Langfuse datasets (slice 7). The bytes each key was checked on are hashed, not stored: they
    belong in R2 once slice 7 and Tom's ruling on D-005 F2 allow.
16. **The eval sets are the keys.** The agent under test must not be able to read `evals/`
    during a run, and read-only GitHub access to this repo would let it. The runner must scope
    it out (a hard rule in the golden set). Once Tom approves a set, a card rests on its hash,
    so any edit lapses the approval loudly; adding `/evals/` to CODEOWNERS would also ask for his
    review on every change. A control-plane change, for a pull request when he wants it.

## For Tom

**This branch** holds D-021 and this handover, and no card, so a merge approves nothing. Merge it
before slice 5's session starts, or that session takes D-021 again (D-020). *To stop that
happening at all* (D-020, recommended): a start-of-session step in `CLAUDE.md` that lists the
branches `main` does not hold and takes the next free decision number above all of them, and an
end-of-session step that merges `main` before the handover is written. It is a rulebook change,
so yours to adopt.

**For the next step.**

1. **Slice 5, the sandbox,** is next: Tom starts it in a fresh session, **after this branch is
   merged** (above), or it takes D-021 again. It runs on Modal
   (modal.com), the cloud service the charter chose for running agent-written code (ADR-0007).
   It needs a Modal account and one API token from it, which comes as two values, a token ID and
   a token secret (`MODAL_TOKEN_ID`, `MODAL_TOKEN_SECRET`; authoritative, Modal's docs). They are
   saved in the environment's settings or a secure form, never in chat. It also needs a Kiln
   budget for its test runs in `config/kiln.yaml`: no budget, no paid call. *Recommended: a $1
   cap.* Modal's free plan includes $30 of use a month, and lists CPU at about $0.00004 per
   core-second, roughly 14 cents an hour (observed, modal.com/pricing, 2026-11-21); the exact
   sandbox rate is rechecked before any run. (D-004, D-014)

**Due now, blocking nothing in phase 0.**

2. **How approvals and passes are made unforgeable** (ADR-0028), before any loop runs unattended.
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

3. **Approve the Researcher's golden questions and their pass rule?** File
   `evals/golden-questions/researcher-first-slice.md`. *Recommended: approve.* Six keys stay
   unverified until item 5 is settled, so the set cannot run before then whatever you answer.
   (D-015)
4. **Approve the baseline protocol and its thresholds?** File
   `evals/baseline/council-vs-single-session.md`: the Council wins only with no floor lost, a
   10-point lead on points covered, 2 of 3 pairwise wins and no loss, at most 3 times the cost
   and 2 times the time. *Recommended: approve, with one run per brief;* two runs per brief
   would halve the chance one bad run decides a brief, at twice the cost. It runs on the three
   sample briefs, so answering it answers item 16 too. (D-015)
5. **Sources a site will not serve to an agent, and sources you add by hand.** Two findings meet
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
     any site that refuses automated access by design. *Recommended (D-020):* in slice 5, check
     from Modal whether the DTA, PSPF and ASD sites answer at all, a reachability check that
     works around nothing; for any that still refuse, you save the pages by hand, and the keys
     are checked against your copies, recorded as added by you.

   Each can be undone. Without an answer nothing changes: no agent fetches a source in phase 0,
   and the golden set cannot run until its six keys are checked.

**These can wait.** Nothing is built on them until you answer.

6. **The charter's layout line for tickets.** `agents/coding-swarm.md` says `tickets.json` holds
   "tickets with passes flags". The passes now live in `build.yaml`, which only the verifier
   writes, so the file you approve at G2 never changes when a ticket passes. *Recommended: amend
   the line to say so.* (D-014)
7. **The gate table** in `docs/charter/operating-model.md` was rebuilt from text; four places
   are marked *inferred*. Correct? The gates now run on that reading, plus three more inferred
   readings in D-012: G0 needs hypotheses covering D, V and F; G1 does not yet need the
   profile's `unknown`s resolved; G3 needs every ticket passing by the verifier's record. (D-003)
8. **The six draft exit tests** in `docs/charter/build-plan.md`: confirm, or send the
   originals. (D-003)
9. **Secrets, before the session that needs them:** `NEON_DATABASE_URL` and the R2 keys for
   slice 7; later an Anthropic key and `BRAVE_API_KEY`. (D-004)
10. **A Langfuse project for Kiln.** The session's keys point at `data-expert-agent`.
    *Recommended: a new one.* (D-005 F1)
11. **Four design rulings from D-005:** real-world results come back as de-identified
    aggregates (R2); provenance, not screening, guards tripwire 1 (R4); files are the record
    and Postgres an index (F2); and the reading of the charter's rules on silence (R5).
    *Recommended: yes to each.*
12. **An allowance for exploration,** beyond slice 5's budget. $1.62 of the second-opinion
    budget is unspent; it is kept for that purpose.
13. **Evaluation policy:** the SOP chooses models on the test split (§20.5) but says "choose on
    dev, report on test". *Recommended: choose on dev, always.* (D-007)
14. **The model heuristics** in `CLAUDE.md` are the SOP's table. Still yours?
15. **How you merge.** You used "Create a merge commit" for pull requests #2 to #5; keep to it,
    or "Squash and merge". "Rebase and merge" can make `kiln approvals` report an approval as
    lapsed when it is not: safe, but noise. The ruleset can allow only the first two. (D-011)
16. **The three sample briefs** in `evals/sample-briefs/`: approve them as the chair's first
    evaluation set, or ask for changes. Needed before phase 1's first run, not before; item 4
    answers it too.
17. **Two risks found in slice 3, for your awareness.** Nothing is needed unless you disagree.
    (D-013)
    - *Trivy, which the charter names, shipped a malicious release in March 2026*
      (CVE-2026-33634) that stole CI credentials. Kiln builds a later version from source,
      checked by Go's checksum database, gives it no credentials, and uses it only to check
      Dockerfiles and configuration. *Recommended: keep it on those terms.*
    - *The spend ledger is per git branch.* Two sessions spending at once on two branches could
      together pass a budget. *Recommended: fund one paid session at a time until slice 7 gives
      the ledger a shared home.*

**Raised by you on 2026-12-03 (D-021).** Neither blocks slice 5; both shape phase 1 and the
Council's design.

18. **Less caution by default, held in place by a closed list of what binds?** The four
    tripwires, your five decisions and what you adopt by card bind; everything else is advice an
    agent may skip, and never stops or asks you over. For the Council's projects, a control the
    proportionality profile does not clearly call for is left out and listed for the human
    experts; ADR-0020 amended so you see only deferrals that touch a tripwire or a show-stopper.
    The eval sets grade over-control as a fault, and each phase ends with one card proposing rules
    to delete. *Recommended: yes,* drafted as one commit that leaves the rulebook shorter. Can be
    undone. Without an answer, the current rules stand.
19. **ADR-0029: flip the burden of proof?** One session that loads each expert's knowledge as
    skills is the default; an expert becomes its own agent only when a real run shows a failure
    one session cannot fix. It supersedes ADR-0029, withdraws the baseline protocol (item 4) and
    keeps the golden questions. Alternatives: a slim comparison with no judge; the protocol as
    drafted; or seven agents built with no comparison. *Recommended: flip.* Can be undone: a
    skill can be split into an agent later. Without an answer, ADR-0029 stands; nothing runs
    before phase 1.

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
