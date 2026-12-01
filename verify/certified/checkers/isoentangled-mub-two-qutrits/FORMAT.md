# Submission format: `isoentangled-mub-two-qutrits`

What is checked: ten explicit orthonormal bases of C^3 (x) C^3 (nine vectors each), in exact arithmetic in a cyclotomic
field Q(zeta_n). The checker verifies (1) every basis is orthonormal (`<u|v> = delta`), (2) any two bases are mutually
unbiased (`|<u|v>|^2 = 1/9` for all 81 pairs, as an exact field identity) and (3) all 90 vectors have the same
entanglement spectrum: for each vector `u` with coefficient matrix `M[a][b] = u[3a+b]` the reduced state of the first
qutrit is `rho = M M^dagger`; the checker compares the exact coefficients `e2` (sum of the principal 2x2 minors of `rho`)
and `e3 = det rho` over all vectors (`e1 = tr rho = 1` follows from normalisation), which fixes the characteristic
polynomial and therefore the unordered eigenvalue list.

What is NOT checked: a proof that no such family exists. A rejection says only that this particular file is not a valid
construction. Entries must lie in a cyclotomic field `Q(zeta_n)` with `n <= 60` and degree `phi(n) <= 16` (so that exact arithmetic runs well inside the runner's time limit; for example n = 3, 4, 8, 12, 24, 60 are fine, a prime such as 59 is refused); a construction that needs other algebraic
numbers is outside this format (it can often be re-expressed in a larger cyclotomic field).

File: JSON, at `verify/certified/submissions/isoentangled-mub-two-qutrits/<name>.json` in your pull request (at most 8 MB).

```json
{"order": 3,
 "bases": [
   [ [ [[0, "1/3"]], [[1, "1/3"]], [[2, "1/3"]], [[0, "1/3"]], [[1, "1/3"]], [[2, "1/3"]], [[0, "1/3"]], [[1, "1/3"]], [[2, "1/3"]] ],
     "... 8 more vectors ..." ],
   "... 9 more bases ..." ]}
```

- `order`: the integer `n`, `1 <= n <= 60` with `phi(n) <= 16`; the field is `Q(zeta_n)` with `zeta_n = exp(2 pi i / n)`.
- `bases`: exactly 10 bases; each basis exactly 9 vectors; each vector exactly 9 amplitudes in the order
  `|00>, |01>, |02>, |10>, ..., |22>` (index `3a+b`, `a` = first qutrit, `b` = second).
- An amplitude is a list of `[exponent, rational]` terms meaning `sum rational * zeta_n^exponent` (empty list = 0).
  A rational is an integer string `"3"` or a fraction string `"-1/2"`. No decimals, no floats. Exponents may be any
  integers (reduced mod `n`). Vectors must be exactly normalised (norm 1), not merely up to a scalar.
- Note that `1/sqrt(3)`-type scalars are in `Q(zeta_n)` only for suitable `n` (for example `sqrt(3) = zeta_12 + zeta_12^-1`).

Exit codes of `python3 verify/run_checker.py isoentangled-mub-two-qutrits <file>`: 0 accepted, 1 rejected (reason on the
last line), 2 runner error (timeout, crash, missing verdict; never counted as a rejection or an acceptance).

Sanity fixtures in `fixtures/` are toys, not solutions: `toy_two_product_bases_good.json` (the computational basis and the
Fourier (x) Fourier basis, both product, hence trivially isoentangled) and `toy_one_entangled_basis_good.json` (one
maximally entangled basis) are accepted only with the local override `check.py --num-bases 2` (resp. `1`); the `neg_*.json`
files must be rejected: `neg_not_orthonormal` and `neg_biased` under `--num-bases 2`, `neg_spectrum_differs` (three bases,
each orthonormal and pairwise unbiased, but spectra `(1,0,0)` versus `(1/3,1/3,1/3)`) under `--num-bases 3`, and every
`neg*` and `toy_*` file under the real target of 10 bases (`neg10_*` are ten-basis files that fail the orthonormality
resp. unbiasedness test; the others fail on the count).
The checker version is `VERSION` in `check.py`.
