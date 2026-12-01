# Reproducibility harness (tier `reproducible`)

**Reproducible is not correct.** `repro.py check` answers one question: does the pinned environment, the run script and
the inputs give byte-identical outputs? A bug, a bad model or a numerical artifact reproduces just as faithfully. There is
no automatic verdict on whether a result is right; `checker_ready` stays `false` for this tier and a record needs the
`/approve` reviews described in `MAINTAINERS.md`. This tool is for those reviewers (and for authors preparing a submission).

    python3 verify/reproducible/repro.py freeze DIR          # author: run once, write output hashes into DIR/manifest.json
    python3 verify/reproducible/repro.py check  DIR --runs 2 # reviewer: re-run in a fresh temp copy and compare hashes

Exit codes: 0 reproduced, 1 not reproduced, 2 harness or run error (crash, timeout, bad manifest, wrong Python).

A submission directory holds `manifest.json`, the pinned environment file, the run script, any inputs and (after a run) the
outputs. The manifest names: the problem id and `protocol_version`; the environment file with its SHA-256 and the Python
`major.minor`; the run command (argv); the seed (exported as `REPRO_SEED`; `PYTHONHASHSEED=0`, single-threaded BLAS,
`TZ=UTC`, `LC_ALL=C` are fixed by the harness); a timeout; input files with SHA-256; output files with SHA-256.
The environment file is a pip requirements file with every requirement pinned `name==version` (add
`--hash=sha256:...` for byte-level pinning); the harness checks the file hash and the pins but installs nothing: the
reviewer builds the environment from that file. The run happens in a fresh temporary copy with a minimal environment
(no inherited variables except `PATH`); the harness does not isolate the network, so reviewers should run it offline.
`--runs N` repeats the run and requires identical outputs each time (a determinism check).

Floating-point output that depends on the CPU, BLAS build or thread count will not reproduce across machines: record the
platform in the submission and write results with fixed formatting, or hash a rounded summary. For a long computation
write output hashes of the final artefacts only (the harness hashes files, it does not compare numbers).

`examples/toy` is a sanity object (a seeded integer sequence), not a solution to any problem. Tests:
`python3 -m unittest discover -s verify/reproducible`.
