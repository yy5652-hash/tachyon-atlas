import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `npt-bound-entanglement` (protocol v2).

IMPORTANT: LOCC protocols are not formalised. "Distillable" is encoded through the n-copy criterion of
Horodecki, Horodecki and Horodecki (PRL 80, 5239 (1998)): a bipartite state `ρ` is distillable iff for some `n` there is a
vector `ψ` of Schmidt rank at most 2 on `(A^n) ⊗ (B^n)` with `⟨ψ| (ρ^{⊗n})^{Γ} |ψ⟩ < 0`, `Γ` the partial transpose on Bob.
Equivalently, local rank-2 projections of `ρ^{⊗n}` leave an NPT two-qubit state. The formal `Claim` is therefore the
statement "every NPT state satisfies the n-copy criterion", which is the problem by that (published) theorem, not by
a Lean proof.
A state is a positive semidefinite matrix of trace 1 on `Fin dA × Fin dB`; NPT means the partial transpose
`ρ^Γ (a,b) (a',b') = ρ (a,b') (a',b)` is not positive semidefinite.
"Distillable" means `E_D > 0`: by the same theorem (together with the two-qubit result that every NPT two-qubit state is
distillable) it is equivalent to the problem's "near-perfect Bell pairs from many copies by LOCC".
A solution proves `Claim`, or `¬ Claim`: an NPT state for which the criterion fails for every `n`. That establishes
`E_D = 0` (no LOCC protocol on any number of copies) only through the cited theorem, which is not proved in Lean; a
reviewer recording such a result must accept that citation.
-/
namespace NptBoundEntanglement

abbrev State (dA dB : ℕ) := Matrix (Fin dA × Fin dB) (Fin dA × Fin dB) ℂ

def IsState {dA dB : ℕ} (ρ : State dA dB) : Prop := ρ.PosSemidef ∧ ρ.trace = 1

/-- Partial transpose on the second system. -/
def pt {dA dB : ℕ} (ρ : State dA dB) : State dA dB :=
  Matrix.of fun x y => ρ (x.1, y.2) (y.1, x.2)

def IsNPT {dA dB : ℕ} (ρ : State dA dB) : Prop := ¬ (pt ρ).PosSemidef

/-- `ρ^{⊗n}` as a bipartite state on `(Fin n → Fin dA) × (Fin n → Fin dB)`. -/
noncomputable def copies {dA dB : ℕ} (ρ : State dA dB) (n : ℕ) :
    Matrix ((Fin n → Fin dA) × (Fin n → Fin dB)) ((Fin n → Fin dA) × (Fin n → Fin dB)) ℂ :=
  Matrix.of fun x y => ∏ k : Fin n, ρ (x.1 k, x.2 k) (y.1 k, y.2 k)

/-- The n-copy criterion: a nonzero vector `ψ` of Schmidt rank at most 2 with negative expectation of `(ρ^{⊗n})^Γ`. -/
def NCopyCriterion {dA dB : ℕ} (ρ : State dA dB) (n : ℕ) : Prop :=
  ∃ (u : Fin 2 → (Fin n → Fin dA) → ℂ) (v : Fin 2 → (Fin n → Fin dB) → ℂ),
    (∃ a b, ∑ t, u t a * v t b ≠ 0) ∧
    (∑ x : (Fin n → Fin dA) × (Fin n → Fin dB), ∑ y : (Fin n → Fin dA) × (Fin n → Fin dB),
      star (∑ t, u t x.1 * v t x.2) *
        ((Matrix.of fun (x y : (Fin n → Fin dA) × (Fin n → Fin dB)) =>
            copies ρ n (x.1, y.2) (y.1, x.2)) x y) *
        (∑ t, u t y.1 * v t y.2)).re < 0

def Claim : Prop :=
  ∀ (dA dB : ℕ) (ρ : State dA dB), IsState ρ → IsNPT ρ → ∃ n : ℕ, NCopyCriterion ρ n

end NptBoundEntanglement
