#!/usr/bin/env python3
"""Reproducibility harness for problems of tier `reproducible` (standard library only).

    repro.py check  DIR [--runs N]   re-run the submission in DIR and compare output hashes with its manifest
    repro.py freeze DIR              run once and write the output hashes into DIR/manifest.json (author's tool)

REPRODUCIBLE IS NOT CORRECT. Exit 0 ("reproduced") says only that the pinned environment, the run script and the
inputs give byte-identical outputs, so the run is repeatable. A bug, a bad model or a numerical artifact reproduces just
as faithfully. Nothing here decides whether a result is right; that stays with expert review.

Manifest (DIR/manifest.json):
  {"problem": "<id>", "protocol_version": 1,
   "environment": {"file": "requirements.lock", "sha256": "<hex>", "python": "3.12"},
   "run": ["python3", "run.py"],            # argv, executed with DIR copied to a fresh temporary directory
   "seed": 12345,                           # exported as REPRO_SEED; PYTHONHASHSEED is fixed to 0
   "timeout_s": 600,
   "inputs":  [{"path": "data/in.csv", "sha256": "<hex>"}],
   "outputs": [{"path": "out/result.json", "sha256": "<hex>"}]}
The environment file is a pip requirements file in which EVERY requirement is pinned with `==` (hashes via
`--hash=sha256:...` are encouraged); the harness checks the file's own hash and the pins, and that the running Python's
major.minor equals `python`. It does not install anything: the maintainer prepares the environment from the file.
Exit codes: 0 reproduced, 1 not reproduced (a hash differs, an output is missing, or the environment is not pinned),
2 harness or run error (crash, timeout, unreadable manifest); an error is never a verdict."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"
HEX = re.compile(r"[0-9a-f]{64}")
PIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9,._-]+\])?==[A-Za-z0-9][A-Za-z0-9._+!-]*(\s*;.*)?(\s+--hash=sha256:[0-9a-f]{64})*\s*\\?$")
MAX_TIMEOUT = 24 * 3600


class Fail(Exception):
    """Not reproduced (exit 1)."""


class Err(Exception):
    """Harness error (exit 2)."""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe(root, rel):
    """Resolve a manifest path inside root (no absolute paths, no `..`, no symlink escape)."""
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in Path(rel).parts:
        raise Err(f"bad path in manifest: {rel!r}")
    p = (root / rel).resolve()
    if root.resolve() not in p.parents:
        raise Err(f"path escapes the submission directory: {rel!r}")
    return p


def load_manifest(d):
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        env = m["environment"]
        run = m["run"]
        assert isinstance(m["problem"], str) and isinstance(env["file"], str) and isinstance(env["python"], str)
        assert isinstance(run, list) and run and all(isinstance(x, str) for x in run)
        assert isinstance(m.get("seed", 0), int) and not isinstance(m.get("seed", 0), bool)
        assert isinstance(m.get("timeout_s", 600), int) and 1 <= m.get("timeout_s", 600) <= MAX_TIMEOUT
        assert isinstance(m.get("inputs", []), list) and isinstance(m["outputs"], list)
        assert all(isinstance(o, dict) and isinstance(o.get("path"), str) for o in m["outputs"] + m.get("inputs", []))
    except (OSError, ValueError, KeyError, TypeError, AssertionError):
        raise Err("unreadable manifest.json (see the module docstring for the format)")
    return m


def check_environment(d, env, require_hash=True):
    f = safe(d, env["file"])
    if not f.is_file():
        raise Err(f"environment file missing: {env['file']}")
    if require_hash and env.get("sha256") != sha(f):
        raise Fail("environment file hash differs from the manifest")
    pins = 0
    for line in f.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("--hash=") or s.startswith("--"):
            continue
        if not PIN.match(s):
            raise Fail(f"environment line is not pinned with ==: {s!r}")
        pins += 1
    want = env["python"]
    have = f"{sys.version_info.major}.{sys.version_info.minor}"
    if want != have:
        raise Err(f"this Python is {have}, the manifest pins {want}")
    return pins


def check_inputs(d, m):
    for x in m.get("inputs", []):
        p = safe(d, x["path"])
        if not p.is_file():
            raise Fail(f"input missing: {x['path']}")
        if sha(p) != x.get("sha256"):
            raise Fail(f"input hash differs: {x['path']}")


def run_once(d, m):
    """Copy the submission to a fresh temp dir, run, return {output path: sha256}."""
    tmp = Path(tempfile.mkdtemp(prefix="repro-"))
    try:
        work = tmp / "work"
        shutil.copytree(d, work, symlinks=True, ignore=shutil.ignore_patterns("out"))
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp), "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
               "PYTHONHASHSEED": "0", "REPRO_SEED": str(m.get("seed", 0)), "OMP_NUM_THREADS": "1",
               "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run(m["run"], cwd=work, env=env, capture_output=True, text=True, timeout=m.get("timeout_s", 600))
        except subprocess.TimeoutExpired:
            raise Err("run timed out")
        except OSError as e:
            raise Err(f"cannot start the run command: {e}")
        if r.returncode != 0:
            raise Err(f"run exited with {r.returncode}: {r.stderr.strip()[-300:]}")
        out = {}
        for o in m["outputs"]:
            p = safe(work, o["path"])
            out[o["path"]] = sha(p) if p.is_file() else None
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check(d, runs=1):
    m = load_manifest(d)
    pins = check_environment(d, m["environment"])
    check_inputs(d, m)
    if not m["outputs"]:
        raise Err("manifest lists no outputs")
    first = None
    for i in range(runs):
        got = run_once(d, m)
        if first is not None and got != first:
            raise Fail("two runs of the same submission differ (not deterministic)")
        first = got
    for o in m["outputs"]:
        if not HEX.fullmatch(str(o.get("sha256", ""))):
            raise Err(f"manifest output has no sha256: {o.get('path')}")
        if first[o["path"]] is None:
            raise Fail(f"output not produced: {o['path']}")
        if first[o["path"]] != o["sha256"]:
            raise Fail(f"output hash differs: {o['path']}")
    return m, pins, runs


def freeze(d):
    m = load_manifest(d)
    f = safe(d, m["environment"]["file"])
    m["environment"]["sha256"] = sha(f)
    check_environment(d, m["environment"])
    for x in m.get("inputs", []):
        x["sha256"] = sha(safe(d, x["path"]))
    got = run_once(d, m)
    for o in m["outputs"]:
        if got[o["path"]] is None:
            raise Err(f"output not produced: {o['path']}")
        o["sha256"] = got[o["path"]]
    (d / "manifest.json").write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")
    return m


def main(argv):
    args = argv[1:]
    try:
        if len(args) >= 2 and args[0] == "check":
            runs = 1
            if "--runs" in args:
                runs = int(args[args.index("--runs") + 1])
                if not 1 <= runs <= 10:
                    raise Err("--runs must be 1..10")
            m, pins, n = check(Path(args[1]), runs)
            print(f"reproduced: {len(m['outputs'])} output hash(es) match over {n} run(s); environment pinned ({pins} requirement(s)). "
                  "This shows the run is repeatable, not that its result is correct.")
            return 0
        if len(args) == 2 and args[0] == "freeze":
            m = freeze(Path(args[1]))
            print(f"frozen: {len(m['outputs'])} output hash(es) written to manifest.json")
            return 0
        print(__doc__.split("\n\n")[0])
        return 2
    except Fail as e:
        print(f"not reproduced: {e}")
        return 1
    except (Err, ValueError, IndexError) as e:
        print(f"error: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
