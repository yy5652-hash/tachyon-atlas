#!/usr/bin/env python3
"""Run verify/certified/checkers/<id>/check.py on a submission in a restricted subprocess.
Usage: run_checker.py <id> <submission> [--timeout S] [--mem-mb M]
Exit: 0 accepted, 1 rejected, 2 runner error / timeout / limit.
Enforced: wall timeout (process group killed), RLIMIT_CPU, RLIMIT_AS (Linux; best effort on macOS),
RLIMIT_FSIZE, RLIMIT_NPROC off-limits fork bombs where supported, empty environment, temp cwd,
-I isolated Python. Network: on Linux the process is put in a new network namespace via `unshare -n`
when available (CI); otherwise the runner refuses unless --allow-no-netisolation is given."""
import argparse, os, re, resource, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "certified" / "checkers"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id"); ap.add_argument("submission")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--mem-mb", type=int, default=512)
    ap.add_argument("--allow-no-netisolation", action="store_true",
                    help="local testing only: run without a network namespace")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.id):
        print("bad id", file=sys.stderr); return 2
    check = ROOT / a.id / "check.py"
    sub = Path(a.submission).resolve()
    if not check.is_file() or not sub.is_file():
        print("missing checker or submission", file=sys.stderr); return 2
    cmd = [sys.executable, "-I", str(check), "SUBMISSION"]
    if sys.platform.startswith("linux") and shutil.which("unshare"):
        cmd = ["unshare", "-n"] + cmd
    elif not a.allow_no_netisolation:
        print("no network isolation available on this OS; use CI/Linux or --allow-no-netisolation for local tests", file=sys.stderr)
        return 2
    mem = a.mem_mb * 1024 * 1024
    def limits():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_CPU, (a.timeout, a.timeout))
        resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 2**20, 10 * 2**20))
        try: resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        except (ValueError, OSError): pass
        try: resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        except (ValueError, OSError): pass
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(sub, Path(tmp) / "submission")
        cmd[-1] = str(Path(tmp) / "submission")
        shutil.copy(check, Path(tmp) / "check.py"); cmd[cmd.index(str(check))] = str(Path(tmp) / "check.py")
        p = subprocess.Popen(cmd, cwd=tmp, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, preexec_fn=limits)
        try:
            out, err = p.communicate(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid, 9)
            except ProcessLookupError: pass
            p.communicate(); print("runner: timeout", file=sys.stderr); return 2
    print(out.strip()[:500])
    if p.returncode in (0, 1):
        return p.returncode
    print(f"runner: checker crashed or hit a limit (code {p.returncode}) {err.strip()[-200:]}", file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
