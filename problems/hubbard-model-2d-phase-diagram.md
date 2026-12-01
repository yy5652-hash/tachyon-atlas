---
id: hubbard-model-2d-phase-diagram
title: "Two-dimensional Hubbard model"
field: many-body
tags: ["hubbard model", "strongly correlated electrons", "superconductivity", "phase diagram", "numerical methods"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry B10"
  url: "https://openquantumproblems.com/p/B10"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: reproducible
contract: "A reproducible, error-controlled numerical determination of the ground-state order of the square-lattice Hubbard model (benchmark: U/t=8, doping 1/8), with public code and data; reproducibility is not a proof of correctness."
problem_status: open
status_note: ""
difficulty: 95
points: 95
prize: null
references:
  - "Qin, Schäfer, Andergassen, Corboz, Gull, 'The Hubbard model: a computational perspective', Annu. Rev. Condens. Matter Phys. 13 (2022) (https://arxiv.org/abs/2104.00064)"
  - "Zheng et al. (Simons Collaboration), 'Stripe order in the underdoped region of the two-dimensional Hubbard model', Science 358 (2017) (https://arxiv.org/abs/1701.00054)"
  - "Qin et al., 'Absence of superconductivity in the pure two-dimensional Hubbard model', PRX 10, 031016 (2020) (https://arxiv.org/abs/1910.08931)"
  - "Xu et al., 'Coexistence of superconductivity with partially filled stripes in the Hubbard model', Science 384, adh7691 (2024) — model with next-nearest-neighbour hopping (https://arxiv.org/abs/2303.08376)"
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Reproducibility harness verify/reproducible/repro.py added (pinned environment, run script, output-hash comparison); reproducible is not correct; protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: false                # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
Consider the single-band Hubbard model on the square lattice with nearest-neighbor hopping $t$ and on-site repulsion $U$,
$H=-t\sum_{\langle ij\rangle\sigma}(c^\dagger_{i\sigma}c_{j\sigma}+\text{h.c.})+U\sum_i n_{i\uparrow}n_{i\downarrow}$,
where each unordered nearest-neighbor bond is counted once. The task is to determine the thermodynamic ground-state order as a function of $U/t$ and hole doping. A concrete benchmark is whether long-range d-wave pair correlations survive at $U/t=8$ and doping $1/8$, where they would have to compete with stripe order. Finite-temperature pseudogap behavior is a separate question.

## Background
This model is the minimal square-lattice description of strongly correlated electrons and a leading candidate for cuprate high-temperature superconductivity. Its zero-temperature phase diagram in filling and $U/t$ is the target. Numerical work is hampered at finite doping by sign problems and by finite-size and geometry effects that complicate extrapolation to the thermodynamic limit.

## What is known
- Half-filled antiferromagnetic and Mott behavior has strong support, including rigorous results under particular lattice, coupling, and limiting assumptions; these do not establish long-range antiferromagnetic order at every coupling.
- At finite doping, multi-method studies find closely competing stripe and pairing states in specific parameter regimes (Zheng et al. 2017), but these do not constitute a rigorous full phase diagram.
- In the benchmark regime, Qin et al. (2020) combine constrained-path AFQMC and DMRG and find a non-superconducting ground state for the pure nearest-neighbor model at moderate-to-strong coupling near optimal hole doping.
- Adding a next-nearest-neighbor hopping $t'$ defines a different Hamiltonian; Xu et al. (2024) find superconductivity coexisting with partially filled stripes there.
- All cited numerical studies rest on extrapolation and method assumptions rather than proofs.

## What would count
A qualifying contribution would deliver a reproducible numerical phase diagram with quantified uncertainties and demonstrated control of finite-size and method systematics, resolving whether d-wave pairing survives at the stated benchmark. The status is open: no claimed solution exists, and the cited numerical findings are evidence rather than proof. Finite-temperature pseudogap claims must be assessed separately from the ground-state ordering question.

Reproducibility harness: `verify/reproducible/repro.py` (see `verify/reproducible/README.md`) re-runs a submitted computation from a pinned requirements file with a fixed seed and compares the SHA-256 hashes of the outputs with a manifest. It does not decide correctness: **reproducible is not correct**, since a bug, a bad model or a numerical artifact reproduces just as faithfully. `checker_ready` stays `false` for this tier; a record needs the reviews described in `MAINTAINERS.md`, and the physics question (error control, finite-size and method systematics) remains a matter for expert judgement.

## References
- Qin, Schäfer, Andergassen, Corboz, Gull, 'The Hubbard model: a computational perspective', Annu. Rev. Condens. Matter Phys. 13 (2022) (https://arxiv.org/abs/2104.00064)
- Zheng et al. (Simons Collaboration), 'Stripe order in the underdoped region of the two-dimensional Hubbard model', Science 358 (2017) (https://arxiv.org/abs/1701.00054)
- Qin et al., 'Absence of superconductivity in the pure two-dimensional Hubbard model', PRX 10, 031016 (2020) (https://arxiv.org/abs/1910.08931)
- Xu et al., 'Coexistence of superconductivity with partially filled stripes in the Hubbard model', Science 384, adh7691 (2024) — model with next-nearest-neighbour hopping (https://arxiv.org/abs/2303.08376)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/B10*
