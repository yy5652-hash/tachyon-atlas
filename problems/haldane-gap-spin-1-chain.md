---
id: haldane-gap-spin-1-chain
title: "Haldane gap for the spin-1 Heisenberg chain"
field: many-body
tags: ["haldane gap", "spin chains", "heisenberg model", "spectral gap"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry M5"
  url: "https://openquantumproblems.com/p/M5"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: lean
contract: "A Lean-checked proof that the spin-1 Heisenberg antiferromagnetic chain has a spectral gap bounded away from zero uniformly in the chain length."
problem_status: claimed_resolved
status_note: "OpenAI, \"The periodic spin-one Haldane gap\" (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) claims a solution, but this is a claim not independently verified."
difficulty: 80
points: 80
prize: null
references:
  - "Lu, 'Bridging Gaps with Tensor Networks: From the Haldane Gap and Beyond' (2026 preprint, v1) (https://arxiv.org/abs/2611.11049v1)"
  - "Tasaki, 'OpenAI's proof of the Haldane gap in the S=1 antiferromagnetic Heisenberg chain' (expository notes, October 2026) (https://haltasaki.github.io/writings/AI/OpenAI_Haldane.html)"
  - "Tasaki, 'On the uniqueness of translation-invariant ground states of the S=1 Heisenberg and J–D antiferromagnetic chains' (2026 preprint, v2) (https://arxiv.org/abs/2610.34330v2)"
  - "Grover, 'Extensions of the Haldane gap proof: higher dimensions, near degeneracy, fermions and tensor-network states' (2026 preprint, v1) (https://arxiv.org/abs/2611.07400v1)"
  - "OpenAI, 'The periodic spin-one Haldane gap' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-periodic-spin-one-Haldane-gap-September-24-2026/paper.pdf)"
  - "Hastings, 'Lieb–Schultz–Mattis in higher dimensions', PRB 69, 104431 (2004) (https://doi.org/10.1103/PhysRevB.69.104431)"
  - "Tasaki, online lectures (index page; includes the webinar 'Haldane conjecture, valence-bond picture, SPT phases and all that in quantum spin chains', February 2025) (https://haltasaki.github.io/OL/)"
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
For the spin-1 antiferromagnetic Heisenberg chain
$$H_L=\sum_{j=1}^{L}\vec S_j\cdot\vec S_{j+1}$$
on a periodic ring of even length $L$, with $E_0(L)$ the ground-state energy and $E_1(L)$ the lowest energy strictly above the ground space, prove
$$\liminf_{L\to\infty,\;L\in 2\mathbb N}\,(E_1(L)-E_0(L))>0.$$

## Background
Haldane predicted in 1983 a qualitative split between integer and half-integer spin chains: integer-spin chains have a unique gapped ground state with exponentially decaying correlations, while half-integer chains are gapless. The spin-1 case is the canonical test. Periodic boundary conditions and even length avoid conflating the bulk gap with boundary-spin effects and geometric frustration of odd rings. Numerically the gap is about $0.4105\,J$, and it has been seen experimentally in quasi-1D magnets.

## What is known
- For half-integer spin, the Lieb-Schultz-Mattis theorem, extended by Affleck and Lieb and to higher dimensions by Hastings, forbids a unique gapped ground state; in general it permits degeneracy as an alternative to gaplessness.
- Affleck-Kennedy-Lieb-Tasaki proved the AKLT model, a nearby tuned Hamiltonian, has a unique gapped ground state with valence-bond-solid structure and hidden string order, the paradigm of a symmetry-protected topological phase; this does not by itself give a gapped interpolation to the Heisenberg chain.
- Den Nijs-Rommelse and Kennedy-Tasaki clarified the hidden $\mathbb Z_2\times\mathbb Z_2$ order and its detection.
- A claimed proof by OpenAI gives uniform positive bounds for even periodic rings, combining spatial-moment bounds with two finite thermal initializations checked by a supplied numerical verifier, but no Lean formalization is listed and the README says the finite checks do not replace the analytic argument.
- Tasaki's October 2026 expository notes conclude the analytic argument proves the conjecture in the standard periodic formulation, but state the computer-assisted estimates were not independently checked; these are one expert's notes, not a refereed assessment.
- Tasaki then used the same machinery and imported numerical inputs to prove uniqueness of the translation-invariant ground state of the infinite chain and convergence of finite-chain ground states, an extension, not an independent verification.

## What would count
A contribution must supply a complete, checkable analytic argument establishing the uniform positive lower bound for all even $L$ in the limit, with any computer-assisted inputs either proved or independently certified. The claimed solution by OpenAI is not independently verified here. Confirmation would require independent expert checking of the analytic steps and independent validation of the two finite thermal initializations used as numerical inputs.

## References
- Lu, 'Bridging Gaps with Tensor Networks: From the Haldane Gap and Beyond' (2026 preprint, v1) (https://arxiv.org/abs/2611.11049v1)
- Tasaki, 'OpenAI's proof of the Haldane gap in the S=1 antiferromagnetic Heisenberg chain' (expository notes, October 2026) (https://haltasaki.github.io/writings/AI/OpenAI_Haldane.html)
- Tasaki, 'On the uniqueness of translation-invariant ground states of the S=1 Heisenberg and J–D antiferromagnetic chains' (2026 preprint, v2) (https://arxiv.org/abs/2610.34330v2)
- Grover, 'Extensions of the Haldane gap proof: higher dimensions, near degeneracy, fermions and tensor-network states' (2026 preprint, v1) (https://arxiv.org/abs/2611.07400v1)
- OpenAI, 'The periodic spin-one Haldane gap' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-periodic-spin-one-Haldane-gap-September-24-2026/paper.pdf)
- Hastings, 'Lieb–Schultz–Mattis in higher dimensions', PRB 69, 104431 (2004) (https://doi.org/10.1103/PhysRevB.69.104431)
- Tasaki, online lectures (index page; includes the webinar 'Haldane conjecture, valence-bond picture, SPT phases and all that in quantum spin chains', February 2025) (https://haltasaki.github.io/OL/)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/M5*
