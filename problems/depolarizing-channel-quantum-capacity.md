---
id: depolarizing-channel-quantum-capacity
title: "Quantum capacity of the qubit depolarizing channel"
field: quantum-information
tags: ["quantum capacity", "depolarizing channel", "coherent information", "open threshold"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry C11"
  url: "https://openquantumproblems.com/p/C11"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reviewed
contract: "An exact value of the quantum capacity of the qubit depolarizing channel, or of its positivity threshold, with a complete written proof including a converse, accepted after independent review; certified numerical bounds (interval arithmetic or exact certificates) count only as progress, not as a solution."
problem_status: open
status_note: "Partial progress recorded in the source catalogue (its status: improved)."
difficulty: 90
points: 90
prize: null
references:
  - "Ahmed, Bhalerao, Lee, Leditzky, Leung, Schaeffer & Smith, 'A depolarizing choir sings in Gaussian harmony' (2026 preprint, v3) (https://arxiv.org/abs/2609.39747v3)"
  - "Kondra, Brinster, Kampermann, Bruß & Wyderka, 'Sharp Quantum Capacity Thresholds: Exponential Strong Converses for Degradable and Antidegradable Channels' (2026 preprint, v1) (found via the QIQCOP Zoo) (https://arxiv.org/abs/2608.01308v1)"
  - "Krohn-Grimberghe, 'A certified lower bound on the quantum-capacity threshold of the depolarizing channel' (2026 preprint) (https://arxiv.org/abs/2608.15870)"
  - "Harish Santhanalakshmi Ganesan, 'Certified positive coherent information of the qubit depolarizing channel at per-Pauli p = 32483/500000 (45 qubits, rank-2 symmetric input): state, exact certificates, evaluator' (Zenodo dataset, 19 October 2026) (https://doi.org/10.5281/zenodo.23484691)"
  - "Harish Santhanalakshmi Ganesan, 'Infinity Machine: a self-improving AI agent for research', Appendix A.1 (26 October 2026) (https://arxiv.org/abs/2610.35579v1)"
  - "Agarwal, Kalra, Lee, Leung, Schaeffer, Sinha & Smith, 'Enhanced quantum capacity thresholds from symmetry' (2026 preprint) (https://arxiv.org/abs/2605.09138)"
  - "Shor & Smolin, 'Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome' (1996 preprint) (https://arxiv.org/abs/quant-ph/9604006)"
  - "DiVincenzo, Shor & Smolin, 'Quantum-channel capacity of very noisy channels', PRA 57, 830 (1998) (https://arxiv.org/abs/quant-ph/9706061)"
  - "Smith & Smolin, 'Degenerate quantum codes for Pauli channels', PRL 98, 030501 (2007) (https://arxiv.org/abs/quant-ph/0604107)"
  - "Fern & Whaley, 'New lower bounds on the non-zero capacity of Pauli channels', PRA 78, 062335 (2008) (https://arxiv.org/abs/0708.1597)"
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
For the qubit depolarizing channel $\mathcal D_q(\rho)=(1-q)\rho+\frac q3(X\rho X+Y\rho Y+Z\rho Z)$, with $q$ the total probability of a nonidentity Pauli error (each of the three Pauli errors having probability $q/3$), determine the unassisted memoryless quantum capacity $Q(\mathcal D_q)$, or at least the threshold $q_*=\sup\{q\in[0,3/4]:Q(\mathcal D_q)>0\}$. Different conventions for "depolarizing probability" exist, so any numerical threshold must state its convention.

## Background
This channel is a standard, deliberately simple noise model, yet its ordinary (unassisted) quantum capacity is not known. Antidegradability already forces $Q(\mathcal D_q)=0$ for $q\in[1/4,3/4]$. Coherent-information and degenerate-code constructions give lower bounds, but single-use optimization generally differs from the capacity. The unsettled region remains a sharp problem even for a two-dimensional channel.

## What is known
- Antidegradability gives zero quantum capacity for $q\in[1/4,3/4]$.
- Lower-bound threshold ladder (per-Pauli $p$): Shor and Smolin (1996), concatenated degenerate code, $0.063452$, with the random-code hashing bound just below at $0.063096$; DiVincenzo, Shor and Smolin (1998), $0.06352$; Smith and Smolin (2007), $0.063626$; Fern and Whaley (2008), $0.0637675$. Code constructions are rigorous but final-sign checks at printed points were numerical.
- Agarwal et al. (2026), symmetric-subspace search: $0.064657$, i.e. $q\approx0.19397$.
- Kondra, Brinster, Kampermann, Bruß and Wyderka (2026) claim exponential strong converses for degradable and antidegradable channels, giving an efficiently computable bound for full-support qubit Pauli channels that vanishes exactly at the antidegradability threshold and beats the regularized Rains bound at high noise; this sharpens the converse side.
- Ahmed, Bhalerao, Lee, Leditzky, Leung, Schaeffer and Smith (2026) show coherent information of $\mathcal D_q^{\otimes M}$ for bounded-excitation symmetric inputs converges to a bosonic Gaussian thermal attenuator; a two-codeword bosonic input yields $q_*\ge0.2029161$ ($p\approx0.067639$), a floating-point lower bound, not a certificate.
- Krohn-Grimberghe (2026) supplies an exact-arithmetic certificate of positive coherent information for a 45-copy rank-two input at $p=0.064956$, i.e. $q=0.194868$, permitting independent checking; this catalogue has not verified it.
- A Zenodo dataset by Harish Santhanalakshmi Ganesan (2026) applies the same certifier to a polished 45-copy rank-two symmetric-subspace input, reporting certified-positive coherent information at $p=32483/500000=0.064966$, i.e. $q=0.194898$, with enclosure $I_c\in[2.31,2.78]\times10^{-8}$ bits. The state came from an autonomous AI search agent; the sign check is the deposited exact computation, not peer reviewed, and has not been rerun here.

## What would count
An exact capacity formula or exact threshold characterization, proved, including a converse, and accepted after independent review. Candidate-specific certified lower bounds (e.g. $q_*\ge0.194898$) and the Kondra et al. converse do not by themselves close the problem. Whether $q_*=1/4$ is the depolarizing instance of the question whether every qubit-to-qubit channel with zero quantum capacity is antidegradable. Unassisted vanishing-error capacity is intended; two-way, zero-error, and restricted-code capacities are distinct quantities.

## References
- Ahmed, Bhalerao, Lee, Leditzky, Leung, Schaeffer & Smith, 'A depolarizing choir sings in Gaussian harmony' (2026 preprint, v3) (https://arxiv.org/abs/2609.39747v3)
- Kondra, Brinster, Kampermann, Bruß & Wyderka, 'Sharp Quantum Capacity Thresholds: Exponential Strong Converses for Degradable and Antidegradable Channels' (2026 preprint, v1) (found via the QIQCOP Zoo) (https://arxiv.org/abs/2608.01308v1)
- Krohn-Grimberghe, 'A certified lower bound on the quantum-capacity threshold of the depolarizing channel' (2026 preprint) (https://arxiv.org/abs/2608.15870)
- Harish Santhanalakshmi Ganesan, 'Certified positive coherent information of the qubit depolarizing channel at per-Pauli p = 32483/500000 (45 qubits, rank-2 symmetric input): state, exact certificates, evaluator' (Zenodo dataset, 19 October 2026) (https://doi.org/10.5281/zenodo.23484691)
- Harish Santhanalakshmi Ganesan, 'Infinity Machine: a self-improving AI agent for research', Appendix A.1 (26 October 2026) (https://arxiv.org/abs/2610.35579v1)
- Agarwal, Kalra, Lee, Leung, Schaeffer, Sinha & Smith, 'Enhanced quantum capacity thresholds from symmetry' (2026 preprint) (https://arxiv.org/abs/2605.09138)
- Shor & Smolin, 'Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome' (1996 preprint) (https://arxiv.org/abs/quant-ph/9604006)
- DiVincenzo, Shor & Smolin, 'Quantum-channel capacity of very noisy channels', PRA 57, 830 (1998) (https://arxiv.org/abs/quant-ph/9706061)
- Smith & Smolin, 'Degenerate quantum codes for Pauli channels', PRL 98, 030501 (2007) (https://arxiv.org/abs/quant-ph/0604107)
- Fern & Whaley, 'New lower bounds on the non-zero capacity of Pauli channels', PRA 78, 062335 (2008) (https://arxiv.org/abs/0708.1597)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/C11*
