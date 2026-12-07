import Mathlib

/-!
# Finite contextual observability and a single optional evidence purchase

All losses are sums of class-conditional masses (multiply by 1/2 for equal
prior expected loss). The optimization is pointwise, over finite alphabets.
Joint masses model one fixed evidence source; no independence is required.
-/

namespace FeedbackChannel.ContextualIntegrity

open scoped BigOperators

def binaryLoss (p q : ℚ) (allow : Bool) : ℚ :=
  if allow then q else p

def binaryChoice (p q : ℚ) : Bool :=
  if q ≤ p then true else false

theorem binary_point_lower (p q : ℚ) (a : Bool) :
    min p q ≤ binaryLoss p q a := by
  cases a <;> simp [binaryLoss, min_le_left, min_le_right]

theorem binary_point_attains (p q : ℚ) :
    binaryLoss p q (binaryChoice p q) = min p q := by
  by_cases h : q ≤ p
  · simp [binaryLoss, binaryChoice, h, min_eq_right h]
  · have hp : p ≤ q := le_of_not_ge h
    simp [binaryLoss, binaryChoice, h, min_eq_left hp]

def overlap {X : Type*} [Fintype X] (p q : X → ℚ) : ℚ :=
  ∑ x, min (p x) (q x)

def totalVariation {X : Type*} [Fintype X] (p q : X → ℚ) : ℚ :=
  (∑ x, |p x - q x|) / 2

theorem binary_lower {X : Type*} [Fintype X] (p q : X → ℚ)
    (a : X → Bool) :
    overlap p q ≤ ∑ x, binaryLoss (p x) (q x) (a x) := by
  unfold overlap
  exact Finset.sum_le_sum (fun x _ => binary_point_lower (p x) (q x) (a x))

theorem binary_attains {X : Type*} [Fintype X] (p q : X → ℚ) :
    (∑ x, binaryLoss (p x) (q x) (binaryChoice (p x) (q x))) =
      overlap p q := by
  unfold overlap
  apply Finset.sum_congr rfl
  intro x _
  exact binary_point_attains (p x) (q x)

/-- Arbitrary rational randomization probability: the same pointwise bound. -/
theorem randomized_binary_point_lower (p q a : ℚ)
    (ha : 0 ≤ a) (ha1 : a ≤ 1) :
    min p q ≤ a * q + (1 - a) * p := by
  calc
    min p q = a * min p q + (1 - a) * min p q := by ring
    _ ≤ a * q + (1 - a) * p :=
      add_le_add (mul_le_mul_of_nonneg_left (min_le_right p q) ha)
        (mul_le_mul_of_nonneg_left (min_le_left p q) (sub_nonneg.mpr ha1))

theorem randomized_binary_lower {X : Type*} [Fintype X]
    (p q a : X → ℚ) (ha : ∀ x, 0 ≤ a x) (ha1 : ∀ x, a x ≤ 1) :
    overlap p q ≤ ∑ x, (a x * q x + (1 - a x) * p x) := by
  unfold overlap
  exact Finset.sum_le_sum (fun x _ =>
    randomized_binary_point_lower (p x) (q x) (a x) (ha x) (ha1 x))

theorem twice_min (p q : ℚ) : 2 * min p q = p + q - |p - q| := by
  rcases le_total p q with h | h
  · rw [min_eq_left h, abs_of_nonpos (sub_nonpos.mpr h)]
    ring
  · rw [min_eq_right h, abs_of_nonneg (sub_nonneg.mpr h)]
    ring

theorem overlap_eq_one_sub_tv {X : Type*} [Fintype X]
    (p q : X → ℚ) (hp : ∑ x, p x = 1) (hq : ∑ x, q x = 1) :
    overlap p q = 1 - totalVariation p q := by
  have h : (2 : ℚ) * (∑ x, min (p x) (q x)) =
      ∑ x, (p x + q x - |p x - q x|) := by
    rw [Finset.mul_sum]
    apply Finset.sum_congr rfl
    intro x _
    exact twice_min (p x) (q x)
  rw [Finset.sum_sub_distrib, Finset.sum_add_distrib, hp, hq] at h
  unfold overlap totalVariation
  linarith

inductive Decision where
  | allow
  | deny
  | defer
  deriving DecidableEq

