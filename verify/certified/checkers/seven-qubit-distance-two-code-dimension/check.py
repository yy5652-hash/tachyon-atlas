#!/usr/bin/env python3
"""Frozen checker for `seven-qubit-distance-two-code-dimension` (construction side): a code on 7 qubits of dimension
K >= 25 (the known maximum is 24) that detects every single-qubit error, exactly. See FORMAT.md."""
import os, sys
_here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_here, os.path.join(_here, "..", "_lib")]   # the runner copies klengine.py next to check.py
import klengine
VERSION = "1.0.0"
TARGET = {"n": 7, "min_k": 25, "max_k": 128, "dist": 2}
sys.exit(klengine.main(TARGET, sys.argv))
