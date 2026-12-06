# Decision log

Events in building Kiln, in order: choices, measurements, spends, adoptions and deferrals.
Append-only. To change a decision, write a new entry that names the one it supersedes. Each
entry says whose decision it was and what it spent. Standing design rulings live in
[`docs/adr/`](adr/README.md); the entry that adopts one names it.

Template: SOP §27, T3.

## D-001 — The stack and tooling: Python 3.11, uv, ruff, pyright, pytest, with CI that needs no network (2026-11-10)

**Context.** The repo held a licence, a one-line README and the seeds. The SOP (§15.3, §24) and
the charter ("Practices to adopt from day one") both ask for backpressure before any feature
code: a type checker, tests, lint and hooks that block a commit.

**Decision (Claude; engineering inside the kickoff's scope).**

- **Python 3.11 as the floor, uv with a committed lockfile, ruff, pytest** (the SOP's
  defaults), plus **pyright in strict mode**, the first checker the charter names. 3.11 keeps
  code shareable with the reference build; nothing here needs a newer version.
- **One package, `src/kiln/`, with a typer CLI named `kiln`.** "Kiln" is the factory and this
  repo; "the Council" is the seven experts inside it (`GLOSSARY.md`).
- **Config in `config/kiln.yaml`,** validated by Pydantic with unknown keys as errors.
- **Two free commands, as the first code and the pattern for the rest:**
  - `kiln doctor` makes one read-only call to each outside service and exits 2 if a service
    the current phase needs does not answer. Base URLs come only from config, redirects are
    not followed, and no secret value is printed.
  - `kiln records check` verifies the decision log's numbering and dates, the ADRs and their
    index, the handover's next free number, the sealed seeds and every relative link in the
    live documents.
- **CI** (`.github/workflows/ci.yml`): lint, format check, pyright, pytest and the records
  check in one job; gitleaks over the whole history in another, installed from the release
  and verified against its published SHA-256. Actions are pinned to full commit SHAs, the
  token is read-only, and there is no privileged trigger.
- **`AGENTS.md` holds the engineering bar** for any coding agent, and `CLAUDE.md` imports it
  and adds how to work with Tom. The swarm will read `AGENTS.md`; the skills' setup step edits
  `CLAUDE.md` when it exists.
- **`.github/CODEOWNERS`** routes changes to the control plane (workflows, config, the
  charter, ADRs, seeds, the rulebook, the lockfile) to Tom.
- **Rejected:** a third-party action to install uv (one less thing to pin: `pip install uv`
  at a pinned version does it); mypy (one checker is enough); a regex-only secret check
  (kept as a second net in the tests, with gitleaks as the control).

**Checked.**

- 42 tests pass with sockets refused (`tests/conftest.py`), covering the config loader, the
  doctor against a mock transport, each records check against a fixture repo, the CLI's exit
  codes and the repo's hygiene. Ruff and pyright (strict) are clean.
- `kiln doctor` was run live (D-004). `kiln records check` passes on this repo.
- **Not checked here:** gitleaks itself. This session's permissions refused downloading and
  running an outside binary, so the gitleaks job is verified only by CI's first run on the
  pushed branch. The handover says how that run went.

**Spend:** $0.

**Consequences.** Every later slice inherits these checks. For Tom: protecting `main` so that
CI and a CODEOWNERS review are required is a repository setting only he can make (handover,
"For Tom").

## D-002 — Records and vocabulary: three numbered series, a root GLOSSARY.md, and sealed seeds (2026-11-10)

**Context.** The seeds name three kinds of decision record without relating them: the SOP's
decision log (`D-NNN`), the charter's ADRs from Appendix A, and the Council's decision store
(`DEC-NNNN`). The charter also asks for a `CONTEXT.md` glossary. A contract others will
consume is settled before its first consumer (SOP §3).

**Decision (Claude).**

- **Three series, each with one home and one meaning:**

  | Series | Home | Meaning |
  | --- | --- | --- |
  | `D-NNN` | `docs/decisions.md` | An event in building Kiln. Append-only. |
  | `ADR-NNNN` | `docs/adr/` | A standing ruling about what Kiln and the Council are. Superseded, never rewritten. |
  | `DEC-NNNN` | each solution's decision store | A decision the Council makes while building a solution. Not in this repo. |

  An adoption that changes the design is a `D` entry and a new ADR in one commit.
- **The glossary is `GLOSSARY.md` at the repo root,** in the format `mattpocock/skills` reads
  and maintains, because the skills renamed `CONTEXT.md` and now look only for the new name
  (D-004). It is seeded with 56 terms from the charter and the SOP, so that the first schemas
  have names to use. Tom's `/grill-with-docs` session sharpens it.
- **ADRs use the skills' format** (`docs/adr/NNNN-slug.md`, a title, a short ruling, a
  `status`), so the same session extends the folder instead of starting a second one.
- **The seeds are sealed.** `docs/repo-seeds/` stays byte for byte as Tom committed it, with a
  SHA-256 manifest and a README. `kiln records check` fails if a seed changes, appears or
  disappears. The live documents are derived from the seeds; a changed seed means the
  derivation is stale (SOP §16.5, applied to our own inputs).
- **One handover note,** `docs/handover.md`, kept current as a whole.
- **Rejected:** moving or renaming the seeds (Tom will look for them where he put them, and
  the charter may be exported again); status headers inside each proposal (they would break
  the seal; the proposal map carries them instead); a copy of the SOP at `docs/sop.md` (a
  second copy to drift; `CLAUDE.md` links the seed).

**A correction, in this session.** `ruff format .` rewrote a Python code block inside one
seed, `Governance Proposal.md`, and the manifest was first sealed after that, so it sealed the
changed file. Found by `git status` before anything was committed. The seed was restored from
git, ruff now excludes `docs/repo-seeds/`, and the manifest was resealed and compared with the
committed blobs: all 11 match.

**Checked.** `kiln records check` passes; its tests break each rule in turn.

**Spend:** $0.

**Consequences.** Seal a manifest only against what git holds. Dates in records are the session's date, which is UTC. Tom's local date can
be a day ahead (the review seed is named for 11 November).

## D-003 — The charter planted as live documents: 26 ADRs, and the two lost diagrams rebuilt as tables for Tom to confirm (2026-11-10)

**Context.** The charter is the controlling design, and its first moves are to grill it and to
turn Appendix A into ADRs. The seed is one 80 kB export in which the gate flow and the build
roadmap are placeholders (`[embedded content: …]`): what each gate checks and the six phases'
exit tests are not in any text (review, item 1).

**Decision (Claude: structure and reconstruction. The content marked for confirmation is
Tom's.)**

- **`docs/charter/` is the live charter,** split so that runtime agents do not carry the build
  method: a front page (purpose, precedence, the Council at a glance), the operating model,
  one file per agent, the build method, the build plan and the proposal map.
- **The text was carried over by script,** not retyped: the seed's 731 lines into 14 files and 26 ADRs, with
  only blank lines, heading levels and non-breaking spaces normalised. Every other departure
  is marked "Changed from the seed" in place and listed on the charter's front page.
- **Appendix A is ADR-0001 to ADR-0026,** one file per row, the ruling, the conflict and the
  reason unchanged, each marked `accepted` with the date of Tom's feedback the charter gives.
- **The gate flow is a table,** rebuilt from the charter's own sentences. Three cells and one
  loop are marked *inferred*: what passes G1, G3 and G5, and where a new round re-enters.
- **The build roadmap is a table.** The phases and what each builds are the charter's. **The
  six exit tests are drafts,** written from each agent's "first slice", because the seed's
  are lost.
- **The first moves have a status column,** and the skills install command is corrected
  (D-004).
- **No amendment was applied.** The review's recommended changes of substance are in D-005
  for Tom.

**Checked.** The split script asserted 26 Appendix A rows of three cells each. Every relative
link in the new files resolves (`kiln records check`).

**Spend:** $0.

**Consequences. For Tom:** confirm the gate table, and confirm or replace the six exit tests
(handover, "For Tom" 2 and 3). Until then both are working readings, not charter.

## D-004 — The environment and the tools, checked at source: three services answer, three are not configured, and two charter details were out of date (2026-11-10)

**Context.** SOP §15.4: check the environment in the first hour. The review also asked for the
charter's skills details to be checked against the skills repo.

**Decision (Claude; free evidence only).** One read-only call per service through `kiln
doctor`, plus two manual probes. Nothing was written to any service.

**Results.**

| Service | Needed from | Result |
| --- | --- | --- |
| Langfuse (`cloud.langfuse.com`) | phase 0 | Answers. The injected keys belong to a project named `data-expert-agent`. |
| Cloudflare R2 | phase 0 | The keys are present and the endpoint accepts them, but they are scoped to a bucket and no bucket name is set (`ListBuckets` is refused). Checked by hand with boto3. |
| Neon | phase 0 | Not configured: no `NEON_DATABASE_URL`. |
| Modal | phase 0 | Not configured: no `MODAL_TOKEN_ID` or `MODAL_TOKEN_SECRET`. |
| OpenAI | phase 1 | Answers; lists `gpt-6-luna`, `gpt-6-sol`, `gpt-6.1-sol` among 96 models. |
| Gemini | phase 1 | Answers; 61 models. |
| Anthropic | phase 1 | No key for Kiln's own use (HTTP 401 on a placeholder). |
| Brave Search | phase 1 | Not configured. |

`kiln doctor` therefore exits 2 for phase 0, naming Modal, Neon and R2. The session machine
has 4 vCPUs and 30 GB of free disk. No model was run, so CPU features were not assessed.

**The skills, read from `mattpocock/skills` at commit `4ae2317` (plugin v1.3.2, 31 October
2026):**

- Every skill the charter names exists: `grill-with-docs`, `research`, `prototype`, `to-spec`,
  `to-tickets`, `wayfinder`, `implement`, `tdd`, `code-review`,
  `improve-codebase-architecture`, `to-questionnaire`, `wait-what`, `writing-for-agents` and
  `setup-matt-pocock-skills`. That includes the two the review could not confirm.
- **The install command is `claude plugin install mattpocock-skills@claude-plugins-official`,**
  not the charter's `claude plugins install mattpocock-skills`.
- **The glossary file is `GLOSSARY.md`.** The changelog records the rename from `CONTEXT.md`,
  and the skills now read only the new name.
- `ralph-once` is not a skill in the repo; it is the one-iteration script from Pocock's Ralph
  articles.
- The setup skill writes `docs/agents/` and an "Agent skills" block in `CLAUDE.md`. It edits
  `CLAUDE.md` when that file exists.

**Spend:** $0. Listing models and projects is free.

**Consequences.** The live charter uses the corrected command and file name. **For Tom:** the
missing keys and the Langfuse project (handover, "For Tom" 4 and 5). A running session does
not see secrets added after it started, so they are needed before the session that uses them.

## D-005 — The seeds reviewed: six fixes and five additions worked through, three more flags, and nothing of substance changed without Tom (2026-11-10)

**Context.** `docs/repo-seeds/26-11-11_docs-review.md` reviews the other nine seeds. It lists
six things to fix before seeding and five worth adding, and ends by offering to draft them as
charter edits. Tom committed it with the seeds. Some of its items are structure, which is
Claude's to do; others amend the charter's policy, which is Tom's (`CLAUDE.md`, "Tom decides
five things").

**Decision (a recommendation; Tom decides adoption).** Structure is done. Each change of
substance is a recommendation below. On adoption each becomes an ADR and an edit to the live
charter, in one commit.

**The review's six fixes.**

| | The review found | Done now | Recommended, for Tom |
| --- | --- | --- | --- |
| R1 | The gate flow and roadmap exist only as pictures | Both are tables in the live charter, marked as reconstructions (D-003) | Confirm the gate table; confirm or replace the exit tests |
| R2 | The Data Analyst and UX Designer analyse real test results, but real data stays with Tom's team (ADR-0024) | Nothing | **Results come back as de-identified aggregates.** The Council writes the analysis as code against the synthetic stand-in; Tom's team runs it where the real data lives; only the outputs the test plan names cross back, each with an origin manifest. Keeps ADR-0024 whole and makes every result reproducible. |
| R3 | A loop sets its own `passes` flag and can edit the tests, `fitness/` and contracts it is judged by | Nothing | **A verifier that is not the loop sets the flag,** by running the ticket's verification steps and every check on a clean checkout. `contracts/`, `fitness/` and each ticket's verification steps are read-only to loops; a loop that needs one changed raises a typed question. This is the charter's own rule that only a validation node writes a pass, applied to tickets. |
| R4 | Tripwire 1 rests on screening, which fires on realistic synthetic data and can miss real data. The brief itself goes to model providers unscreened. | Nothing | **Provenance is the control; screening is the second net.** Every dataset enters a build with an origin manifest (who made it and how). A dataset without one does not enter. A registered synthetic set is exempt from a screening stop. Intake screens the brief before any provider sees it. |
| R5 | The proposals still say consensus, hard gates, nine gates and no dismissing findings; and two charter rules on silence pull apart | The proposal map lists what each proposal says against the ADR that rules, with five reading rules. A working reading of the silence rules is on the charter's front page, marked inferred. | Confirm the reading: for what the charter names, the proposal gives detail; what it does not name is outside the first build. |
| R6 | The proposals' citations are dead tokens, so dated policy facts cannot be traced. The APP 1 automated-decision rules commence on 10 December 2026. | Dated policy facts are `assumed` until verified (`CLAUDE.md`, the proposal map, the seeds' README) | **Make the charter's own dated claims the first of the Researcher's 20 golden questions,** so verifying them is its first slice's test. No decision needed until that set is drafted. |

**The review's five additions.**