def terminalLoss (p q c : ℚ) : Decision → ℚ
  | .allow => q
  | .deny => p
  | .defer => c * (p + q)

def terminalValue (p q c : ℚ) : ℚ :=
  min (min p q) (c * (p + q))

def terminalChoice (p q c : ℚ) : Decision :=
  if c * (p + q) ≤ min p q then .defer
  else if q ≤ p then .allow else .deny

theorem terminal_lower (p q c : ℚ) (d : Decision) :
    terminalValue p q c ≤ terminalLoss p q c d := by
  unfold terminalValue
  cases d with
  | allow =>
    exact le_trans (min_le_left _ _) (min_le_right _ _)
  | deny =>
    exact le_trans (min_le_left _ _) (min_le_left _ _)
  | defer =>
    exact min_le_right _ _

theorem terminal_attains (p q c : ℚ) :
    terminalLoss p q c (terminalChoice p q c) = terminalValue p q c := by
  by_cases h : c * (p + q) ≤ min p q
  · rw [terminalValue, min_eq_right h]
    simp [terminalChoice, h, terminalLoss]
  · have hm : min p q ≤ c * (p + q) := le_of_not_ge h
    rw [terminalValue, min_eq_left hm]
    by_cases hb : q ≤ p
    · have hn : ¬ c * (p + q) ≤ q := by
        rw [min_eq_right hb] at h
        exact h
      simp [terminalChoice, hb, hn, terminalLoss]
    · have hp : p ≤ q := le_of_not_ge hb
      have hn : ¬ c * (p + q) ≤ p := by
        rw [min_eq_left hp] at h
        exact h
      simp [terminalChoice, hb, hp, hn, terminalLoss]

theorem deferral_lower {X : Type*} [Fintype X] (p q : X → ℚ)
    (c : ℚ) (d : X → Decision) :
    (∑ x, terminalValue (p x) (q x) c) ≤
      ∑ x, terminalLoss (p x) (q x) c (d x) :=
  Finset.sum_le_sum (fun x _ => terminal_lower (p x) (q x) c (d x))

theorem deferral_attains {X : Type*} [Fintype X] (p q : X → ℚ)
    (c : ℚ) :
    (∑ x, terminalLoss (p x) (q x) c (terminalChoice (p x) (q x) c)) =
      ∑ x, terminalValue (p x) (q x) c := by
  apply Finset.sum_congr rfl
  intro x _
  exact terminal_attains (p x) (q x) c

def mass {Y : Type*} [Fintype Y] (p : Y → ℚ) : ℚ := ∑ y, p y

def refinedValue {Y : Type*} [Fintype Y] (p q : Y → ℚ) (c : ℚ) : ℚ :=
  ∑ y, terminalValue (p y) (q y) c

/-- Optional free refinement weakly improves the optimum even for an empty
alphabet; a fixed coarse decision can always ignore the new evidence. -/
theorem refinement_le {Y : Type*} [Fintype Y] (p q : Y → ℚ) (c : ℚ) :
    refinedValue p q c ≤ terminalValue (mass p) (mass q) c := by
  unfold refinedValue terminalValue mass
  apply le_min
  · apply le_min
    · exact Finset.sum_le_sum (fun y _ =>
        le_trans (min_le_left _ _) (min_le_left _ _))
    · exact Finset.sum_le_sum (fun y _ =>
        le_trans (min_le_left _ _) (min_le_right _ _))
  · rw [← Finset.sum_add_distrib, Finset.mul_sum]
    exact Finset.sum_le_sum (fun y _ => min_le_right _ _)

def acquisitionValue {Y : Type*} [Fintype Y]
    (p q : Y → ℚ) (c k : ℚ) : ℚ :=
  k * (mass p + mass q) + refinedValue p q c

def sequentialValue {Y : Type*} [Fintype Y]
    (p q : Y → ℚ) (c k : ℚ) : ℚ :=
  min (terminalValue (mass p) (mass q) c) (acquisitionValue p q c k)

inductive FirstAction where
  | stop (d : Decision)
  | acquire
  deriving DecidableEq

def sequenceLoss {Y : Type*} [Fintype Y]
    (p q : Y → ℚ) (c k : ℚ) (a : FirstAction) (next : Y → Decision) : ℚ :=
  match a with
  | .stop d => terminalLoss (mass p) (mass q) c d
  | .acquire => k * (mass p + mass q) + ∑ y, terminalLoss (p y) (q y) c (next y)

