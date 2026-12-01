---
id: bec-fixed-density
title: "Bose–Einstein condensation at fixed density"
field: stat-mech
tags: ["bose einstein condensation", "dilute bose gas", "one body density matrix", "thermodynamic limit", "hard core potentials"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry B13"
  url: "https://openquantumproblems.com/p/B13"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reviewed
contract: "A complete written proof, accepted after independent review (a Lean proof is welcome but not required), that the zero-temperature homogeneous 3D Bose gas at small fixed gas parameter has a one-body density matrix with largest eigenvalue at least cN, for the stated class of potentials including hard cores."
problem_status: open
status_note: "Partial progress recorded in the source catalogue (its status: improved)."
difficulty: 92
points: 92
prize: null
references:
  - "Solovej, 'Mathematical physics of dilute Bose gases', C. R. Physique 26, 339–348 (2025), sections 5 and 8 (https://comptes-rendus.academie-sciences.fr/physique/item/10.5802/crphys.247.pdf)"
  - "OpenAI, 'A density-uniform condensate bound for dilute Bose gases' (OpenAI Math Release manuscript, dated 27 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/A-density-uniform-condensate-bound-for-dilute-Bose-gases-September-27-2026/paper.pdf)"
  - "OpenAI, 'Ground-state condensation in the dilute hard-sphere gas' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Ground-state-condensation-in-the-dilute-hard-sphere-gas-September-24-2026/paper.pdf)"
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
Consider a homogeneous three-dimensional Bose gas in a periodic box of side $L$ with $N$ particles, fixed density $\rho=N/L^3$, and a fixed nonnegative radial finite-range two-body potential having positive scattering length $a$. Admissible interactions include singular ones such as hard cores. The problem is to prove, at zero temperature in the thermodynamic limit ($N,L\to\infty$ with $N/L^3=\rho$ fixed), that the largest eigenvalue of the one-body density matrix is at least $cN$ for some $c>0$, for all sufficiently small fixed gas parameter $\rho a^3>0$. This is a fixed-density (not mean-field or Gross-Pitaevskii scaling) condensation statement.

## Background
Bose-Einstein condensation at fixed density means the largest eigenvalue of the one-body density matrix is of order $N$ in the homogeneous thermodynamic limit, with periodic boxes, fixed kinetic-energy normalization, and fixed potential as the box grows. Rigorous energy asymptotics and condensation theorems exist in other scaling regimes, but they do not by themselves yield a macroscopic one-body eigenvalue in this homogeneous fixed-density limit. Solovej separates the energy expansion from the condensation question. The target class includes singular radial interactions, which the announced results do not fully cover.

## What is known
- OpenAI (2026a) claims a density-uniform condensate bound: for every bounded, measurable, nonnegative, radial finite-range potential not almost everywhere zero, a uniform lower bound on constant-orbital condensate fraction for small fixed densities and temperatures $0\le T\le\rho^2$, including the zero-temperature state. Not peer reviewed.
- OpenAI (2026b) claims ground-state condensation in the dilute hard-sphere gas with a fraction independent of the gas parameter. Not peer reviewed.
- Companion manuscripts claim positive-temperature condensation and Bogoliubov depletion asymptotics for hard spheres and fixed bounded repulsive potentials; the depletion manuscript assumes radiality and boundedness. Not peer reviewed.
- OpenAI states an unreleased internal model produced the collection; a Lean formalization covers uniform ground-state condensation for hard spheres only, not the bounded-potential theorem or depletion asymptotics, and was not rebuilt here.
- Solovej (2025) presents rigorous energy asymptotics and condensation in other regimes without implying the fixed-density one-body eigenvalue.

## What would count
A rigorous proof covering the full admissible class, including singular interactions such as hard cores, at zero temperature and fixed density, establishing the $cN$ lower bound uniformly for small fixed $\rho a^3$. The announced bounded-potential and hard-sphere results do not establish the target for the entire class; the claims are not independently verified here. Confirmation would require independent peer assessment and verification of any Lean formalization scope.

## References
- Solovej, 'Mathematical physics of dilute Bose gases', C. R. Physique 26, 339–348 (2025), sections 5 and 8 (https://comptes-rendus.academie-sciences.fr/physique/item/10.5802/crphys.247.pdf)
- OpenAI, 'A density-uniform condensate bound for dilute Bose gases' (OpenAI Math Release manuscript, dated 27 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/A-density-uniform-condensate-bound-for-dilute-Bose-gases-September-27-2026/paper.pdf)
- OpenAI, 'Ground-state condensation in the dilute hard-sphere gas' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Ground-state-condensation-in-the-dilute-hard-sphere-gas-September-24-2026/paper.pdf)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/B13*
