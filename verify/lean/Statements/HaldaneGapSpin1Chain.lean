import Mathlib

/-!
Frozen statement for the problem `haldane-gap-spin-1-chain` (protocol v2).

The Hilbert space of a ring of `L` spin-1 sites is `Config L → ℂ`, with `Config L = Fin L → Fin 3` (the three local
basis states are `S^z = +1, 0, -1`, in this order). `siteOp j s` acts as the 3×3 matrix `s` on site `j` and as the
identity elsewhere. `H L = ∑_j S_j · S_{j+1}` with the indices of `Fin L` taken mod `L` (periodic ring).
`Spec` is the set of real eigenvalues of `H L`; `H L` is Hermitian, so this is its whole spectrum.
`Claim`: there are `γ > 0` and `L₀` such that for every even `L ≥ L₀`, every spectral value of `H L` is either the
least one `E₀` or at least `E₀ + γ`. This is exactly `liminf_{L even} (E₁(L) - E₀(L)) > 0` with `E₁` the lowest
energy strictly above the ground space (a degenerate ground space is allowed and counts as one level).
A solution proves `Claim` or `¬ Claim`.
-/
namespace HaldaneGapSpin1Chain

abbrev Config (L : ℕ) := Fin L → Fin 3

/-- Spin-1 matrices in the basis `m = +1, 0, -1`. -/
noncomputable def sx : Matrix (Fin 3) (Fin 3) ℂ :=
  !![0, (Real.sqrt 2 / 2 : ℝ), 0; (Real.sqrt 2 / 2 : ℝ), 0, (Real.sqrt 2 / 2 : ℝ); 0, (Real.sqrt 2 / 2 : ℝ), 0]

noncomputable def sy : Matrix (Fin 3) (Fin 3) ℂ :=
  !![0, -Complex.I * (Real.sqrt 2 / 2 : ℝ), 0;
     Complex.I * (Real.sqrt 2 / 2 : ℝ), 0, -Complex.I * (Real.sqrt 2 / 2 : ℝ);
     0, Complex.I * (Real.sqrt 2 / 2 : ℝ), 0]

def sz : Matrix (Fin 3) (Fin 3) ℂ := !![1, 0, 0; 0, 0, 0; 0, 0, -1]

open Classical in
/-- The matrix `s` acting on site `j`, identity on the other sites. -/
noncomputable def siteOp {L : ℕ} (j : Fin L) (s : Matrix (Fin 3) (Fin 3) ℂ) :
    Matrix (Config L) (Config L) ℂ :=
  fun σ τ => if ∀ k, k ≠ j → σ k = τ k then s (σ j) (τ j) else 0

/-- Heisenberg Hamiltonian on the periodic ring of `L` sites. -/
noncomputable def H (L : ℕ) [NeZero L] : Matrix (Config L) (Config L) ℂ :=
  ∑ j : Fin L, (siteOp j sx * siteOp (j + 1) sx + siteOp j sy * siteOp (j + 1) sy +
    siteOp j sz * siteOp (j + 1) sz)

/-- Real eigenvalues of a matrix acting on vectors. -/
def Spec {ι : Type} [Fintype ι] (A : Matrix ι ι ℂ) : Set ℝ :=
  {E | ∃ φ : ι → ℂ, φ ≠ 0 ∧ A.mulVec φ = (E : ℂ) • φ}

def Claim : Prop :=
  ∃ γ : ℝ, 0 < γ ∧ ∃ L₀ : ℕ, ∀ (L : ℕ) [NeZero L], Even L → L₀ ≤ L →
    ∀ E₀ : ℝ, IsLeast (Spec (H L)) E₀ → ∀ E ∈ Spec (H L), E = E₀ ∨ E₀ + γ ≤ E

end HaldaneGapSpin1Chain
