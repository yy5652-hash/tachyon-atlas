# Certified verification tier (template)

Each certified problem `<id>` gets `checkers/<id>/check.py`:

    python3 check.py <submission-path>      # exit 0 = accepted, 1 = rejected; one-line reason on stdout

Rules for checkers: standard library only (or pinned deps listed in `checkers/<id>/requirements.txt`),
deterministic, exact or interval arithmetic (`fractions`, integers), no network, no writes outside a temp dir,
finish within the limits below. A checker verifies a certificate; it never searches for one.

Run through the sandbox runner, never directly on untrusted input:

    python3 verify/run_checker.py <id> <submission> [--timeout 60] [--mem-mb 512]

Exit codes: 0 accepted, 1 rejected, 2 runner error (crash, signal, timeout, limit hit, missing verdict). A checker must print a last line starting `accept` (exit 0) or `reject` (exit 1); an uncaught exception exits 1 without that line and is therefore an error, never a rejection. `selftest-crash` and `selftest-fork` check this in CI. RLIMIT_NPROC stops fork bombs. Limits are CPU time, wall time, address space,
no new files larger than 10 MB, and no network (see `run_checker.py` for what is enforced on each OS).
`example-sum-of-squares` is for a fake problem and exists to test the runner.
Real checkers: `qubit-code-7-3-3-existence` and `seven-qubit-distance-two-code-dimension` (exact Knill-Laflamme / error-detection
check of an explicit code over the Gaussian rationals, shared engine `checkers/_lib/klengine.py`, which the runner copies next to
`check.py`). Also `isoentangled-mub-two-qutrits` (exact check of ten explicit pairwise unbiased bases of C^3 (x) C^3 over a cyclotomic field, with the entanglement-spectrum comparison done exactly, existence side only; self-contained `check.py`). Each has a `FORMAT.md` describing the submission file and `fixtures/` with toy sanity objects (not solutions): a
known small code accepted only through a local override (`--params`, or `--num-bases` for the qutrit checker), and negatives that must exit 1.
Submissions go in a pull request as `verify/certified/submissions/<id>/<name>.json`; CI runs the checker from the BASE commit.
Tests: `python3 -m unittest discover -s verify/certified`.
