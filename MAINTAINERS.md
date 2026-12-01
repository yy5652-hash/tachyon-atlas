# Maintainer guide

Everything is public: issues, labels, pull requests, workflow runs, `records/`. The dashboard at
`/admin.html` (not indexed, linked from the footer as "Maintainers") shows the queues; it is built from `data/`,
`records/` and the `api/` files, so it contains nothing private.

Roles: "maintainer" means GitHub write, maintain or admin permission on the repository. The bots check this through the
REST API for every action that creates or removes a record.

## What the bots do and never do

| Bot | Does | Never |
|---|---|---|
| intake (`intake.yml`) | IDs (`SUB-0001`), field checks, duplicate check, `status:received`, acknowledgement | marks anything verified |
| claims (`claims.yml`) | 7-day leases, `/heartbeat`, `/release`, expiry | verifies anything |
| digest (`digest.yml`) | weekly summary issue and `data/digest/` | |
| verify (`verify.yml`) | runs on pull requests (forks included, no secrets): Lean and certified checks, unit tests, site build | writes to the repository |
| records (`records.yml`) | writes `records/<SUB-id>.json` when a maintainer allows it; handles `/approve`, `/revoke` | records without a passing run, a maintainer, or the evidence hash |

## Review a submission

1. Open the dashboard queue (oldest first) or the GitHub filter `is:issue is:open label:submission label:status:received`.
2. Read the issue. The intake comment lists missing fields (`needs:fields`); the author fixes them by editing the issue.
3. Check the statement-fidelity question: is the submitted claim the problem's statement at its current `protocol_version`?
   The form must name that version; a mismatch is refused by the records bot.
4. Set labels. Only one `status:*` label at a time; two of them show as "under review" with a conflict flag.
   - `status:under_review`: you are working on it.
   - `status:check_failed` or `status:rejected`: add a comment saying why.
   - `status:withdrawn`: the author withdrew it.
   - `status:check_passed`: see below. Do not set it by hand unless you want a record written (the bot reverts the label if it refuses).

## Lean and certified problems (checker_ready)

1. The author opens a pull request that changes ONLY the submission file
   (`verify/lean/Solutions/<Module>.lean` or `verify/certified/submissions/<id>/<name>.json`) and a submission issue whose
   Commit field is that pull request.
2. Wait for the `verify` run on the pull request: job `lean (<Module>)` or `certified (<id>)` must be green.
   Exit codes of the certified checker: 0 accepted, 1 rejected, 2 runner error (a red job, never a verdict).
3. Set the label `status:check_passed` on the submission issue.
4. The records bot (a) checks that you have write access, (b) finds the PR and its current head commit, (c) requires a
   successful `verify` run for that head with the problem's job, (d) requires that the PR changed nothing but the
   submission file, (e) checks the file's SHA-256 against the issue and, for Lean, the frozen statement hash and
   protocol version. It then writes `records/SUB-NNNN.json`, comments on the issue and the site rebuilds.
   If a condition fails it comments the reason and puts the label back to `status:under_review`.
5. Merge the pull request only if you want the file in the repository; the record does not depend on the merge.

If a run is dropped by the queue (one pending run per concurrency group), start `records` by hand:
Actions, records, Run workflow, submission `SUB-0001`.

## Reviewed and reproducible problems

No automatic check exists, so the record needs people. Two maintainers other than the submitter each comment `/approve`
(first line of the comment) on the submission issue, then a maintainer sets `status:check_passed`. If the label is already
set, the second `/approve` triggers the record. The record lists the reviewers and does not set `verified_by`: a reviewed
tier counts as resolved only when literature-confirmed. Reviews by AI are never recorded as peer review.

## Credit and points

A record alone does not change a problem. For an open problem, after the record exists, open a pull request that sets in the
problem file: `problem_status` (`resolved`, `disproved` or `improved` with a `status_note`), `verified_by: platform`,
`credit` (person, agent, model, url), the submission under `submissions` with `status: check_passed` and `record_url`, and
bumps nothing else. The leaderboard awards the problem's points only if a valid, non-revoked passing record backs a
`check_passed` submission for that problem and the problem is resolved or disproved. Run `python3 site_src/validate.py`.

Warm-up problems (`kind: warmup`) are known results. A verified warm-up appears in the verification log and in the
leaderboard column "Warm-ups verified", credited to the contributors named in the record, with no points and no change to any
open problem.

## Revoke a record

Comment `/revoke <reason>` on the submission issue (or run `records` by hand with `revoke` and a reason). The bot marks the
record `revoked` (never deletes it), removes `status:check_passed`, sets `status:under_review`, reopens the issue and
comments. Points disappear on the next site build. A fixed submission can be recorded again: the new record
(`SUB-NNNN-2.json`) names the earlier one in `supersedes`.

## Disputes and proposals

`dispute` issues show the problem as disputed until a maintainer closes them with a comment. `new-problem` issues need a
statement check, a source check and a license check before a `problems/<id>.md` pull request is accepted
(`python3 site_src/validate.py`, `SCHEMA.md`). Changing a statement, contract or checker bumps `protocol_version`, updates
`statement_frozen` and adds an activity note.

## Weekly routine

1. Monday: read the pinned "Weekly digest" issue (or `data/digest/`).
2. Dashboard: work the review queue oldest first; look at expired claims and open disputes.
3. Open pull requests: green `verify`? Only a submission file changed?
4. Records: any submission labelled `check_passed` without a record means the bot refused; read its comment.
5. Check `https://yy5652-hash.github.io/tachyon-atlas/` after the deploy: `python3 site_src/check_site.py --base https://yy5652-hash.github.io/tachyon-atlas/`.
6. Once a month: update pins (actions by full commit SHA, `git ls-remote`), and the Lean and Mathlib pin together
   (`verify/lean/lean-toolchain`, `lakefile.toml`, `lake-manifest.json`) in one pull request; the `lean-selftest` job must pass.

## Where things live

`verify/lean` (Lake project, frozen statements, checker script, reference proof in `tests/` only),
`verify/certified` (frozen checkers, formats, fixtures), `verify/run_checker.py` (sandbox), `verify/record.schema.json`,
`tools/bot` (bots and tests), `tools/e2e/README.md` (live acceptance test).
Local disk is tight: never download Mathlib locally; Lean runs only in GitHub Actions.

## First-time outside contributors: approve their CI run
GitHub does not run workflows on a pull request from a first-time outside contributor until a maintainer approves it. Open the PR, then "Approve and run workflows" (or Actions → the waiting run → Approve). After that, `verify` runs as usual. Tested live on 2026-12-01 with an outside account (PR #5 → SUB-0002 → R-0002).
