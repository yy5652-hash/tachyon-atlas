import Mathlib

/-!
Frozen statement for the problem `aaronson-ambainis-conjecture` (protocol v2).

A function `p : {−1,1}ⁿ → ℝ` is encoded on `Fin n → Bool` (the bit `true` stands for the sign −1).
Every such function is a unique multilinear polynomial; its degree is at most `d` exactly when all Fourier
coefficients on sets of size greater than `d` vanish. Expectations are under the uniform measure.
`influence p i = E[(p x − p (x with sign i flipped))²] / 4`.
`Claim`: there are universal constants `c, C > 0` such that every `[0,1]`-valued function of degree at most `d ≥ 1`
with positive variance has a variable of influence at least `c (Var p / d)^C`.
(Degree at most `d` instead of exactly `d` gives the same statement: a smaller degree only strengthens the bound.)
A solution proves `Claim` or `¬ Claim`.
-/
namespace AaronsonAmbainisConjecture

/-- The sign (±1) of a bit. -/
def sgn (b : Bool) : ℝ := if b then -1 else 1

noncomputable def mean {n : ℕ} (p : (Fin n → Bool) → ℝ) : ℝ :=
  (∑ x, p x) / 2 ^ n

noncomputable def variance {n : ℕ} (p : (Fin n → Bool) → ℝ) : ℝ :=
  (∑ x, (p x - mean p) ^ 2) / 2 ^ n

/-- Fourier coefficient on the set `S`. -/
noncomputable def fourier {n : ℕ} (p : (Fin n → Bool) → ℝ) (S : Finset (Fin n)) : ℝ :=
  (∑ x, p x * ∏ i ∈ S, sgn (x i)) / 2 ^ n

/-- Flip the sign of coordinate `i`. -/
def flip {n : ℕ} (x : Fin n → Bool) (i : Fin n) : Fin n → Bool :=
  Function.update x i (!x i)

noncomputable def influence {n : ℕ} (p : (Fin n → Bool) → ℝ) (i : Fin n) : ℝ :=
  (∑ x, (p x - p (flip x i)) ^ 2) / 2 ^ n / 4

/-- The multilinear polynomial of `p` has degree at most `d`. -/
def DegreeLE {n : ℕ} (p : (Fin n → Bool) → ℝ) (d : ℕ) : Prop :=
  ∀ S : Finset (Fin n), d < S.card → fourier p S = 0

noncomputable def Claim : Prop :=
  ∃ c C : ℝ, 0 < c ∧ 0 < C ∧
    ∀ (n d : ℕ) (p : (Fin n → Bool) → ℝ), 1 ≤ d → (∀ x, 0 ≤ p x ∧ p x ≤ 1) →
      DegreeLE p d → 0 < variance p →
      ∃ i : Fin n, c * (variance p / (d : ℝ)) ^ C ≤ influence p i

end AaronsonAmbainisConjecture
