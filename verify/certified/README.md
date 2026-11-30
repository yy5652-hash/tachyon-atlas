# Certified verification tier (template)

Each certified problem `<id>` gets `checkers/<id>/check.py`:

    python3 check.py <submission-path>      # exit 0 = accepted, 1 = rejected; one-line reason on stdout

Rules for checkers: standard library only (or pinned deps listed in `checkers/<id>/requirements.txt`),
deterministic, exact or interval arithmetic (`fractions`, integers), no network, no writes outside a temp dir,
finish within the limits below. A checker verifies a certificate; it never searches for one.

Run through the sandbox runner, never directly on untrusted input:

    python3 verify/run_checker.py <id> <submission> [--timeout 60] [--mem-mb 512]

Exit codes: 0 accepted, 1 rejected, 2 runner error/timeout/limit hit. Limits are CPU time, wall time, address space,
no new files larger than 10 MB, and no network (see `run_checker.py` for what is enforced on each OS).
The only checker here, `example-sum-of-squares`, is for a fake problem and exists to test the runner.
