import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `entanglement-of-purification-additivity` (protocol v2).

A bipartite state on finite index types `A`, `B` is a positive semidefinite matrix of trace 1 on `A × B`.
A purification with ancillas `A' = Fin m`, `B' = Fin n` is a vector `ψ` on `(A × Fin m) × (B × Fin n)` whose reduction
to `A × B` is the state: `ρ (a,b) (a',b') = ∑_{x,y} ψ ((a,x),(b,y)) * conj ψ ((a',x),(b',y))`.
`entropy` is the von Neumann entropy `∑ -λ log λ` of the eigenvalues of a Hermitian matrix.
`EP ρ` is the infimum, over all ancilla dimensions `m, n` and all purifications, of the entropy of the reduced state on
`A A'` (for a pure state this equals the entropy on `B B'`).
`tensor ρ σ` is the state `ρ ⊗ σ` on `(A × A₂) × (B × B₂)`, with the split `A A₂ : B B₂`.
`Claim`: `EP (ρ ⊗ σ) = EP ρ + EP σ` for all finite-dimensional states `ρ`, `σ`.
A solution proves `Claim` (additivity) or `¬ Claim` (a pair `ρ`, `σ` where it fails).
-/
namespace EntanglementOfPurificationAdditivity

open Classical in
/-- von Neumann entropy of a matrix (meaningful for Hermitian positive semidefinite matrices). -/
noncomputable def entropy {ι : Type} [Fintype ι] (R : Matrix ι ι ℂ) : ℝ :=
  if h : R.IsHermitian then ∑ i, Real.negMulLog (h.eigenvalues i) else 0

def IsState {A B : Type} [Fintype A] [Fintype B] (ρ : Matrix (A × B) (A × B) ℂ) : Prop :=
  ρ.PosSemidef ∧ ρ.trace = 1

/-- `ψ` purifies `ρ` with ancillas of dimensions `m` (on Alice's side) and `n` (on Bob's side). -/
def Purifies {A B : Type} [Fintype A] [Fintype B] (ρ : Matrix (A × B) (A × B) ℂ) (m n : ℕ)
    (ψ : (A × Fin m) × (B × Fin n) → ℂ) : Prop :=
  ∀ (a a' : A) (b b' : B), ρ (a, b) (a', b') =
    ∑ x : Fin m, ∑ y : Fin n, ψ ((a, x), (b, y)) * star (ψ ((a', x), (b', y)))

/-- Reduced state of `ψ` on `A × Fin m`. -/
def reducedA {A B : Type} [Fintype A] [Fintype B] {m n : ℕ} (ψ : (A × Fin m) × (B × Fin n) → ℂ) :
    Matrix (A × Fin m) (A × Fin m) ℂ :=
  Matrix.of fun p p' => ∑ q : B × Fin n, ψ (p, q) * star (ψ (p', q))

/-- Entanglement of purification (infimum form). -/
noncomputable def EP {A B : Type} [Fintype A] [Fintype B] (ρ : Matrix (A × B) (A × B) ℂ) : ℝ :=
  sInf {s : ℝ | ∃ (m n : ℕ) (ψ : (A × Fin m) × (B × Fin n) → ℂ),
    Purifies ρ m n ψ ∧ s = entropy (reducedA ψ)}

/-- `ρ ⊗ σ` on `(A × A₂) × (B × B₂)`. -/
def tensor {A B A₂ B₂ : Type} (ρ : Matrix (A × B) (A × B) ℂ) (σ : Matrix (A₂ × B₂) (A₂ × B₂) ℂ) :
    Matrix ((A × A₂) × (B × B₂)) ((A × A₂) × (B × B₂)) ℂ :=
  Matrix.of fun x y => ρ (x.1.1, x.2.1) (y.1.1, y.2.1) * σ (x.1.2, x.2.2) (y.1.2, y.2.2)

def Claim : Prop :=
  ∀ (A B A₂ B₂ : Type) [Fintype A] [Fintype B] [Fintype A₂] [Fintype B₂]
    (ρ : Matrix (A × B) (A × B) ℂ) (σ : Matrix (A₂ × B₂) (A₂ × B₂) ℂ),
    IsState ρ → IsState σ → EP (tensor ρ σ) = EP ρ + EP σ

end EntanglementOfPurificationAdditivity
