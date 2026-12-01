import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `ppt-squared-conjecture` (protocol v2).

A quantum channel `Φ : M_a → M_b` is given by its Choi matrix `J : Matrix (Fin a × Fin b) (Fin a × Fin b) ℂ`,
`J = ∑_{i,j} |i⟩⟨j| ⊗ Φ(|i⟩⟨j|)`, i.e. `Φ(|i⟩⟨j|) = ∑_{k,l} J (i,k) (j,l) |k⟩⟨l|`.
* `IsChannel J`: completely positive (`J` is positive semidefinite) and trace preserving (`∑_k J (i,k) (j,k) = δ_{ij}`).
* `IsPPT J`: the partial transpose on the output system, `(i,k),(j,l) ↦ J (i,l) (j,k)`, is positive semidefinite.
* `comp JΦ JΨ`: Choi matrix of `Ψ ∘ Φ` (`Φ : M_a → M_b`, `Ψ : M_b → M_c`):
  `∑_{k,l} JΦ (i,k) (j,l) * JΨ (k,m) (l,n)`.
* `IsEB J`: entanglement breaking = separable Choi matrix, `J = ∑_t A_t ⊗ B_t` with every `A_t`, `B_t` positive
  semidefinite (finite sum, `r` terms).
`Claim`: for all dimensions and all pairs of composable PPT channels, the composition is entanglement breaking.
A solution proves `Claim` or `¬ Claim`.
-/
namespace PptSquaredConjecture

abbrev Choi (a b : ℕ) := Matrix (Fin a × Fin b) (Fin a × Fin b) ℂ

def IsChannel {a b : ℕ} (J : Choi a b) : Prop :=
  J.PosSemidef ∧ ∀ i j : Fin a, ∑ k : Fin b, J (i, k) (j, k) = if i = j then 1 else 0

def IsPPT {a b : ℕ} (J : Choi a b) : Prop :=
  (Matrix.of fun (x y : Fin a × Fin b) => J (x.1, y.2) (y.1, x.2)).PosSemidef

noncomputable def comp {a b c : ℕ} (JΦ : Choi a b) (JΨ : Choi b c) : Choi a c :=
  Matrix.of fun (x y : Fin a × Fin c) =>
    ∑ k : Fin b, ∑ l : Fin b, JΦ (x.1, k) (y.1, l) * JΨ (k, x.2) (l, y.2)

def IsEB {a b : ℕ} (J : Choi a b) : Prop :=
  ∃ (r : ℕ) (A : Fin r → Matrix (Fin a) (Fin a) ℂ) (B : Fin r → Matrix (Fin b) (Fin b) ℂ),
    (∀ t, (A t).PosSemidef) ∧ (∀ t, (B t).PosSemidef) ∧
    ∀ (i j : Fin a) (k l : Fin b), J (i, k) (j, l) = ∑ t, A t i j * B t k l

def Claim : Prop :=
  ∀ (a b c : ℕ) (JΦ : Choi a b) (JΨ : Choi b c),
    IsChannel JΦ → IsPPT JΦ → IsChannel JΨ → IsPPT JΨ → IsEB (comp JΦ JΨ)

end PptSquaredConjecture
