# Submission format: `qubit-code-7-3-3-existence`

What is checked: an explicit rank-3 code on 7 qubits (a `((7,3,3))` code, stabilizer or not) given by three exact
vectors. The checker verifies, in exact rational arithmetic, that the three vectors are linearly independent and that
the Knill-Laflamme condition `P E P = c_E P` holds for **every** one of the 210 Pauli operators `E` of weight 1 or 2
(21 of weight 1, 189 of weight 2), where `P` is the projector onto their span.

What is NOT checked: a proof that no such code exists. That side is `reviewed` by people, not by this checker. A
rejection by this checker says only that this particular file is not a valid code.

File: JSON, at `verify/certified/submissions/qubit-code-7-3-3-existence/<name>.json` in your pull request (at most 8 MB).

```json
{"vectors": [
  {"0000000": ["1", "0"], "1111111": ["-1/2", "3/4"]},
  {"0000011": ["1", "0"]},
  {"1010101": ["0", "1"]}
]}
```

- `vectors`: exactly 3 objects. Each maps a 7-character bit string (qubit 0 is the leftmost character) to an
  amplitude `[re, im]`; absent keys are zero.
- An amplitude part is an exact rational: an integer string `"3"` or a fraction string `"-1/2"`. No decimals, no floats.
- Vectors need not be normalized or orthogonal, only linearly independent.

Exit codes of `python3 verify/run_checker.py qubit-code-7-3-3-existence <file>`: 0 accepted, 1 rejected (reason on the
last line), 2 runner error (timeout, crash, missing verdict; never counted as a rejection or an acceptance).

Sanity fixtures in `fixtures/` are toys, not solutions: `toy_5_1_3_good.json` is the five-qubit `((5,2,3))` code, accepted
only with the local override `check.py --params 5,2,2,3 FILE`; the `neg_*.json` files must be rejected.
The checker version is `VERSION` in `check.py` (shared engine: `../_lib/klengine.py`).
