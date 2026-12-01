---
id: unitary-derivation-of-thermalization
title: "Unitary derivation of thermalization"
field: stat-mech
tags: ["thermalization", "unitary dynamics", "many body local", "relaxation times", "nonintegrable"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry B5"
  url: "https://openquantumproblems.com/p/B5"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reviewed
contract: "A referee-accepted proof that local observables relax to the thermal ensemble for at least one fully specified nonintegrable local Hamiltonian and initial-state family, with relaxation-time bounds and a stated order of limits. Never marked solved automatically."
problem_status: open
status_note: "Partial progress recorded in the source catalogue (its status: improved)."
difficulty: 85
points: 85
prize: null
references:
  - "Jakšić, Pillet & Szczepanek, 'Approach to Equilibrium in Translation-Invariant Quantum Systems: Structural Results II' (2026 preprint, v1) (https://arxiv.org/abs/2610.21475v1)"
  - "Jakšić, Pillet & Szczepanek, 'Dynamical Conservation Laws in Quantum Spin Systems' (2026 preprint, v1) (https://arxiv.org/abs/2610.21489v1)"
  - "Saúl Pilatowsky-Cameo, Georgios Styliaris, Ainesh Bakshi, Daniel Malz, 'One-dimensional quantum Gibbs states in constant circuit depth' (2026 preprint, v1) (https://arxiv.org/abs/2609.35973v1)"
  - "Pilatowsky-Cameo & Choi, 'Quantum thermalization must occur in translation-invariant systems at high temperature', Nat. Commun. 17, 75 (published online 16 December 2025) (https://arxiv.org/abs/2409.07516)"
  - "Linden, Popescu, Short, Winter, 'Quantum mechanical evolution towards thermal equilibrium', PRE 79, 061103 (2009) (https://arxiv.org/abs/0812.2385)"
  - "Gogolin & Eisert, 'Equilibration, thermalisation, and the emergence of statistical mechanics in closed quantum systems', Rep. Prog. Phys. 79 (2016) (https://arxiv.org/abs/1503.07538)"
  - "Campbell et al., 'Roadmap on Quantum Thermodynamics', Quantum Sci. Technol. 11, 012501 (2026) — includes non-Abelian conservation-law questions (https://arxiv.org/abs/2504.20145)"
activity: []
credit: null
added: 2026-11-30
verified_by: none
checker_ready: false                # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 1
statement_frozen: 2026-11-30
---

## Statement
Fix a translation-invariant, nonintegrable local Hamiltonian and a family of initial states with low correlations and narrow energy density. Prove, from the microscopic unitary evolution alone, that local observables converge in time (or become close on most times) to the values predicted by the appropriate thermal ensemble. The proof must give explicit relaxation time scales, bounds on residual fluctuations, control of finite-size errors, and the ordering of the limits taken. Because closed systems recur, unrestricted global trace-norm convergence to a fixed state cannot be the target; conserved charges and symmetry sectors must be fixed, and deliberately stationary or atypical initial states excluded by the stated family.

## Background
Thermalization in isolated quantum systems concerns how unitary dynamics of a nonintegrable many-body system reproduces equilibrium predictions for local observables. This goes beyond treating the eigenstate thermalization hypothesis as an ansatz: it requires a derivation with quantitative time scales and finite-size control. Recurrences forbid naive global convergence, so the natural targets are local observables, time-averaged closeness, or convergence on most times rather than all times.

## What is known
- Equilibration-on-average theorems (Linden-Popescu-Short-Winter; reviewed by Gogolin-Eisert) bound fluctuations about a time-averaged state under effective-dimension and energy-gap assumptions (nondegenerate gaps, or a bounded number of degenerate gaps in refinements), but do not identify that state with a Gibbs ensemble or yield useful relaxation times.
- Controlled free and selected integrable quenches give generalized-ensemble results, not a universal relaxation theorem.
- Pilatowsky-Cameo and Choi proved thermalization must occur in translation-invariant systems at high temperature; Pilatowsky-Cameo, Styliaris, Bakshi and Malz extended local thermalization to all positive temperatures in one dimension for spin chains with nondegenerate gaps and maximally entropic low-complexity initial states, controlling ensemble/time-averaged deviations and finite-size errors but giving no general rate bound and not covering arbitrary states.
- Jaksic, Pillet and Szczepanek reduce thermalization to restoration of a local thermodynamic description and classification of local constants of motion; their companion paper proves the underlying finite-time conservation laws. This proves thermalization for no concrete model and gives no relaxation times.
- A non-Abelian subtarget remains: for models with conserved noncommuting charges, derive local equilibrium predictions and rate/finite-size bounds under a stated charge-preparation convention.

## What would count
A resolution needs a theorem meeting the contract for a concrete model, not merely structural reduction. No solution is claimed here.

## References
- Jakšić, Pillet & Szczepanek, 'Approach to Equilibrium in Translation-Invariant Quantum Systems: Structural Results II' (2026 preprint, v1) (https://arxiv.org/abs/2610.21475v1)
- Jakšić, Pillet & Szczepanek, 'Dynamical Conservation Laws in Quantum Spin Systems' (2026 preprint, v1) (https://arxiv.org/abs/2610.21489v1)
- Saúl Pilatowsky-Cameo, Georgios Styliaris, Ainesh Bakshi, Daniel Malz, 'One-dimensional quantum Gibbs states in constant circuit depth' (2026 preprint, v1) (https://arxiv.org/abs/2609.35973v1)
- Pilatowsky-Cameo & Choi, 'Quantum thermalization must occur in translation-invariant systems at high temperature', Nat. Commun. 17, 75 (published online 16 December 2025) (https://arxiv.org/abs/2409.07516)
- Linden, Popescu, Short, Winter, 'Quantum mechanical evolution towards thermal equilibrium', PRE 79, 061103 (2009) (https://arxiv.org/abs/0812.2385)
- Gogolin & Eisert, 'Equilibration, thermalisation, and the emergence of statistical mechanics in closed quantum systems', Rep. Prog. Phys. 79 (2016) (https://arxiv.org/abs/1503.07538)
- Campbell et al., 'Roadmap on Quantum Thermodynamics', Quantum Sci. Technol. 11, 012501 (2026) — includes non-Abelian conservation-law questions (https://arxiv.org/abs/2504.20145)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/B5*
