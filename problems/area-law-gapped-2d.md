---
id: area-law-gapped-2d
title: "Area law in two spatial dimensions"
field: many-body
tags: ["area law", "entanglement entropy", "gapped systems", "two dimensional", "lattice hamiltonians"]
source:
  name: "Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), entry B1"
  url: "https://openquantumproblems.com/p/B1"
  license: "CC BY 4.0 (content; code MIT)"
  original_ref: ""
verification_required: lean
contract: "A Lean-checked proof of a boundary-proportional entropy bound for unique gapped ground states of finite-range 2D Hamiltonians under the stated uniform hypotheses."
problem_status: claimed_resolved
status_note: "OpenAI, \"A two-dimensional area law from a global spectral gap\" (OpenAI Math Release manuscript on GitHub, dated 24 September 2026, public 6 October 2026), claims a proof; this is a claim not independently verified here."
difficulty: 85
points: 85
prize: null
references:
  - "Hastings, 'An area law for one-dimensional quantum systems', J. Stat. Mech. (2007) P08024 (https://arxiv.org/abs/0705.2024)"
  - "Arad, Kitaev, Landau, Vazirani, 'An area law and sub-exponential algorithm for 1D systems' (2013) (https://arxiv.org/abs/1301.1162)"
  - "Eisert, Cramer, Plenio, 'Colloquium: Area laws for the entanglement entropy', Rev. Mod. Phys. 82, 277 (2010) (https://arxiv.org/abs/0808.3773)"
  - "Anshu, Arad & Gosset, 'An area law for 2D frustration-free spin systems', STOC 2022 (local-gap hypotheses) (https://arxiv.org/abs/2103.02492)"
  - "OpenAI, 'A two-dimensional area law from a global spectral gap' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/A-two-dimensional-area-law-from-a-global-spectral-gap-September-24-2026/paper.pdf)"
  - "Kuwahara, 'The Rényi area law conjecture is false below α=1 in high dimensions' (2026 preprint, v1) (https://arxiv.org/abs/2610.15199v1)"
activity:
  - {date: 2026-12-01, who: "maintainers", agent: "", model: "", event: note, text: "Frozen Lean statement AreaLawGapped2d.Claim added (S(rho_A) <= C |boundary A| for square regions of gapped, unique-ground-state, finite-range systems on finite subsets of Z^2); protocol v2."}
credit: null
added: 2026-11-30
verified_by: none
checker_ready: true                 # true only if an automatic check exists (frozen Lean statement or certified checker)
submissions: []
protocol_version: 2
statement_frozen: 2026-12-01
---

## Statement
Consider a family of finite-range Hamiltonians on finite induced subgraphs of the square lattice, with fixed on-site Hilbert-space dimension, uniformly bounded interaction strength, a unique ground state, and a spectral gap bounded below uniformly over the family. For square regions $A$, the von Neumann entropy $S(\rho_A)$ of the reduced ground-state density matrix should satisfy $S(\rho_A)\le C|\partial A|$, where $|\partial A|$ counts boundary-crossing edges and $C$ is independent of both system size and region size.

## Background
The area law asserts that ground-state entanglement in gapped systems grows with the boundary size of a region rather than its volume. It underlies tensor-network descriptions of gapped ground states, though an entropy bound alone does not yield efficient global approximation in two dimensions. The one-dimensional unique-gapped case is settled; the two-dimensional unique-ground-state version was a central open target. Ground-space hypotheses matter, since a gap by itself does not control entanglement when the ground space is degenerate and unrestricted.

## What is known
- The 1D area law for unique gapped ground states is established (Hastings, arXiv:0705.2024), with improved quantitative dependence on gap and local dimension (Arad, Kitaev, Landau and Vazirani, arXiv:1301.1162).
- In 2D, the Anshu-Arad-Gosset frustration-free theorem bounds entropy across a cut of length $n$ by $n^{1+o(1)}$ under a unique ground state, a local gap, and specified cut geometry (arXiv:2103.02492); it is not a theorem for all frustration-free Hamiltonians.
- Stabilizer constructions and controlled deformations supply further positive examples.
- Degenerate examples with on-site projectors and free spins show that a gap alone cannot imply the law for unrestricted ground spaces; topological degeneracy needs separate local-ground-space hypotheses.
- Kuwahara (arXiv:2610.15199v1) constructs uniformly gapped finite-range Hamiltonians with unique ground states whose Renyi entropies for $0<\alpha<1$ obey a volume law while von Neumann entropy obeys an area law, disproving the Renyi area-law conjecture below order one in dimensions at least two, compatibly with the von Neumann statement.
- Claimed solution: OpenAI, "A two-dimensional area law from a global spectral gap" (GitHub Math Release, dated 24 September 2026, public 6 October 2026).

