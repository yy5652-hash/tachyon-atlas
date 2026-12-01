import Mathlib

/-!
Frozen statement for the problem `mub-dimension-six` (protocol v2).

Bases are the columns of unitary matrices. The standard basis, `U`, `V` and `W` are four orthonormal bases of ℂ⁶.
Two bases are mutually unbiased when every overlap has squared modulus 1/6:
the overlap of the standard basis with the columns of `U` is the entry `U i j`;
the overlap of the columns of `U` with those of `V` is the entry `(Uᴴ V) i j`.
`Claim` says that four pairwise mutually unbiased bases exist, that is M(6) ≥ 4.
A solution proves `Claim` (four exist) or `¬ Claim` (none, so M(6) = 3 given the known three).
-/
namespace MubDimensionSix

def Claim : Prop :=
  ∃ U V W : Matrix (Fin 6) (Fin 6) ℂ,
    U ∈ Matrix.unitaryGroup (Fin 6) ℂ ∧ V ∈ Matrix.unitaryGroup (Fin 6) ℂ ∧
    W ∈ Matrix.unitaryGroup (Fin 6) ℂ ∧
    (∀ i j, ‖U i j‖ ^ 2 = 1 / 6) ∧ (∀ i j, ‖V i j‖ ^ 2 = 1 / 6) ∧ (∀ i j, ‖W i j‖ ^ 2 = 1 / 6) ∧
    (∀ i j, ‖(Matrix.conjTranspose U * V) i j‖ ^ 2 = 1 / 6) ∧
    (∀ i j, ‖(Matrix.conjTranspose U * W) i j‖ ^ 2 = 1 / 6) ∧
    (∀ i j, ‖(Matrix.conjTranspose V * W) i j‖ ^ 2 = 1 / 6)

end MubDimensionSix
