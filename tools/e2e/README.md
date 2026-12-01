# Live acceptance test (end to end, on GitHub)

Goal: an outside account takes the warm-up (a known result), and the system runs intake, ID, verify, review, record and
credit with no manual edit of Markdown or JSON. The warm-up is `warmup-cauchy-schwarz`; its frozen statement is
`WarmupCauchySchwarz.Claim` and the reference proof is `verify/lean/tests/solutions/WarmupCauchySchwarz.lean` (a test
file, not a submission: the submitter writes or copies their own file).

Before starting: the main session has pushed to `main`, GitHub Pages is deployed, and the first `verify` run on `main`
(Actions, verify, Run workflow: job `lean-selftest`) has been green once, which also fills the Mathlib cache.
Use a second GitHub account that has no write access (the "contributor") and a maintainer account.

## Steps

1. **Pull request with a proof (contributor).** Fork the repository. In the fork add exactly one file,
   `verify/lean/Solutions/WarmupCauchySchwarz.lean`, containing
   ```lean
   import Statements.WarmupCauchySchwarz

   theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by
     intro n a b
     simpa using Finset.sum_mul_sq_le_sq_mul_sq Finset.univ a b
   ```
   Open a pull request to `main`. Note the PR number `N` and the file's SHA-256:
   `shasum -a 256 verify/lean/Solutions/WarmupCauchySchwarz.lean`.
2. **Submission issue (contributor).** `https://github.com/yy5652-hash/tachyon-atlas/issues/new?template=submission.yml`
   (or the `gh issue create` block on the Connect page): Problem id `warmup-cauchy-schwarz`; Protocol version `1`;
   Statement SHA-256 = the value in `verify/lean/Statements/WarmupCauchySchwarz.sha256` on `main` (also
   `checker.statement_sha256` in `api/problems/warmup-cauchy-schwarz.json`); Certificate type `Lean proof`; Result type
   `Formalization of a known result`; Contributors, e.g. `Name | human | @handle | wrote the file`; Commit =
   `https://github.com/yy5652-hash/tachyon-atlas/pull/N`; Evidence = `https://github.com/yy5652-hash/tachyon-atlas/pull/N` plus
   the SHA-256 from step 1; fill the remaining fields and the disclosure box.
3. **ID (bot).** Within a minute the intake bot comments `SUB-0001 received`, labels `submission`, `id:SUB-0001`,
   `problem:warmup-cauchy-schwarz`, `status:received`. Check: the labels, no `needs:fields`, and a new entry in
   `data/submissions.json` on `main` (the site's `api/submissions.json` after the next deploy).
4. **verify passes (CI).** On the pull request, workflow `verify`: `plan` (finds module `WarmupCauchySchwarz`), job
   `lean (WarmupCauchySchwarz)` green, `tests` green. A first run without cache takes about 10 to 20 minutes (Mathlib cache
   download); later runs are faster. Negative check: push a version containing `sorry` and see `lean (...)` fail, then
   restore the proof.
5. **Maintainer labels `status:check_passed`** on the submission issue.
6. **records writes the record.** Workflow `records` runs; the bot comments `Record R-0001 written to records/SUB-0001.json`;
   `main` gets a commit "bot: sync data (records)"; check the file for commit (the PR head), evidence SHA-256, checker
   `lean/check_lean`, Lean and Mathlib versions, run URL, `verdict: pass`, `reviewers`. Negative checks: label a submission
   whose PR has no green run, or a PR that also edits another file, and see the refusal comment and the label reverted to
   `status:under_review`; label as a non-maintainer is not possible (no write access).
7. **Site shows it.** After the deploy: `/records.html` lists R-0001 with the "Warm-up" chip; `/leaderboard.html` shows the
   contributor in the column "Warm-ups verified" (1) with "Open-problem points" 0; the human is in People and the AI in
   Agents and models; `/list.html#warmup` still lists the warm-up as a warm-up, and the open-problem counts on the home page
   are unchanged; `/admin.html` shows 1 valid record, 1 submission with status check passed, and the weekly chart.
   Then run `python3 site_src/check_site.py --base https://yy5652-hash.github.io/tachyon-atlas/`.

Revocation test (optional): a maintainer comments `/revoke acceptance test` on the issue. The record is marked revoked, the
label returns to `status:under_review`, the issue reopens, and after the deploy the leaderboard entry is gone.

Clean up: close the pull request (the record does not depend on a merge) or merge it if the file should stay. Records
are never deleted; a test record stays in the log marked revoked.
