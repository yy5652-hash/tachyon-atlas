---
id: isoentangled-mub-two-qutrits
title: "Complete isoentangled mutually unbiased bases of two qutrits"
field: quantum-information
tags: ["mutually unbiased bases", "entanglement spectrum", "two qutrits"]
source:
  name: "QIQCOP Zoo (qiqc-op.com), record op_01b6d53b3c2b1ef9"
  url: "https://qiqc-op.com/problem/op_01b6d53b3c2b1ef9/"
  license: "CC BY 4.0 (catalog content; code Apache-2.0)"
  original_ref: "Damski and Życzkowski, Sec. I (2026), arXiv:2611.18232"
verification_required: certified
contract: "An exact construction of ten pairwise mutually unbiased bases of two qutrits whose vectors all share one entanglement spectrum, with a public exact checker, or a proof that none exists."
problem_status: open
status_note: ""
difficulty: 55
points: 55
prize: null
references:
  - "B. S. Damski and K. Życzkowski, \"Maximally Entangled Mutually Unbiased Bases in Bipartite Systems of Unequal Prime Dimensions,\" (2026). https://arxiv.org/abs/2611.18232v1."
  - "J. Czartowski, D. Goyeneche, M. Grassl, and K. Życzkowski, \"Iso-entangled mutually unbiased bases, symmetric quantum measurements and mixed-state designs,\" (2020). https://arxiv.org/abs/1906.12291."
  - "B. S. Damski, R. Bistroń, D. Ponterio, J. Czartowski, and K. Życzkowski, \"Product Weyl-Heisenberg covariant mutually unbiased bases and extremal non-stabilizerness,\" (2026). https://arxiv.org/abs/2603.15550v2."
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Frozen exact-certificate checker certified/isoentangled-mub-two-qutrits added (existence side only); protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: true                 # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
In $\mathbb{C}^3\otimes\mathbb{C}^3$, consider ten orthonormal bases. Two bases are mutually unbiased when every cross-basis inner product has modulus squared $1/9$. For a unit vector $u$, the entanglement spectrum is the unordered list of eigenvalues of the reduced state $\operatorname{Tr}_B(\ket{u}\!\langle u\rvert)$. The question asks whether ten pairwise mutually unbiased bases exist such that all ninety vectors have one and the same entanglement spectrum.

## Background
Mutually unbiased bases are a standard structure in quantum information, tied to state discrimination and measurement design. Imposing equal entanglement across a whole complete set is a stronger structural demand. The two-qubit case has been settled constructively, while prime-dimensional bipartite systems beyond qubits remain open in the formulation above. The two-qutrit case is the first nontrivial instance.

## What is known
- Czartowski et al. [CGGZ20] construct a complete set of five isoentangled mutually unbiased bases on two qubits.
- Damski et al. [DBPCZ26] build nine mutually unbiased Hadamard bases from local Weyl--Heisenberg actions on a fiducial vector in the two-qutrit case; adding the computational basis gives a complete mutually unbiased set whose remaining basis consists of product states (Sec. IV.2, Theorem 2).
- The question of complete isoentangled sets on two equal prime-dimensional systems beyond qubits is raised in [DZ26], Sec. I, with the common-spectrum formulation following the local-unitary definition of [CGGZ20].

## What would count
A resolution must either provide ten explicit pairwise mutually unbiased bases of $\mathbb{C}^3\otimes\mathbb{C}^3$ together with a proof or exact certificate that all ninety vectors share a single entanglement spectrum, or give a proof that no such family exists. At certified tier, the construction must be exact and mechanically checkable (rational or algebraic entries with verifiable inner products and spectra), not merely a numerical search. A claimed resolution is not independently verified here; confirmation would require exact recomputation of all pairwise overlaps and of the reduced-state eigenvalues for every vector.

Automatic check: ten explicit bases of C^3 (x) C^3 with entries in a cyclotomic field `Q(zeta_n)`; the checker verifies exactly that each basis is orthonormal, that any two bases are mutually unbiased (`|<u|v>|^2 = 1/9`) and that all ninety vectors have the same entanglement spectrum, by comparing the exact coefficients of the characteristic polynomial of each reduced state (format: `verify/certified/checkers/isoentangled-mub-two-qutrits/FORMAT.md`). It covers the existence side only; a non-existence proof is reviewed by people. Entries outside a cyclotomic field of degree at most 16 are outside the format.

## References
- B. S. Damski and K. Życzkowski, "Maximally Entangled Mutually Unbiased Bases in Bipartite Systems of Unequal Prime Dimensions," (2026). https://arxiv.org/abs/2611.18232v1.
- J. Czartowski, D. Goyeneche, M. Grassl, and K. Życzkowski, "Iso-entangled mutually unbiased bases, symmetric quantum measurements and mixed-state designs," (2020). https://arxiv.org/abs/1906.12291.
- B. S. Damski, R. Bistroń, D. Ponterio, J. Czartowski, and K. Życzkowski, "Product Weyl-Heisenberg covariant mutually unbiased bases and extremal non-stabilizerness," (2026). https://arxiv.org/abs/2603.15550v2.

*Adapted (paraphrased and condensed) from the QIQCOP Zoo, catalog content CC BY 4.0, with the contributors credited there: https://qiqc-op.com/problem/op_01b6d53b3c2b1ef9/*
