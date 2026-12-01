---
id: ppt-squared-conjecture
title: "PPT-squared conjecture"
field: quantum-information
tags: ["ppt channels", "entanglement breaking", "channel composition"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry C12"
  url: "https://openquantumproblems.com/p/C12"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: "Problem G of the report of the 2012 Banff workshop \"Operator structures in quantum information theory\" (BIRS 12w5084)"
verification_required: lean
contract: "A machine-checked proof that the composition of any two compatible PPT channels is entanglement breaking, or an explicit pair of complex finite-dimensional PPT channels (with a Lean-checked or exactly verified argument) whose composition is not."
problem_status: claimed_resolved
status_note: "OpenAI, \"Entanglement with zero distillable secret key in local dimension ten\" (OpenAI Math Release, GitHub, public 6 October 2026), claims a counterexample; this is a claim, not independently verified."
difficulty: 55
points: 55
prize: null
references:
  - "Christandl, Müller-Hermes & Wolf, 'When Do Composed Maps Become Entanglement Breaking?', Annales Henri Poincaré (2019) (https://arxiv.org/abs/1807.01266)"
  - "OpenAI, 'Entanglement with zero distillable secret key in local dimension ten' (OpenAI Math Release manuscript, dated 27 September 2026; public 6 October 2026) — Theorems 1.2 and 1.3 (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Entanglement-with-zero-distillable-secret-key-in-local-dimension-ten-September-27-2026/paper.pdf)"
  - "Prudhoe, 'Entanglement Breaking Structure of Cartan-Covariant Quantum Channels' (2026 revision, v3) (https://arxiv.org/abs/2501.03959)"
  - "Park, 'k-Positivity and high-dimensional bound entanglement under symplectic group symmetries' (2026 preprint) (https://arxiv.org/abs/2602.09860)"
  - "An & Lee, 'Beyond the Positive Partial Transpose Squared Conjecture: The Qutrit Case' (2026 preprint) (https://arxiv.org/abs/2607.15947)"
  - "Park, 'Every PPT channel has finite entanglement breaking index' (2026 preprint, v2) (https://arxiv.org/abs/2608.13551v2)"
  - "Chiribella, Davidson, Paulsen & Rahaman, 'Positive maps and entanglement in real Hilbert spaces' (real-analogue counterexample) (https://arxiv.org/abs/2207.02510)"
  - "Turturean & Bao, 'Entanglement Breaking after 2(d−1) PPT Maps' (PSI paper, repository snapshot of 23 October 2026; GitHub, not peer reviewed) (https://github.com/physical-superintelligence/oqp-batch-2026/blob/7049357c42a8fe85262da08fdc10d57b4d9e67a0/ppt-composition-bound/paper/ppt-composition-bound.pdf)"
  - "PSI, Lean 4 formalization of the 2(d−1) bound (statement map in docs/FIDELITY.md) (https://github.com/physical-superintelligence/oqp-batch-2026/blob/7049357c42a8fe85262da08fdc10d57b4d9e67a0/ppt-composition-bound/lean/docs/FIDELITY.md)"
  - "IQOQI Vienna, Open Quantum Problems, #38 The PPT-squared conjecture (cross-reference, link only) (https://oqp.iqoqi.oeaw.ac.at/the-ppt-squared-conjecture/)"
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Frozen Lean statement PptSquaredConjecture.Claim added (composable PPT channels have an entanglement-breaking composition); protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: true                 # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
The PPT-squared conjecture asks whether the composition $\Psi\circ\Phi$ of any two compatible finite-dimensional complex completely positive, trace-preserving maps is entanglement breaking, whenever both Choi matrices have positive partial transpose (PPT). A PPT channel is one whose Choi matrix remains positive under partial transpose; an entanglement-breaking channel has a separable Choi matrix and destroys entanglement with any reference system. The conjecture concerns whether two compatible PPT stages always suffice. The scalar field matters: the analogous statement over real Hilbert spaces is false.

## Background
The problem links channel composition to limits on entanglement swapping across PPT-entangled links. Special cases were developed by Christandl, Muller-Hermes and Wolf. The two-map form appears as Conjecture IV.1 in the OpenAI manuscript cited below; the channel form appears as Problem G of the 2012 Banff workshop report, which the source states was not consulted.

## What is known
- Special cases include low dimensions and Gaussian channels (Christandl-Muller-Hermes-Wolf 2019).
- The real-Hilbert-space analogue is false (Chiribella-Davidson-Paulsen-Rahaman 2022).
- Partial results cover symplectic-covariant maps (Park 2026) and Cartan-covariant maps (Prudhoe 2026).
- An and Lee claim a stronger qutrit composition theorem involving one-copy-undistillable Choi matrices and Schmidt number at most two (2026); it does not settle arbitrary higher dimension.
- Park claims every PPT channel has finite entanglement-breaking index, with an index-at-most-three bound for a restricted family (2026).
- Turturean and Bao (PSI 2026; GitHub, not peer reviewed) claim a uniform bound: any $2(d-1)$ PPT maps on $M_d(\mathbb{C})$ compose to an entanglement-breaking map, so every PPT map has index at most $2(d-1)$; the main theorem is reportedly formalized in Lean 4.
- OpenAI claims explicit PPT maps on $M_{10}(\mathbb{C})$ whose composition is not entanglement breaking (not necessarily trace preserving), and a trace-preserving PPT channel on $M_{21}(\mathbb{C})$ whose square is not entanglement breaking (Theorems 1.2 and 1.3).

## What would count
A resolving contribution either supplies a verified counterexample (a complex finite-dimensional pair of compatible PPT channels with non-entanglement-breaking composition, or the squared-channel form) or a proof that none exists. The claimed counterexample is not independently verified here; confirmation would require rebuilding the reported Lean formalizations and independent assessment, since the manuscript is a non-peer-reviewed GitHub release. If both the counterexample and the PSI bound hold, the least $N(d)$ with every composition of $N(d)$ PPT maps on $M_d(\mathbb{C})$ entanglement breaking satisfies $3\le N(10)\le18$; whether $N(d)$ grows with $d$ and the single-channel index question remain open.

Lean checking: the frozen statement is `PptSquaredConjecture.Claim` in `verify/lean/Statements/PptSquaredConjecture.lean`. A submission proves `Claim` or `not Claim`.

### Fidelity notes
- Encoded, over the complex field and in all finite dimensions `a, b, c`: a channel is its Choi matrix `J = sum_ij |i><j| (x) Phi(|i><j|)` (positive semidefinite = completely positive; `sum_k J(i,k)(j,k) = delta_ij` = trace preserving); PPT = positivity of the partial transpose on the output; `comp` is the Choi matrix of `Psi . Phi` computed from the Choi matrices (`Phi: M_a -> M_b`, `Psi: M_b -> M_c` are "compatible" when the middle dimension matches); entanglement breaking = separable Choi matrix, a finite sum of `PSD (x) PSD` terms.
- `Claim` does not assume the composition is PPT and does not assume anything beyond the two PPT channels, as in the Statement. Degenerate dimensions (`b = 0` or `c = 0` with `a > 0`) have no channels and are vacuous.
- Not encoded: the real-field variant (it is false and is not claimed), and infinite-dimensional channels.

## References
- Christandl, Müller-Hermes & Wolf, 'When Do Composed Maps Become Entanglement Breaking?', Annales Henri Poincaré (2019) (https://arxiv.org/abs/1807.01266)
- OpenAI, 'Entanglement with zero distillable secret key in local dimension ten' (OpenAI Math Release manuscript, dated 27 September 2026; public 6 October 2026) — Theorems 1.2 and 1.3 (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Entanglement-with-zero-distillable-secret-key-in-local-dimension-ten-September-27-2026/paper.pdf)
- Prudhoe, 'Entanglement Breaking Structure of Cartan-Covariant Quantum Channels' (2026 revision, v3) (https://arxiv.org/abs/2501.03959)
- Park, 'k-Positivity and high-dimensional bound entanglement under symplectic group symmetries' (2026 preprint) (https://arxiv.org/abs/2602.09860)
- An & Lee, 'Beyond the Positive Partial Transpose Squared Conjecture: The Qutrit Case' (2026 preprint) (https://arxiv.org/abs/2607.15947)
- Park, 'Every PPT channel has finite entanglement breaking index' (2026 preprint, v2) (https://arxiv.org/abs/2608.13551v2)
- Chiribella, Davidson, Paulsen & Rahaman, 'Positive maps and entanglement in real Hilbert spaces' (real-analogue counterexample) (https://arxiv.org/abs/2207.02510)
- Turturean & Bao, 'Entanglement Breaking after 2(d−1) PPT Maps' (PSI paper, repository snapshot of 23 October 2026; GitHub, not peer reviewed) (https://github.com/physical-superintelligence/oqp-batch-2026/blob/7049357c42a8fe85262da08fdc10d57b4d9e67a0/ppt-composition-bound/paper/ppt-composition-bound.pdf)
- PSI, Lean 4 formalization of the 2(d−1) bound (statement map in docs/FIDELITY.md) (https://github.com/physical-superintelligence/oqp-batch-2026/blob/7049357c42a8fe85262da08fdc10d57b4d9e67a0/ppt-composition-bound/lean/docs/FIDELITY.md)
- IQOQI Vienna, Open Quantum Problems, #38 The PPT-squared conjecture (cross-reference, link only) (https://oqp.iqoqi.oeaw.ac.at/the-ppt-squared-conjecture/)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/C12*
