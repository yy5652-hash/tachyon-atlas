---
id: distillable-entanglement-antisymmetric-state
title: "Distillable entanglement of the antisymmetric state"
field: quantum-information
tags: ["entanglement distillation", "antisymmetric state", "locc", "irreversibility"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry E17"
  url: "https://openquantumproblems.com/p/E17"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reviewed
contract: "A complete written proof, accepted after independent review (a Lean proof is welcome but not required), of the exact LOCC distillable entanglement of the antisymmetric state for at least d=3 (protocol plus converse), or of the large-d limit of d times that quantity."
problem_status: open
status_note: ""
difficulty: 70
points: 70
prize: null
references:
  - "Kondra, Brinster, Kampermann, Bruß & Wyderka, 'Very Strong Irreversibility of Quantum Entanglement' (2026 preprint, v1) (found via the QIQCOP Zoo) (https://arxiv.org/abs/2607.27195v1)"
  - "Christandl, Schuch & Winter, 'Entanglement of the Antisymmetric State', Comm. Math. Phys. 311 (2012) (https://arxiv.org/abs/0910.4151)"
  - "Yura, 'Entanglement Cost of Three-Level Antisymmetric States', J. Phys. A 36 (2003) (https://arxiv.org/abs/quant-ph/0302163)"
  - "Rains, 'A semidefinite program for distillable entanglement', IEEE Trans. Inf. Theory 47 (2001) (https://arxiv.org/abs/quant-ph/0008047)"
  - "Vidal & Werner, 'A computable measure of entanglement', PRA 65 (2002) (https://arxiv.org/abs/quant-ph/0102117)"
  - "Wang & Duan, 'Irreversibility of Asymptotic Entanglement Manipulation Under Quantum Operations Completely Preserving Positivity of Partial Transpose', PRL 119 (2017) (https://arxiv.org/abs/1606.09421)"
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
For $d\ge 3$, let $\rho_{\rm as}^{(d)} = \frac{2}{d(d-1)} P_{\rm as}$ be the normalized projector onto the antisymmetric subspace of $\mathbb{C}^d\otimes\mathbb{C}^d$. The task is to determine exactly the LOCC distillable entanglement $E_D(\rho_{\rm as}^{(d)})$, beginning with the case $d=3$, and to decide whether the quantity $d\,E_D(\rho_{\rm as}^{(d)})$ converges as $d\to\infty$, and if so to identify its limit.

## Background
The antisymmetric state is the standard example of extreme irreversibility in entanglement manipulation: its entanglement cost remains bounded below for every $d$, while its distillable entanglement is expected to vanish as $d$ grows. This separation makes an exact determination of $E_D$ valuable, since generic upper bounds such as the logarithmic negativity and the Rains bound do not pin down the achievable LOCC rate. Related irreversibility questions appear under E6.

## What is known
- Its entanglement cost is one ebit at $d=3$ (Yura, quant-ph/0302163).
- $E_D>0$ because the state is one-copy distillable; for $d=3$ the bounds are roughly $1/3 \le E_D \le \log_2(5/3)$, with logarithmic negativity (Vidal-Werner, quant-ph/0102117) and the Rains bound (quant-ph/0008047) supplying upper bounds; the PPT-operation relaxation is known exactly as $\log_2(1+2/d)$.
- Christandl, Schuch and Winter proved the distillable key, hence $E_D$, is $O(1/d)$, while the entanglement cost stays bounded below (arXiv:0910.4151).
- Wang and Duan established strict PPT irreversibility for every rank-two state supported on the $3\otimes3$ antisymmetric subspace; this excludes $\rho_{\rm as}^{(3)}$ itself, which has rank three (arXiv:1606.09421).
- Kondra, Brinster, Kampermann, Bruß and Wyderka built analytically solvable families from antisymmetric states showing exponential strong-converse irreversibility under PPT operations; their results concern cost and error exponents, leaving LOCC analogues and the vanishing-error LOCC rate open (arXiv:2607.27195v1).

## What would count
A complete resolution supplies, for some $d$ (starting with $d=3$), an explicit LOCC protocol together with a matching converse establishing the exact value of $E_D$. Separately, settling whether $d\,E_D$ converges, and to which value, counts as resolving the asymptotic target; note that $d\,E_D$ is bounded above by $d\log_2(1+2/d)$ but convergence is not established in the cited sources.

## References
- Kondra, Brinster, Kampermann, Bruß & Wyderka, 'Very Strong Irreversibility of Quantum Entanglement' (2026 preprint, v1) (found via the QIQCOP Zoo) (https://arxiv.org/abs/2607.27195v1)
- Christandl, Schuch & Winter, 'Entanglement of the Antisymmetric State', Comm. Math. Phys. 311 (2012) (https://arxiv.org/abs/0910.4151)
- Yura, 'Entanglement Cost of Three-Level Antisymmetric States', J. Phys. A 36 (2003) (https://arxiv.org/abs/quant-ph/0302163)
- Rains, 'A semidefinite program for distillable entanglement', IEEE Trans. Inf. Theory 47 (2001) (https://arxiv.org/abs/quant-ph/0008047)
- Vidal & Werner, 'A computable measure of entanglement', PRA 65 (2002) (https://arxiv.org/abs/quant-ph/0102117)
- Wang & Duan, 'Irreversibility of Asymptotic Entanglement Manipulation Under Quantum Operations Completely Preserving Positivity of Partial Transpose', PRL 119 (2017) (https://arxiv.org/abs/1606.09421)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/E17*
