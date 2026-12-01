#!/usr/bin/env python3
"""Lean solution checker. Trust model: the frozen statement, its hash and THIS script come from the trusted base
commit (in CI: a checkout of the base ref in its own directory); the solution comes from the PR tree and is
never trusted. Build and axiom checks run in the trusted tree with only the vetted solution file copied in.

Usage:
  check_lean.py --trusted DIR --pr DIR [--lean] Pid [Pid ...]
    --trusted  repo checkout of the base ref (statements, hashes, lakefile live here)
    --pr       repo checkout holding the proposed Solutions/<Pid>.lean (default: same as --trusted)
    --lean     also run `lake env lean` in the trusted tree (needs Lean installed): final theorem type and
               `#print axioms` (only propext, Classical.choice, Quot.sound allowed)
Convention: module <Pid> (CamelCase of the problem id) -> final theorem `<pid>_solved`, where <pid> is <Pid> with
a lowercase first letter, proving `<Pid>.Claim` or `¬ <Pid>.Claim`. Exit 0 pass, 1 fail (one line per failure)."""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN = re.compile(
    r"(?<![\w.'])(sorry|admit|axiom|opaque|native_decide|implemented_by|unsafe|"
    r"run_cmd|run_elab|run_meta|elab|elab_rules|macro|macro_rules|syntax|initialize|builtin_initialize|"
    r"extern|open_private|import_private|ofReduceBool|reduceBool)(?![\w'])|#eval|#reduce|@\[extern"
    r"|(?<![\w.'])set_option\s+(?!maxHeartbeats\b|maxRecDepth\b)")
ALLOWED_IMPORT = re.compile(r"(Mathlib|Batteries|Aesop|Std|Init)(\.[\w.]+)?")
MOD_RE = re.compile(r"[A-Z][A-Za-z0-9]*")


