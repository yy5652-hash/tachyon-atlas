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
| records (`records.yml`) | writes `records/<SUB-id>.json` for every outcome a maintainer labels (`status:check_passed` = pass; `status:check_failed` = fail, error or inconclusive); keeps the digest-bound `/approve` ledger; handles `/revoke` | records a pass without a bound passing run, a maintainer, or the evidence hash |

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
2. Wait for the `verify` run on the pull request: job `lean (<Module>)` or `certified (<id>)` must be green. For a
   first-time contributor's fork PR the run does not start until you approve it (see the last section); the author
   cannot hurry this, so look at the PR list. Exit codes of the certified checker: 0 accepted, 1 rejected, 2 runner error (a red job, never a verdict).
3. Set the label `status:check_passed` on the submission issue.
4. The records bot (a) checks that you have write access, (b) finds the PR (target `main`) and its current head commit,
   (c) requires a completed successful `verify` run that is bound to that PR number and head, and contains the
   problem's job (job id recorded), (d) takes the base commit that run used from the job's `atlas-binding` annotation
   (or the run's own `pull_requests` list, empty for forks), requires it to be on `main`, and reads the checker version,
   permalink and frozen statement hash from THAT commit, not from today's `main`, (e) requires that the PR changed
   nothing but the submission file, (f) checks the file's SHA-256 against the issue and the protocol version. It then
   writes `records/SUB-NNNN.json` with a `binding` object (PR, base, head, run id, job id), comments on the issue and the
   site rebuilds. If a condition fails it comments the reason and puts the label back to `status:under_review`.
   A run from before the `atlas-binding` step (and from a fork) cannot be recorded as a pass: re-run `verify`
   (Actions, re-run jobs) so it prints the annotation.
4b. Failure records: set `status:check_failed` instead. The bot writes a record whose verdict comes from the run: a failed
   job is `fail`; a cancelled, timed-out or skipped job, a workflow that broke before the job, or a PR that changes more
   than the one file is `error`; no run, or no job for this problem, is `inconclusive`. The run log is linked. If the job
   actually succeeded the bot refuses (label `status:check_passed` instead). To force an outcome, run `records` by hand
   with `outcome` fail, error or inconclusive. A later pass supersedes a failure record (the old one gets
   `superseded_by`); a failure label on a submission with an active pass is refused until you `/revoke` it.
5. Merge the pull request only if you want the file in the repository; the record does not depend on the merge.

If a run is dropped by the queue (one pending run per concurrency group), start `records` by hand:
Actions, records, Run workflow, submission `SUB-0001`.

## Reviewed and reproducible problems

No automatic check exists, so the record needs people. Two maintainers other than the submitter each comment `/approve`
(first line of the comment) on the submission issue, then a maintainer sets `status:check_passed`. If the label is already
set, the second current `/approve` triggers the record.

Each `/approve` is bound to a digest of the issue body, the evidence SHA-256 and the commit as they were when you approved:
the bot keeps a ledger comment (`<!-- atlas-approvals -->`, written only by the bot). If the author edits the issue, changes
the evidence hash or the commit, earlier approvals stop counting; the bot updates the ledger comment and a refusal names who
must comment `/approve` again. An `/approve` the bot never saw (dropped event) is listed as "no record of it": comment again.
Read the issue again before re-approving. `status:check_failed` records a `fail` (no approvals needed). The record lists the reviewers and does not set `verified_by`: a reviewed
tier counts as resolved only when literature-confirmed. Reviews by AI are never recorded as peer review.

## Credit and points

Open-problem points are bound to ONE submission. When you mark an open problem resolved or disproved, set `credit.submission`
to the SUB id (and `credit.person` to someone named among that record's contributors). The build awards points only if
that submission has a valid pass under the problem's CURRENT `protocol_version` (a pass under an older version does not
count after a bump), the record has a `binding` object (records written before binding, such as R-0001 and R-0002, are
legacy: valid passes, never open-problem points) and the person is a contributor in the record. `validate.py` enforces
`credit.submission` for resolved or disproved open problems. The site shows problem status, verified passes and open-problem
points as three separate numbers, from one function (`site_src/scoring.py`).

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
GitHub does not run workflows on a pull request from a first-time outside contributor until a maintainer approves it. Open the PR, then "Approve and run workflows" (or Actions → the waiting run → Approve). After that, `verify` runs as usual. Until you do, the contributor sees nothing happen; the site lists this as the "maintainer approves first fork run" step, so check the Actions tab for waiting runs. Tested live on 2026-12-01 with an outside account (PR #5 → SUB-0002 → R-0002).

## Hosting

- **Main site: https://tachyonatlas.com** (tachyonatlas.org and www redirect to it). Cloudflare (DNS, proxy, registrar) in front of the Tencent Cloud Singapore server. On the server, `~/tachyon-atlas/sync.sh` runs every 5 minutes from cron: it pulls `main`, builds with `TA_BASE_URL` from `~/tachyon-atlas/base_url` and swaps `/var/www/tachyon-atlas/current`. nginx site `tachyon-atlas`; Let's Encrypt certificates (webroot `/var/www/letsencrypt`) renew automatically.
- **Backup: GitHub Pages** (https://yy5652-hash.github.io/tachyon-atlas/), built by `site.yml` with `TA_BASE_URL` set to that address. Its canonical links point to tachyonatlas.com (`config.json` `base_url`).
