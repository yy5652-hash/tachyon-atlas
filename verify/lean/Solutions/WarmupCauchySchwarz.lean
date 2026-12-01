import Statements.WarmupCauchySchwarz

/-! Warm-up submission from an outside account (acceptance test of the contributor path). Known result. -/

theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by
  intro n a b
  simpa using Finset.sum_mul_sq_le_sq_mul_sq Finset.univ a b
