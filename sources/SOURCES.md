# Sources, licenses and how we use them

Catalog seeded 2026-11-30. Every problem file links the exact source entry in its `source.url`.
Nothing here comes from any private or unpublished research.

| Source | License | How we use it |
|---|---|---|
| Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors. Repo: https://github.com/jpbruneton/open_quantum_problems (shallow clone in `vendor/`, read-only) | Content (catalog entries, `app/data/`, docs, research): **CC BY 4.0** (`LICENSE-CONTENT`, README "License" section). Code: MIT (`LICENSE`). | 34 entries adapted: statements and progress paraphrased and condensed, references copied as citations. Each file's footer carries the attribution line and "adapted" notice (CC BY 4.0 requires credit, link, license and indication of changes). Source statuses map as: `open` -> open; `improved` -> open with a status_note; `claimed-solved` -> `claimed` with the claimant named. No source entry is marked solved, so none of ours is. |
| QIQCOP Zoo (https://qiqc-op.com/), repo https://github.com/Naixu-Guo/quantum-open-problems (shallow clone in `vendor/`) | Original catalog content: **CC BY 4.0** (`LICENSE-CONTENT`, `LICENSING.md`). Software: Apache-2.0. The CC license does not relicense cited papers. | 2 entries adapted (`qubit-code-7-3-3-existence`, `isoentangled-mub-two-qutrits`), paraphrased and condensed, with attribution line and link to the record. Many more records in this catalog are cross-referenced by the OQP repo; we did not import them. |
| Wikipedia, "List of unsolved problems in physics" https://en.wikipedia.org/wiki/List_of_unsolved_problems_in_physics | CC BY-SA 4.0 | Link and our own short summary only, no text copied (4 entries: `glass-transition`, `high-tc-superconductivity-mechanism`, `hubble-tension`, `arrow-of-time`). The cited papers in those entries are standard reviews chosen by us. |
| IQOQI Vienna, Open Quantum Problems https://oqp.iqoqi.oeaw.ac.at/ | No license statement found on the site | Link-only cross-references (title and URL, as listed in the OQP repo's `crossrefs.js`) in the References of matching entries; no text reused. |
| Clay Mathematics Institute, Yang-Mills problem https://www.claymath.org/millennium/yang-mills-the-maths-gap/ | n/a | Only the existence and amount of the Millennium Prize (US$1,000,000), recorded in `yang-mills-mass-gap`. This platform does not award it. |

## Workflow notes
- First drafts of the body text were produced with DeepSeek from the source text and then checked by hand: references and links come from the source records (not from the model), statuses and claimants were verified against the source's claim text, contracts were written by hand.
- Verification tier and difficulty (1-100, a rough estimate, same scale across the set) are our own judgement, not the sources'.
- Statuses `claimed` mean: a source reports a claimed resolution that is not independently verified here.
- `python3 site_src/validate.py` checks all `problems/*.md` against `SCHEMA.md`.
