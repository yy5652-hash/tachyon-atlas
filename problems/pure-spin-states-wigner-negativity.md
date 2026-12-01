---
id: pure-spin-states-wigner-negativity
title: "No pure spin state has a non-negative SU(2) Wigner function"
field: foundations
tags: ["wigner function", "spin systems", "hudson theorem", "quasiprobability"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry F18"
  url: "https://openquantumproblems.com/p/F18"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: "Davis, Kumari, Mann and Ghose (2021) and Davis, Hennigar, Mann and Ghose (2023), as reported by Kam (2026)"
verification_required: lean
contract: "A Lean-checked proof that every pure spin state has a negative SU(2) Wigner function somewhere on the sphere, for all spin values, or an explicit counterexample."
problem_status: claimed_resolved
status_note: "Xiuzhi Yang claims a solution in \"Spherical Wigner Negativity of Pure Spin States\" (GitHub manuscript, 24 November 2026); this is a claim not independently verified here."
difficulty: 55
points: 55
prize: null
references:
  - "Yang, 'Spherical Wigner Negativity of Pure Spin States' (manuscript of 24 November 2026; GitHub repository with LaTeX source and PDF, not peer reviewed) (https://github.com/HandsomeSteven666/spherical-wigner-negativity-for-all-pure-spin-states/tree/75c19189c67319604e061f7f1afc7f37562a11d1)"
  - "Wang, 'Universal Wigner Negativity for Pure Spin States via π-Rotation Orthogonality' (Zenodo preprint v1.0.0, 26 November 2026; not peer reviewed) (https://doi.org/10.5281/zenodo.24563264)"
  - "Gichev, 'A note on common zeroes of Laplace–Beltrami eigenfunctions', Ann. Global Anal. Geom. 26, 201–208 (2004) (https://arxiv.org/abs/math/0511688)"
  - "Davis, Hennigar, Mann & Ghose, 'Stellar representation of extremal Wigner-negative spin states', J. Phys. A 56, 265302 (2023)"
  - "Davis, Kumari, Mann & Ghose, 'Wigner negativity in spin-j systems', Phys. Rev. Research 3, 033134 (2021) (https://arxiv.org/abs/2008.10167)"
  - "Kam, 'Hudson's theorem fails for the SU(1,1) discrete series' (2026 preprint) (https://arxiv.org/abs/2609.07242)"
  - "Gross, 'Hudson's theorem for finite-dimensional quantum systems', J. Math. Phys. 47, 122107 (2006) (https://arxiv.org/abs/quant-ph/0602001)"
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
Let $j\in\tfrac12\mathbb N$ and let $W_\rho(\mathbf n)=\mathrm{tr}[\rho\,\Delta_j(\mathbf n)]$ be the SU(2)-covariant Stratonovich Wigner function on $S^2$ with the self-dual kernel ($s=0$), where $\Delta_j(\mathbf n)=\sum_m\Delta_{j,m}|j,m;\mathbf n\rangle\langle j,m;\mathbf n|$ and $\Delta_{j,m}=\sum_{l=0}^{2j}\frac{2l+1}{2j+1}\langle j,m;l,0|j,m\rangle$. Decide whether it is true that for every $j$ and every pure state $|\psi\rangle\in\mathbb C^{2j+1}$ one has $\min_{\mathbf n\in S^2}W_{\psi}(\mathbf n)<0$, or whether instead some pure spin state has everywhere non-negative Wigner function.

## Background
The sphere $S^2=SU(2)/U(1)$ is the classical phase space of a spin-$j$ system, and the Stratonovich-Weyl correspondence assigns covariant quasiprobabilities on it, with traciality $\mathrm{tr}[AB]=\int W_AW_B\,d\mu$ and $d\mu=\frac{2j+1}{4\pi}\sin\theta\,d\theta\,d\varphi$. In flat phase space Hudson's theorem restricts non-negative Wigner functions to Gaussian pure states, and on odd-dimensional discrete Weyl-Heisenberg spaces to stabilizer states (Gross 2006). The conjecture is that on the sphere no pure state is Wigner-positive, not even spin coherent states; for $j=\tfrac12$ the state $|\!\uparrow\rangle$ has $W=\tfrac12+\tfrac{\sqrt3}2\cos\theta$, negative near the south pole.

## What is known
- Davis, Kumari, Mann and Ghose (2021) computed Wigner negativity for spin coherent, cat and Dicke states; coherent-state negativity decreases quickly with $j$ but stays non-zero numerically.
- Davis, Hennigar, Mann and Ghose (2023) proved every spin coherent state in every dimension has non-zero Wigner negativity, and studied maximally Wigner-negative states via the Majorana representation.
- Denis, Davis, Mann and Martin (2024) characterized mixed spin states whose Wigner function stays above a bound under every unitary via eigenvalue polytopes.
- For negative curvature, Klimov, Munoz, Leuchs, Gazeau and Sanchez-Soto (2026) showed all Perelomov SU(1,1) coherent states have strictly positive Wigner functions, and Kam (2026) showed Hudson's theorem fails for the SU(1,1) discrete series.

## What would count
A complete proof covering all $j$ and all pure states, or an explicit counterexample pure state, would resolve the lean-tier statement. The present claim by Yang (Theorems 1 and 2) is not independently verified here; confirming it requires checking the two-step argument (existence of a rotation $g$ with $\langle\psi|U_j(g)|\psi\rangle=0$ via Gichev's corollary, then the traciality contradiction) and the uniform bound. The exact minimal negative volume over pure states and its asymptotics remain open.

## References
- Yang, 'Spherical Wigner Negativity of Pure Spin States' (manuscript of 24 November 2026; GitHub repository with LaTeX source and PDF, not peer reviewed) (https://github.com/HandsomeSteven666/spherical-wigner-negativity-for-all-pure-spin-states/tree/75c19189c67319604e061f7f1afc7f37562a11d1)
- Wang, 'Universal Wigner Negativity for Pure Spin States via π-Rotation Orthogonality' (Zenodo preprint v1.0.0, 26 November 2026; not peer reviewed) (https://doi.org/10.5281/zenodo.24563264)
- Gichev, 'A note on common zeroes of Laplace–Beltrami eigenfunctions', Ann. Global Anal. Geom. 26, 201–208 (2004) (https://arxiv.org/abs/math/0511688)
- Davis, Hennigar, Mann & Ghose, 'Stellar representation of extremal Wigner-negative spin states', J. Phys. A 56, 265302 (2023)
- Davis, Kumari, Mann & Ghose, 'Wigner negativity in spin-j systems', Phys. Rev. Research 3, 033134 (2021) (https://arxiv.org/abs/2008.10167)
- Kam, 'Hudson's theorem fails for the SU(1,1) discrete series' (2026 preprint) (https://arxiv.org/abs/2609.07242)
- Gross, 'Hudson's theorem for finite-dimensional quantum systems', J. Math. Phys. 47, 122107 (2006) (https://arxiv.org/abs/quant-ph/0602001)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/F18*
