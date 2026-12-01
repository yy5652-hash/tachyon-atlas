import Mathlib

open scoped ComplexOrder

/-!
Frozen statement for the problem `many-copy-bell-nonlocality` (protocol v2).

A state of two `d`-level systems is a positive semidefinite matrix of trace 1 on `Fin d × Fin d`.
`IsSeparable ρ`: finite convex combination of product states (`ρ = ∑ₜ pₜ σA_t ⊗ σB_t`, all PSD, `pₜ ≥ 0`).
`copies ρ n` is `ρ^{⊗n}` as a bipartite state with Alice holding the `n` left factors and Bob the `n` right ones
(index types `Fin n → Fin d`).
A collective local measurement is a POVM on Alice's (resp. Bob's) `n` copies: `kx` settings (inputs), `ka` outcomes.
`behaviour` is `p(a,b|x,y) = Re tr[ρ^{⊗n} (E_{a|x} ⊗ F_{b|y})]`.
`IsLocal p`: `p` is a convex mixture of deterministic strategies (`p(a,b|x,y) = ∑_λ q_λ [f_λ x = a][g_λ y = b]`),
i.e. it has a local hidden-variable model.
`Claim`: every entangled (non-separable) state has, for some number of copies `n` and some finite POVM families, a
behaviour with no local hidden-variable model. A solution proves `Claim` or `¬ Claim` (an entangled state that stays
local for every `n` and every finite family of collective measurements).
-/
namespace ManyCopyBellNonlocality

abbrev State (d : ℕ) := Matrix (Fin d × Fin d) (Fin d × Fin d) ℂ

def IsState {d : ℕ} (ρ : State d) : Prop := ρ.PosSemidef ∧ ρ.trace = 1

def IsSeparable {d : ℕ} (ρ : State d) : Prop :=
  ∃ (r : ℕ) (p : Fin r → ℝ) (σA σB : Fin r → Matrix (Fin d) (Fin d) ℂ),
    (∀ t, 0 ≤ p t) ∧ (∀ t, (σA t).PosSemidef) ∧ (∀ t, (σB t).PosSemidef) ∧
    ∀ x y : Fin d × Fin d, ρ x y = ∑ t, (p t : ℂ) * σA t x.1 y.1 * σB t x.2 y.2

/-- `ρ^{⊗n}` with Alice's copies as the first index and Bob's as the second. -/
noncomputable def copies {d : ℕ} (ρ : State d) (n : ℕ) :
    Matrix ((Fin n → Fin d) × (Fin n → Fin d)) ((Fin n → Fin d) × (Fin n → Fin d)) ℂ :=
  Matrix.of fun x y => ∏ k : Fin n, ρ (x.1 k, x.2 k) (y.1 k, y.2 k)

/-- A POVM with `k` outcomes on the index type `ι`. -/
def IsPOVM {ι : Type} [Fintype ι] [DecidableEq ι] {k : ℕ} (E : Fin k → Matrix ι ι ℂ) : Prop :=
  (∀ a, (E a).PosSemidef) ∧ ∑ a, E a = 1

/-- `p(a,b|x,y)` for the state `ρ^{⊗n}` and collective POVMs `E x`, `F y`. -/
noncomputable def behaviour {d : ℕ} (ρ : State d) (n : ℕ) {kx ky ka kb : ℕ}
    (E : Fin kx → Fin ka → Matrix (Fin n → Fin d) (Fin n → Fin d) ℂ)
    (F : Fin ky → Fin kb → Matrix (Fin n → Fin d) (Fin n → Fin d) ℂ)
    (a : Fin ka) (b : Fin kb) (x : Fin kx) (y : Fin ky) : ℝ :=
  (∑ u : Fin n → Fin d, ∑ v : Fin n → Fin d, ∑ u' : Fin n → Fin d, ∑ v' : Fin n → Fin d,
    copies ρ n (u, v) (u', v') * E x a u' u * F y b v' v).re

/-- Local hidden-variable model: a probability distribution over deterministic strategies. -/
def IsLocal {kx ky ka kb : ℕ} (p : Fin ka → Fin kb → Fin kx → Fin ky → ℝ) : Prop :=
  ∃ q : (Fin kx → Fin ka) × (Fin ky → Fin kb) → ℝ,
    (∀ l, 0 ≤ q l) ∧ ∑ l, q l = 1 ∧
    ∀ a b x y, p a b x y = ∑ l, q l * (if l.1 x = a ∧ l.2 y = b then 1 else 0)

noncomputable def Claim : Prop :=
  ∀ (d : ℕ) (ρ : State d), IsState ρ → ¬ IsSeparable ρ →
    ∃ (n kx ky ka kb : ℕ)
      (E : Fin kx → Fin ka → Matrix (Fin n → Fin d) (Fin n → Fin d) ℂ)
      (F : Fin ky → Fin kb → Matrix (Fin n → Fin d) (Fin n → Fin d) ℂ),
      (∀ x, IsPOVM (E x)) ∧ (∀ y, IsPOVM (F y)) ∧ ¬ IsLocal (behaviour ρ n E F)

end ManyCopyBellNonlocality
