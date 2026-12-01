---
id: yang-mills-mass-gap
title: "Yang–Mills existence and mass gap"
field: qft-math-phys
tags: ["yang mills", "mass gap", "constructive qft", "millennium problem", "continuum limit"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry QF1"
  url: "https://openquantumproblems.com/p/QF1"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: "Clay Mathematics Institute Millennium Problem, official description by Jaffe and Witten"
verification_required: reviewed
contract: "A referee-accepted construction of four-dimensional quantum Yang-Mills theory for every compact simple gauge group satisfying a standard axiom system, with a proof of a positive mass gap (the Clay Millennium Problem). Never marked solved automatically."
problem_status: open
status_note: ""
difficulty: 99
points: 99
prize: {amount: "US$1,000,000", offered_by: "Clay Mathematics Institute", url: "https://www.claymath.org/millennium/yang-mills-the-maths-gap/", rules: "CMI Millennium Prize rules (2018, https://www.claymath.org/millennium-problems/rules/): publication in a Qualifying Outlet, at least two years since publication, and general acceptance in the global mathematics community; CMI does not accept direct submissions. This platform does not award or adjudicate it."}
references:
  - "Douglas, Gross (chair), Jaffe, Klebanov & Nekrasov, 'Proof by OpenAI of the Existence of Quantum Yang–Mills theory: statement by the shepherding committee' (KITP, October 2026) (https://www.kitp.ucsb.edu/sites/default/files/YM_working_group.pdf)"
  - "OpenAI, 'Working with academic communities to build scientific understanding' (announcement, 26 October 2026) (https://openai.com/index/building-scientific-understanding-with-academic-communities/)"
  - "Bringmann, Cao, Hairer & Zhao, 'Construction of the 2D non-Abelian Yang–Mills–Higgs measure via stochastic quantisation' (2026 preprint, v1) (https://arxiv.org/abs/2611.03640v1)"
  - "Clay Mathematics Institute, Yang–Mills & the Mass Gap (problem page) (https://www.claymath.org/millennium/yang-mills-the-maths-gap/)"
  - "Jaffe & Witten, 'Quantum Yang–Mills theory' (official problem description, as linked from the Clay problem page) (https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf)"
  - "Chandra, Chevyrev, Hairer, Shen, 'Langevin dynamic for the 2D Yang–Mills measure', Publ. IHÉS (2022) (https://arxiv.org/abs/2006.04987)"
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
For every compact simple gauge group $G$, construct a nontrivial quantum Yang–Mills theory on $\mathbb{R}^4$ that satisfies suitable axioms (for instance the Wightman or Osterwalder–Schrader axioms), and prove that the associated Hamiltonian has a mass gap: there exists $\Delta>0$ such that the spectrum above the vacuum begins at $\Delta$. The construction must control both the continuum limit and the infinite-volume limit while preserving the axioms; a gap at fixed lattice spacing is not sufficient.

## Background
This is one of the Clay Millennium Problems. Classical Yang–Mills fields are massless, so the required gap is a genuinely nonperturbative spectral property of the quantized theory. The gap is a statement about the excitation threshold above the vacuum and is distinct from screening of external colour charges and from confinement; confinement does not follow from a mass gap alone. Asymptotic freedom governs short-distance perturbation theory but neither constructs the theory nor establishes the nonperturbative gap.

## What is known
- Two-dimensional Yang–Mills has rigorous constructions, and the Chandra–Chevyrev–Hairer–Shen work concerns the 2D Yang–Mills measure via a Langevin dynamic, not a 3D or 4D continuum construction.
- Strong-coupling lattice results and lower-dimensional constructions serve as benchmarks, but a lattice mass gap at fixed spacing does not give a positive gap in the four-dimensional continuum limit.
- Asymptotic freedom (Gross–Wilczek–Politzer) controls short-distance perturbation theory only.
- Bringmann, Cao, Hairer and Zhao construct the nonabelian 2D Yang–Mills–Higgs measure on the torus by stochastic quantisation for any fixed couplings; this is nonperturbative but two-dimensional.
- An announced, unpublished claim of a four-dimensional existence proof, including coupling to fermions, is held by a shepherding committee; according to the committee, mass gap and confinement remain open. No manuscript was public on 8 November 2026.

## What would count
A resolution must supply a complete construction meeting the stated axioms together with a proof of a strictly positive mass gap in the continuum, infinite-volume theory. Partial results, such as a rigorous lower-dimensional construction or a lattice gap at fixed spacing, do not count. The announced existence claim is not independently verified here; confirmation would require public release of the manuscript and Lean formalisation and the committee's assessment that the standard definitions and informal-formal alignment are correct, and even then it would address only existence, not the mass gap.

## References
- Douglas, Gross (chair), Jaffe, Klebanov & Nekrasov, 'Proof by OpenAI of the Existence of Quantum Yang–Mills theory: statement by the shepherding committee' (KITP, October 2026) (https://www.kitp.ucsb.edu/sites/default/files/YM_working_group.pdf)
- OpenAI, 'Working with academic communities to build scientific understanding' (announcement, 26 October 2026) (https://openai.com/index/building-scientific-understanding-with-academic-communities/)
- Bringmann, Cao, Hairer & Zhao, 'Construction of the 2D non-Abelian Yang–Mills–Higgs measure via stochastic quantisation' (2026 preprint, v1) (https://arxiv.org/abs/2611.03640v1)
- Clay Mathematics Institute, Yang–Mills & the Mass Gap (problem page) (https://www.claymath.org/millennium/yang-mills-the-maths-gap/)
- Jaffe & Witten, 'Quantum Yang–Mills theory' (official problem description, as linked from the Clay problem page) (https://www.claymath.org/wp-content/uploads/2022/06/yangmills.pdf)
- Chandra, Chevyrev, Hairer, Shen, 'Langevin dynamic for the 2D Yang–Mills measure', Publ. IHÉS (2022) (https://arxiv.org/abs/2006.04987)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/QF1*
