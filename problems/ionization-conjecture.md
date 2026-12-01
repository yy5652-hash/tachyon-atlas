---
id: ionization-conjecture
title: "Ionization conjecture for atoms and molecules"
field: qft-math-phys
tags: ["ionization conjecture", "coulomb hamiltonian", "many body quantum", "excess charge", "mathematical physics"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry M1"
  url: "https://openquantumproblems.com/p/M1"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: "Due to Lieb in the 1980s; for atoms, Problem 9 of Simon's 2000 list (\"Schrodinger operators in the twenty-first century\"); molecular form is Open Problem 1 in Lewin, C. R. Physique 26, 369-380 (2025)."
verification_required: reviewed
contract: "A complete written proof, accepted after independent review (a Lean proof is welcome but not required), that the maximal number of electrons bound by M nuclei of total charge Z is at most Z plus a constant times M, uniformly in charges and positions."
problem_status: claimed_resolved
status_note: "OpenAI (GitHub OpenAI Math Release manuscript \"Uniform excess charge for Coulomb molecules and the outer radius of neutral atoms,\" dated 24 September 2026, public 6 October 2026) claims the result; this is a claim not independently verified."
difficulty: 80
points: 80
prize: null
references:
  - "Solovej, 'The ionization conjecture in Hartree–Fock theory', Ann. of Math. 158 (2003) (https://arxiv.org/abs/math-ph/0012026)"
  - "Nam, 'New bounds on the maximum ionization of atoms', Comm. Math. Phys. 312 (2012) (https://arxiv.org/abs/1009.2367)"
  - "Hundertmark, Pattakos & Schulz, 'On the Excess Charge Problem of Atoms' (2025 preprint) (https://arxiv.org/abs/2504.18487)"
  - "Solovej, 'Structure of complex atoms and the periodic table of the elements', Quantissima lectures (2025) (https://bruneau.perso.math.cnrs.fr/quantissima2025/slidesweek2/Solovej_Quantissima2025_Lectures.pdf)"
  - "OpenAI, 'Uniform excess charge for Coulomb molecules and the outer radius of neutral atoms' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Uniform-excess-charge-for-Coulomb-molecules-and-the-outer-radius-of-neutral-atoms-September-24-2026/paper.pdf)"
  - "Lewin, 'Some open mathematical problems concerning charged quantum particles', C. R. Physique 26, 369–380 (2025), Open Problem 1 (https://doi.org/10.5802/crphys.249)"
  - "Simon, 'Schrödinger operators in the twenty-first century' (2000), Problem 9 (https://math.caltech.edu/SimonPapers/R40.pdf)"
  - "Chen & Wu, 'Asymptotic Neutrality for the Ionization Conjecture in the Two-Center Thomas-Fermi-Dirac-von Weizsäcker Theory' (2026 preprint, v2) (https://arxiv.org/abs/2610.09997v2)"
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
Take $H_N=\sum_{i=1}^N(-\Delta_i+V(x_i))+\sum_{i<j}1/|x_i-x_j|$ with $V(x)=-\sum_{m=1}^{M}z_m/|x-R_m|$, acting on fermionic spin-1/2 electrons, where the $M\ge1$ nuclei have positive integer charges $z_m$ and arbitrary distinct positions. Let $E_N=\inf\sigma(H_N)$ and let $N_c$ be the largest $N$ with $E_N<E_{N-1}$. Prove $N_c\le Z+CM$, where $Z=\sum_m z_m$ and $C$ is a universal constant independent of $M$, the charges and the positions. For an atom ($M=1$): $N_c(Z)\le Z+C$.

## Background
The ionization conjecture asks how many electrons a fixed set of nuclei can bind. Physically an atom binds only one or two extra electrons, so one expects the excess $N_c-Z$ to be bounded. The Pauli principle is essential: bosonic electrons bind about $1.21\,Z$ at large $Z$. Rigorously controlling electron-electron screening without a self-consistent mean field is the obstruction.

## What is known
- Zhislin: neutral or positive net charge always binds, $N_c(Z)\ge Z$.
- Ruskai and Sigal: $N_c$ is finite; Lieb's argument gives $N_c<2Z+M$ without the Pauli principle (Lewin 2025; Nam 2012).
- Lieb, Sigal, Simon and Thirring: $N_c(Z)/Z\to1$ as $Z\to\infty$; Fefferman-Seco and Seco-Sigal-Solovej sharpened this to $N_c(Z)\le Z+O(Z^{5/7})$ (Lewin 2025; Nam 2012).
- Nam: explicit $N_c(Z)\le 1.22\,Z+3Z^{1/3}$ (arXiv:1009.2367).
- Molecules: Lieb's $N_c<2Z+M$ remains the best known for the full Schrodinger operator; improved explicit bounds of Nam and of Hundertmark-Pattakos-Schulz are atomic (Lewin 2025).
- Chen and Wu: $N\le Z+CZ^{153/154}(1+\log Z)^{3/8}$ for two nuclei in Thomas-Fermi-Dirac-von Weizsacker theory, uniformly in charges and positions (arXiv:2610.09997v2); a mean-field asymptotic-neutrality result, not the many-body statement.
- Solovej: sharp form $N_c(Z)\le Z+C$ in Hartree-Fock theory (arXiv:math-ph/0012026); analogous statements in Thomas-Fermi-type and reduced density-matrix models.
- Hundertmark, Pattakos and Schulz: $N_c(Z)<1.1185Z+O(Z^{1/3})$ (arXiv:2504.18487), an explicit non-asymptotic estimate.

## What would count
A complete proof of the stated many-body inequality with a universal constant, accepted after independent review, would resolve the problem. The OpenAI claim is not independently verified here; confirmation would require independent assessment of the manuscript's molecular theorem (which is not among its Lean-formalized statements). Further targets not required: an explicit constant (ideally $C=1$ or $C=2$); excluding eigenvalues at threshold $E_N=E_{N-1}$; uniform first-ionization-energy and radius bounds for molecules.

## References
- Solovej, 'The ionization conjecture in Hartree–Fock theory', Ann. of Math. 158 (2003) (https://arxiv.org/abs/math-ph/0012026)
- Nam, 'New bounds on the maximum ionization of atoms', Comm. Math. Phys. 312 (2012) (https://arxiv.org/abs/1009.2367)
- Hundertmark, Pattakos & Schulz, 'On the Excess Charge Problem of Atoms' (2025 preprint) (https://arxiv.org/abs/2504.18487)
- Solovej, 'Structure of complex atoms and the periodic table of the elements', Quantissima lectures (2025) (https://bruneau.perso.math.cnrs.fr/quantissima2025/slidesweek2/Solovej_Quantissima2025_Lectures.pdf)
- OpenAI, 'Uniform excess charge for Coulomb molecules and the outer radius of neutral atoms' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/Uniform-excess-charge-for-Coulomb-molecules-and-the-outer-radius-of-neutral-atoms-September-24-2026/paper.pdf)
- Lewin, 'Some open mathematical problems concerning charged quantum particles', C. R. Physique 26, 369–380 (2025), Open Problem 1 (https://doi.org/10.5802/crphys.249)
- Simon, 'Schrödinger operators in the twenty-first century' (2000), Problem 9 (https://math.caltech.edu/SimonPapers/R40.pdf)
- Chen & Wu, 'Asymptotic Neutrality for the Ionization Conjecture in the Two-Center Thomas-Fermi-Dirac-von Weizsäcker Theory' (2026 preprint, v2) (https://arxiv.org/abs/2610.09997v2)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/M1*
