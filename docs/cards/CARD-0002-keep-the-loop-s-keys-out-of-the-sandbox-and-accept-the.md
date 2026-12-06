---
id: CARD-0002
title: Keep the loop's keys out of the sandbox, and accept the lookup leak
put_by: build_session
put_on: '2026-12-05'
question: A sandbox run given any host can send data out, and take instructions in, by name lookups. Which
  design should slice 6 build for the loop's keys?
options:
- label: Full fix
  consequences: No network inside the sandbox. Packages come from an image built beforehand from the lockfile,
    wheels only; the loop's calls to Anthropic and to documentation are made outside; neither key is inside;
    Kiln commits the files the loop changed. Closes the lookup leak. The loop is split between inside
    and outside, more work in slice 6, and a few cents per image.
- label: Middle option
  consequences: Modal adds the Anthropic key to the loop's requests outside the sandbox (`_experimental_outbound_policy`,
    untested here). No GitHub key and no GitHub host inside; Kiln commits the files the loop changed.
    A hijacked sandbox reaches no repository, and can use the key within its cap while the run lasts but
    not take it. The lookup leak stays open, carrying out only the loop's own code and synthetic data,
    and letting instructions in unseen. Less work than the full fix.
- label: Both keys outside
  consequences: 'As the middle option, but Modal also adds a GitHub key outside, so the loop pushes its
    own commits. Code inside can use the GitHub key while the run lasts, through an allowed host, where
    it looks like normal work. Watching lookup volume as well was considered and not recommended: Modal
    shows Kiln no lookups, a key is a few lookups, and an alert comes after the run.'
- label: Keys inside
  consequences: 'The charter as seeded: each sandbox holds a short-lived GitHub token and a spend-capped
    model key. No extra work. Code inside can take either key and send it out by lookups.'
- label: Another provider
  consequences: A sandbox provider that filters lookups. A shared-infrastructure choice and a new sketch;
    slice 5 would be rebuilt.
recommendation:
  option: Full fix
  reason: Tom's concern is a hijacked sandbox being used against the rest of his code. Only no network
    inside closes the lookup leak. The middle option is a sound fallback if the split proves heavy.
dissent: []
undo:
  possible: true
  how: Slice 6 is not built yet. A card that supersedes this one changes the design; once slice 6 is built,
    moving to the full fix replaces Modal's outbound policy with calls made outside, and adds the image.
if_no_answer: Slice 6 gives the loop no key, and `kiln sandbox check` keeps reporting the lookup item
  as failed.
rests_on:
- path: docs/charter/agents/coding-swarm.md
  sha256: sha256:e5a189ed8e07017ad21be02e2de24b36aaccc9a9482e2f856dd0b0384929e0ad
gate: null
supersedes: null
answer:
  choice: Middle option
  words: Alright, I think I'd like to go with the middle option. We'll include that as part of the Slice
    6 build. I'm reluctant to impede the processes by being overprotective. Once we build the security
    agent we can ask it's opinion on the matter.
  answered_on: '2026-12-06'
---

# CARD-0002: Keep the loop's keys out of the sandbox, and accept the lookup leak

**The question.** A sandbox run given any host can send data out, and take instructions in, by name lookups. Which design should slice 6 build for the loop's keys?

| Option | What it costs or changes |
| --- | --- |
| Full fix | No network inside the sandbox. Packages come from an image built beforehand from the lockfile, wheels only; the loop's calls to Anthropic and to documentation are made outside; neither key is inside; Kiln commits the files the loop changed. Closes the lookup leak. The loop is split between inside and outside, more work in slice 6, and a few cents per image. |
| Middle option | Modal adds the Anthropic key to the loop's requests outside the sandbox (`_experimental_outbound_policy`, untested here). No GitHub key and no GitHub host inside; Kiln commits the files the loop changed. A hijacked sandbox reaches no repository, and can use the key within its cap while the run lasts but not take it. The lookup leak stays open, carrying out only the loop's own code and synthetic data, and letting instructions in unseen. Less work than the full fix. |
| Both keys outside | As the middle option, but Modal also adds a GitHub key outside, so the loop pushes its own commits. Code inside can use the GitHub key while the run lasts, through an allowed host, where it looks like normal work. Watching lookup volume as well was considered and not recommended: Modal shows Kiln no lookups, a key is a few lookups, and an alert comes after the run. |
| Keys inside | The charter as seeded: each sandbox holds a short-lived GitHub token and a spend-capped model key. No extra work. Code inside can take either key and send it out by lookups. |
| Another provider | A sandbox provider that filters lookups. A shared-infrastructure choice and a new sketch; slice 5 would be rebuilt. |

**Recommended: Full fix.** Tom's concern is a hijacked sandbox being used against the rest of his code. Only no network inside closes the lookup leak. The middle option is a sound fallback if the split proves heavy.

**Dissent.** None recorded.

**Can it be undone?** Yes. Slice 6 is not built yet. A card that supersedes this one changes the design; once slice 6 is built, moving to the full fix replaces Modal's outbound policy with calls made outside, and adds the image.

**If Tom does not answer.** Slice 6 gives the loop no key, and `kiln sandbox check` keeps reporting the lookup item as failed.

**What Tom is approving.** These files, at exactly these versions:

| File | sha256 |
| --- | --- |
| `docs/charter/agents/coding-swarm.md` | `e5a189ed8e07017ad21be02e2de24b36aaccc9a9482e2f856dd0b0384929e0ad` |

Put by build_session on 2026-12-05.

**Answer: Middle option.** Tom, 2026-12-06: “Alright, I think I'd like to go with the middle option. We'll include that as part of the Slice 6 build. I'm reluctant to impede the processes by being overprotective. Once we build the security agent we can ask it's opinion on the matter.”

The answer takes effect when Tom merges this card into `main`. `kiln approvals` shows whether it has.

<!-- Rendered from the front matter by Kiln. Edit the front matter, then run `kiln records render`. -->
