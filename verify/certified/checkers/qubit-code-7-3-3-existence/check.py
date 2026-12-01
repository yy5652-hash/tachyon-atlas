#!/usr/bin/env python3
"""Frozen checker for `qubit-code-7-3-3-existence` (existence side only): a rank-3 code on 7 qubits with exact
Knill-Laflamme conditions for every Pauli of weight 1 or 2. See FORMAT.md. Run through verify/run_checker.py."""
import os, sys
_here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_here, os.path.join(_here, "..", "_lib")]   # the runner copies klengine.py next to check.py
import klengine
VERSION = "1.0.0"
TARGET = {"n": 7, "min_k": 3, "max_k": 3, "dist": 3}
sys.exit(klengine.main(TARGET, sys.argv))
