---
id: neel-order-2d-heisenberg
title: "Néel order in the 2D spin-1/2 Heisenberg antiferromagnet"
field: many-body
tags: ["heisenberg antiferromagnet", "neel order", "mathematical physics", "spin systems"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry B17"
  url: "https://openquantumproblems.com/p/B17"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: "Lieb, open problem in Aizenman's list of open problems in mathematical physics, 27 January 1999"
verification_required: lean
contract: "A Lean-checked proof that the square-lattice spin-1/2 Heisenberg antiferromagnet has strictly positive staggered magnetization in the thermodynamic limit, at the isotropic point."
problem_status: claimed_resolved
status_note: "Chadha, Wang, Nosov, Scheer and Khalaf, arXiv:2611.03241v1 (2026 preprint), claim a bootstrap proof; this is a claim and has not been independently verified."
difficulty: 90
points: 90
prize: null
references:
  - "Lieb, 'Long Range Order for the Quantum Heisenberg Model', open problem in Aizenman's list of open problems in mathematical physics (27 January 1999) (https://web.math.princeton.edu/~aizenman/OpenProblems_MathPhys/9901.HeisenbergFerr.html)"
  - "Chadha, Wang, Nosov, Scheer & Khalaf, 'Establishing Néel order in the square-lattice antiferromagnetic Heisenberg model: a bootstrap proof' (2026 preprint, v1) (https://arxiv.org/abs/2611.03241v1)"
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Frozen Lean statement NeelOrder2dHeisenberg.Claim added (finite even L x L tori, every ground state, `<M_x^2> >= c L^4` for all large even L); protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: true                 # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
Consider the spin-$1/2$ Heisenberg antiferromagnet with nearest-neighbour couplings on the square lattice $\mathbb Z^2$. On growing even square tori $\Lambda$, let $M_x=\sum_{j\in\Lambda}(-1)^{j_1+j_2}S_j^x$ be the staggered magnetization in the $x$ direction. The problem is to prove Néel long-range order, i.e. that the ground-state expectation $\langle M_x^2\rangle_\Lambda/|\Lambda|^2$ has a strictly positive lower limit as the volume grows. The finite-volume symmetric ground state may have zero mean staggered magnetization even when this order is present; spontaneous magnetization is an infinite-volume notion.

## Background
This model is a parent model of the cuprate superconductors. Its Néel long-range order has very strong numerical support but has resisted a proof. Dyson, Lieb and Simon (1978) established long-range order at positive temperature for large spin, using reflection positivity and infrared bounds.

## What is known
- Neves and Perez proved ground-state Néel order in two dimensions for spin $S\ge1$ (1986).
- Kennedy, Lieb and Shastry proved order for spin $1/2$ on the cubic lattice, including weakly coupled layers with interlayer ratio $0.16\le r\le1$.
- For the two-dimensional spin-$1/2$ model, Kennedy, Lieb and Shastry derived short-distance correlator inequalities, each sufficient for order but not verified at the time.
- Lieb's 1999 problem list records the two-dimensional spin-$1/2$ ground-state question as Problem B.

## What would count
A resolution requires a rigorous proof, at the lean tier, that the stated positive lower limit exists at the isotropic point. The claimed solution by Chadha, Wang, Nosov, Scheer and Khalaf offers a bootstrap (semidefinite) method generalizing the Kennedy-Lieb-Shastry inequalities, giving positive lower bounds for a discrete set of anisotropies in $[0,2]$ including the isotropic point, with numerical bounds converted into exact rational certificates presented as a complete computer-assisted proof. That claim is not independently verified here; it is not peer reviewed and its certificates were not rerun. Confirmation would require independent checking of the rational certificates and validation of the bootstrap argument and its conversion to exact bounds.

Lean checking: the frozen statement is `NeelOrder2dHeisenberg.Claim` in `verify/lean/Statements/NeelOrder2dHeisenberg.lean`. A submission proves `Claim` or `not Claim`.

### Fidelity notes
- Encoded: the spin-1/2 Heisenberg model with bonds `j~j+e1` and `j~j+e2` on the periodic `L x L` torus (explicit Pauli/2 matrices, `S_i.S_j = S^x S^x + S^y S^y + S^z S^z`, antiferromagnetic sign `+1`), the staggered `M_x = sum_j (-1)^(j1+j2) S^x_j`, and the claim `exists c>0, L0: for all even L >= L0 and every ground state psi, <psi|M_x^2|psi> >= c L^4`, i.e. a positive lower limit of `<M_x^2>/|Lambda|^2` as in the Statement above.
- Ground states are the unit vectors minimising the energy over unit vectors. On even tori the ground state is unique up to a phase (Marshall-Lieb-Mattis), so quantifying over every ground state is the same claim; it is never weaker.
- Not encoded: the infinite-volume state and spontaneous magnetization. The contract's phrase "strictly positive staggered magnetization in the thermodynamic limit" is read as the finite-volume order parameter of the Statement (the problem text itself notes that the symmetric finite-volume ground state has zero mean magnetization), not as a symmetry-broken infinite-volume expectation. Other boundary conditions and other directions of `M` are not covered (by SU(2) symmetry `M_x`, `M_y`, `M_z` agree).
- `L = 2` and small `L` (double bonds on the torus) are excluded by `L0` and play no role.

## References
- Lieb, 'Long Range Order for the Quantum Heisenberg Model', open problem in Aizenman's list of open problems in mathematical physics (27 January 1999) (https://web.math.princeton.edu/~aizenman/OpenProblems_MathPhys/9901.HeisenbergFerr.html)
- Chadha, Wang, Nosov, Scheer & Khalaf, 'Establishing Néel order in the square-lattice antiferromagnetic Heisenberg model: a bootstrap proof' (2026 preprint, v1) (https://arxiv.org/abs/2611.03241v1)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/B17*
