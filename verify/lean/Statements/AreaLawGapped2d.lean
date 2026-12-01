import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `area-law-gapped-2d` (protocol v2).

Sites are points of `ℤ × ℤ`; a system is a finite set `S` of sites with on-site dimension `d` (Hilbert space
`(↥S → Fin d) → ℂ`). The Hamiltonian is `H = ∑_{X ⊆ S} h X` over all subsets `X` of `S`, where
* `h X` is Hermitian and acts as `B ⊗ 1` on `X` (`IsLocalOn`: its matrix elements vanish unless the configurations agree
  off `X`, and otherwise depend only on the `X` parts),
* `h X = 0` unless `X` is connected through nearest-neighbour steps inside `X` (interactions run along the graph, as for
  an induced subgraph of the lattice) and every two sites of `X` differ by at most `r` in each coordinate (finite
  range `r`). A term acting on a set `X` also acts on any larger `X'` (as `B ⊗ 1`), so longer-range or diagonal couplings
  are allowed whenever `S` contains sites connecting them; without the connectedness requirement a coupling could
  straddle the boundary of `A` without any counted edge and the claim would fail trivially (two sites at distance 2),
* `‖h X‖ ≤ J` in operator norm (`‖h X v‖² ≤ J² ‖v‖²`).
`IsGapped H ψ E γ`: `ψ` is a unit eigenvector with `H ψ = E ψ` and `⟨φ|H|φ⟩ ≥ (E+γ)‖φ‖²` for all `φ ⊥ ψ`
(so `E` is the lowest eigenvalue, simple, and the gap is at least `γ`).
`A` is a square region (`ℓ × ℓ` box) contained in `S`; `reduced` is the reduced state of `ψ` on `A`, `entropy` its von Neumann
entropy, and `boundary S A` the number of nearest-neighbour edges of the induced subgraph on `S` joining `A` to `S \ A`.
`Claim`: for all `d, r, J, γ` (with `d ≥ 1`, `J > 0`, `γ > 0`) there is `C` such that for every such system, every
square region and every such gapped ground state, `S(ρ_A) ≤ C · |∂A|`; `C` does not depend on `S`, `A` or the
(unspecified) Hamiltonian, only on `d, r, J, γ`. A solution proves `Claim` or `¬ Claim`.
-/
namespace AreaLawGapped2d

open Classical in
/-- von Neumann entropy of a matrix (meaningful for Hermitian positive semidefinite matrices). -/
noncomputable def entropy {ι : Type} [Fintype ι] (R : Matrix ι ι ℂ) : ℝ :=
  if h : R.IsHermitian then ∑ i, Real.negMulLog (h.eigenvalues i) else 0

abbrev Conf (S : Finset (ℤ × ℤ)) (d : ℕ) := ↥S → Fin d

/-- `A` acts as an operator supported on `X` (`B ⊗ 1`). -/
def IsLocalOn {S : Finset (ℤ × ℤ)} {d : ℕ} (X : Finset (ℤ × ℤ)) (A : Matrix (Conf S d) (Conf S d) ℂ) : Prop :=
  ∃ B : Conf S d → Conf S d → ℂ,
    (∀ σ σ' τ τ' : Conf S d, (∀ s : ↥S, (s : ℤ × ℤ) ∈ X → σ s = σ' s ∧ τ s = τ' s) → B σ τ = B σ' τ') ∧
    ∀ σ τ : Conf S d, A σ τ = if (∀ s : ↥S, (s : ℤ × ℤ) ∉ X → σ s = τ s) then B σ τ else 0

/-- Every two sites of `X` differ by at most `r` in each coordinate. -/
def Range (r : ℕ) (X : Finset (ℤ × ℤ)) : Prop :=
  ∀ x ∈ X, ∀ y ∈ X, |x.1 - y.1| ≤ r ∧ |x.2 - y.2| ≤ r

