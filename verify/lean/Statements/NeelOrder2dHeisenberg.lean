import Mathlib

/-!
Frozen statement for the problem `neel-order-2d-heisenberg` (protocol v2).

Finite square tori with `L × L` sites, `Site L = ZMod L × ZMod L`. The Hilbert space is `Config L → ℂ` with
`Config L = Site L → Fin 2` (local basis `S^z = +1/2, -1/2`). `siteOp j s` acts as the 2×2 matrix `s` on site `j` and
as the identity elsewhere. `H L = ∑_j (S_j · S_{j+e₁} + S_j · S_{j+e₂})` (nearest neighbours, periodic).
`Mx L = ∑_j (-1)^{j₁+j₂} S^x_j` (for even `L` the sign is well defined on the torus).
`IsGround ψ` says `ψ` is a unit vector minimising the energy `⟨φ|H|φ⟩` over all unit vectors, i.e. a ground state.
`Claim`: there are `c > 0` and `L₀` such that for every even `L ≥ L₀` and EVERY ground state `ψ`,
`⟨ψ|Mx²|ψ⟩ ≥ c |Λ|²` with `|Λ| = L²`. (On even tori the ground state is unique up to phase by the Marshall–Lieb–Mattis
theorem; stating it for every ground state makes the formal claim at least as strong as the one for the unique state.)
A solution proves `Claim` or `¬ Claim`.
-/
namespace NeelOrder2dHeisenberg

abbrev Site (L : ℕ) := ZMod L × ZMod L
abbrev Config (L : ℕ) := Site L → Fin 2

/-- Spin-1/2 matrices in the basis `S^z = +1/2, -1/2`. -/
noncomputable def sx : Matrix (Fin 2) (Fin 2) ℂ := !![0, 1 / 2; 1 / 2, 0]
noncomputable def sy : Matrix (Fin 2) (Fin 2) ℂ := !![0, -Complex.I / 2; Complex.I / 2, 0]
noncomputable def sz : Matrix (Fin 2) (Fin 2) ℂ := !![1 / 2, 0; 0, -1 / 2]

open Classical in
noncomputable def siteOp {L : ℕ} [NeZero L] (j : Site L) (s : Matrix (Fin 2) (Fin 2) ℂ) :
    Matrix (Config L) (Config L) ℂ :=
  fun σ τ => if ∀ k, k ≠ j → σ k = τ k then s (σ j) (τ j) else 0

/-- `S_i · S_j`. -/
noncomputable def dotOp {L : ℕ} [NeZero L] (i j : Site L) : Matrix (Config L) (Config L) ℂ :=
  siteOp i sx * siteOp j sx + siteOp i sy * siteOp j sy + siteOp i sz * siteOp j sz

noncomputable def H (L : ℕ) [NeZero L] : Matrix (Config L) (Config L) ℂ :=
  ∑ j : Site L, (dotOp j (j + (1, 0)) + dotOp j (j + (0, 1)))

noncomputable def Mx (L : ℕ) [NeZero L] : Matrix (Config L) (Config L) ℂ :=
  ∑ j : Site L, ((-1 : ℂ) ^ (j.1.val + j.2.val)) • siteOp j sx

/-- `⟨ψ|A|ψ⟩`, real part. -/
noncomputable def expect {ι : Type} [Fintype ι] (A : Matrix ι ι ℂ) (ψ : ι → ℂ) : ℝ :=
  (∑ x, star (ψ x) * (A.mulVec ψ) x).re

def IsUnit' {ι : Type} [Fintype ι] (ψ : ι → ℂ) : Prop := ∑ x, Complex.normSq (ψ x) = 1

/-- `ψ` is a ground state: a unit vector minimising the energy over unit vectors. -/
def IsGround {L : ℕ} [NeZero L] (ψ : Config L → ℂ) : Prop :=
  IsUnit' ψ ∧ ∀ φ : Config L → ℂ, IsUnit' φ → expect (H L) ψ ≤ expect (H L) φ

def Claim : Prop :=
  ∃ c : ℝ, 0 < c ∧ ∃ L₀ : ℕ, ∀ (L : ℕ) [NeZero L], Even L → L₀ ≤ L →
    ∀ ψ : Config L → ℂ, IsGround ψ → c * ((L : ℝ) ^ 2) ^ 2 ≤ expect (Mx L * Mx L) ψ

end NeelOrder2dHeisenberg
