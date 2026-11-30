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
The script is a stub (`scripts/check_lean.py`) until the first Lean problem is added.