/-- `X` is connected by nearest-neighbour steps through sites of `X`. -/
def NnConnected (X : Finset (ℤ × ℤ)) : Prop :=
  ∀ x ∈ X, ∀ y ∈ X, Relation.ReflTransGen
    (fun a b : ℤ × ℤ => a ∈ X ∧ b ∈ X ∧ |a.1 - b.1| + |a.2 - b.2| = 1) x y

def OpNormLE {S : Finset (ℤ × ℤ)} {d : ℕ} (J : ℝ) (A : Matrix (Conf S d) (Conf S d) ℂ) : Prop :=
  ∀ v : Conf S d → ℂ, ∑ x, Complex.normSq ((A.mulVec v) x) ≤ J ^ 2 * ∑ x, Complex.normSq (v x)

/-- Admissible interaction `h` on `S`. -/
def Admissible (S : Finset (ℤ × ℤ)) (d r : ℕ) (J : ℝ) (h : Finset (ℤ × ℤ) → Matrix (Conf S d) (Conf S d) ℂ) : Prop :=
  ∀ X ∈ S.powerset, (h X).IsHermitian ∧ IsLocalOn X (h X) ∧ OpNormLE J (h X) ∧ (¬ (Range r X ∧ NnConnected X) → h X = 0)

/-- `⟨x, y⟩ = ∑ conj x_i y_i`. -/
def ip {ι : Type} [Fintype ι] (x y : ι → ℂ) : ℂ := ∑ i, star (x i) * y i

def IsGapped {ι : Type} [Fintype ι] (H : Matrix ι ι ℂ) (ψ : ι → ℂ) (E γ : ℝ) : Prop :=
  ip ψ ψ = 1 ∧ H.mulVec ψ = (E : ℂ) • ψ ∧
    ∀ φ : ι → ℂ, ip ψ φ = 0 → (E + γ) * (ip φ φ).re ≤ (ip φ (H.mulVec φ)).re

open Classical in
/-- Reduced state of `ψ` on `A ⊆ S`. -/
noncomputable def reduced {S : Finset (ℤ × ℤ)} {d : ℕ} (A : Finset (ℤ × ℤ)) (hA : A ⊆ S) (ψ : Conf S d → ℂ) :
    Matrix (↥A → Fin d) (↥A → Fin d) ℂ :=
  Matrix.of fun α α' =>
    ∑ σ : Conf S d, ∑ τ : Conf S d,
      if ((fun a : ↥A => σ ⟨a.1, hA a.2⟩) = α ∧ (fun a : ↥A => τ ⟨a.1, hA a.2⟩) = α' ∧
          ∀ s : ↥S, (s : ℤ × ℤ) ∉ A → σ s = τ s)
      then ψ σ * star (ψ τ) else 0

/-- The `ℓ × ℓ` box with lower corner `(x₀, y₀)`. -/
def box (x₀ y₀ : ℤ) (ℓ : ℕ) : Finset (ℤ × ℤ) :=
  Finset.Ico x₀ (x₀ + ℓ) ×ˢ Finset.Ico y₀ (y₀ + ℓ)

/-- Edges of the induced subgraph on `S` between `A` and `S \ A`. -/
def boundary (S A : Finset (ℤ × ℤ)) : ℕ :=
  ((A ×ˢ (S \ A)).filter fun p => |p.1.1 - p.2.1| + |p.1.2 - p.2.2| = 1).card

noncomputable def Claim : Prop :=
  ∀ (d r : ℕ) (J γ : ℝ), 1 ≤ d → 0 < J → 0 < γ →
    ∃ C : ℝ, ∀ (S : Finset (ℤ × ℤ)) (h : Finset (ℤ × ℤ) → Matrix (Conf S d) (Conf S d) ℂ),
      Admissible S d r J h →
      ∀ (ψ : Conf S d → ℂ) (E : ℝ), IsGapped (∑ X ∈ S.powerset, h X) ψ E γ →
      ∀ (x₀ y₀ : ℤ) (ℓ : ℕ) (hA : box x₀ y₀ ℓ ⊆ S),
        entropy (reduced (box x₀ y₀ ℓ) hA ψ) ≤ C * boundary S (box x₀ y₀ ℓ)

end AreaLawGapped2d
