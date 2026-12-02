import Statements.WarmupCauchySchwarz

open scoped BigOperators

theorem warmupCauchySchwarz_solved : WarmupCauchySchwarz.Claim := by
  intro n a b
  have row (i : Fin n) :
      (∑ j : Fin n, (a i * b j - b i * a j) ^ 2) =
        a i ^ 2 * (∑ j : Fin n, b j ^ 2) +
          b i ^ 2 * (∑ j : Fin n, a j ^ 2) -
            (2 * (a i * b i)) * (∑ j : Fin n, a j * b j) := by
    simp only [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro j _
    ring
  have squares_nonneg :
      0 ≤ ∑ i : Fin n, ∑ j : Fin n, (a i * b j - b i * a j) ^ 2 :=
    Finset.sum_nonneg fun i _ => Finset.sum_nonneg fun j _ => sq_nonneg _
  have gap_nonneg :
      0 ≤ 2 * ((∑ i : Fin n, a i ^ 2) * (∑ i : Fin n, b i ^ 2) -
        (∑ i : Fin n, a i * b i) ^ 2) := by
    calc
      0 ≤ ∑ i : Fin n, ∑ j : Fin n, (a i * b j - b i * a j) ^ 2 := squares_nonneg
      _ = 2 * ((∑ i : Fin n, a i ^ 2) * (∑ i : Fin n, b i ^ 2) -
        (∑ i : Fin n, a i * b i) ^ 2) := by
        simp only [row, Finset.sum_sub_distrib, Finset.sum_add_distrib,
          ← Finset.sum_mul, ← Finset.mul_sum]
        ring
  nlinarith only [gap_nonneg]
