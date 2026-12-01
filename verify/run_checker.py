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


def net_prefix():
    """Command prefix that runs a program without network, or None. Each candidate is probed with `true`."""
    if not (sys.platform.startswith("linux") and shutil.which("unshare")):
        return None
    cands = [["unshare", "-n"], ["unshare", "-rn"]]
    if shutil.which("sudo") and shutil.which("setpriv"):
        cands.append(["sudo", "-n", "unshare", "-n", "setpriv", f"--reuid={os.getuid()}", f"--regid={os.getgid()}", "--clear-groups"])
    for c in cands:
        try:
            if subprocess.run(c + ["true"], capture_output=True, timeout=10).returncode == 0:
                return c
        except (OSError, subprocess.TimeoutExpired):
            pass
    return None


def verdict(returncode, out):
    """'accept' / 'reject' / None (error) under the checker protocol described above."""
    last = out.strip().splitlines()[-1].strip().lower() if out.strip() else ""
    if returncode == 0 and last.startswith("accept"):
        return "accept"
    if returncode == 1 and last.startswith("reject"):
        return "reject"
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id"); ap.add_argument("submission")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--mem-mb", type=int, default=512)
    ap.add_argument("--nproc", type=int, default=32, help="RLIMIT_NPROC for the checker's user")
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
    pre = net_prefix()
    if pre:
        cmd = pre + cmd
    elif not a.allow_no_netisolation:
        print("no network isolation available here; use CI/Linux or --allow-no-netisolation for local tests", file=sys.stderr)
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
        # RLIMIT_NPROC counts every process of this uid (CI runners already have many), so allow
        # the processes that exist now plus a.nproc more for the checker.
        uid, have = os.getuid(), 0
        if os.path.isdir('/proc'):
            for d in os.listdir('/proc'):
                if not d.isdigit():
                    continue
                try:
                    if os.stat('/proc/' + d).st_uid == uid:
                        have += 1
                except OSError:
                    pass  # process exited while counting
        have += 16  # headroom for sudo/unshare/setpriv in the chain
        try: resource.setrlimit(resource.RLIMIT_NPROC, (have + a.nproc, have + a.nproc))
        except (ValueError, OSError, AttributeError): pass
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(sub, Path(tmp) / "submission")
        cmd[-1] = str(Path(tmp) / "submission")
        shutil.copy(check, Path(tmp) / "check.py"); cmd[cmd.index(str(check))] = str(Path(tmp) / "check.py")
        for lib in sorted((ROOT / "_lib").glob("*.py")):    # shared engines (trusted, from the same checkout)
            shutil.copy(lib, Path(tmp) / lib.name)
        p = subprocess.Popen(cmd, cwd=tmp, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, preexec_fn=limits)
        try:
            out, err = p.communicate(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid, 9)
            except ProcessLookupError: pass
            p.communicate(); print("runner: timeout", file=sys.stderr); return 2
    print(out.strip()[:500])
    v = verdict(p.returncode, out)
    if v:
        return 0 if v == "accept" else 1
    print(f"runner: checker crashed, hit a limit or gave no verdict (code {p.returncode}) {err.strip()[-200:]}", file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
