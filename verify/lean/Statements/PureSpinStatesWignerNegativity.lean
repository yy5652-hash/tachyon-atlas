import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `pure-spin-states-wigner-negativity` (protocol v2).

Spin `j = N/2` (`N = 2j`), Hilbert space `Fin (N+1) → ℂ` with basis `|j, m_k⟩`, `m_k = j - k` (`k = 0..N`).
* `jx, jy, jz`: standard spin matrices (Condon–Shortley phases), `nJ n = n₀ Jx + n₁ Jy + n₂ Jz` for a unit vector `n`.
* `proj N n k`: the projector onto the eigenvalue `m_k` of `n·J`, `∏_{k'≠k} (n·J - m_{k'}) / (m_k - m_{k'})`
  (the spectrum of `n·J` is `{m_0,…,m_N}`, each simple, so this is the spectral projector `|j,m_k;n⟩⟨j,m_k;n|`).
* `cg N k l`: the Clebsch–Gordan coefficient `⟨j m_k; l 0 | j m_k⟩`, by the Racah closed formula (all arguments of the
  factorials are natural numbers because `j - m_k = k`, `j + m_k = N - k`).
* `Δdiag N k = ∑_{l=0}^{2j} (2l+1)/(2j+1) · ⟨j m_k; l 0 | j m_k⟩`, `Δ n = ∑_k Δdiag N k · proj N n k`
  and `W ψ n = Re ⟨ψ|Δ n|ψ⟩` (the kernel is Hermitian, so `W` is real).
`Claim`: for every spin `j ≥ 1/2` (`N ≥ 1`) and every unit vector `ψ` there is a unit vector `n` with `W ψ n < 0`.
A solution proves `Claim` or `¬ Claim` (a pure spin state with everywhere non-negative Wigner function).
The case `j = 0` is excluded on purpose: there `W ≡ 1`.
-/
namespace PureSpinStatesWignerNegativity

abbrev Vec (N : ℕ) := Fin (N + 1) → ℂ

/-- `m_k = N/2 - k`. -/
noncomputable def mval (N : ℕ) (k : Fin (N + 1)) : ℝ := (N : ℝ) / 2 - (k : ℕ)

/-- `√(j(j+1) - m(m+1))` for `m = m_k`. -/
noncomputable def ladder (N : ℕ) (k : Fin (N + 1)) : ℝ :=
  Real.sqrt ((N : ℝ) / 2 * ((N : ℝ) / 2 + 1) - mval N k * (mval N k + 1))

noncomputable def jz (N : ℕ) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  Matrix.diagonal fun k => (mval N k : ℂ)

/-- `J₊ |m_k⟩ = ladder_k |m_{k-1}⟩`; `J₋` is its adjoint; `Jx = (J₊ + J₋)/2`. -/
noncomputable def jx (N : ℕ) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  Matrix.of fun r c =>
    if (r : ℕ) + 1 = c then (ladder N c / 2 : ℝ)
    else if (c : ℕ) + 1 = r then (ladder N r / 2 : ℝ) else 0

/-- `Jy = (J₊ - J₋)/(2i)`. -/
noncomputable def jy (N : ℕ) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  Matrix.of fun r c =>
    if (r : ℕ) + 1 = c then -Complex.I * (ladder N c / 2 : ℝ)
    else if (c : ℕ) + 1 = r then Complex.I * (ladder N r / 2 : ℝ) else 0

noncomputable def nJ (N : ℕ) (n : Fin 3 → ℝ) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  (n 0 : ℂ) • jx N + (n 1 : ℂ) • jy N + (n 2 : ℂ) • jz N

/-- Spectral projector of `n·J` onto the eigenvalue `m_k`. -/
noncomputable def proj (N : ℕ) (n : Fin 3 → ℝ) (k : Fin (N + 1)) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  (((List.finRange (N + 1)).filter (fun k' => k' ≠ k)).map fun k' =>
    (((mval N k - mval N k')⁻¹ : ℝ) : ℂ) • (nJ N n - (mval N k' : ℂ) • (1 : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ))).prod

/-- `⟨j m_k; l 0 | j m_k⟩` (Racah formula specialised to `j₁ = J = j`, `m₁ = M = m_k`, `j₂ = l`, `m₂ = 0`). -/
noncomputable def cg (N : ℕ) (k : Fin (N + 1)) (l : ℕ) : ℝ :=
  Real.sqrt (((N + 1) * (N - l).factorial * l.factorial * l.factorial : ℕ) / (N + l + 1).factorial) *
    (((N - k).factorial * (k : ℕ).factorial * l.factorial : ℕ) : ℝ) *
    ∑ i ∈ Finset.range (l + 1),
      if i ≤ (k : ℕ) ∧ l ≤ (N - k) + i then
        (-1 : ℝ) ^ i / ((i.factorial ^ 2 * (l - i).factorial ^ 2 * ((k : ℕ) - i).factorial *
          ((N - k) + i - l).factorial : ℕ) : ℝ)
      else 0

noncomputable def Δdiag (N : ℕ) (k : Fin (N + 1)) : ℝ :=
  ∑ l ∈ Finset.range (N + 1), (2 * (l : ℝ) + 1) / (N + 1) * cg N k l

/-- The Stratonovich kernel `Δ(n)` (self-dual, `s = 0`). -/
noncomputable def kernel (N : ℕ) (n : Fin 3 → ℝ) : Matrix (Fin (N + 1)) (Fin (N + 1)) ℂ :=
  ∑ k, (Δdiag N k : ℂ) • proj N n k

/-- Wigner function `W_ψ(n) = ⟨ψ|Δ(n)|ψ⟩` (real part). -/
noncomputable def W (N : ℕ) (ψ : Vec N) (n : Fin 3 → ℝ) : ℝ :=
  (∑ x, star (ψ x) * ((kernel N n).mulVec ψ) x).re

def Claim : Prop :=
  ∀ (N : ℕ), 1 ≤ N → ∀ ψ : Vec N, ∑ x, Complex.normSq (ψ x) = 1 →
    ∃ n : Fin 3 → ℝ, ∑ i, n i ^ 2 = 1 ∧ W N ψ n < 0

end PureSpinStatesWignerNegativity
