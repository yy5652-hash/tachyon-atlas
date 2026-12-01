---
id: qubit-code-7-3-3-existence
title: "Existence of a ((7,3,3)) qubit code"
field: quantum-information
tags: ["quantum error correction", "qubit codes", "nonexistence", "Knill Laflamme"]
source:
  name: "QIQCOP Zoo (qiqc-op.com), record op_4765bc6f2ac91d46"
  url: "https://qiqc-op.com/problem/op_4765bc6f2ac91d46/"
  license: "CC BY 4.0 (catalog content; code Apache-2.0)"
  original_ref: ""
verification_required: certified
contract: "An explicit rank-three projector on seven qubits satisfying the Knill-Laflamme conditions for all errors of weight at most two, with an exact certificate, or an exact proof that none exists."
problem_status: open
status_note: ""
difficulty: 50
points: 50
prize: null
references:
  - "A. M. Steane, \"Multiple-particle interference and quantum error correction,\" Proceedings of the Royal Society of London. Series A: Mathematical, Physical and Engineering Sciences 452, 2551-2577 (1996). https://doi.org/10.1098/rspa.1996.0136; https://arxiv.org/abs/quant-ph/9601029."
  - "I. L. Chuang, A. W. Cross, G. Smith, J. A. Smolin, and B. Zeng, \"Codeword stabilized quantum codes: Algorithm and structure,\" Journal of Mathematical Physics 50, 042109 (2009). https://doi.org/10.1063/1.3086833; https://arxiv.org/abs/0803.3232."
  - "C. Cao, C. Zhang, Z. Wu, M. Grassl, and B. Zeng, \"Quantum variational learning for quantum error-correcting codes,\" Quantum 6, 828 (2022). https://doi.org/10.22331/q-2022-10-06-828; https://arxiv.org/abs/2204.03560."
  - "G. Anglès Munné and F. Huber, \"SDP bounds on quantum codes: rational certificates,\" arXiv preprint (2026). https://arxiv.org/abs/2603.19901; https://github.com/ganglesmunne/SDP_bounds_on_quantum_codes_rational_certificates."
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Frozen exact-certificate checker certified/qubit-code-7-3-3-existence added (existence side only); protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: true                # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
Over $(\mathbb{C}^{2})^{\otimes 7}$, consider Pauli operators $\mathcal{P}_7=\{I,X,Y,Z\}^{\otimes 7}$ with weight $\operatorname{wt}(E)$ equal to the number of non-identity tensor factors. The question is whether there exists an orthogonal projector $P$ on the seven-qubit space with $P=P^{\dagger}=P^{2}$, $\operatorname{Tr}P=3$, such that $PEP=\frac{\operatorname{Tr}(PE)}{3}P$ for every $E\in\mathcal{P}_7$ with $1\leq\operatorname{wt}(E)\leq 2$. Such a projector would define a $((7,3,3))_2$ code, a three-dimensional subspace with minimum distance at least three; the associated question is whether $K_{\max}(7,3)\geq 3$, where $K_{\max}(7,3)$ is the largest dimension of a seven-qubit code of distance at least three. No stabilizer or other structure is assumed; codewords may be arbitrary vectors.

## Background
A three-dimensional seven-qubit code of distance three would encode one logical qutrit and would improve on the two-dimensional Steane code. The Knill-Laflamme conditions encode the requirement that every Pauli error of weight at most two is detected, so that an arbitrary error on any single qubit is correctable. The existence question is listed as open, with a rigorous dimension gap remaining.

## What is known
- The Steane code $[[7,1,3]]_2$ gives $K_{\max}(7,3)\geq 2$ [Ste96].
- Chuang, Cross, Smith, Smolin, and Zeng show that every $((n,3,d))_2$ codeword-stabilized code is a subcode of some $((n,4,d))_2$ stabilizer code; since the additive $((7,2,3))_2$ code is optimal among stabilizer codes, no $((7,3,3))_2$ codeword-stabilized code exists, although the linear programming bound permits these parameters [CCSSZ09]. This excludes only a structured class.
- Cao, Zhang, Wu, Grassl, and Zeng ran a variational search (VarQEC) with $L=31$ layers and $N_{\mathrm{start}}=20\,000$ starting points and found no such code, taken as strong numerical evidence of nonexistence [CZWGZ22].
- Anglès Munné and Huber give semidefinite-programming bounds with rational infeasibility certificates, but their Table 1 retains $2\leq K_{\max}(7,3)\leq 3$ [AMH26].

## What would count
To count as resolving the problem, a contribution must supply either an explicit rank-three projector satisfying the projector and Knill-Laflamme conditions exactly, or a rigorous proof that no rank-three projector can satisfy them. Numerical failure of a search or an SDP bound leaving dimension three feasible does not suffice. Any claimed resolution is not independently verified here; confirmation would require exact symbolic or certified verification of the projector conditions in the existence case, or independent checking of the proof in the nonexistence case.

Automatic check: an explicit rank-3 code given by three exact vectors over the Gaussian rationals; the checker verifies the Knill-Laflamme conditions for all 210 Paulis of weight 1 or 2 exactly (format: `verify/certified/checkers/qubit-code-7-3-3-existence/FORMAT.md`). It covers the existence side only; a non-existence proof is reviewed by people.

## References
- A. M. Steane, "Multiple-particle interference and quantum error correction," Proceedings of the Royal Society of London. Series A: Mathematical, Physical and Engineering Sciences 452, 2551-2577 (1996). https://doi.org/10.1098/rspa.1996.0136; https://arxiv.org/abs/quant-ph/9601029.
- I. L. Chuang, A. W. Cross, G. Smith, J. A. Smolin, and B. Zeng, "Codeword stabilized quantum codes: Algorithm and structure," Journal of Mathematical Physics 50, 042109 (2009). https://doi.org/10.1063/1.3086833; https://arxiv.org/abs/0803.3232.
- C. Cao, C. Zhang, Z. Wu, M. Grassl, and B. Zeng, "Quantum variational learning for quantum error-correcting codes," Quantum 6, 828 (2022). https://doi.org/10.22331/q-2022-10-06-828; https://arxiv.org/abs/2204.03560.
- G. Anglès Munné and F. Huber, "SDP bounds on quantum codes: rational certificates," arXiv preprint (2026). https://arxiv.org/abs/2603.19901; https://github.com/ganglesmunne/SDP_bounds_on_quantum_codes_rational_certificates.

*Adapted (paraphrased and condensed) from the QIQCOP Zoo, catalog content CC BY 4.0, with the contributors credited there: https://qiqc-op.com/problem/op_4765bc6f2ac91d46/*