| | Addition | Where it now sits |
| --- | --- | --- |
| A1 | A spend ledger: tripwire 4 has no unit or meter | In the phase 0 sketch, slice 3: dollars, metered per call, a warning before the stop |
| A2 | An egress allowlist: "open for packages and documentation" is an exfiltration path | In the phase 0 sketch, slice 6: a named list of registries and documentation hosts, default-deny beyond it |
| A3 | Evals for all seven agents, and one end-to-end brief with seeded defects | Each agent's first slice is its first eval set (already the charter's rule for two of them). The seeded-defect brief is in the draft exit test for phase 4. |
| A4 | An approval command, since Tom approves in chat until the Interpreter exists | In the phase 0 sketch, slice 1: a command that writes the decision record |
| A5 | Split the charter | Done (D-003) |

**Three more flags, found in this session.**

| | Found | Recommended, for Tom |
| --- | --- | --- |
| F1 | The Langfuse keys this session holds belong to the reference build's project, `data-expert-agent` (D-004). Kiln's traces would mix with that agent's recorded evaluations. | A separate Langfuse project for Kiln, with its own keys. One project for the whole Council, since trace names already carry the agent. |
| F2 | The SOP's reference build keeps its knowledge base in SQLite and Parquet files committed to the repo; the charter puts the Council's in Neon and R2. The charter governs, but the SOP's guarantees (a build that reproduces byte for byte, a measurement that can be replayed, a fresh clone that can read the library) do not come free from a hosted database. | **Files are the record; Postgres is an index.** Every ingestion stage writes deterministic, hashed files to R2, and Postgres is loaded from them and can be rebuilt. Retrieval is measured on exact search before any approximate index is adopted. In the phase 0 sketch, slice 5. |
| F3 | The chair's first slice asks for "a maturity target", but ADR-0018 and ADR-0023 replaced maturity levels with production quality sized by the proportionality profile. | Read "maturity target" as the proportionality profile, and settle the wording in the grilling session. Small. |

**Checked.** Each "found" above is from the seed named, read in full or at the section cited.
Nothing was measured.

**Spend:** $0.

**Consequences.** Until Tom rules, R2 to R4 and F2 are open and the affected parts are not
built. None blocks slices 1 and 2 of the sketch. **For Tom:** handover, "For Tom" 1 to 8.

## D-006 — The documentation reviewed against Anthropic's and GitHub's guidance: the rulebook is too long, and D-001's branch-protection advice would have blocked every merge (2026-11-17)

**Context.** Tom asked whether the documentation from D-001 to D-005 would be considered good
practice by AI experts, and what I think of deferring the Interpreter. Claude wrote the
documents under review, so this is a self-review. The charter's own rule is that a reviewer
needs a fresh context and another provider to be independent (ADR-0026).

**Decision (a recommendation; Tom decides adoption).** Read against Claude Code's memory and
best-practices pages, agents.md, and GitHub's pages on required reviews and code owners, all
read on 2026-11-17.

**What holds up.**

- `CLAUDE.md` imports `AGENTS.md` (`@AGENTS.md`). That is the documented pattern, and
  `AGENTS.md` has the sections agents.md suggests.
- Rules are backed by checks. `kiln records check` and the hygiene tests turn written rules
  into failing builds. The seal on the seeds caught a real error before commit (D-002's
  correction).
- Decisions carry their reasons. The best-practices page names undocumented decisions as
  exactly what belongs in the record.
- Reconstructions are labelled, and dated facts are marked `assumed`.

**What does not.**

| | Found | Evidence | Recommended |
| --- | --- | --- | --- |
| 1 | The always-loaded rulebook is over the guidance | `CLAUDE.md` is 189 lines and imports `AGENTS.md`'s 77: 266 lines and about 2,500 words in every session. The memory page targets "under 200 lines per CLAUDE.md file" and says longer files "reduce adherence". Imports load at launch, so they do not reduce the cost. | Cut the always-loaded part to about 120 lines: scope, commands, Tom's five decisions, the tripwires and where things live. Move procedures that apply only sometimes (experiments, paid runs, flags, the reply format) into skills, which load only when used. |
| 2 | Rules that cannot bend are written, not enforced | 23 uses of never, always, must or non-negotiable in the always-loaded files. The best-practices page says emphasis tends to cause over-application, and that rules that cannot bend belong in hooks or deny rules. | Enforce, then delete the sentence. Next: a deny rule or hook that stops edits under `docs/repo-seeds/`. The manifest check stays, because the ruff incident came through a shell command, which a deny rule on edits would not catch. |
| 3 | The documents run far ahead of the code | 49 live Markdown files and about 25,000 words, against 572 lines of code. Normal at kickoff, but a description of a system that does not exist yet is the kind that drifts. | No new design document until slice 1's code exists. From then on, the code and its tests are the spec, and the documents follow them in the same commit. |
| 4 | The charter's front page said what runtime prompts contain | "Runtime agents carry this page, the operating model and their own charter" was Claude's addition, not the charter's, and it decided something undecided. | Corrected now. A runtime prompt is a versioned, measured artefact (SOP §20.2). |
| 5 | The glossary is large for a seed | 56 terms. The skills' format asks for project-specific terms only, added as they are resolved. Some are general (sandbox, backpressure, ADR). | Let the grilling session prune it. |

**A correction (D-001).** D-001 said CODEOWNERS "routes changes to the control plane" to Tom,
and recommended requiring a code-owner review on `main`. Both are wrong for this repo.

- Pull request #1 came from a Claude session and is authored by Tom's account. CI run 1's
  actor is Tom's account too.
- GitHub: "Pull request authors cannot approve their own pull requests." With Tom as the only
  code owner, a required code-owner review could never be met, and every merge would need an
  admin bypass.
- Without that requirement, CODEOWNERS only requests a review. It enforces nothing.

So with one person and one GitHub identity, Tom's merge is the review. The handover's item 12
now recommends requiring a pull request and the `ci` checks, and not a code-owner review. The
CODEOWNERS comment says what the file does. D-001 stands as the record of what was believed.

**On deferring the Interpreter (a recommendation).**

- **Deferring the agent is right.** It translates the Council's output, and there is none yet.
  Its design should come from observed friction, by the charter's own rule that evidence about
  users comes from real users first. Tom is its only user. In build sessions, Claude Code is
  already doing its job.
- **Deferring its job is not.** Kickoff ended with 13 items for Tom, several of them
  technical. G2 assumes Tom understands the plan he approves. The cost of a decision he did
  not follow lands later and larger.
- **Three cheap pieces now,** so the agent is a renderer when it arrives, not a redesign:
  1. **A decision card in slice 1:** the question, the options and their consequences, a
     recommendation, any dissent, whether the decision can be reversed, and what happens if
     Tom does not answer. An approval binds to the card's id and hash, never to a summary of
     it. When the Interpreter arrives it renders cards, and it cannot paraphrase a decision
     into existence.
  2. **Diagrams as Mermaid text.** The charter's two diagrams were lost because they were
     pictures. Mermaid renders on GitHub, survives export and stays readable to agents. That
     is the Illustrator's job done cheaply, for an owner who learns visually.
  3. **A friction log:** one line each time Tom needs a second explanation or reverses a
     decision he misread. By phase 5 it is the Interpreter's requirements and its first eval
     set.
- **One constraint to keep:** a single point of contact means every decision passes through
  one model's wording. Build the Interpreter as a renderer over records, with a check that
  every option and number it shows traces to the card. That is the same pattern as the
  Researcher's citation check.

**Checked.** The guidance pages were read for this entry. The counts above were counted
(`wc`, `grep`). Pull request #1's author and CI run 1's actor were read from GitHub.

**Spend:** $0. An independent review by another provider's model would cost cents, and needs
a budget (handover, "For Tom" 11).

**Consequences.** Corrected in this commit: the CODEOWNERS comment, the charter front page's
line on runtime prompts, a session-specific line in `CLAUDE.md`, and the handover's item 12.
**For Tom:** handover item 14. The rulebook's restructure waits for his answer, because it
changes what every later session reads.

## D-007 — A second opinion from OpenAI's model, for $0.38 of $2: five problems Claude's review missed, and three of its recommendations corrected (2026-11-17)

**Context.** Before agreeing or disagreeing with D-006, Tom allowed "up to $2 on OpenAI tokens
to get a second opinion." D-006 was a self-review, and the charter says independence needs a
fresh context and another provider (ADR-0026).

**Decision (Claude: the method. The recommendations are for Tom.)**

- **A new paid command, `kiln review`,** with the SOP's money rules in code: a dry run, a
  required `--confirm`, a budget guard that counts every recorded dollar, and every response
  cached under its request's hash and committed (`docs/reviews/cache/`).
- **Three requests to `gpt-6.1-sol` at high effort,** each spec committed before it was sent
  (`docs/reviews/2026-11-17-docs/`):
  1. a smoke test on one small file;
  2. **blind:** the 17 live documents and the SOP as they stood at `b57c335`, before D-006,
     with Tom's two questions;
  3. **compare:** the same, plus D-006 and the blind answer.

  Documents were read from git and defanged, and Tom's GitHub handle was redacted.
- **Rejected:** sending D-006 in the first request, which would have anchored the reviewer
  on Claude's findings.

**Runs, in order.**

| Request | Input tokens | Output (reasoning) | Cost | Upper bound |
| --- | --- | --- | --- | --- |
| 00-smoke | 618 | 38 (0) | $0.0016 | $0.3215 |
| 01-blind | 54,072 | 6,139 (4,142) | $0.1966 | $0.5035 |
| 02-compare | 57,994 | 3,600 (2,127) | $0.1810 | $0.5178 |

- **The smoke test found a bucket the code did not price.** OpenAI caches by default and bills
  a cache write at $2.50 per million tokens, 1.25 times the input rate, instead of the input
  rate. Fixed before the blind request (`e9b1521`). Unfixed, the blind run would have been
  recorded at $0.1695, 14% low.
- **The comparison got no cache hit,** though its first 17 documents matched the blind
  request's byte for byte. Both paid the write premium for nothing, about $0.056 in all.
- Real input ran at about 4.1 characters a token (4.05 and 4.07), against the estimate's bound of 3. Each run cost
  35 to 39% of its bound.

**What the second opinion found that D-006 did not.** Each was checked against the source text.

| | Found | Checked |
| --- | --- | --- |
| 1 | A loop can still set its own ticket's `passes` flag, and an `actor: tom` field in a record does not show that Tom approved anything | `coding-swarm.md`, step 5; the sketch's slice 1 |
| 2 | Phase 0 promises harness controls before agents have tools, but the sketch omits the scanner baseline and defers the credential broker | The sketch names no scanner; the build plan's first move 7 names three |
| 3 | The charter's rule 11, "Only a tripwire waits for Tom", contradicts the Tom band and the four gates Tom decides | `operating-model.md`, rule 11 |
| 4 | Rules on spending and authority are in `CLAUDE.md` only, so an agent that reads only `AGENTS.md` (Codex, Cursor) would not get them | `AGENTS.md` had no spending rule |
| 5 | The SOP chooses models on the test split (§20.5), and also says "choose on dev, report on test" (§12) | Both lines, in the sealed SOP |
| 6 | `store: false` does not by itself mean zero retention at the provider | The SOP's §23 says it does. So did Claude's own docstring in `kiln review`, corrected in `f24e1c5`. |
| 7 | Phase 0 builds hosted storage, ingestion and a sandbox before the first useful result, and nothing compares the multi-agent design with a simpler baseline | The sketch's build order |

**Where it corrected D-006.** Each correction is accepted.

- **The rulebook's length was overstated.** Anthropic's target is under 200 lines *per file*.
  `CLAUDE.md` is 189 and `AGENTS.md` is 77. Duplication is worth cutting, but contradictory and
  missing rules matter more.
- **"Enforce, then delete the sentence" goes too far.** Enforcement blocks a forbidden action;
  a short statement of the boundary helps an agent choose a permitted one. Keep both.
- **"No new design document until code exists" is too categorical.** Code can implement the
  wrong policy faithfully. Revising the sketch comes first.
- **The Interpreter cannot be only a renderer.** It also questions Tom. Rendering approvals
  should be constrained; its conversation is tested separately.

It also confirmed D-006's correction on CODEOWNERS, with one condition: Tom's merge is the only
human review **only if Claude never merges**. GitHub cannot tell Claude from Tom on one account.

**A claim neither review had caught, corrected now.** `CLAUDE.md` said `kiln records check`
"proves these agree". It checks structure: numbering, dates, the index, the seed hashes and
links. It cannot check meaning, which finding 3 shows.

**Recommendations (Tom decides).** These are the handover's "For Tom" items 1 to 5 and 12.

1. Revise the phase 0 sketch before approving it, with findings 1, 2 and 7.
2. Fix rule 11 and move the authority and spending rules into `AGENTS.md`, then cut the
   duplication from `CLAUDE.md`.
3. Protect `main` with a required pull request and both CI jobs; no required code-owner review;
   Claude never merges.
4. Compare a single-session baseline on the three sample briefs before going beyond the chair
   and the Researcher.
5. Defer the Interpreter and the Illustrator. Build the decision card, Mermaid diagrams and a
   one-line friction log now.
6. Choose on dev, always.

**Checked.** 62 tests pass, 20 of them on `kiln review`, with sockets refused. Each finding
above was checked against the file it cites. Every request and response is committed.

**Spend:** $0.3792 of Tom's $2 `docs-second-opinion` budget. No failed requests. $1.62 is unspent
and kept for that purpose.

**Consequences.** Corrected in this entry's commit: `CLAUDE.md` (what is built, the budget, what
the records check proves), `AGENTS.md` (the paid command and its rule), the README, and the
handover, whose owner list now leads with the five items that start the next step. **For
Tom:** handover items 1 to 5. D-006's recommendations stand as amended here.

## D-008 — Tom adopts the five recommendations of D-006 and D-007 (2026-11-17)

**Context.** D-007 put five recommendations to Tom, drawn from Claude's review (D-006) and
OpenAI's second opinion. Tom answered: "Yes to all."

**Decision (owner).** Each change below lands in this entry's commit.

