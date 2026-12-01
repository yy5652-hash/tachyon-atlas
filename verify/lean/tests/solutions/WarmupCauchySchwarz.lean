import Statements.WarmupCauchySchwarz

/-! Reference proof for the pipeline test only. It is NOT a submission and is never copied into Solutions/ except by
the self-test job in verify.yml. -/

theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by
  intro n a b
  simpa using Finset.sum_mul_sq_le_sq_mul_sq Finset.univ a b
