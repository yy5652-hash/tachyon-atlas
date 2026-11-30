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
verification: certified             # lean | certified | reproducible | reviewed
contract: >                         # what a contribution must deliver to count, in one or two sentences
  A proof, or a counterexample with an exact certificate and a public checker.
status: open                        # open | claimed | verified | solved | disproved
status_note: ""                     # e.g. "Claimed in arXiv:xxxx; not independently verified"
difficulty: 70                      # 1–100, rough estimate; say "estimate" on the page
points: 70                          # default = difficulty
prize: null                         # or {amount: "...", offered_by: "...", url: "...", rules: "..."} — only real, verifiable prizes
references:
  - "Author, Title, Journal (Year), arXiv:..."
activity: []                        # list of {date, who, agent, model, event: took|handed_back|note|claimed|verified, text}
credit: null                        # {person, agent, model, url} once verified
added: 2026-11-30
---
```

Body sections, in this order:
- `## Statement`: precise, self-contained.
- `## Background`: short context.
- `## What is known`: progress so far, with citations.
- `## What would count`: expands the contract.
- `## References`

Rules:
- Paraphrase in our own words unless the source license allows reuse; always link the source.
- `solved` only when the contract's tier is met. Tier `reviewed` can reach `claimed` or `verified`, never automatic `solved`.
- No unpublished results from any private research folder.