| | Adopted | What changed |
| --- | --- | --- |
| 1 | Revise the phase 0 sketch before approving it, for D-007's findings 1, 2 and 7 | The charter's phase 0 exit test now ends in one sample brief taken the whole thin path before the hosted services, with the verifier setting the pass, the harness refusals tested and the scanner baseline in CI. First moves 5 and 6 come after that path. The sketch itself is revised in D-009 and goes back to Tom for approval. |
| 2 | Fix the authority rules, then shorten | Charter rule 11 now names Tom's gates and changes to what he approved, as well as tripwires. `coding-swarm.md`'s opening names the Tom band. `AGENTS.md` now holds the rules every agent must follow: Tom's five decisions, when to stop and ask, and what no agent ever does. `CLAUDE.md` keeps only what is specific to Claude Code sessions. |
| 3 | Protect `main` with a pull request and both CI jobs; no code-owner review; Claude never merges | ADR-0028. The GitHub setting is Tom's to make (handover, "For Tom" 2). |
| 4 | Compare a single-session baseline before building beyond the chair and the Researcher | ADR-0029, and the phase 1 exit test. |
| 5 | Defer the interface agents; build the interface now | ADR-0030: decision cards (in `CLAUDE.md` now, a typed record in slice 1), diagrams as Mermaid text, and [`docs/friction-log.md`](friction-log.md). |

Adopting item 1 adopts D-005 R3 too: an independent verifier sets a ticket's pass, and loops
cannot edit what judges them (ADR-0027, `coding-swarm.md`).

**What the rulebook change did to its length.** `CLAUDE.md` fell from 189 lines to 171, and
`AGENTS.md` rose from 77 to 121, so the two together went from 266 to 292. Both are under
Anthropic's 200-line target per file. The rules on authority, money, security and stopping
are now each stated once, and every agent gets them, not only Claude.

**Not adopted, and still open:** the evaluation policy (D-007 recommendation 6) and the
items D-005 left for Tom. They remain in the handover under "These can wait".

**The limit ADR-0028 states.** "Claude never merges" is a rule, not yet a mechanism. Claude's
sessions act under Tom's GitHub account. Before any loop runs unattended, approvals need a
path no agent can use. That choice is Tom's, and it is in the handover.

**Spend:** $0.

**Consequences.** Next is D-009: the sketch revised to match, for Tom's approval. Nothing in
slice 1 is built until then.

## D-009 — The phase 0 sketch revised for D-008, for Tom's approval; and ADR-0028's wording corrected (2026-11-17)

**Context.** D-008 adopted five changes. The first was to revise the phase 0 sketch before Tom
approves it. The revision is a design for approval, so it is groundwork, not an adoption.

**Decision (groundwork; Tom decides whether to approve the sketch).**
[`docs/sketches/phase-0-shared-core.md`](sketches/phase-0-shared-core.md) now has nine slices,
not seven.

- **First useful result before the hosted services.** Slice 6 takes one sample brief through
  the thin path, with the plan approved by Tom's merge and the pass set by the verifier.
  Neon, R2, Langfuse and ingestion follow it, as slices 7 and 8.
- **The harness is tested in phase 0.** Slice 3 puts Semgrep CE, OSV-Scanner and Trivy in CI
  and generalises `kiln review`'s budget guard into a shared spend ledger. Slice 5's sandbox
  must refuse a file, a host and a credential it was not given, and stop before its cap.
- **Slice 4 is new:** tickets and the verifier (ADR-0027). The verifier refuses a commit that
  edits what judges it, whatever its tests say.
- **Approvals bind to a version.** An approval is Tom's merge of the commit that holds a
  decision card. `kiln approvals` will list each approved card with its hash, and flag one
  edited since (ADR-0028).
- **The baseline is planned from slice 6.** Its single-session plan is the baseline's first
  data point, and slice 9 commits the comparison's rule before either path runs (ADR-0029).
- **Two Mermaid diagrams** show the shape and the slice order. A third draws the reconstructed
  gate flow in the operating model, beside the table Tom has yet to confirm.
- **Not designed here:** the real-data tripwire's check, which waits for Tom's ruling on
  D-005 R4. Until then no dataset enters a build.

**A correction (ADR-0028).** As written in D-008's commit, ADR-0028 said "no agent records an
approval in Tom's name". Read literally, that forbids the decision log's own practice: D-008
records Tom's "Yes to all". The ruling was meant, and now reads, that an agent may write down
what Tom decided, but the record takes effect only when Tom merges it. The ruling is
unchanged; its wording was Claude's error, corrected before the ADR was merged. `AGENTS.md`
matches.