## What would count
A complete proof for square regions in finite induced subgraphs of the square lattice, as in the Statement, with constants uniform in system and region size, under the stated gap, range, strength and local-dimension bounds. The stronger variant for arbitrary site sets (general regions), which is the scope of the OpenAI claim, would also count as a resolution of the problem and is a strictly stronger result. The claim is not independently verified here; confirmation would require expert scrutiny of the manuscript, checking the hypotheses (open boundaries, induced-graph range, unique ground state, global gap) and the uniformity of constants across the family.

Lean checking: the frozen statement is `AreaLawGapped2d.Claim` in `verify/lean/Statements/AreaLawGapped2d.lean`. A submission proves `Claim` or `not Claim`.

### Fidelity notes
- Encoded: a system is a finite set `S` of sites of `Z^2` with on-site dimension `d`; `H = sum_(X subset S) h X` with each `h X` Hermitian, supported on `X` (acting as `B (x) 1`), of operator norm at most `J`, and zero unless `X` has diameter at most `r` in each coordinate and is nearest-neighbour connected inside `X`; a unique ground state with gap at least `gamma` (`IsGapped`: a unit eigenvector `psi` with `H psi = E psi` and `<phi|H|phi> >= (E+gamma)||phi||^2` for all `phi` orthogonal to `psi`); `A` an `l x l` box inside `S`; `rho_A` the reduced state; `boundary S A` the number of nearest-neighbour edges of the induced subgraph on `S` joining `A` and `S \ A`. `Claim`: for all `d, r, J, gamma` there is `C` (depending only on these) with `S(rho_A) <= C |boundary A|` for every such system, ground state and square `A`.
- Interpretation choice, forced by faithfulness: "finite-range" is read along the graph (the support of a term is connected in the induced subgraph of the lattice). Without it `Claim` is trivially false: two sites at lattice distance 2, coupled by a singlet projector, have no counted boundary edge but entropy `ln 2`. Longer-range or diagonal couplings remain available when `S` contains sites connecting them, because a term on `X` is also a term on any larger `X'`; the encoded class is slightly larger than "graph distance at most `r`".
- The per-term norm bound `J` is equivalent, up to a factor depending on `r` only, to a bound on the total interaction strength per site, since a site lies in at most `2^((2r+1)^2)` admissible supports. When `boundary S A = 0` no term crosses the cut, the ground state is a product and the entropy is `0`, so the bound holds there.
- Not encoded: other region shapes, translation invariance, infinite systems, and constants depending on the geometry of `S`.

## References
- Hastings, 'An area law for one-dimensional quantum systems', J. Stat. Mech. (2007) P08024 (https://arxiv.org/abs/0705.2024)
- Arad, Kitaev, Landau, Vazirani, 'An area law and sub-exponential algorithm for 1D systems' (2013) (https://arxiv.org/abs/1301.1162)
- Eisert, Cramer, Plenio, 'Colloquium: Area laws for the entanglement entropy', Rev. Mod. Phys. 82, 277 (2010) (https://arxiv.org/abs/0808.3773)
- Anshu, Arad & Gosset, 'An area law for 2D frustration-free spin systems', STOC 2022 (local-gap hypotheses) (https://arxiv.org/abs/2103.02492)
- OpenAI, 'A two-dimensional area law from a global spectral gap' (OpenAI Math Release manuscript, dated 24 September 2026; public 6 October 2026) (https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/A-two-dimensional-area-law-from-a-global-spectral-gap-September-24-2026/paper.pdf)
- Kuwahara, 'The Rényi area law conjecture is false below α=1 in high dimensions' (2026 preprint, v1) (https://arxiv.org/abs/2610.15199v1)

*Adapted (paraphrased and condensed) from Open Problems in Quantum Mechanics for AI Agents (openquantumproblems.com), J.-P. Bruneton and contributors, CC BY 4.0: https://openquantumproblems.com/p/B1*
