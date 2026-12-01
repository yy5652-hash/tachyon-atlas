# Lean verification tier (template)

Nothing here is compiled or downloaded in the local draft: Mathlib and PhysLib are declared in
`lakefile.toml` but not fetched (disk is tight). CI fetches them.

## Layout, per problem `<id>` (kebab-case id -> CamelCase module `Pid`)

    Statements/<Pid>.lean   frozen statement: definitions plus `def <Pid>.Claim : Prop := ...` (no proof, no sorry)
    Statements/<Pid>.sha256 hash of the frozen file, written when reviewers freeze it
    Solutions/<Pid>.lean    imports Statements.<Pid>, proves `theorem <pid>_solved : <Pid>.Claim` (or `¬ <Pid>.Claim`)

Rules:
- A statement is frozen after review; changing it means a new problem version, not an edit.
- A solution may add lemmas freely but must not redefine anything from the statement file.

## Trust model (CI)

`verify.yml` checks out the PR in `pr/` and the BASE commit in `trusted/`. The frozen statement, its `.sha256`, the
checker script, the lakefile and the toolchain all come from `trusted/`; a PR that edits them is ignored (a warning is
printed). Only a vetted `Solutions/<Pid>.lean` is copied into the trusted tree, then built there. New statements
therefore need a maintainer commit before any solution PR can be checked.
Theorem naming: module `<Pid>` (CamelCase of the problem id) has final theorem `<pid>_solved` (first letter lowercase),
e.g. `qubitCode733_solved`. Stage 2 below generates `example : <Pid>.Claim := <pid>_solved` (and the `¬` form) and runs
`#print axioms`; only `propext`, `Classical.choice`, `Quot.sound` are accepted. Comments are stripped by a real scanner
(`--` line comments, nested `/- -/`, strings), not a regex. Forbidden: `sorry admit axiom opaque native_decide
implemented_by unsafe extern #eval macro/elab/syntax/initialize run_cmd`, `set_option` other than `maxHeartbeats` and
`maxRecDepth`, and imports other than Mathlib, Batteries, Aesop, Std and `Statements.<Pid>`.
Tests: `python3 -m unittest discover -s verify/lean/scripts`.

## Checker (`scripts/check_lean.py`, spec)

For each changed `Solutions/<Pid>.lean`:
1. `Statements/<Pid>.lean` must hash to the value in `Statements/<Pid>.sha256` (byte-exact; no edits).
2. The solution must import `Statements.<Pid>` and state `<Pid>.Claim` or `¬ <Pid>.Claim` verbatim as the
   type of its final theorem (checked with `#check` plus `lake env lean`).
3. Reject if the solution text contains `sorry`, `admit`, `axiom`, `native_decide`, `implemented_by`,
   `unsafe`, `opaque` with a body from `extern`, or `set_option` that weakens checking.
4. `lake build Solutions.<Pid>` succeeds, then `#print axioms <pid>_solved` must list only
   `propext`, `Classical.choice`, `Quot.sound`.
5. Exit 0 on pass, 1 on fail, with one line per failure.
`check_lean.py --trusted DIR --pr DIR [--lean] Pid...` implements 1 to 3 statically and 4 with `--lean`. No Lean problem exists yet, so the Lean path is untested against real Lean.