def strip_comments(src):
    """Remove Lean comments and string/char literal contents without regex backtracking tricks.
    `-- ...` to end of line; `/- ... -/` (including `/-- doc -/`) NESTS; markers inside strings are not
    comments; string contents are blanked. Raises ValueError for an unterminated block comment or string."""
    out, i, n = [], 0, len(src)
    while i < n:
        c, two = src[i], src[i:i + 2]
        if two == "--":
            while i < n and src[i] != "\n":
                i += 1
        elif two == "/-":
            depth, i = 1, i + 2
            while i < n and depth:
                if src.startswith("/-", i):
                    depth, i = depth + 1, i + 2
                elif src.startswith("-/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            if depth:
                raise ValueError("unterminated block comment")
            out.append(" ")
        elif c == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            if i >= n:
                raise ValueError("unterminated string literal")
            i += 1
            out.append('""')
        elif c == "'" and re.match(r"'(\\.|[^\\'\n])'", src[i:i + 4]):
            i += len(re.match(r"'(\\.|[^\\'\n])'", src[i:i + 4]).group(0))
            out.append("' '")
        else:
            out.append(c)
            i += 1
    return "".join(out)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def static_check(mod, trusted, pr):
    """Static checks; returns a list of error strings. Statement and hash are read from `trusted` only."""
    errs = []
    if not MOD_RE.fullmatch(mod):
        return [f"{mod!r}: not a valid module name"]
    tl, pl = Path(trusted) / "verify" / "lean", Path(pr) / "verify" / "lean"
    st, hf = tl / "Statements" / f"{mod}.lean", tl / "Statements" / f"{mod}.sha256"
    so = pl / "Solutions" / f"{mod}.lean"
    if not (st.is_file() and hf.is_file()):
        return [f"{mod}: no frozen statement or .sha256 in the trusted base (new statements need a maintainer commit first)"]
    if so.is_symlink() or not so.is_file():
        return [f"{mod}: Solutions/{mod}.lean missing in the PR tree (or a symlink, which is not allowed)"]
    words = hf.read_text().split()
    if not words or sha(st) != words[0]:
        errs.append(f"{mod}: trusted statement does not match its trusted hash (maintainer problem)")
    for ext in ("lean", "sha256"):  # a PR must not carry a different statement or hash
        a, b = pl / "Statements" / f"{mod}.{ext}", tl / "Statements" / f"{mod}.{ext}"
        if a.exists() and a.read_bytes() != b.read_bytes():
            errs.append(f"{mod}: PR changes frozen Statements/{mod}.{ext}")
    if not re.search(r"\bClaim\b", strip_comments(st.read_text())):
        errs.append(f"{mod}: trusted statement defines no `Claim`")
    try:
        text = strip_comments(so.read_text())
    except ValueError as e:
        return errs + [f"{mod}: {e}"]
    imports = re.findall(r"^[ \t]*import[ \t]+([\w.]+)", text, re.M)
    if f"Statements.{mod}" not in imports:
        errs.append(f"{mod}: solution must import Statements.{mod}")
    for imp in imports:
        if imp != f"Statements.{mod}" and not ALLOWED_IMPORT.fullmatch(imp):
            errs.append(f"{mod}: import {imp} not allowed (only Statements.{mod}, Mathlib, Batteries, Aesop, Std)")
    for m in FORBIDDEN.finditer(text):
        errs.append(f"{mod}: forbidden token {m.group(0)!r}")
    thm = mod[0].lower() + mod[1:] + "_solved"
    if not re.search(rf"^\s*(?:@\[[^\]]*\]\s*)*theorem\s+{re.escape(thm)}\b", text, re.M):
        errs.append(f"{mod}: no top-level `theorem {thm}`")
    return errs


def parse_axioms(output, name):
    """Axioms listed by `#print axioms name`, or None if the output has no such line.
    Formats: "'n' depends on axioms: [a, b]" and "'n' does not depend on any axioms"."""
    m = re.search(rf"'?{re.escape(name)}'? depends on axioms: \[(.*?)\]", output, re.S)
    if m:
        return {a.strip() for a in m.group(1).split(",") if a.strip()}
    if re.search(rf"'?{re.escape(name)}'? does not depend on any axioms", output):
        return set()
    return None


def lean_check(mod, trusted):
    """Needs Lean. Runs in the TRUSTED tree (the vetted solution was copied in): the final theorem must have type
    `Mod.Claim` or `¬ Mod.Claim`, and its axioms must be allowed."""
    errs, thm, ld = [], mod[0].lower() + mod[1:] + "_solved", Path(trusted).resolve() / "verify" / "lean"   # resolved: cwd changes below
    probe = ld / "Solutions" / f"_Check{mod}.lean"
    src = lambda ty: f"import Solutions.{mod}\nexample : {ty} := {thm}\n#print axioms {thm}\n"
    results = {}
    for tag, ty in (("claim", f"{mod}.Claim"), ("negation", f"¬ {mod}.Claim")):
        probe.write_text(src(ty), encoding="utf-8")
        try:
            r = subprocess.run(["lake", "env", "lean", str(probe)], cwd=ld, capture_output=True, text=True, timeout=1800)
        finally:
            if probe.exists():
                probe.unlink()
        results[tag] = r
    ok = [t for t, r in results.items() if r.returncode == 0]
    if not ok:
        errs.append(f"{mod}: `{thm}` has neither type {mod}.Claim nor ¬ {mod}.Claim")
        return errs
    if len(ok) == 2:
        errs.append(f"{mod}: `{thm}` proves both Claim and ¬Claim (inconsistent; reject)")
    axioms = parse_axioms(results[ok[0]].stdout + results[ok[0]].stderr, thm)
    if axioms is None:
        errs.append(f"{mod}: could not read `#print axioms {thm}` output")
    else:
        bad = axioms - ALLOWED_AXIOMS
        if bad:
            errs.append(f"{mod}: uses disallowed axioms {sorted(bad)}")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--trusted", required=True)
    ap.add_argument("--pr")
    ap.add_argument("--lean", action="store_true")
    ap.add_argument("mods", nargs="+")
    a = ap.parse_args(argv)
    pr = a.pr or a.trusted
    bad = []
    for m in a.mods:
        e = static_check(m, a.trusted, pr)
        if not e and a.lean:
            e = lean_check(m, a.trusted)
        bad += e
    print("\n".join(bad) if bad else "checks passed" + ("" if a.lean else " (static only; lake build and axioms run with --lean)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