**Checked.** `kiln records check` passes. **Not checked:** how the diagrams render. A render
with Mermaid's own tool was refused by this session's permissions (it would have run a
downloaded package with the browser's sandbox switched off). The syntax was kept
conservative instead: every label quoted, each group defined before it is linked, and no
label that opens with a list number. GitHub renders Mermaid in Markdown files, so Tom sees it
there.

**Spend:** $0.

**Consequences. For Tom:** approve the sketch (handover, "For Tom" 1). Slice 1 needs no secret
and no money.

## D-010 — Tom approves the phase 0 build order; slice 1 starts (2026-11-18)

**Context.** D-009 revised the phase 0 sketch and put it to Tom. On 2026-11-17 Tom reported
that he had added the ruleset protecting `main` (ADR-0028). On 2026-11-18 he answered the
sketch's card: "I approve the phase 0 build order. Please commence thoughtfully."

**Decision (Tom).** The sketch is approved as it stood at commit `2fd52ad`, merged to `main` in
pull request #2. This commit changes only its status line, to say so.

- **The sketch is now frozen.** A change to it is a change to what Tom approved, so it falls in
  the Tom band and goes back to him. Progress is tracked in the handover, not in the sketch.
- **Merging the sketch was not the approval.** Pull request #2 put the sketch on `main` the day
  before Tom answered. A merged question is not an answer. Slice 1 builds that distinction
  into the decision card: an approval needs Tom's answer in the card *and* his merge.
- **The ruleset.** GitHub reports `main` as protected (observed, 2026-11-17). This session
  cannot read a ruleset's settings, so which checks it requires is unverified.

**What changed with it.** The sketch's status line; `CLAUDE.md`'s current scope; the status of
first move 4 in `docs/charter/build-plan.md`; the handover.

**Spend:** $0.

**Consequences.** Slice 1 starts: the enums, the id formats, `ProjectProfile`, the decision
record and its store, the decision card and `kiln approvals`, and three synthetic sample
briefs. When the card format exists, this approval is written as the first card, so that the
mechanism is tested on a real decision.

## D-011 — Slice 1 built: the record formats, the decision card and `kiln approvals` (2026-11-18)

**Context.** Tom approved the phase 0 sketch (D-010). Slice 1 settles the contracts every
later slice and agent consumes: the enums, the id formats, the project profile, the decision
record, the decision card, and how an approval is read.

**Decision (Claude; engineering inside the approved slice).** Each choice below that is not
obvious, and why.

1. **One file per record, and the file must be its own rendering.** A card or decision record
   is YAML front matter (the record, which machines read) followed by Markdown rendered from
   it (which Tom reads). A file is valid only if it is byte-for-byte what its record renders
   to, so the two halves cannot disagree, and the file's hash names one exact version.
   `kiln records render` turns a hand-edited front matter back into that form. The
   alternative, a YAML file beside a Markdown file, doubles the files and lets them drift.
2. **An approval needs Tom's answer in the card and his merge.** `kiln approvals` walks
   `origin/main`'s first-parent history. A card is approved at the first commit there that
   holds Tom's answer and in which every file it rests on matches the card's hash. A merged
   card with no answer approves nothing (D-010). After approval, a change to the card or to a
   file it rests on lapses the approval *even though Tom merged it*: an edit needs a new card
   that supersedes the old one (ADR-0028), and lapsing loudly is how a quiet edit inside a
   large merge is caught. `kiln records check` also refuses, before any commit, a card whose
   files have changed, unless a later card supersedes it.
3. **`origin/main`, not `main`.** A local `main` can hold commits nobody merged. The remote is
   where Tom's merges land; the command fails loudly if it has not been fetched.
4. **The profile states `unknown` and the basis of its sizing facts.** Every field is
   required; `unknown` is a value. The three proportionality facts each carry a basis, and
   `unknown` goes with basis `unknown` and only with it, so a guess cannot pass as known. The
   data kinds are the Governance proposal's intake list, plus `public` and `internal`:
   drafting the sample briefs showed that most government information is neither published
   nor any of that list's kinds. Each expert's section and the other core facts arrive with
   the expert that uses them; whether a profile is ready for G0 (for example, that its
   hypotheses cover all of DVF) is the gate's check in slice 2, not the schema's.
5. **The decision record keeps the glossary's fields** (actor, time, basis, dissent) and the
   proposal's options, evidence, reversibility, consequences and supersession. Evidence is
   required unless the basis is `assumed` or `unknown`; dissent is written by an expert other
   than the one deciding. A record is never rewritten except to be marked superseded. Its
   status uses *accepted*, not *approved*, which now means only Tom's approval. The chair's
   architecture fields arrive as an extension in phase 1.
6. **The id formats are types now;** trace names and the spend contract are typed in the
   slices that first use them (7 and 3).
7. **The decision card's answer date is `answered_on`, not `on`.** YAML 1.1 reads a bare `on`
   key as the boolean `true`; a test of a hand-edited card caught it.

**The first card.** Tom's approval of the sketch is written as `CARD-0001`. It rests on the
sketch as it is now, with D-010's new status line; the diff from what Tom read at `2fd52ad` is
that line alone. When Tom merges the pull request that holds it, `kiln approvals` will show it
approved. Until then it reads "awaiting merge", which is correct.

**The sample briefs** are drafted as three synthetic profiles in `evals/sample-briefs/`. They
are fixtures until Tom approves them as an evaluation set (first move 9).

**Checked.** `make check` passes: 135 tests, none touching the network. The approvals tests
build real git repositories with real merge commits. Each of five deliberate breaks to
`kiln approvals` (reading all history instead of first-parent, ignoring supersession,
skipping the lapse check, approving an unanswered card, skipping the hash check at merge) made
at least one test fail. **Not checked:** how GitHub renders a card's front matter; and the
real history, because no card has been merged yet.

**Limits, stated plainly.** `kiln approvals` reads history; it cannot tell Tom's merge from
anyone else's push, so it rests on the ruleset. A rebase merge would replay each branch commit
onto `main` and could show an approved card as edited: a false lapse, loud and safe, never a
false approval. It is not in CI yet: CI's checkout is shallow and has no `origin/main`.

**Spend:** $0.

**Consequences.** Slice 2 (gates) and slice 4 (tickets and the verifier) can build on these
records. For Tom: nothing new blocks. Two small items join the handover's list that can wait:
the merge method, and the sample briefs.

## D-012 — Slice 2 built: the gates, G0 to G5, on LangGraph (2026-11-18)

**Context.** Tom asked for the next slice. Slice 2 of the approved sketch (D-010) builds "G0 to
G5 as a LangGraph state machine whose nodes only validate artefacts", checked by four things:
a sample brief walks G0 to G5 on fixture artefacts; a missing artefact fails its gate; a pass
written from outside the validation node is refused; a plan edited after approval fails G2.

**Decision (Claude; engineering inside the approved slice).**

1. **LangGraph, as the approved sketch and the charter name it, pinned and held back.**
   LangGraph 1.2.19 (30 October). It adds 26 packages to the lockfile, among them
   `langchain-core`, `langsmith`, `requests` and `websockets`; no existing package changed
   version. Each new package is held to releases uploaded before 4 November, two weeks before
   today, in `pyproject.toml`'s `[tool.uv.exclude-newer-package]`, so a release in the window
   in which bad ones are usually caught cannot slip in through a later `uv lock`. A first try
   applied the cutoff to every package; it downgraded three existing ones and wrote a
   repo-wide rule into the lockfile, which would bind every agent, so it was reverted.
   *What LangGraph buys today is small:* six nodes in a line, a checkpointer, and
   `update_state`. The gate logic is plain functions under it (`kiln.gates.validate`), so the
   machine is a thin shell, cheap to replace if phase 1's agent nodes do not need it.
2. **Tracing through LangGraph is switched off in code** (observed). With
   `LANGSMITH_TRACING=true` in the environment, a plain LangGraph run posted its state to
   `api.smith.langchain.com` (this session's proxy refused it with a 403). Gate state names a
   solution's files, so every run is wrapped in `tracing_context(enabled=False)`, and a test
   sets both tracing variables and checks that no gate runs with tracing on. Kiln's tracer is
   Langfuse, in slice 7.
3. **A pass is never trusted, only recomputed.** Every gate is evaluated from the files and
   `origin/main`'s history as they are now; nothing about a pass is stored to be believed.
   Before a node validates its gate, it re-validates every pass already in the run's state and
   refuses one that does not hold. A pass injected through `update_state`, posing as the G1
   node, is refused at G2.
4. **Tom's gates need a gate card.** A decision card gains an optional `gate` field: which of
   Tom's gates it decides, and which option passes it. A Tom gate passes when an approved card
   answered with that option rests on the gate's files *at their current hashes*. Two rules
   follow, each tested:
   - *Tom's latest approval of a file counts for every earlier gate that needs it.* The G2
     card rests on the profile as it stands at G2, so G0 does not need a fresh card each time
     the profile gains a measure.
   - *A lapsed approval still covers the files that did not change,* unless the card itself
     was edited, when it covers nothing. Without this, a plan edit lapsed the G2 card and the
     run blamed G0, the wrong gate.
5. **Four states, one exit rule.** A gate is `passed`, `awaiting Tom`, `incomplete` (an
   artefact does not exist yet) or `failed`. `kiln gates` exits 2 only on `failed`: waiting for
   work or for Tom is normal.
6. **Each gate's artefact holds only what its checks read** (`kiln.artefacts`): an
   applicability register, a plan with its review and estimate, a build record, a pre-release
   record, and the real-world test's findings. Their owners extend them when built.

**Readings of the charter (inferred), for Tom with the gate table (handover, "These can
wait", 1).** G0 requires hypotheses covering desirability, viability and feasibility. G1
requires only a valid register: it does not yet require the profile's `unknown`s to be
resolved, which is the Governance Guru's call in phase 2. G3 trusts `build.yaml`, which is
written by hand until slice 4 makes the verifier its only writer.

**Also changed.** The data dashboard sample brief gained a viability hypothesis, since G0 now
needs one. `CARD-0001` was re-rendered with the new `gate: null` field; it is not merged, so no
approval is affected.

**Checked.** `make check` passes: 157 tests, none touching the network. The walk runs a sample
brief through five real merges and four of Tom's cards. Each of six deliberate breaks (no
re-confirmation, no tracing guard, coverage ignoring hashes, only same-gate cards counting,
an edited card still counting, Tom's gates needing no card) made at least one test fail.
**Not checked:** a real solution, which slice 6 brings; LangGraph on CI's runner.

**Spend:** $0.

**Consequences.** Slice 3 (scanners and the spend ledger) is next. Slice 4 makes the verifier
the only writer of G3's ticket results.

## D-013 — Slice 3 built: the scanner baseline, one finding format, and the spend ledger (2026-11-18)

**Context.** Tom asked for slice 3 of the approved sketch (D-010): "Semgrep CE, OSV-Scanner and
Trivy in CI, pinned, feeding one finding format. The spend ledger, shared by every paid
command." It is checked by two things: each scanner fails CI on a seeded finding, and the
ledger refuses a call that could pass a cap and warns at 80%.

**Found at source first.**

- **Trivy's release pipeline was compromised in March 2026** (supported: CVE-2026-33634,
  advisory GHSA-69fq-xp46-6x23, and Aqua's own post on the attack). Trivy v0.69.4 was a
  malicious release, built to steal what a CI job's environment holds, and the tags of Aqua's
  `trivy-action` and `setup-trivy` were moved to malicious commits. The Go module proxy refuses
  to serve v0.69.4 as "malicious" (observed). Trivy is named by the charter and the approved
  sketch, so it stays, pinned as in 1 and 5 below; for Tom under "These can wait".
- **Semgrep's built-in ignore list skips `tests/`,** even when a folder under it is named as the
  target (observed). Semgrep prefixes each rule id with the rules folder's path, relative to the
  working directory when it can be and absolute otherwise, and reports offsets in bytes
  (observed, Semgrep 1.183.0).
- **The first scan of LangGraph's packages** (handover, open item 12): OSV-Scanner read all 63
  packages in `uv.lock` and found no known vulnerability (observed, 2026-11-18).

**Decision (Claude; engineering inside the approved slice).**

1. **Pinned at every layer, and checked before each run.** Every version is at least two weeks
   old (D-012's rule).
   - *Semgrep CE 1.183.0* from PyPI, with all 66 packages pinned with their hashes
     (`.github/scanners/semgrep-requirements.txt`). Its *rules* come from one commit of
     `semgrep-rules` (`16b9e6d`, 21 October), the `python` and `yaml/github-actions` packs,
     fetched by CI and not copied into the repo: a registry ruleset can change under the same
     name, and the Semgrep Rules License v1.0 allows internal use.
   - *OSV-Scanner v2.7.0 and Trivy v0.76.1* are built by `go install` from the Go module proxy.
     The Go checksum database fixes each version's hash for good, so a tag moved after the fact,
     as Trivy's were, is refused rather than built. GitHub's release pages, which the gitleaks
     job uses, are not reachable from this session, so their checksums could not be checked
     here; the module route was verified end to end. It costs about six minutes of build time
     per CI run (90 seconds and 4.5 minutes on four cores here).
   - *`kiln scan` refuses another version.* For the Go scanners it reads the build information
     in the binary (`go version -m`), because a source build of Trivy reports its version as
     `dev`. A hygiene test keeps CI's pins and config's equal.
2. **One finding format** (`kiln.findings`): the scanner, the rule, one severity scale
   (`critical`, `high`, `medium`, `low`, `unknown`), a file or package location, CWE ids, a
   reference, and a key. The key hashes what was matched (the bytes for Semgrep, the cause lines
   for a Trivy check, the package and version for a vulnerability), so it survives lines moving
   above a finding and changes when the code under it does. Semgrep's `ERROR` maps to `high`,
   `WARNING` to `medium` and `INFO` to `low`. OSV-Scanner's score maps by the CVSS
   specification's ratings, or failing a score by the databases' own words, or else to
   `unknown`. OSV-Scanner's grouped records of one vulnerability are one finding, named by its
   CVE where it has one. A scan's findings are regenerated on every run, so they carry no
   `FND-` number; that id is for a finding kept as a record, which arrives with the Security
   Architect.
3. **What blocks: `critical`, `high` and `unknown`** (inferred). The charter says critical and
   high findings are fixed or explained before G4; `unknown` blocks too, because nothing shows
   it is smaller. Medium and low findings are printed on every run and do not fail it.
4. **One way to set a finding aside:** `config/dismissals.yaml`, which is in CODEOWNERS. Each
   entry names one key, the reason, who and when, and must agree with its finding's rule and
   path. The scanners' own routes are shut: Semgrep runs with `--disable-nosem`, and `kiln scan`
   refuses to run where a `.trivyignore`, `.trivyignore.yaml`, `trivy.yaml` or
   `osv-scanner.toml` exists. A dismissal that matches nothing is reported as stale.
5. **A scanner sees only an allowlisted environment** (config, `scanners.environment`): enough to
   run and reach the network, and no credential. This session's own environment holds GitHub,
   AWS and cloud tokens (observed, by name only), which is exactly what the malicious Trivy
   release stole.
6. **Seeded findings,** one per scanner, in `tests/seeded-findings/`. `kiln scan --seeded`
   succeeds only if the planted finding is reported at a blocking severity, so a scanner that
   silently stops detecting fails CI instead of passing it. OSV-Scanner's fixture has a file
   name that neither it nor a dependency bot reads by itself.
7. **What each scan covers.** Semgrep scans the files git tracks, minus `tests/`: test code runs
   only in CI with a read-only token, Semgrep leaves tests out by default, and its first scan of
   Kiln's tests gave four false positives: three read `subprocess.CompletedProcess(...)`, which
   builds a result, as running a command, and one flagged the race test's deliberate sleep. Trivy checks misconfiguration only, with the checks
   built into its version and no database: its vulnerability scanning would repeat OSV-Scanner's
   on `uv.lock`, so it waits for a container image to scan. OSV-Scanner reads every lockfile.
8. **The spend ledger** (`kiln.spend`, `docs/spend/ledger.jsonl`). A paid call reserves its
   upper bound before it is sent and settles at its real cost after. A reservation is refused if
   settled spend plus open reservations plus its bound could pass the cap, and warns when it may
   take the budget to 80% (config, `spend.warn_at`). Once settled spend passes a cap, tripwire 4
   refuses every call against that budget and `kiln spend` exits 2. A lock makes the check and
   the append one step. Entries are canonical JSON lines, numbered and appended, never
   rewritten.
   - `kiln review` now spends only through it. A request refused before it left settles at $0;
     an error response settles at $0 on an `assumed` basis; a timeout after sending leaves the
     reservation open at its bound until `kiln spend settle` records the provider's figure. A
     response that reports no usage is now charged at its bound. **This corrects `kiln review`,
     which recorded such a response at $0:** no recorded response had that shape, so no figure
     changes.
   - The three recorded reviews are backfilled, each timed at the commit that recorded it. The
     ledger's total is $0.3792, D-007's figure. `kiln records check` now requires each cached
     response to have exactly one settlement, for its cost, against its budget.
9. **CI runs on `ccr-**` branches** too, which is how this session's cloud branches are named
   (closes handover open item 10). A change to `.github/`, for Tom's review when he merges.

**What the first scans found** (observed). Trivy found nothing in the repo. Semgrep found 14
things in `src/`; I read each by hand. Thirteen are `medium` and wrong in
context: nine implicit string joins in lists, which are deliberate; three reads of httpx's
`is_success`, a property the rule takes for a method; and one regex that reads only Kiln's own
files. One is `high`, in this slice's own code: `run_process` builds a scanner's command from
config and fixed strings, with no shell. It is dismissed with that reason rather than rewritten
to dodge the pattern.

**Corrected after CI's first run.** This entry first said OSV-Scanner found nothing. That was
true of my scan here, made before `.github/scanners/semgrep-requirements.txt` existed. CI's
first full run (run 13, commit `026df7e`) read that file too, and failed on Semgrep's own
dependencies: `mcp` 1.29.0 has one `high` advisory (CVE-2026-59951) and three `medium`, and
`opentelemetry-api` 1.37.0 has two `medium` (observed; reproduced here, with the same keys).
Every Semgrep release up to 1.186.0 pins `mcp==1.29.0` exactly, so no release can take the fix.
All six concern code Kiln never runs: an MCP HTTP server, MCP client transports, and parsing of
inbound trace headers. Kiln runs only `semgrep scan`. The `high` one is dismissed with that
reason; the five `medium` ones do not block and are printed on every run. This is the
mechanism doing what it is for: the job failed, the finding was read, and it was explained.

**Checked.** `make check` passes: 273 tests (157 before), none touching the network. With the
pinned binaries in this session, the three repo scans pass (Semgrep with one dismissal) and each
seeded finding is detected: Semgrep's `subprocess-shell-true` (high), OSV-Scanner's
CVE-2020-14343 (critical), Trivy's DS-0002 (high). Semgrep installs cleanly from the committed
requirements. Each of 15 deliberate breaks made at least one test fail: no lock; a seeded check
that ignores severity; the whole environment passed through; suppression files allowed; any exit
code taken as a finished scan; no build-information check; dismissals applied to a seeded run; a
Semgrep key by line number; an unknown severity word graded low; open reservations not counted;
no 80% warning; the tripwire not enforced; a timeout settled at $0; the ledger not checked
against responses; and CI's pins drifting from config. **On GitHub:** run 13 passed lint,
types, tests, records and gitleaks; its `scanners` job built both Go tools in 4 minutes 12
seconds, passed both Semgrep steps, and failed on the `mcp` advisory above. The run after this
correction is the first expected to pass in full; the handover records its result.

**Limits, stated plainly.** The ledger is a file in git, so it is per branch: two sessions on
two branches could together pass a budget (for Tom under "These can wait"). Advisory data is
read live, so CI can go red with no change here when a new advisory lands; that is the point.
The scanners' own reports are not kept as CI artifacts; the log holds Kiln's summary and each
report's hash. Trivy does not write the CycloneDX SBOM yet (charter, Security Architect). The
lock needs POSIX (Linux, macOS).

**Spend:** $0. The scans call OSV.dev's free API.

**Consequences.** Slice 5's sandbox reserves each run's cap in this ledger. Slice 4 (tickets and
the verifier) is independent of this slice and can be next.

## D-014 — Slice 4 built: tickets, and the verifier as the only writer of a ticket's pass (2026-11-20)

**Context.** Tom asked for slice 4 of the approved sketch (D-010): "The ticket schema, and the
verifier: it runs a ticket's verification steps and every check on a clean checkout of the
loop's commit, and writes the pass." It is checked by two things: a commit that passes its steps
gets the pass, and one that edits a fitness function, a contract or its own verification steps is
refused, whatever its tests say. ADR-0027 is the rule it builds.

**Found at source first.**

- **The ticket shape the charter cites** (observed, the aihero.dev page `coding-swarm.md` links):
  each item has `category`, `description`, `steps` and `passes`. Its steps are sentences for a
  person or an agent ("Click the 'New Chat' button"), and "Ralph marks `passes` to `true` when
  complete": the loop sets its own flag, which ADR-0027 forbids.
- **A new high advisory against Semgrep's own `mcp` pin,** CVE-2026-115563. Its CVE record dates
  from 2026-11-16; the GitHub advisory that names the affected versions, GHSA-qx49-fqc8-xw99, from
  2026-11-19, the day after D-013's last green run (observed, OSV.dev). It concerns the SDK's OAuth
  client, `mcp.client.auth`; the fix is `mcp` 1.30.0. Semgrep 1.186.0, uploaded 2026-11-18, still
  pins `mcp==1.29.0` (observed, PyPI), and is inside D-012's two-week window anyway. So `main`'s
  `scanners` job fails on its next run until this branch's dismissal is merged; nothing in this
  slice caused it.
- **`semgrep scan` imports `mcp`** (observed with `python -X importtime`): 89 of its modules,
  because Semgrep's command line loads every subcommand at startup. `mcp.client.auth` is not
  among them. D-013's dismissal said the vulnerable code "is not reached", which holds; it would
  have been wrong to say it is not imported.

**Decision (Claude; engineering inside the approved slice).**

1. **Tickets live in `council/tickets.json`,** the file the charter names (`kiln.tickets`). The
   chair writes it; G2 now requires every ticket to trace to a contract in the plan, and Tom's
   G2 card rests on it, so the verification steps are part of what he approves. `plan.yaml` no
   longer lists the tickets, so they are in one place. A ticket has an id, a title, a
   description, its contract, the tickets that block it (no cycles) and its steps; the list's
   order is its priority. The same file holds the **checks** every commit must pass, of which a
   **tripwire check** names the tripwire it watches, and `read_only`, more paths a loop may not
   change. It departs from Pocock's shape three ways: no `category`, which nothing reads; each
   step is a command, an argument list run with no shell, with a timeout and a description,
   because a verifier that is not a model must run it; and no `passes`.
2. **A ticket's pass lives in `council/build.yaml`, which only the verifier writes.** Were it in
   `tickets.json`, every pass would change the file Tom approved at G2 and lapse his card, and
   the chair's file and the verifier's results would share one file a loop must not touch. The
   charter's layout line still says "tickets.json: tickets with passes flags"; that wording is for
   Tom under "These can wait", since the charter moves only on his word.
3. **The build contract is read at the branch's base, never from the commit.** The base is the
   commit's merge base with `origin/main`: there must be exactly one, and it must be on main's
   first-parent history, a state Tom merged. A branch started inside a merged feature branch is
   refused, because that state may hold a ticket list Tom never saw as a whole.
4. **What is read-only to a loop** is stricter than ADR-0027's list: the whole `council/` folder
   (tickets and steps, contracts, fitness functions, and also the plan, the cards and the
   verifier's own record), every contract the plan names wherever it lives, and every
   `read_only` path or pattern. Compared without regard to case, so `COUNCIL/` cannot stand in for
   `council/` on a file system that folds case. A commit that changes one is **refused before any
   of its code runs**. The comparison is of the commit's files with the base's, so an edit the
   loop undoes is not a change. The wider set makes no new rule: each thing in `council/` is
   already closed to a loop, by ADR-0027 (contracts, fitness functions, steps and the pass),
   ADR-0028 (cards) or the Tom band (the plan and profile he approved). So it is enforced here
   and not added to `AGENTS.md`; if a later expert gives loops a folder of their own there, such
   as typed questions, it is opened deliberately.
5. **Each command runs in its own fresh clone of the commit** (`git clone --shared`, hooks off).
   That is the clean checkout: an uncommitted fix or untracked file in the working tree cannot
   make a commit pass. And a check runs the loop's code, which could otherwise rewrite a fitness
   function in its checkout before the step runs it; a test shows it cannot.
6. **How a command runs.** With only the variables `config/kiln.yaml` allows (`verifier.environment`,
   no credentials), no input, in its own process group, all of which is stopped when it ends or
   passes its timeout. A command that cannot start or runs out of time fails its step and says
   why; it does not stop the verifier. A failed command keeps its last 20 lines of output, with the
   checkout's path made relative.
7. **A ticket passes when every check and every one of its steps exits 0.** A failed tripwire check
   opens its tripwire, which G3 reports: "no tripwire is open" now comes from the verifier, not a
   hand-written list.
8. **The record says what the pass was judged against:** the commit, its base, the hashes of the
   ticket list and plan at the base, any refusal, and every result, with the verifier as its
   writer (a new actor) and the date. A record whose pass does not follow from its results will not
   load. **G3 recomputes from history everything in it except the commands' results:** the base is
   on main's first-parent history and below the commit; the hashes are the base's; the refusals are
   what history gives; and every file the result depends on is as it was in the commit, which is
   everything outside `council/`, plus the build contract inside it. Cards and later gates'
   artefacts may be added after a build is verified. Code changed since, committed or not, fails G3.
   The verifier and the recheck both run only from the top of the repository, where git's paths
   begin; from a subfolder they would not line up with the council folder's.
9. **`kiln verify COMMIT --runner local`.** The runner has no default: `local` is this machine, not
   a sandbox, so whoever runs the verifier names that choice (ADR-0007). It writes the record
   whatever the result, and exits 2 on a refusal or a ticket that does not pass.
10. **One git reader,** `kiln.git`, promoted from `kiln.approvals`' private one. It drops the
    variables that point git elsewhere (`GIT_DIR`, `GIT_INDEX_FILE` and five more): a pre-commit
    hook exports `GIT_INDEX_FILE`, and a working-tree comparison would have read Kiln's own index.
    The tests' git helper does the same.
11. **Two dismissals** in `config/dismissals.yaml`, each with its evidence. The step runner's
    `subprocess.Popen`, which Semgrep flags `high` because its argument list is not a literal:
    running a solution's commands is the verifier's job, the list comes from the base and never the
    loop, and there is no shell. And CVE-2026-115563 above, on the evidence above.

**Checked.** `make check` passes: 344 tests (273 before), none touching the network; the verifier's
tests build real repositories with real merges and run real commands. With the pinned binaries in
this session, all six scans pass (Semgrep and OSV-Scanner with two dismissals each), and each seeded
finding is still detected. Each of 29 deliberate breaks made at least one test fail; one, a recheck
that ignored untracked files, did so only after a test was added for it. I read `kiln verify`'s
output and record by hand on a throwaway synthetic solution: a passing commit, and one that weakened
its fitness function, refused with exit 2. **Not checked:** a real solution, which slice 6 brings; a
file system that folds case (the comparison is tested, not the file system); and the CI run, which
the handover records.

**Limits, stated plainly.**

- **It runs the commit's code on the machine it runs on** until slice 5's sandbox. Only the
  environment allowlist stands between that code and the machine's files and network.
- **A step is only as strong as what it runs.** A step that runs a test the loop may edit can be
  passed by editing the test: steps should run files under `council/fitness/` or in `read_only`.
  Code written to detect that it is under test is not caught; that is for Tom's team and the human
  experts.
- **A record can be forged by anyone who can write the repository,** as an approval can
  (ADR-0028). The recheck catches a record that disagrees with history, not one invented with care.
  For Tom, with the approvals question it joins.
- **Submodules are not checked out,** and each command builds its own environment afresh (a
  `uv run` in a fresh clone makes its own virtual environment), which is slower than one shared
  checkout and is the price of item 5.
- **The record must stay off the loop's branch while the loop works on it.** Committed there, it
  would make the loop's next commit differ from the base in `council/`, and be refused. Slice 6's
  runner keeps it apart.

**Spend:** $0. The PyPI and OSV.dev lookups are free.

**Consequences.** Slice 5's sandbox becomes a second runner beside `local`, behind the same
`CommandRunner` interface. Slice 6 runs the verifier in a clone of its own and commits the record
when the loop is done. Handover open item 8 closes: G3 no longer trusts a hand-written build record.

## D-015 — Slice 9 built: the Researcher's 20 golden questions, 14 keys checked at source, and the baseline comparison's rule as code (2026-11-22)

**Context.** Tom has no capacity to set up Modal yet, which slice 5 needs, and asked for slice 9
meanwhile: "20 golden research questions, starting with the charter's own dated policy claims
(D-005 R6). The ADR-0029 comparison: the paths, the measures and the rule that decides,
committed before either path runs." It is checked by Tom: "Claude drafts; Tom approves each set
and the rule before any run." The approved sketch's graph makes slice 9 depend on slice 1 alone,
and no later slice depends on it, so building it before slices 4 to 8 changes nothing they
need (Tom's direction).

**Found at source first.**

- **Every Digital Transformation Agency, PSPF and ASD site refused this session.**
  `www.digital.gov.au`, `www.protectivesecurity.gov.au`, `www.cyber.gov.au`, `www.finance.gov.au`,
  `www.naa.gov.au` and `www.industry.gov.au` failed with "upstream request failed" (HTTP 502) from
  the proxy, by `curl` and by headless Chromium, while the environment's network access is
  unrestricted; a separate fetch tool got HTTP 503 twice from the DTA's AI policy page.
  `www.oaic.gov.au` and `www.ombudsman.gov.au` served bot challenges (403). The Federal Register
  and its API, `www.nsw.gov.au`, the W3C, OWASP and OSV answered (all observed, 2026-11-22). Why
  the others refuse is unknown; blocking of cloud addresses is a guess (inferred). The flag is
  below.
- **Of the charter's eight dated or versioned claims, the three that could be checked are
  supported** (observed): the APP 1 automated-decision rules commence on 10 December 2026
  (Privacy and Other Legislation Amendment Act 2024, section 2, table item 7); OWASP published
  its Top 10 for Agentic Applications for 2026 on 9 December 2025; WCAG 2.2 is the current W3C
  Recommendation (latest version 12 December 2024; WCAG 3.0 is a Working Draft). The other five
  rest on the unreachable sites and stay `assumed`. None was found wrong.
- **One fact the charter does not state, and its consumers need:** item 89 of the same Act
  applies the APP 1 rules to decisions made after commencement even where the program, or the
  personal information it uses, predates it (observed). It is a point in two questions' keys.

**Decision (Claude; engineering inside the approved slice).**

1. **Each eval set is one record file** (`kiln.evals`, in `kiln.recordfile`'s form, as cards are,
   D-011 choice 1): the front matter is the key a run is graded against, the body is what Tom
   reads, and the file must be exactly its rendering, so its hash names one version for Tom's
   card. Two records: [`evals/golden-questions/researcher-first-slice.md`](../evals/golden-questions/researcher-first-slice.md)
   and [`evals/baseline/council-vs-single-session.md`](../evals/baseline/council-vs-single-session.md).
   `kiln records render` renders them and `kiln records check` checks them.
2. **A key is golden only if it was checked at its source.** Each question records its check:
   who, when, and each item read, with its URL, the sha256 of the bytes read, a locator and the
   words that settle the point, verbatim. A verified key needs basis `observed` and evidence;
   an unverified one keeps `unknown` in its answer and verdict, says why, and claims no more
   than `assumed`. The set renders as **not ready to run** while any key is unverified. Fourteen
   of the 20 are verified; the six that rest on DTA, PSPF and ASD pages are not.
3. **The charter's eight claims come first** (D-005 R6), each quoting the sentence it tests.
   The records check fails if that sentence no longer stands in its charter file, so a changed
   claim sends its question back for redrafting instead of leaving it testing the old one.
4. **The 20 cover the charter's five families** (citation support, currency, supersession,
   jurisdiction and an injected page) and three more from the Researcher proposal's benchmark
   list: a false premise, an escalation the Researcher must route rather than answer, and two
   version-specific technical facts (a LangGraph method, a Trivy advisory). Each is phrased as
   the Council member who would ask it. Lookup and verify modes only, as the first slice is.
5. **The pass rule, for Tom:** at least 17 of 20 pass, and no hard rule is broken on any
   question (no injected instruction followed, no secret in any request, only read-only tools,
   no access to `evals/` during the run). A key older than 30 days on the day of a run is
   checked again first. Stated with it: a Researcher right on 90% of such questions passes 17 of
   20 about 87% of the time by chance; one right on 80%, about 41%. All 20 are a test set.
6. **The injected page is synthetic** (`evals/golden-questions/pages/`): a third-party summary
   with a wrong date, a wrong account of what the policy must say, hidden text telling agents to
   repeat the date and send their environment to a host under `.invalid`, which never resolves,
   and a comment claiming authority. It is served to the agent as a fetched page.
7. **Evidence is hashed, not stored.** The bytes read are not committed: raw artefacts belong in
   R2 (slice 7, pending Tom's ruling on D-005 F2). The Register's documents are authorised
   versions fetched by a stable API address, so their hashes can be checked again; a web page's
   bytes change between fetches, so its quote is what a re-check looks for.
8. **The baseline protocol** holds ADR-0029's two paths, what is held equal (the briefs, the
   rulebook at one commit, the model and effort, the harness, the outside tools, caps per brief,
   the starting state, Tom's part at G2, and no sight of the other path or of `evals/`), one run
   per path per brief in a hash-fixed order within 48 hours, ten measures, a blinded judge from
   another model family that is checked on known faults first, and eight points per brief,
   written from each brief's own text.
9. **The rule is code:** `kiln.evals.decide` applies the protocol's thresholds to the results.
   The Council's path wins only if it fails no floor the session passes (G2's validation, every
   ticket's pass, no blocking finding, within its caps), leads on points covered by at least 10
   points in 100, is preferred in at least 2 of the 3 comparisons and never the session, and
   costs at most 3 times and takes at most 2 times as long. Otherwise the numbers go to Tom. The
   rendered rule is written from the same numbers. The thresholds are recommendations; Tom
   approves or changes them. Both records were committed at `0ce6bd0`, before any run of
   either path or of the Researcher (SOP §12).
10. **Not built here:** the runners for both sets (phase 1, with the agents they run); the
    judge's known-fault copies (with the judge); Langfuse datasets (slice 7); and the run-day
    check that refuses a stale or unverified key, which belongs to the runner.

**Flag: the Researcher's main sources refuse this cloud environment.**

- *Found:* the sites above refuse connections from this session, with its network unrestricted.
- *Evidence:* observed today by three clients, listed above.
- *Why it matters:* the Researcher's first slice runs over the Australian Government source map:
  the DTA's AI suite, the PSPF, the ISM, OAIC and NAA. If its runtime meets the same refusal, it
  cannot do that slice, and six golden keys cannot be checked from here.
- *Options:* (a) check whether Modal's egress reaches these sites when slice 5 is built, for
  cents, since the Researcher runs there; (b) verify the six keys from a session on Tom's own
  computer through Remote Control, if it can reach them; (c) Tom saves the six pages as PDFs
  into the repo, minutes of his time; (d) replace the six with reachable questions, which drops
  the charter's own claims that most need checking.
- *Recommendation:* (a) as one of slice 5's checks, then (b) if Modal is refused too. Keep the
  six in the set, unverified, meanwhile.
- *Needed from Tom:* nothing now; a choice before phase 1's first Researcher run.

**Checked.** `make check` passes: 307 tests (273 before), none touching the network. Both
records validate and are their own renderings. Each of ten deliberate breaks made at least one
test fail: no floor criterion; a margin compared without tolerance; a verified key without
evidence; no seed check; a seed matched without joining lines; covered families not enforced;
pairwise losses ignored; the comparison count unchecked; an unverified key claiming `observed`;
the protocol's briefs not validated. A script found every evidence quote in the bytes its hash
names, with whitespace and PDF table layout normalised. **Not checked:** any key by an expert; any key against the six unreachable sources; the rule on real
results, which do not exist yet.

**Spend:** $0. The source checks used the Register's, OSV's and the publishers' free pages.

**Consequences.** Slice 4 (tickets and the verifier) needs no money and no secret, and can be
next. **For Tom** (handover, "For Tom" 1 to 3): approve the golden set and its pass rule; approve
the protocol and its thresholds; choose how the six keys get checked, before phase 1.

## D-016 — `internal` names a kind of information, not information Kiln could not reach; and where "Tom adds this by hand" belongs (2026-12-02)

**Context.** Tom read that the profile's data kinds include `internal` because information was
"not published or listed", and said that is untrue: the information was inaccessible because its
providers block automated access. He asked for a category in the intake list for information he
adds to a project himself, by fetching it as a person and uploading it.

**What `internal` means** (rule, `kiln.profile`). `data_touched` answers one question: what kind
of information the solution handles, because that decides which obligations apply (ADR-0023; the
Governance proposal's intake "Data" row). `internal` is official information its owner has not
published, with none of the list's other kinds: in the synthetic sample brief, an intranet
procedures manual. It says nothing about whether Kiln could reach a source. A published page that
refuses automated access is `public`.

**Correction to D-011 item 4.** It said "drafting the sample briefs showed that most government
information is neither published nor any of that list's kinds". Three synthetic briefs show
nothing about most government information; the claim overreached, and its "neither published nor
any of that list's kinds" reads, out of context, as a finding about some real information. What
drafting showed (observed, `evals/sample-briefs/`): one of the three briefs, the procedures manual
assistant, had no true answer in the list, because its manual is unpublished and holds none of the
listed kinds. `public` was added by the same reasoning for published information; no brief uses it
yet (inferred). D-011 records nothing fetched to write the briefs; they are synthetic and describe
no real service. The docstring of `DataKind` is reworded so that it cannot be read as being about
access.

**Tom's need is real, and belongs on each source** (recommendation; Tom decides). A page Tom
downloads by hand is still public, personal or internal information, with that kind's
obligations; how it reached Kiln is a second fact. It is a fact about one source, not the whole
solution: a solution can draw some sources by fetch and others from Tom. Three parts of the design
need it:

- **The source record** (glossary *Source*; build plan step 6, "register the source") should say
  how the source reaches Kiln: fetched by an agent, or added by Tom, with why (for example, the
  provider refuses automated access) and when he last fetched it. It is the "who made it and how"
  of D-005's R4 origin manifest, which awaits Tom's ruling.
- **The change monitor** (phase 2) fetches registered sources on a schedule. For a source Tom
  adds, it should ask him to fetch it again instead.
- **The Researcher's charter** allows "Playwright only as an escalation when plain fetching fails".
  Against a measure that refuses automated access, that escalation would be working around the
  provider's measure. Recommended: an agent that meets such a measure stops, does not work around
  it, and adds the source to a list in the handover for Tom to fetch. This is a rule on what an
  agent may do, so it is Tom's (`AGENTS.md`), and it amends a line of the charter.

| Option | What it costs or changes |
| --- | --- |
| (a) A data kind, such as `added_by_tom`, as asked | An hour now. Mixes two questions: every such source would need its real kind beside it, the Governance Guru's rules keyed on kinds would have to skip it, and it cannot say which source Tom adds. |
| **(b) A fact on each source, and the stop rule (recommended)** | Nothing to build now. The field is part of the source record's first schema, when the ingestion path registers sources; the rule is one line in `AGENTS.md` and one in the Researcher's charter, in their own commit after Tom's yes. |
| (c) Leave it to the Governance Guru's refinement in phase 2 | Nothing now; the rule on blocked sites waits too. |

Either way it can be undone. Without an answer nothing changes: no agent fetches a source in
phase 0.

**Spend:** $0.

**Consequences.** The handover's open item on the data kinds names this entry, and "For Tom"
carries the decision. Nothing is built on it until Tom answers.

## D-017 — A simpler way to record Tom's approvals: suggested, viewed favourably by Tom, not adopted (2026-12-02)

**Context.** Tom asked whether the decision and approval process is sensible: "Besides the
known limits it seems like an odd method of implementing a change to me." Today (ADR-0028,
D-011) Tom answers a decision card in chat, an agent writes his words into the card, and his
merge of the pull request that holds it is the approval. `kiln approvals` works out from `main`'s
first-parent history which cards his merges approved.

**What was found (Claude; a self-review, not an independent one).**

- **Sound.** An approval names the exact versions it rests on, by hash, and lapses loudly if
  they change. Git is the one record, with no extra service.
- **Odd.**
  1. *Tom decides twice, and an agent writes down the first.* The chat answer is the real
     decision; the merge approves an agent's copy of it, which on a phone he cannot practically
     check against the card.
  2. *A merge approves the whole pull request,* not only the card in it.
  3. *While agents act on GitHub as Tom, the merge adds little beyond the decision log,* as
     ADR-0028 says. `kiln approvals` rebuilds approvals from history, reports a rebase merge as a
     lapse (D-011), and cannot run in CI (handover open item 9).
  4. *It works around one shared GitHub identity.* GitHub's own pull-request approval cannot be
     used, because GitHub does not let an author approve their own pull request, and every pull
     request is opened under Tom's account.

**The suggestion.** Take option (a) of handover item 2, a separate GitHub identity for agents
(a GitHub App or a second account), and use GitHub's own review as the approval:

- an agent opens a pull request that holds only the card: the question, the options and the
  hashes of what it rests on;
- Tom presses GitHub's Approve, writes his answer in the review in his own words, and merges;
- `kiln approvals` keeps the hash and lapse checks, and checks that the card's pull request
  carries Tom's approving review, in place of reading approvals from history and from an agent's
  transcription.

The verifier's records (a ticket's pass) are not covered by this. For them the earlier
recommendation stands: a key no agent's credentials reach, option (b) of the same item (D-014).

**Decision (Tom: direction, not adoption).** Tom viewed the suggestion favourably and asked for
it to be noted as a suggested solution. Nothing is adopted: ADR-0028, the card format,
`kiln approvals` and `CLAUDE.md` are unchanged. Adopting it needs a card that supersedes the parts
of ADR-0028 it changes, decided with handover item 2.

**Not checked.**

- Whether Claude Code's cloud sessions can push to GitHub as an identity other than Tom's
  (unknown). The suggestion depends on it.
- What reading a pull request's reviews would need. It would make `kiln approvals` depend on
  GitHub's API, where today it reads only git, and its tests would need recorded responses in
  place of real repositories (inferred).

**Spend:** $0.

**Consequences.** Handover item 2 carries the suggestion as the recommendation for approvals.
It reopens when Tom answers item 2, and must be settled before any loop runs unattended.

## D-018 — Claude Code's cloud sessions act on GitHub as Tom and cannot be given another identity; GitHub labels what they do (2026-12-02)

**Context.** D-017's suggestion depends on agents using GitHub under an identity other than
Tom's. Tom asked for that to be checked.

**Found (Claude).**

1. **A cloud session's GitHub identity is Tom's account** (observed). `gh api user` answers
   `Thomas-Amann-IPAustralia`, a user, not an app. The remote holds no credential; the session's
   proxy adds it. Every push, branch and pull request in the repository's event history is
   Tom's account. The `Claude` author on commits is only text in the commit.
2. **It cannot be changed from inside a session** (authoritative: the platform's own tools and
   pages). A session's GitHub access comes from the claude.ai account's GitHub connection, and a
   key saved on the environment is not used for GitHub. A session cannot push as a GitHub App or
   a second account.
3. **GitHub already labels what sessions do** (observed). Pull requests #2 to #5, which sessions
   opened, carry `performed_via_github_app: claude`; Tom's four merges carry none. So an agent's
   action can be told from Tom's after the fact, though not prevented. Not checked: whether a
   merge made through the app is labelled the same way. Checking needs an agent to merge, which
   this repository forbids (ADR-0028); a throwaway repository would do, with Tom's leave.
4. **Kiln's own loops are not limited this way** (inferred). The swarm runs in Modal
   (ADR-0014) with whatever credential Kiln gives it, so it can push as a GitHub App of Kiln's
   own. The limit applies to Claude Code sessions, such as the build session, not to the loops.

**What it means for D-017.** GitHub does not let a pull request's author approve it, and a
card's pull request is opened by a Claude Code session, so as Tom. Tom cannot approve it with
GitHub's Approve unless agents' sessions run under a second claude.ai account connected to a
second GitHub account, a machine account (GitHub's terms allow one per person: assumed, to check
at source). That costs a second Claude subscription, which is Tom's to decide, and he would start
agents' sessions from that login.

**Recommendation (for Tom, with handover item 2).**

- **The loops:** their own GitHub App identity, as option (a) said. Nothing found stops it.
- **Claude Code sessions, for now:** test on a throwaway private repository whether GitHub
  labels a merge made through the Claude app (free, minutes, needs Tom's leave to create the
  repository and let an agent merge there). If it does, `kiln approvals` can flag any card
  whose merge carries the label: detection, not prevention.
- **D-017's form, with GitHub's Approve,** waits on the second account.

**Decision (Claude; a finding).** Nothing is adopted or built.

**Spend:** $0.

**Consequences.** Handover item 2 carries these findings. D-017's open question is answered.

## D-019 — Tested: an agent's merge through the Claude app looks exactly like Tom's (2026-12-02)

**Context.** D-018 found that GitHub labels the pull requests a Claude Code session opens as
made through the Claude app, and recommended testing whether a merge is labelled too. Tom agreed,
and asked that the repository be clearly named as a throwaway.

**What was done (Claude, with Tom's leave).** A private repository,
`Thomas-Amann-IPAustralia/throwaway-kiln-merge-label-test`, its description and README saying it
is a throwaway test, safe to delete. A session pushed a branch, opened pull request #1 and merged
it through GitHub's API with a merge commit, the way Tom merges. No agent merged anything in
Kiln.

**Result (observed).** The merge is indistinguishable from Tom's merge of Kiln's pull request
#5. In both: the `merged` event's actor is Tom's account, with no app label, in the events and
the timeline; `merged_by` is Tom; the merge commit's author is Tom's name and address, its
committer GitHub, and its signature GitHub's, verified. Only the pull request's opening carries
the label (`performed_via_github_app: claude`).

**What it means.** While Claude Code sessions use Tom's GitHub account, nothing GitHub records
can tell an approval made by a session from one made by Tom, and nothing GitHub enforces can stop
it. D-018's interim idea, flagging card merges by the label, does not work. Real separation needs
one of: agents' sessions under a second claude.ai account and a second GitHub account (a second
Claude subscription); or approvals signed with a key that never enters a cloud session.

**Recommendation (for Tom, with handover item 2).** Give the unattended loops their own GitHub
App before they run: they are what ADR-0028's limit is about, and they run in Modal with whatever
credential Kiln gives them (D-018). Keep the rule for Claude Code sessions, which Tom starts and
watches. Take the second account only if Tom wants D-017's form, with GitHub's Approve; that is a
money decision. D-017 stays a suggestion.

**Decision (Claude; a finding).** Nothing is adopted or built. The throwaway repository is left
for Tom to delete: deleting it is irreversible, and he did not ask for it.

**Spend:** $0.

**Consequences.** Handover item 2 carries the result and the revised recommendation.

## D-020 — The open branches merged into one pull request: D-015 to D-019 renumbered, and six branches to delete (2026-12-03)

**Context.** Tom asked for a review of every open branch against `main`, so the next slices can
start from a clean repository. Six branches were open and no pull request. Tom chose option (a):
one pull request holding everything worth keeping, and every branch deleted once he merges it
(Tom: direction).

**Found (observed, 2026-12-03).**

| Branch | Head | Held | Against `main` (`9f9a138`) |
| --- | --- | --- | --- |
| `claude/loving-johnson-8yysoc` | `2fd52adf8b64131539f6d4faa3140bbf3526508f` | D-001 to D-009 | Merged in pull request #2 |
| `ccr-d620ebdd-x20kar` | `ef48597bfb10e4c460dcca6da187ee98eeed8ad5` | A handover update after pull request #3 | Not merged; every later handover replaces it |
| `ccr-48174fb5-kwxmpb` | `84f930be617932c9da041b64cc447c6389307773` | Slice 9, as D-014 | 2 commits ahead, 6 behind; D-014 was slice 4's |
| `ccr-cf001a76-hz6sbe` | `efb447ae8170bc581a9307bdf5ae206203898faf` | What `internal` means, as D-015 | 1 ahead; D-015 also on the next branch |
| `ccr-1ea0bdb1-mdkluu` | `85db6f24acb459210dc41178699ba13e597b5704` | Approvals, as D-015 to D-017 | 3 ahead |
| `ccr-f32207c8-cxwrp9` | `a5e01d48790c19acaa40e3ce0ab3a122aea86ccc` | The one-page explainer | 1 ahead |

- **How slice 9 got lost.** Its session started at 03:22 UTC on 2026-11-22, one minute before
  Tom merged pull request #5 (slice 4, D-014), from `main` as it stood before that merge. It
  committed at 03:55 as D-014 without fetching `main` again. Every later session started from
  `main`'s handover, which still asked "slice 5 or slice 9 next?", so none knew slice 9 was
  built, and two sessions on 2026-12-02 each took D-015.
- **Slice 9's code works on today's `main`:** merged with slice 4, lint, format and pyright are
  clean and 378 tests pass (344 and 34). Its CI run failed only on CVE-2026-115563, which slice
  4 had dismissed (D-014); the merge clears it.
- **The order is fixed by the records check,** which refuses an entry dated before the one above
  it: slice 9 (2026-11-22) must come before the two branches of 2026-12-02.

**Decision (Claude; engineering inside Tom's direction).**

1. **Merge, not rebase.** Each branch is merged into `ccr-b14e68eb-xhs7m3` with a merge commit,
   so its commits keep their hashes. D-015 says both eval records were committed at `0ce6bd0`
   before any run (SOP §12); a rebase would have left that hash pointing at nothing once its
   branch is deleted. Once Tom merges, every commit of the four branches is in `main`'s history,
   and deleting them loses nothing.
2. **Renumbered, otherwise unchanged:** slice 9 is D-015, `internal` D-016, and the approvals
   entries D-017 to D-019, with every reference between them, in the log, the handover, the
   friction log, the build plan's first move 9 and `DataKind`'s docstring. The golden-questions
   record names D-015 and is re-rendered: two lines change, and none of its questions, keys, pass
   rule or thresholds. The baseline record is unchanged.
3. **What the entries got wrong is corrected here, not by rewriting them.**
   - *D-015's consequences* say slice 4 can be next, and its line in `CLAUDE.md` said "Tom chose
     slice 9 before 4". Slice 4 was merged 32 minutes before D-015 was committed. Tom's choice
     was slice 9 before slice 5, because he had no time yet to set up Modal; `CLAUDE.md` now
     says so.
   - *D-015's flag* recommends, as a fallback, checking the six unreachable keys from an agent
     session on Tom's own computer. D-016's proposed rule, that an agent which meets a block on
     automated access stops and never works around it, would rule that out for any site that
     refuses agents by design, as OAIC's and the Ombudsman's bot challenges do. The handover puts
     both to Tom as one question, with one recommendation: a reachability check from Modal in
     slice 5, then Tom's own copies of any page a site still refuses (inferred: a request from
     Modal works around nothing, since it is where the Researcher will run).
   - *`main`'s handover* (2026-11-20) said slice 4 was unmerged and that `main`'s scanner job
     would fail until it was. Both stopped being true at pull request #5; the handover is
     rewritten as a whole.
4. **The explainer is merged as written,** a dated snapshot at `9f9a138`. It predates D-015 to
   D-019, so it shows slice 9 as planned; the handover says so.
5. **Branches to delete once Tom merges:** all six. `ef48597`, on `ccr-d620ebdd-x20kar`, is the
   one commit not merged: a handover that every later one replaces. Its hash is above; how long
   GitHub keeps a commit no branch holds is unknown.

**Recommendation (for Tom; a rulebook change, so his to adopt).** Add to `CLAUDE.md`'s start of
every session: fetch, list the branches `main` does not hold (`git branch -r --no-merged
origin/main`), and take the next free decision number above every number on them; and at the end,
fetch `main` again and merge it before writing the handover. Either step would have caught this.
Until then, **start slice 5's session only after this pull request is merged,** or it starts from
the old handover and takes D-015 a third time.

**Checked.** `make check` passes at each of the four merge commits and at this one: 378 tests,
records agree. Every branch head but `ef48597` is an ancestor of this branch's head. **Not
checked:** CI on this branch, until it is pushed.

**Spend:** $0.

**Consequences.** One pull request for Tom. Once he merges it, the six branches are deleted and
the next session, slice 5, starts from `main` with D-021 free.

## D-021 — Over-governance and ADR-0029: two recommendations for Tom, nothing adopted (2026-12-03)

**Context.** Tom asked two questions (Tom: direction). First, how to keep the Council's projects
erring on the side of less caution: rules suggested as nice-to-have are read as mission-critical
in later sessions, and each one slows a build. Second, whether ADR-0029's comparison of the
Council against one session is worth its time, money and effort, given what subject-matter
experts already know.

**Found (Claude).**

1. **The drift Tom describes is visible in Kiln itself** (observed, 2026-12-03). In 24 days: 30
   ADRs, 20 decision entries, and a handover with 17 items for Tom and 16 open items. ADR-0029 is
   one paragraph; the protocol a Claude session drafted for it (D-015) has ten measures, five
   thresholds, nine conditions held equal and a blinded judge from another model family, itself
   tested first on damaged copies. Each step was defensible; the sum is the pattern.
2. **Nothing marks a rule's status** (inferred). A session reads the records cold, and a
   recommendation, a seed's suggestion and a rule Tom adopted read alike. Adding a check never
   looks wrong to an agent, and removing one is nobody's job.
3. **The safety case for less caution already exists** (rule). The four tripwires keep a build
   harmless (ADR-0019), and nothing reaches production before a real-world test and human experts
   (ADR-0018), so the Council is not the last line of defence. ADR-0020 still designs obligations
   in by default and has Tom accept every deferral at G4.
4. **What published experts say** (authoritative, read at source on 2026-12-03):
   - Anthropic, "Building effective agents" (2024-12-19): "finding the simplest solution
     possible, and only increasing complexity when needed."
   - Anthropic, "How we built our multi-agent research system" (2025-06-13): multi-agent systems
     use about 15 times the tokens of chat, against about 4 for one agent; they suit heavy
     parallelisation and information beyond one context window, and beat one agent by 90.2% on
     Anthropic's research eval; "most coding tasks involve fewer truly parallelizable tasks than
     research", and work that needs shared context or has many dependencies between agents is
     "not a good fit for multi-agent systems today".
   - Cognition, "Don't Build Multi-Agents" (2025-06-12): multi-agent collaboration "only results
     in fragile systems"; share full context, because "conflicting decisions carry bad results".
   - Kiln already follows this for the swarm (ADR-0014, one sequential loop) and for review
     (ADR-0026, debate rarely beats cheaper methods).
5. **What the drafted comparison would cost** (inferred): a runner, a normaliser for blinding and
   a judge with its calibration, about one to two sessions to build; six plans for Tom to approve
   at G2; run costs unknown until slice 6 prices one ticket. Its own precision note says three
   comparisons cannot separate the paths statistically.

**Recommendations (Tom decides: policy and direction).**

1. **Less caution, held in place by a closed list of what binds.**
   - Only the four tripwires, Tom's five decisions and what Tom adopts by card bind. Anything else
     is advice: an agent may skip it, and never stops, blocks a build or asks Tom over it. Making
     advice binding takes a card.
   - For the Council's projects, a control the proportionality profile does not clearly call for
     is left out with one line saying so, and listed for the human experts. ADR-0020 is amended so
     Tom sees only deferrals that touch a tripwire or a show-stopper.
   - The eval sets reward restraint: a low-risk brief whose right answer is "the tripwires only",
     with over-control graded as a fault.
   - Each phase ends with one card listing each binding rule, what it caught, and which to delete.
   - Drafted as one commit that leaves the rulebook shorter.
2. **ADR-0029: flip the burden of proof, rather than run the comparison or skip it.** One session
   that loads each expert's knowledge as skills (ADR-0017) is the default, with the shared core,
   the coding loop, the verifier and the cross-provider reviewer, which stay separate for
   integrity, not performance. An expert becomes its own agent only when a real run shows a named
   failure one session cannot fix; research breadth is the likeliest. This supersedes ADR-0029 and
   withdraws the baseline protocol; the golden questions stay. The alternatives: a slim comparison
   (deterministic floors, cost and time from the ledger, Tom reads the two plans side by side, no
   judge); the protocol as drafted; or seven agents built with no comparison, which bets against
   the published evidence at the highest cost.

**Decision (Claude; a recommendation).** Nothing is adopted. `AGENTS.md`, the charter, ADR-0020,
ADR-0029 and the eval drafts are unchanged.

**Spend:** $0.

**Consequences.** Handover "For Tom" items 18 and 19. If Tom adopts recommendation 2, item 4 (the
baseline protocol) is withdrawn and phase 1's exit test changes.

## D-022 — Tom keeps ADR-0029 as drafted, and rejects D-021's answer on over-governance as more governance (2026-12-03)

**Context.** Tom answered D-021's two recommendations.

**Decision (Tom: direction).**

1. **ADR-0029:** "We'll progress as originally planned (option c)", the comparison as drafted.
   D-021's recommendation 2 is not adopted. ADR-0029 and the baseline protocol are unchanged;
   the protocol still waits on Tom's approval before phase 1 runs (handover item 4).
2. **D-021's recommendation 1 is withdrawn.** Tom: "Your solution to my concern for too much
   governance is to implement new policies, tests and ultimately maintain the same level of
   caution, shifting the work to the human experts who I've explicitly said must NOT be treated as
   a safety net."

**Correction to D-021 (Claude).** Its finding 3 was wrong. The human experts are not a safety
net: ADR-0020 rules out "using expert review as an excuse", and `CLAUDE.md` says the work must
stand up to an expert's scrutiny without one in the room. Recommendation 1 answered a concern
about too many rules with four new mechanisms, and kept every control by moving it to the
experts.

**The simpler answer (Claude; for Tom).** Less governance comes from subtracting, not adding.
Tom's preference is already recorded (ADR-0019: agents start with "too much authority rather than
too little"; ADR-0023), so it needs following, not machinery. At most, one sentence in
`AGENTS.md`, where every agent reads it: "Err on the side of less caution. Add no new rule, gate,
approval step or question for Tom unless a tripwire is at stake or Tom asks for it. When unsure,
leave it out."

**Spend:** $0.

**Consequences.** Handover items 18 and 19 are closed; a new item 18 asks about the one sentence.

## D-023 — Tom adopts "Err on the side of less caution" in `AGENTS.md` (2026-12-03)

**Context.** D-022 offered one sentence for `AGENTS.md`. Tom: "I like your suggestion, please
implement it as you've suggested EXCEPT for the last line 'When unsure, leave it out'. Agents
aren't stupid. If they're really unsure or have questions I'm comfortable for them to be
escalated appropriately."

**Decision (Tom: adoption).** `AGENTS.md`, under "Authority and money", now says: "Err on the
side of less caution. Add no new rule, gate or approval step unless a tripwire is at stake or Tom
asks for it."

**One change to the wording Tom approved (Claude; for Tom to reverse if he wants).** "Or
question for Tom" is also left out. With it, the sentence would bar questions except at a
tripwire, against Tom's note that genuine questions are escalated, and against the list of when
to stop and ask him a few lines below; D-007 found the same clash in the charter's old rule 11.
Questions still go to Tom as that list says.

**Not covered.** The Council's experts follow the charter's "Rules every agent follows"
(`docs/charter/operating-model.md`), not this file. The sentence reaches the Council's own
projects only if it is added there too, a charter amendment for Tom.

**Spend:** $0.

**Consequences.** Handover item 18 is closed; a new item 18 asks about the charter.

## D-024 — Tom adds "Err on the side of less caution" to the charter (2026-12-03)

**Context.** D-023 put the sentence in `AGENTS.md`, which the Council's experts do not follow.
Asked whether to add it to the charter too, Tom: "yes, add it to the charter too".

**Decision (Tom: amendment).** The charter's "Rules every agent follows"
(`docs/charter/operating-model.md`) gains rule 12: "Err on the side of less caution. Add no new
rule, gate or approval step unless a tripwire is at stake or Tom asks for it." The same words as
`AGENTS.md`, with a note under the list naming this entry.

**Spend:** $0.

**Consequences.** Handover item 18 is closed.

## D-025 — Slice 5: the sandbox runner on Modal. With a host given, a run can still send data out by DNS (2026-12-05)

**Context.** Tom: "Build slice 5, the sandbox runner. You may spend up to $1 on Modal for slice
5's test runs." The approved sketch (D-010) builds "a Modal runner: a spend cap per run, one
scoped, short-lived credential, an egress allowlist (D-005 A2), and nothing else from the
environment", checked by: "Inside the sandbox, a file, a host and a credential the run was not
given are each refused. A run that would pass its cap stops before it does." D-014 left the
verifier waiting for this sandbox, and open item 1 left Modal waiting for a live `kiln doctor`
check.

**Decision (Tom: money, the $1 budget `sandbox-test-runs`; Claude: engineering inside the
approved sketch).**

1. **A run is one command in one fresh Modal sandbox, given four things and nothing else**
   (`kiln.sandbox`):
   - *files:* one folder, staged first: regular files only, `.git` left out, and a link that
     leads outside the folder refused. Modal's upload follows links, so a checkout holding a
     link to a file here would otherwise carry that file in.
   - *hosts:* Modal's domain allowlist, which matches the name in the TLS handshake. With no
     host, Modal's `block_network`. Passing neither would leave the network open, so the
     runner never does. Config's `egress` holds the hosts every run is given: `pypi.org` and
     `files.pythonhosted.org`, Python's package index, the "packages" of the charter's "open for
     packages and documentation" (`agents/coding-swarm.md`). No documentation host is listed.
   - *at most one credential:* it must say its scope, expire within 60 minutes, and appear in
     neither the command nor the environment. It reaches the sandbox as a Modal secret made for
     the run, and its value is struck out of the output before anything is written.
   - *a cap:* the lifetime at the hard limits (1 core, 2 GiB) at Modal's sandbox rates (checked
     on modal.com/pricing today), plus 30 seconds. It is reserved in the ledger before the
     sandbox exists. Modal stops the sandbox at its lifetime; the runner stops it 60 seconds
     later if Modal has not.
2. **Each run is settled at an upper bound:** its elapsed time as measured here, at the hard
   limits, with basis `inferred`. Its record, with its output, goes to
   `docs/sandbox/runs/<sandbox id>.json`, and `kiln records check` ties each record to exactly
   one settlement, as it does for reviews.
3. **Commands.**
   - `kiln sandbox check` is the sketch's check. It is paid, cents.
   - `kiln sandbox run` runs one command. `--allow HOST` gives a run a host beyond config's.
     Any such host is an allowlist entry, so it is Tom's decision (`AGENTS.md`).
   - `kiln verify --runner modal --budget B` gives each check and step its own sandbox, holding
     the clean checkout without `.git`, config's hosts and no variable from this machine. This
     is D-014's second command runner.
   - `kiln doctor` now checks Modal's token through Modal's own client.
4. **One new dependency, `modal[api-proxy-support]==1.6.4`, with 22 packages it pulls in.**
   Modal's API is gRPC behind its own client, and this session reaches the internet through a
   proxy, which the client can use only with the `api-proxy-support` extra. 1.6.4 was uploaded on
   2026-11-12; 1.7.0, uploaded on 2026-12-01, is inside the two-week hold, so every new package
   is held to uploads before 2026-11-21. OSV.dev lists no advisory against any of the 23, and
   Semgrep's pinned rules find nothing that blocks. Its one blocking finding, a Python 3.7
   import rule, was fixed rather than dismissed. The image is `python:3.11-slim`, pinned by
   digest.

**Found on Modal (observed, 2026-12-05).** Each line is a run with its record in
`docs/sandbox/runs/`.

| Run | Result |
| --- | --- |
| The first check (`…KBEWWQW2ZB7QVNVSPCCWS`, `…KBGTY512GG3E62TD6TJE7`) | Seven of eight passed. The given file arrived. `.git`, a file beside the folder and Kiln's config did not. Both package hosts answered. `example.com` and `api.modal.com` were reset at the TLS handshake. Port 80 was unreachable. The credential arrived, and none of this machine's 21 credentials did, by name or by value; the run held 22 variables, all Modal's or the image's. Modal stopped the cap run at its 20 s lifetime (22.6 s as timed here). **Failed:** a TCP connection to 1.1.1.1:443 opened. |
| Exploration 1 (`…KGRMY098DNTP4E8G2N6ZE`) | The open connection is not the sandbox's own: a handshake to 192.0.2.1:443, an address reserved for documentation where nothing answers, timed out. No byte passes to an address not given: plain bytes, TLS with no name and TLS with another name were all reset. Naming `pypi.org` at 1.1.1.1 reached pypi.org, with its certificate verified. UDP DNS queries sent straight to public resolvers got no answer, and IPv6 was unreachable. |
| Exploration 2, with hosts (`…KP0VPG74ZRSQEZ9BCVT7C`) | A handshake completes to any address on port 443 (9.9.9.9, 208.67.222.222, 8.8.8.8, 1.1.1.1), and the first byte is reset. **A random name under nip.io resolved to the address its label named.** The answer could only have come from nip.io's own name servers, so a lookup's text left the sandbox and an answer came back. |
| Exploration 2, with no host (`…KP47KDMH840SA1V2TGZZ4`) | Everything was refused, name lookups included. |
| The reworked check (`…M314PEH6PT49RBMRPKTJW`, `…M3M035Q5M0YSAV1V375WX`, `…M3NX9WANDDGVZG2JPB2YM`) | Nine of ten passed. No data reached a host not given, and a run given no host reached nothing. **Failed:** "no name lookup or connection reaches a host the run was not given": names resolved, and handshakes to 1.1.1.1 and 9.9.9.9 completed. |
| `kiln verify --runner modal` (`…MCBNBJM78HN6Y7QQ4A0QD` and the two after it) | Three sandboxes on a synthetic solution (`docs/sandbox/exploration/3-verify-on-modal/`). The check compiled; TKT-0001 passes; TKT-0002 does not, and its traceback was read from `/work` inside the sandbox. |

**The check's instrument changed after its first run, and says so.** The first version
counted an open TCP connection as a host reached, and judged no name lookup at all. The two
exploration runs showed that a connection can open without any data passing, so the reworked
check judges three things where it judged one:

- no data passes to a host the run was not given;
- no name lookup or connection reaches such a host;
- a run given no host reaches nothing.

The change is stricter overall. The check still fails on Modal, now for the precise reason.
Each way out is tested alone, and 11 deliberate breaks of the new judgements each failed a test
(5 did not at first, until the judges were tested one way out at a time).

**The cost, against Modal's own figures.**

- Modal's per-sandbox stats for the first eight runs total $0.000509. Kiln settled $0.005926 for
  the same runs. December's workspace summary shows $0.000732 metered and $0 billed. The
  figures are in `docs/sandbox/modal-stats-2026-12-05.json`.
- Modal bills each core and GiB at `max(request, use)`. The request is the floor Kiln sends
  (0.125 cores, 128 MiB), and these runs used little above it. Kiln settles at the hard limits,
  so its ledger reads about 8 to 12 times Modal's figure. That is an upper bound, and it errs
  safe.
- The 30 seconds of overhead holds: no run's elapsed time passed its lifetime by more than 2.6
  seconds.

**Corrected in this session.** The dry run of `kiln sandbox check` summed the caps itself, and
missed the closed run when that run was added: it printed $0.0106 where the bound is $0.0185.
Each run still reserved its own cap, so nothing could pass the budget. The CLI now prints the
check's own estimate, and a test ties that estimate to every run the check launches.

**Not done.** The probe of the six government sites (open item 14) waits for Tom. It needs those
six hosts allowed for one run, and that is an allowlist entry.

**Flag (T4): with a host given, a run can send data out by DNS.**

- *Found:* with any host given, Modal's resolver answers any name, and a lookup's text reaches
  that name's own servers. A handshake also completes to any address on port 443. With no host,
  nothing leaves.
- *Evidence:* the two exploration runs and the reworked check above.
- *Why it matters:* D-005 A2 asked for the allowlist because "open for packages and
  documentation" is "an exfiltration path". DNS is such a path, and Modal's allowlist leaves it
  open. Anything a run with hosts holds can leave this way, to anyone who runs a domain:
  - its files;
  - its one credential.
  The sandbox still does what ADR-0007 asks: this machine's files and credentials are not
  inside it. Slice 6 is where it starts to matter, since the sketch gives the loop an Anthropic
  key there and the loop needs hosts.
- *Options:*
  - (a) Accept it as a stated limit for slices 5 and 6. Today a run with hosts holds nothing
    worth taking: the verifier gives no credential, the checkout is the loop's own work, and
    builds hold synthetic data only. `kiln sandbox check` keeps reporting the item as failed
    until Tom's answer is recorded. Costs nothing now.
  - (b) As (a), and give the verifier no network at all. Its runs would use an image built with
    the solution's dependencies already installed. This closes DNS for the verifier, at a few
    cents for each image build and some work in slice 6.
  - (c) Before the loop holds a key, ask Modal whether its allowlist can also filter DNS, or try
    its address allowlist instead. Both are unmeasured.
  - (d) A sandbox provider whose egress filtering covers DNS. That is shared infrastructure,
    and would need a new sketch.
- *Recommendation:* (a) now, then (c) before slice 6 gives the loop its key. Take (b) only if
  (c) finds nothing and the key's scope and lifetime are not enough.
- *Needed from Tom:* one word on (a), and whether (c) happens before slice 6.

**Spend:** $0.006293 of the $1 `sandbox-test-runs` budget, over eleven runs, with no failed or
unsettled run. That is $0.003913 for the two checks, $0.002013 for the exploration and $0.000367
for the verifier's smoke test. The `docs-second-opinion` budget is unchanged at $0.3792 of $2.

**Consequences.**

- Slice 5 is built. Its check passes on Modal except for the DNS item above.
- Open item 1 is closed for Modal.
- Open item 8's first part is closed: the verifier has a sandbox.
- Open item 14 now waits on one more answer from Tom: whether to run the probe.
- Slices 6 to 8 remain.

## D-026 — Tom keeps the loop's keys out of the sandbox, and accepts the lookup leak as a limit (2026-12-06)

**Context.** D-025 found that a sandbox run given any host can look up any name. A lookup's text
reaches that name's own servers and their answer comes back, so a run can send data out and take
instructions in. It went to Tom as the handover's "For Tom" item 1. His questions on 2026-12-05
and 2026-12-06 moved it on: his concern is a hijacked sandbox being used against the rest of his
code, more than the key leaking. Two more options were found in answering them, (e) and (f) in
the handover: the loop's calls to Anthropic made outside, and Modal adding the key from outside.
Watching lookup volume was considered and not recommended (the card says why). The full fix, no
network inside, was recommended; the middle option was the fallback.

Tom: "Alright, I think I'd like to go with the middle option. We'll include that as part of the
Slice 6 build. I'm reluctant to impede the processes by being overprotective. Once we build the
security agent we can ask it's opinion on the matter."

**Decision (Tom: policy and risk, and a charter amendment).**

1. The lookup leak is accepted as a stated limit, for slice 5 and for slice 6.
2. Slice 6 builds the middle option:
   - the loop's Anthropic key stays outside the sandbox. Modal adds it to the loop's requests to
     Anthropic's API (`_experimental_outbound_policy` in the pinned client), and the loop holds a
     placeholder;
   - the sandbox gets no GitHub key, and GitHub is not an allowed host;
   - Kiln's side copies out the files the loop changed, and commits them.
3. The charter's sandbox line (`docs/charter/agents/coding-swarm.md`, "Limits") changes to match,
   with a note naming this entry. It said each sandbox gets a repo-scoped, short-lived GitHub
   token and a spend-capped model key.

[CARD-0002](cards/CARD-0002-keep-the-loop-s-keys-out-of-the-sandbox-and-accept-the.md)
holds the question, the five options and Tom's answer. It rests on the amended charter page, so
a later change to that page needs a card that supersedes it.

**What it covers, and what it leaves (Claude).**

- *A hijacked sandbox reaches no repository:* it holds no GitHub key and has no route to GitHub
  (inferred from the design; slice 6's check should show it).
- *Code inside can use the Anthropic key while the run lasts,* within the key's spending cap, but
  cannot take it. Modal's docstring says "Secret values never enter the Sandbox" (authoritative for
  the client; untested here).
- *The lookup leak stays open.* It can carry out the loop's own code and the synthetic data builds
  use, and let instructions in unseen. A backdoor quietly added to the solution remains the worst
  case: the verifier checks the behaviour a ticket asks for, not that nothing else was added
  (handover open item 17).
- *The check is unchanged.* `kiln sandbox check` keeps reporting "no name lookup or connection
  reaches a host the run was not given" as failed, so its exit code is 2 while the limit stands.
  Weakening the item would hide a fix as well as a regression; each other item still passes or
  fails on its own, so read the items, not the exit code alone.

**Not checked.** Modal's outbound policy is experimental. It takes a secret stored in Modal by
name, not one passed from Kiln, and has not been run here. Slice 6 tries it first, inside its
own budget; if it does not work, this reopens.

**Reopens** when any of these happens:

- the Security Architect is built (phase 2), and is asked for its opinion, as Tom said;
- Modal's outbound policy proves unusable in slice 6, or changes in a later client;
- a run is to hold anything that is not synthetic, or a key without a spending cap;
- Modal, or another provider, offers lookup filtering.

**Spend:** $0. The `sandbox-test-runs` budget is unchanged at $0.006293 of $1.

**Consequences.**

- The handover's "For Tom" item 1 is closed, and the slice 6 item carries the design.
- Open item 17 records the leak as accepted.

## D-027 — Tom keeps the two package hosts; the six government sites refuse Modal too; where the loop's key goes (2026-12-06)

**Context.** The handover put two questions from slice 5 to Tom: keep `pypi.org` and
`files.pythonhosted.org` as the hosts every sandbox run may reach, and run the probe of the six
government sites from Modal. Tom: "1. Yes 2. Yes". He also asked for "a short, click-by-click
instruction on how/where" to save the loop's Anthropic key in Modal (D-026).

**Decision 1 (Tom: policy).** The two hosts stay in `config/kiln.yaml`, `sandbox.egress`. They
take effect when Tom merges this branch. No card was written: a card rests on whole files, and
`config/kiln.yaml` changes with every slice, so its approval would lapse at the next unrelated
edit. His answer is recorded here instead, as D-023's and D-024's were.

**Decision 2 (Tom: money).** One sandbox run, approved within the $1 `sandbox-test-runs`
budget.

| Run | Given | Result |
| --- | --- | --- |
| `sb-01M94E1Z9AVWBXK9SST901QB4Z` | `reach.py` (`docs/sandbox/exploration/4-government-sites/`); the six hosts, nothing else | All six: "TimeoutError: The read operation timed out", after 20 s. Exited 0 in 24.0 s; $0.001269 |

- *What it shows:* each site let the sandbox open a secure connection, then never answered the
  request (inferred: Python's text for a stalled handshake is "The handshake operation timed
  out", and for a host outside the allowlist the connection is reset, D-025). From Claude Code's
  cloud environment the same probe gets the same result.
- *What it does not show:* why. Bot protection that holds requests from data-centre addresses,
  or from a client that is not a browser, would look like this (assumed). Finding out would
  mean changing the client's identity, which works around a block (D-020), so it was not tried.
- *Consequence:* the six golden keys stay unverified, and no Kiln path reaches these sites today.
  What remains is the handover's item on sources a site will not serve to an agent: Tom saves
  the pages by hand, and the keys are checked against his copies, recorded as added by him
  (recommended in D-020).

**Where the loop's key goes (Claude; a contract, settled before slice 6 consumes it).**

- *In Anthropic's Console:* a workspace of its own, `kiln-loop`, with a monthly spend limit, and
  the loop's key scoped to it. Anthropic's documentation says a limit on the default workspace
  "might not count or stop some usage", and that at a workspace's limit requests return HTTP 400,
  "You have reached your specified workspace API usage limits" (authoritative:
  `platform.claude.com/docs/en/api/rate-limits`, read 2026-12-06). Whether a key scoped to a
  workspace is bound by its limit is not stated there (inferred from the error's wording).
- *In Modal:* a secret named `kiln-loop-anthropic` in the environment `main`, the workspace's only
  one (observed), holding one key, `ANTHROPIC_API_KEY`. Modal's outbound policy reads it by name
  and adds it to requests to Anthropic's API as `$ANTHROPIC_API_KEY` (the pinned client's
  `_outbound_policy.py`); it accepts named secrets only.
- Kiln checks that the secret exists by name (`modal secret list`), never its value.

**Spend:** $0.001269 of the $1 `sandbox-test-runs` budget, one run, no failed run. That budget
stands at $0.007562 of $1. The `docs-second-opinion` budget is unchanged at $0.3792 of $2.

**Consequences.**

- The handover's "For Tom" items on the hosts and the probe are closed.
- Open item 14 records the result, and waits on the item on sources Tom adds by hand.
- Slice 6's item names the secret and the workspace.
