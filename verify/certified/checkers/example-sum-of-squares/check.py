#!/usr/bin/env python3
"""Example checker for a FAKE sample problem (not on the board):
'Write 2025 as a sum of two positive integer squares.'  Submission: JSON {"a": int, "b": int}."""
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    a, b = d["a"], d["b"]
    ok = type(a) is int and type(b) is int and a > 0 and b > 0 and a * a + b * b == 2025
except Exception as e:
    print(f"reject: unreadable submission ({type(e).__name__})"); sys.exit(1)
print("accept" if ok else "reject: a^2 + b^2 != 2025"); sys.exit(0 if ok else 1)
