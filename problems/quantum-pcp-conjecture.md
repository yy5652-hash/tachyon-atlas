---
id: quantum-pcp-conjecture
title: "Quantum PCP conjecture"
field: quantum-information
tags: ["quantum pcp", "local hamiltonians", "qma hardness", "gap amplification", "quantum complexity"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry A6"
  url: "https://openquantumproblems.com/p/A6"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reviewed
contract: "A complete written proof or disproof, accepted after independent review (a Lean proof is welcome but not required), that approximating the ground-state energy of local Hamiltonians to within a constant fraction of the number of terms is QMA-hard."
problem_status: open
status_note: ""
difficulty: 95
points: 95
prize: null
references:
  - "Bafna, Nguyen & Zhang, 'Gap Amplification for Local Hamiltonians with Combinatorial Soundness' (2026 preprint, v1; accepted to FOCS 2026) (https://arxiv.org/abs/2610.04952v1)"
  - "Gay & Jeronimo, 'Asymptotically Good Quantum Locally Testable Codes' (2026 preprint, v1) (https://arxiv.org/abs/2609.20780v1)"
  - "Anshu, Breuckmann & Nirkhe, 'NLTS Hamiltonians from good quantum codes', STOC 2023 (https://arxiv.org/abs/2206.13228)"
  - "Buhrman, Helsen & Weggemans, 'Quantum PCPs: on Adaptivity, Multiple Provers and Reductions to Local Hamiltonians', Quantum 9, 1791 (2025) (https://quantum-journal.org/papers/q-2025-07-11-1791/)"
  - "Bergamaschi, Metger, Vidick & Zhang, 'Derandomised tensor product gap amplification for quantum Hamiltonians' (2025 preprint) (https://arxiv.org/abs/2510.01333)"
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
Let $H = m^{-1}\sum_{i=1}^{m} h_i$, where each $h_i$ acts on a bounded number of neighbouring subsystems, local dimension is fixed, and $0 \le h_i \le I$. The problem asks: for some constants $a < b$ with $b-a>0$ held fixed, is deciding whether $\lambda_{\min}(H) \le a$ or $\lambda_{\min}(H) \ge b$ QMA-hard? A resolution must prove or disprove this. The normalization gives a constant-precision question about energy density, equivalent to a constant extensive error for the unnormalized sum. Local terms have finite, efficiently specified descriptions.

## Background
The quantum PCP conjecture in Hamiltonian form holds that approximating ground energy to a constant promise gap in energy density is QMA-hard. Without the constant-gap demand, the local-Hamiltonian promise problem is QMA-complete only at inverse-polynomial precision, not for exact real-valued output. Subtleties arise in variants using probabilistically checkable quantum proofs, particularly concerning the verifier and reduction model.

## What is known
- Anshu, Breuckmann and Nirkhe established NLTS: bounded-locality Hamiltonian families exist whose sufficiently low-energy states cannot be produced by constant-depth local circuits. This is weaker than quantum PCP and does not rule out every succinct classical description of a low-energy state.
- Buhrman, Helsen and Weggemans (2025) clarified quantum-PCP definitions, including adaptivity, multiple provers, and reductions to local Hamiltonians.
- Bergamaschi, Metger, Vidick and Zhang (2025) developed derandomized tensor-product gap amplification under their stated hypotheses; this does not supply the complete constant-gap QMA-hardness reduction.
- Gay and Jeronimo (2026) proposed a good qLTC construction; constant local-test soundness for a code Hamiltonian is not a reduction proving QMA-hardness of constant-gap ground-energy approximation.
- Bafna, Nguyen and Zhang (2026) gave a template for locality-preserving gap amplification of local Hamiltonians, proving amplification of the combinatorial gap at fixed locality with moderate increase in local dimension; this is a tool, not a reduction.

## What would count
A valid resolution needs the full constant-gap QMA-hardness reduction (or a proof that no such reduction exists). In particular, amplifying the energy gap of the stated problem and performing alphabet reduction are not yet established and would have to be supplied. The claim is not independently verified here; confirmation would require a rigorous proof, accepted after independent review, that the stated distinguishing task is or is not QMA-hard for some constant promise gap.

## References
- Bafna, Nguyen & Zhang, 'Gap Amplification for Local Hamiltonians with Combinatorial Soundness' (2026 preprint, v1; accepted to FOCS 2026) (https://arxiv.org/abs/2610.04952v1)
- Gay & Jeronimo, 'Asymptotically Good Quantum Locally Testable Codes' (2026 preprint, v1) (https://arxiv.org/abs/2609.20780v1)
- Anshu, Breuckmann & Nirkhe, 'NLTS Hamiltonians from good quantum codes', STOC 2023 (https://arxiv.org/abs/2206.13228)
- Buhrman, Helsen & Weggemans, 'Quantum PCPs: on Adaptivity, Multiple Provers and Reductions to Local Hamiltonians', Quantum 9, 1791 (2025) (https://quantum-journal.org/papers/q-2025-07-11-1791/)
- Bergamaschi, Metger, Vidick & Zhang, 'Derandomised tensor product gap amplification for quantum Hamiltonians' (2025 preprint) (https://arxiv.org/abs/2510.01333)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/A6*
