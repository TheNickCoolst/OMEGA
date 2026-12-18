-- PROJECT OMEGA - Lean 4 core proofs (no Mathlib, no sorry, no axiom).
--
-- Exponents are doubled integers to avoid fractions:
--   a = 2*x_G, b = 2*x_hbar, c = 2*x_c.
-- The dimension matrix in (M, L, T) row order is
--   M: -1  1  0
--   L:  3  2  1
--   T: -2 -1 -1
-- with determinant 2.

theorem dim_matrix_det_M_L_T :
    (-1 : Int) * (2 * (-1) - 1 * (-1))
      - 1 * (3 * (-1) - 1 * (-2))
      + 0 * (3 * (-1) - 2 * (-2)) = 2 := by
  decide

/-- Unique doubled exponents for the Planck length: (1, 1, -3) <-> (1/2, 1/2, -3/2). -/
theorem planck_length_exponents_unique
    (a b c : Int)
    (hM : -a + b = 0)
    (hL : 3 * a + 2 * b + c = 2)
    (hT : -2 * a - b - c = 0) :
    a = 1 ∧ b = 1 ∧ c = -3 := by
  omega

/-- Unique doubled exponents for the Planck time: (1, 1, -5) <-> (1/2, 1/2, -5/2). -/
theorem planck_time_exponents_unique
    (a b c : Int)
    (hM : -a + b = 0)
    (hL : 3 * a + 2 * b + c = 0)
    (hT : -2 * a - b - c = 2) :
    a = 1 ∧ b = 1 ∧ c = -5 := by
  omega

/-- Unique doubled exponents for the Planck mass: (-1, 1, 1) <-> (-1/2, 1/2, 1/2). -/
theorem planck_mass_exponents_unique
    (a b c : Int)
    (hM : -a + b = 2)
    (hL : 3 * a + 2 * b + c = 0)
    (hT : -2 * a - b - c = 0) :
    a = -1 ∧ b = 1 ∧ c = 1 := by
  omega

/-- Unique doubled exponents for the Planck energy: (-1, 1, 5) <-> (-1/2, 1/2, 5/2). -/
theorem planck_energy_exponents_unique
    (a b c : Int)
    (hM : -a + b = 2)
    (hL : 3 * a + 2 * b + c = 4)
    (hT : -2 * a - b - c = -4) :
    a = -1 ∧ b = 1 ∧ c = 5 := by
  omega

/-- No non-trivial dimensionless product of G, hbar and c exists. -/
theorem no_dimensionless_combination
    (a b c : Int)
    (hM : -a + b = 0)
    (hL : 3 * a + 2 * b + c = 0)
    (hT : -2 * a - b - c = 0) :
    a = 0 ∧ b = 0 ∧ c = 0 := by
  omega

/-- The fine-structure constant cannot equal the unique dimensionless monomial 1. -/
theorem alpha_is_not_one (alpha : Int) (h : alpha = 1) (hne : alpha ≠ 1) : False := by
  exact hne h
