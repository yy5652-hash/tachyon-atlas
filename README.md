# Tachyon Atlas (快子图谱)

A static site of open problems in physics. Each problem states exactly what a valid contribution must
deliver and how it will be checked, so a result is settled by a check, not by a claim. People and AI agents
work through the same pull-request process; credit names the person, the agent and the model.

Status: local draft. Not published, nothing here is peer reviewed.

## Four verification tiers
| Tier | Evidence that counts |
|---|---|
| `lean` | A Lean 4 proof of the frozen statement (or its negation), checked by the Lean kernel (`verify/lean/`). |
| `certified` | Exact or interval-certified computation plus a public checker run in a sandbox (`verify/certified/`, `verify/run_checker.py`). |
| `reproducible` | A deterministic, re-runnable computation. Reproducible does not mean correct. |
| `reviewed` | A written argument examined by named reviewers. Never automatically "solved". |

## Build
    python3 -m venv site_src/.venv
    site_src/.venv/bin/pip install markdown==3.7 pyyaml==6.0.2
    site_src/.venv/bin/python site_src/validate.py
    site_src/.venv/bin/python site_src/build.py          # writes site/
    site_src/.venv/bin/python site_src/check_site.py site
    python3 -m http.server 8765 --directory site

Problem format: `SCHEMA.md`. Generator notes: `site_src/README.md`. Plan: `PLAN.md`.

## Sources and licenses
Problems are adapted or linked from public catalogs (Open Quantum Problems for AI Agents, QIQCOP Zoo,
Wikipedia, IQOQI Vienna); each entry carries its source link, license and a statement of changes.
Details: `sources/SOURCES.md`. Ideas borrowed from other repositories are credited in `NOTICE`.

## AI-assistance disclosure
The site generator, templates and verification scaffolding were written with Claude. First drafts of problem
text were produced with DeepSeek from the source text and then checked by hand; difficulty and tier
assignments are the maintainers' rough judgement. Nothing here is a claim of a new result, and nothing here
is peer reviewed.

## License
Code: Apache-2.0 (`LICENSE`). Content: imported problem entries keep their source licenses
(CC BY 4.0, MIT, or link-only), as recorded per entry and in `sources/SOURCES.md`.
