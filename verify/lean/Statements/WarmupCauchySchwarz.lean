import Mathlib

/-!
Frozen statement for the WARM-UP problem `warmup-cauchy-schwarz` (a known result, not an open problem).

The finite-dimensional Cauchy–Schwarz inequality, the step behind the Heisenberg–Robertson uncertainty
relation: for real vectors `a`, `b`, (Σ aᵢ bᵢ)² ≤ (Σ aᵢ²)(Σ bᵢ²).
-/
namespace WarmupCauchySchwarz

def Claim : Prop :=
  ∀ (n : ℕ) (a b : Fin n → ℝ), (∑ i, a i * b i) ^ 2 ≤ (∑ i, a i ^ 2) * (∑ i, b i ^ 2)

end WarmupCauchySchwarz