def chooseFirst {Y : Type*} [Fintype Y]
    (p q : Y → ℚ) (c k : ℚ) : FirstAction :=
  if acquisitionValue p q c k ≤ terminalValue (mass p) (mass q) c
  then .acquire else .stop (terminalChoice (mass p) (mass q) c)

theorem sequential_lower {Y : Type*} [Fintype Y] (p q : Y → ℚ)
    (c k : ℚ) (a : FirstAction) (next : Y → Decision) :
    sequentialValue p q c k ≤ sequenceLoss p q c k a next := by
  unfold sequentialValue
  cases a with
  | stop d =>
    exact le_trans (min_le_left _ _) (terminal_lower (mass p) (mass q) c d)
  | acquire =>
    apply le_trans (min_le_right _ _)
    unfold acquisitionValue refinedValue sequenceLoss
    exact add_le_add (le_refl (k * (mass p + mass q))) (deferral_lower p q c next)

theorem sequential_attains {Y : Type*} [Fintype Y] (p q : Y → ℚ)
    (c k : ℚ) :
    sequenceLoss p q c k (chooseFirst p q c k)
      (fun y => terminalChoice (p y) (q y) c) = sequentialValue p q c k := by
  have hnext : (∑ y, terminalLoss (p y) (q y) c
      (terminalChoice (p y) (q y) c)) = refinedValue p q c :=
    deferral_attains p q c
  by_cases h : acquisitionValue p q c k ≤ terminalValue (mass p) (mass q) c
  · rw [sequentialValue, min_eq_right h]
    unfold chooseFirst
    rw [if_pos h]
    change k * (mass p + mass q) + (∑ y, terminalLoss (p y) (q y) c
      (terminalChoice (p y) (q y) c)) = acquisitionValue p q c k
    exact congrArg (fun z : ℚ => k * (mass p + mass q) + z) hnext
  · have hh : terminalValue (mass p) (mass q) c ≤ acquisitionValue p q c k :=
      le_of_not_ge h
    rw [sequentialValue, min_eq_left hh]
    unfold chooseFirst
    rw [if_neg h]
    exact terminal_attains (mass p) (mass q) c

/-- Global lower bound across coarse contexts, with a joint evidence alphabet. -/
theorem global_lower {X Y : Type*} [Fintype X] [Fintype Y]
    (p q : X → Y → ℚ) (c k : ℚ) (a : X → FirstAction)
    (next : X → Y → Decision) :
    (∑ x, sequentialValue (p x) (q x) c k) ≤
      ∑ x, sequenceLoss (p x) (q x) c k (a x) (next x) :=
  Finset.sum_le_sum (fun x _ => sequential_lower (p x) (q x) c k (a x) (next x))

theorem global_attains {X Y : Type*} [Fintype X] [Fintype Y]
    (p q : X → Y → ℚ) (c k : ℚ) :
    (∑ x, sequenceLoss (p x) (q x) c k
      (chooseFirst (p x) (q x) c k)
      (fun y => terminalChoice (p x y) (q x y) c)) =
        ∑ x, sequentialValue (p x) (q x) c k := by
  apply Finset.sum_congr rfl
  intro x _
  exact sequential_attains (p x) (q x) c k

theorem free_evidence_eq {Y : Type*} [Fintype Y] (p q : Y → ℚ) (c : ℚ) :
    sequentialValue p q c 0 = refinedValue p q c := by
  simp [sequentialValue, acquisitionValue, min_eq_right (refinement_le p q c)]

/-- Weak inequality includes exact break-even. Zero mass is intentionally
excluded from the divided threshold; the Bellman minimum still applies. -/
theorem acquire_iff_threshold {Y : Type*} [Fintype Y] (p q : Y → ℚ)
    (c k : ℚ) (hm : 0 < mass p + mass q) :
    acquisitionValue p q c k ≤ terminalValue (mass p) (mass q) c ↔
      k ≤ (terminalValue (mass p) (mass q) c - refinedValue p q c) /
        (mass p + mass q) := by
  rw [le_div_iff₀ hm]
  unfold acquisitionValue
  constructor <;> intro h <;> linarith

end FeedbackChannel.ContextualIntegrity
