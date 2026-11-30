#!/usr/bin/env python3
"""Stub of the Lean checker. See verify/lean/README.md for the spec. Usage: check_lean.py <PidModule> ...
Static checks (hash, forbidden tokens) are implemented; the lake build / axiom listing is left to CI."""
import hashlib, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|unsafe)\b|@\[extern")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}

def check(pid):
    errs = []
    st, so, hf = (ROOT / "Statements" / f"{pid}.lean", ROOT / "Solutions" / f"{pid}.lean", ROOT / "Statements" / f"{pid}.sha256")
    if not (st.exists() and so.exists() and hf.exists()):
        return [f"{pid}: missing statement, solution or .sha256"]
    if hashlib.sha256(st.read_bytes()).hexdigest() != hf.read_text().split()[0]:
        errs.append(f"{pid}: statement differs from the frozen hash")
    text = re.sub(r"--.*|/-.*?-/", "", so.read_text(), flags=re.S)
    if f"import Statements.{pid}" not in text:
        errs.append(f"{pid}: solution must import Statements.{pid}")
    for m in FORBIDDEN.finditer(text):
        errs.append(f"{pid}: forbidden token {m.group(0)!r}")
    return errs

if __name__ == "__main__":
    bad = [e for pid in sys.argv[1:] for e in check(pid)]
    print("\n".join(bad) if bad else "static checks passed (lake build and #print axioms run in CI)")
    sys.exit(1 if bad else 0)
