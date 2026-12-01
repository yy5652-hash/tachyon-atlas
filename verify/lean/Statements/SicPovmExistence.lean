import Mathlib

/-!
Frozen statement for the problem `sic-povm-existence` (protocol v2).

For every dimension d ≥ 2 there are d² unit vectors in ℂᵈ whose pairwise squared overlaps all equal 1/(d+1).
A solution proves `Claim` (exist in every dimension) or `¬ Claim` (some dimension d ≥ 2 has none).
Checking finitely many dimensions does not prove `Claim`.
-/
open scoped InnerProductSpace

namespace SicPovmExistence

def Claim : Prop :=
  ∀ d : ℕ, 2 ≤ d → ∃ v : Fin (d ^ 2) → EuclideanSpace ℂ (Fin d),
    (∀ j, ‖v j‖ = 1) ∧
    ∀ j k, j ≠ k → ‖⟪v j, v k⟫_ℂ‖ ^ 2 = 1 / ((d : ℝ) + 1)

end SicPovmExistence
