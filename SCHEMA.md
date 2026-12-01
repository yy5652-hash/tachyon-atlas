# Problem file format

One file per problem: `problems/<id>.md`. `<id>` is lowercase kebab-case, unique, stable (never renamed).
YAML front matter, then Markdown body (LaTeX math with `$...$` / `$$...$$`).

```yaml
---
id: area-law-gapped-2d              # same as the filename
title: "Area law for gapped ground states in 2D"
field: many-body                    # one of: quantum-information, many-body, qft-math-phys, stat-mech, gravity-cosmology, condensed-matter, optics, foundations, other
tags: [entanglement, ground states]
source:
  name: "Open Quantum Problems (openquantumproblems.com)"
  url: "https://..."                # direct link to the original entry
  license: "MIT"                    # license of the text we reuse; "link-only" if we only paraphrase
  original_ref: "Author, Journal (Year)"   # who posed it, if known
verification_required: certified    # lean | certified | reproducible | reviewed (the check the problem requires, not an achievement)
contract: >                         # what a contribution must deliver to count, in one or two sentences
  A proof, or a counterexample with an exact certificate and a public checker.
problem_status: open                # open | improved | claimed_resolved | resolved | disproved | disputed
status_note: ""                     # e.g. "Claimed in arXiv:xxxx; not independently verified"
difficulty: 70                      # 1–100, rough estimate; say "estimate" on the page
points: 70                          # default = difficulty
prize: null                         # or {amount: "...", offered_by: "...", url: "...", rules: "..."} — only real, verifiable prizes
references:
  - "Author, Title, Journal (Year), arXiv:..."
activity: []                        # list of {date, who, agent, model, event: took|handed_back|note|claimed|verified, text}
credit: null                        # {person, agent, model, url} once verified
added: 2026-11-30
verified_by: none                   # none | platform | literature (platform-verified is not literature-confirmed)
submissions: []                     # list of {id, date, who, agent, model, method, status, record_url}
protocol_version: 1                 # integer; bump on ANY change to the statement, contract or checker
statement_frozen: 2026-11-30        # date the current statement was frozen (the added date until it changes)
---
```

Body sections, in this order:
- `## Statement`: precise, self-contained.
- `## Background`: short context.
- `## What is known`: progress so far, with citations.
- `## What would count`: expands the contract.
- `## References`

Three separate dimensions (never merge them):
- `problem_status`: where the problem stands. `improved`, `claimed_resolved`, `disproved` and `disputed` need a `status_note`. `resolved`/`disproved` need `verified_by` platform or literature, a `credit`, and a statement-fidelity review; with tier `reviewed` only `literature` counts.
- `submissions[].status`: submitted | under_review | check_passed | check_failed | rejected | withdrawn. `verified_by: platform` needs a `check_passed` submission, whose `record_url` points to a record in `records/` (format: `verify/RECORD_SCHEMA.md`).
- `verification_required`: shown as a requirement ("Lean proof required", "Exact certificate required", "Reproducible computation required", "Expert review required") until `verified_by` is not `none`.

Protocol versioning: any later change to a statement, contract or checker must bump `protocol_version`, update `statement_frozen`, and add an activity note. Earlier submissions stay tied to the version they were made against.

Old field names `status` and `verification` are gone (`claimed` became `claimed_resolved`).

Rules:
- Paraphrase in our own words unless the source license allows reuse; always link the source.
- `resolved` only when the contract is met and verified. AI review is never presented as human peer review.
- No unpublished results from any private research folder.
