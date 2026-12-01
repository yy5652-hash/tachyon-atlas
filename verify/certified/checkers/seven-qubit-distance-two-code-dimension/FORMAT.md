# Submission format: `seven-qubit-distance-two-code-dimension`

What is checked: an explicit code on 7 qubits of dimension `K >= 25` given by `K` exact vectors. The checker verifies,
in exact rational arithmetic, that the vectors are linearly independent and that all 21 single-qubit detection
conditions `P E P = c_E P` (`E` one of `X_j, Y_j, Z_j`) hold. The largest known dimension is 24, so an accepted file
is a new lower bound (`K` = 25 or 26) and must still be independently reviewed before the problem status changes.

What is NOT checked: any upper bound (excluding 25 or 26). Exclusions are `reviewed` by people.

File: JSON, at `verify/certified/submissions/seven-qubit-distance-two-code-dimension/<name>.json` (at most 8 MB):
`{"vectors": [ {"<7-bit string>": ["<re>", "<im>"], ...}, ... ]}` with 25 to 128 vectors. Amplitudes are exact rationals
written as strings (`"3"`, `"-1/2"`); qubit 0 is the leftmost bit; absent keys are zero; vectors need not be
normalized or orthogonal.

Exit codes of `python3 verify/run_checker.py seven-qubit-distance-two-code-dimension <file>`: 0 accepted, 1 rejected
(reason on the last line), 2 runner error (never counted as a rejection or an acceptance).

Sanity fixtures in `fixtures/` are toys: `toy_4_2_2_good.json` is the four-qubit `((4,4,2))` code, accepted only with
the local override `check.py --params 4,4,4,2 FILE`; the `neg_*.json` files must be rejected.
The checker version is `VERSION` in `check.py` (shared engine: `../_lib/klengine.py`).
