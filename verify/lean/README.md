# Lean verification tier

Pinned: `lean-toolchain` (Lean 4.36.0), Mathlib tag `v4.36.0` (commit `fc4f59e5...`) in `lakefile.toml`, and every transitive
package by commit in the committed `lake-manifest.json`, so CI never runs `lake update`. CI fetches the Mathlib build cache with
`lake exe cache get` (the downloaded `.ltar` files are cached by `actions/cache`, keyed on toolchain, lakefile and manifest).
Never download Mathlib locally (disk is tight); Lean runs only in GitHub Actions.
To bump versions change toolchain, tag and manifest together in one pull request; the `lean-selftest` job must pass.

## Layout, per problem `<id>` (kebab-case id -> CamelCase module `Pid`)

    Statements/<Pid>.lean   frozen statement: `namespace <Pid>`, definitions and `def Claim : Prop := ...` (no proof, no sorry)
    Statements/<Pid>.sha256 hash of the frozen file, written when reviewers freeze it
    Solutions/<Pid>.lean    imports Statements.<Pid>, proves `theorem <pid>_solved : <Pid>.Claim` (or `¬ <Pid>.Claim`)
    tests/solutions, tests/negative   reference proof and bad proofs of the warm-up, used only by the CI self-test

Frozen statements: `MubDimensionSix` (four mutually unbiased bases of C^6), `SicPovmExistence` (SICs in every dimension d >= 2),
`AaronsonAmbainisConjecture` (influence bound on the Boolean cube), and the warm-up `WarmupCauchySchwarz` (a known result);
and, added 2026-12-01 (protocol v2): `NeelOrder2dHeisenberg` (finite-torus staggered-magnetization bound, every ground state),
`HaldaneGapSpin1Chain` (uniform gap of the periodic spin-1 chain), `PptSquaredConjecture` (Choi-matrix form, over C),
`EntanglementOfPurificationAdditivity` (infimum form), `ManyCopyBellNonlocality` (collective POVMs, local polytope),
`NptBoundEntanglement` (distillability through the n-copy Schmidt-rank-2 criterion of Horodecki-Horodecki-Horodecki, cited
not proved), `AreaLawGapped2d` (finite subsets of Z^2, graph-connected interaction terms) and
`PureSpinStatesWignerNegativity` (explicit Stratonovich kernel, `j >= 1/2`).
They compile against the pinned Mathlib. Fidelity of each formal statement to the physics is a review question: the file header
says what is encoded and how, and each problem page has a "Fidelity notes" section saying what the statement does and does not
capture. A statement that cannot be stated faithfully (infinite-volume limits, QFT, unbounded operators, asymptotic rates) is not
frozen; its problem is moved to the `reviewed` tier instead.

Rules:
- A statement is frozen after review; changing it means a new problem version (`protocol_version` bump), not an edit.
- A solution may add lemmas freely but must not redefine anything from the statement file.

## Trust model (CI)

`verify.yml` checks out the PR in `pr/` and the BASE commit in `trusted/`. The frozen statement, its `.sha256`, the
checker script, the lakefile, manifest and toolchain all come from `trusted/`; a PR that edits them is ignored for checking
(and the records bot refuses to record a PR that changes anything but the submission file). Only a vetted
`Solutions/<Pid>.lean` is copied into the trusted tree, then built there with the Mathlib cache.
Theorem naming: module `<Pid>` has final theorem `<pid>_solved` (first letter lowercase), e.g. `mubDimensionSix_solved`.
The checker generates `example : <Pid>.Claim := <pid>_solved` (and the `¬` form) and runs `#print axioms`; only `propext`,
`Classical.choice`, `Quot.sound` are accepted. Comments are stripped by a real scanner (`--` line comments, nested `/- -/`,
strings), not a regex. Forbidden: `sorry admit axiom opaque native_decide implemented_by unsafe extern #eval macro/elab/syntax/initialize run_cmd`,
`set_option` other than `maxHeartbeats` and `maxRecDepth`, and imports other than Mathlib, Batteries, Aesop, Std and `Statements.<Pid>`.
Tests: `python3 -m unittest discover -s verify/lean/scripts`; the end-to-end self-test (reference proof accepted, `sorry`,
axiom and wrong-type proofs rejected) is the `lean-selftest` job. Verified once locally against the pinned toolchain with a
pre-existing Mathlib build (not downloaded for this project).

## Checker (`scripts/check_lean.py`)

`check_lean.py --trusted DIR --pr DIR [--lean] Pid...`: static checks (hash, imports, forbidden tokens, theorem name) and, with
`--lean`, the final theorem type and axioms through `lake env lean`. Exit 0 pass, 1 fail (one line per failure).
