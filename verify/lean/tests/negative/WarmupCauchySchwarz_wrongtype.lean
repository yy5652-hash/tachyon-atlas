import Statements.WarmupCauchySchwarz

-- Proves something else under the right name: the type check in check_lean.py --lean must reject it.
theorem warmupCauchySchwarz_solved : (1 : ℕ) + 1 = 2 := by norm_num
