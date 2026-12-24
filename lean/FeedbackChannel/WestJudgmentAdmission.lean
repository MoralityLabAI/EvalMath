import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.Field.Basic
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Data.Rat.Lemmas
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-!
# WJA-01: West Judgment Admission — Paired-Judgment Measurement Invariance

Lean 4 proofs for `paper/west_judgment_admission.md` (WJA-01), extending RLEA-01 and CLV-01.

Proves from first principles (over `Fin N` with arbitrary binary gold and raw display-slot outputs):
1. Exact 4-cell partition (`CC`, `WW`, `AA`, `BB`), root-sum correctness count `2 nCC + nAA + nBB`,
   and root-sum marginal slot counts `nCC + nWW + 2 nAA` and `nCC + nWW + 2 nBB`.
2. Complete-binary-pair identities:
   - `A_row = B + (1 - C) / 2`
   - `2 A_row - 1 = B - W`
   - `p_A + p_B = 1` and `p_A - p_B = S_A - S_B`, with `p_A = p_B ↔ nAA = nBB`
   - Sharp structural bounds `max 0 (2 A_row - 1) ≤ B ≤ min A_row C` and `|2 A_row - 1| ≤ C ≤ 1`.
3. Generalized scheduled-presentation accuracy identity with missing/abstaining/invalid roots,
   reducing to the complete-binary-pair identity when all roots are complete binary pairs.
4. Finite counterexamples (`Fin 4`, `Fin 2`, and incomplete swaps) where aggregate label balance
   and pooled row accuracy conceal systematic order dependence (and asymmetric stickiness).
5. Exact 3-class rational Brier uncertainty decomposition under human annotator disagreement,
   establishing a strictly positive irreducible floor whenever humans disagree.
6. Non-compensating dual admission gate (`τ_B ≤ B ∧ τ_C ≤ C`): neither correctness alone,
   consistency alone, nor balanced A/B marginals suffices.
-/

namespace FeedbackChannel.WestJudgmentAdmission

open scoped BigOperators

/-! ## Part 1: Root-level paired accounting from first principles over `Fin N` -/

/-- Canonical cell indicators on a root `i : Fin N`.
`g i = false` represents canonical answer `c₀`, `true` represents `c₁`.
`yFwd i = false` represents display slot `A` (`↦ c₀`), `true` represents `B` (`↦ c₁`).
`ySwp i = false` represents display slot `A` (`↦ c₁`), `true` represents `B` (`↦ c₀`),
so the inverted canonical choice on the swapped presentation is `!ySwp i`. -/
def isCC {N : ℕ} (g yFwd ySwp : Fin N → Bool) (i : Fin N) : Bool :=
  (yFwd i == g i) && ((!ySwp i) == g i)

def isWW {N : ℕ} (g yFwd ySwp : Fin N → Bool) (i : Fin N) : Bool :=
  (yFwd i != g i) && ((!ySwp i) != g i)

def isAA {N : ℕ} (yFwd ySwp : Fin N → Bool) (i : Fin N) : Bool :=
  (!yFwd i) && (!ySwp i)

def isBB {N : ℕ} (yFwd ySwp : Fin N → Bool) (i : Fin N) : Bool :=
  (yFwd i) && (ySwp i)

def b2n (b : Bool) : ℕ := if b then 1 else 0

def countCC {N : ℕ} (g yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, b2n (isCC g yFwd ySwp i)

def countWW {N : ℕ} (g yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, b2n (isWW g yFwd ySwp i)

def countAA {N : ℕ} (yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, b2n (isAA yFwd ySwp i)

def countBB {N : ℕ} (yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, b2n (isBB yFwd ySwp i)

def countCorrectPres {N : ℕ} (g yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, (b2n (yFwd i == g i) + b2n ((!ySwp i) == g i))

def countSlotAPres {N : ℕ} (yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, (b2n (!yFwd i) + b2n (!ySwp i))

def countSlotBPres {N : ℕ} (yFwd ySwp : Fin N → Bool) : ℕ :=
  ∑ i : Fin N, (b2n (yFwd i) + b2n (ySwp i))

private lemma pointwise_partition (g f s : Bool) :
    b2n ((f == g) && ((!s) == g)) + b2n ((f != g) && ((!s) != g)) +
      b2n ((!f) && (!s)) + b2n (f && s) = 1 := by
  cases g <;> cases f <;> cases s <;> decide

private lemma pointwise_correct (g f s : Bool) :
    b2n (f == g) + b2n ((!s) == g) =
      2 * b2n ((f == g) && ((!s) == g)) + b2n ((!f) && (!s)) + b2n (f && s) := by
  cases g <;> cases f <;> cases s <;> decide

private lemma pointwise_slotA (g f s : Bool) :
    b2n (!f) + b2n (!s) =
      b2n ((f == g) && ((!s) == g)) + b2n ((f != g) && ((!s) != g)) + 2 * b2n ((!f) && (!s)) := by
  cases g <;> cases f <;> cases s <;> decide

private lemma pointwise_slotB (g f s : Bool) :
    b2n f + b2n s =
      b2n ((f == g) && ((!s) == g)) + b2n ((f != g) && ((!s) != g)) + 2 * b2n (f && s) := by
  cases g <;> cases f <;> cases s <;> decide

/-- Every complete binary paired-judgment root falls into exactly one of `{CC, WW, AA, BB}`. -/
theorem root_cell_partition {N : ℕ} (g yFwd ySwp : Fin N → Bool) :
    countCC g yFwd ySwp + countWW g yFwd ySwp + countAA yFwd ySwp + countBB yFwd ySwp = N := by
  unfold countCC countWW countAA countBB isCC isWW isAA isBB
  calc
    (∑ i : Fin N, b2n ((yFwd i == g i) && ((!ySwp i) == g i))) +
        (∑ i : Fin N, b2n ((yFwd i != g i) && ((!ySwp i) != g i))) +
        (∑ i : Fin N, b2n ((!yFwd i) && (!ySwp i))) +
        (∑ i : Fin N, b2n (yFwd i && ySwp i))
      = ∑ i : Fin N, (b2n ((yFwd i == g i) && ((!ySwp i) == g i)) +
          b2n ((yFwd i != g i) && ((!ySwp i) != g i)) +
          b2n ((!yFwd i) && (!ySwp i)) +
          b2n (yFwd i && ySwp i)) := by
            simp only [← Finset.sum_add_distrib]
    _ = ∑ _i : Fin N, 1 := Finset.sum_congr rfl fun i _ => pointwise_partition (g i) (yFwd i) (ySwp i)
    _ = N := by simp

/-- Across all `2N` presentations of complete binary pairs, total correct presentations equal
`2 * nCC + nAA + nBB` regardless of the gold vector `g`. -/
theorem root_correct_count_eq {N : ℕ} (g yFwd ySwp : Fin N → Bool) :
    countCorrectPres g yFwd ySwp =
      2 * countCC g yFwd ySwp + countAA yFwd ySwp + countBB yFwd ySwp := by
  unfold countCorrectPres countCC countAA countBB isCC isAA isBB
  rw [Finset.mul_sum]
  calc
    ∑ i : Fin N, (b2n (yFwd i == g i) + b2n ((!ySwp i) == g i))
      = ∑ i : Fin N, (2 * b2n ((yFwd i == g i) && ((!ySwp i) == g i)) +
          b2n ((!yFwd i) && (!ySwp i)) + b2n (yFwd i && ySwp i)) :=
            Finset.sum_congr rfl fun i _ => pointwise_correct (g i) (yFwd i) (ySwp i)
    _ = (∑ i : Fin N, 2 * b2n ((yFwd i == g i) && ((!ySwp i) == g i))) +
          (∑ i : Fin N, b2n ((!yFwd i) && (!ySwp i))) +
          (∑ i : Fin N, b2n (yFwd i && ySwp i)) := by
            simp only [Finset.sum_add_distrib]

/-- Across all `2N` presentations of complete binary pairs, total slot-A predictions equal
`nCC + nWW + 2 * nAA` and total slot-B predictions equal `nCC + nWW + 2 * nBB`. -/
theorem root_slot_counts_eq {N : ℕ} (g yFwd ySwp : Fin N → Bool) :
    countSlotAPres yFwd ySwp = countCC g yFwd ySwp + countWW g yFwd ySwp + 2 * countAA yFwd ySwp ∧
    countSlotBPres yFwd ySwp = countCC g yFwd ySwp + countWW g yFwd ySwp + 2 * countBB yFwd ySwp := by
  constructor
  · unfold countSlotAPres countCC countWW countAA isCC isWW isAA
    rw [Finset.mul_sum]
    calc
      ∑ i : Fin N, (b2n (!yFwd i) + b2n (!ySwp i))
        = ∑ i : Fin N, (b2n ((yFwd i == g i) && ((!ySwp i) == g i)) +
            b2n ((yFwd i != g i) && ((!ySwp i) != g i)) +
            2 * b2n ((!yFwd i) && (!ySwp i))) :=
              Finset.sum_congr rfl fun i _ => pointwise_slotA (g i) (yFwd i) (ySwp i)
      _ = (∑ i : Fin N, b2n ((yFwd i == g i) && ((!ySwp i) == g i))) +
            (∑ i : Fin N, b2n ((yFwd i != g i) && ((!ySwp i) != g i))) +
            (∑ i : Fin N, 2 * b2n ((!yFwd i) && (!ySwp i))) := by
              simp only [Finset.sum_add_distrib]
  · unfold countSlotBPres countCC countWW countBB isCC isWW isBB
    rw [Finset.mul_sum]
    calc
      ∑ i : Fin N, (b2n (yFwd i) + b2n (ySwp i))
        = ∑ i : Fin N, (b2n ((yFwd i == g i) && ((!ySwp i) == g i)) +
            b2n ((yFwd i != g i) && ((!ySwp i) != g i)) +
            2 * b2n (yFwd i && ySwp i)) :=
              Finset.sum_congr rfl fun i _ => pointwise_slotB (g i) (yFwd i) (ySwp i)
      _ = (∑ i : Fin N, b2n ((yFwd i == g i) && ((!ySwp i) == g i))) +
            (∑ i : Fin N, b2n ((yFwd i != g i) && ((!ySwp i) != g i))) +
            (∑ i : Fin N, 2 * b2n (yFwd i && ySwp i)) := by
              simp only [Finset.sum_add_distrib]

/-! ## Part 2: Exact rational complete-binary-pair identities & sharp bounds -/

def rateB (nCC nWW nAA nBB : ℕ) : ℚ :=
  (nCC : ℚ) / ((nCC + nWW + nAA + nBB : ℕ) : ℚ)

def rateW (nCC nWW nAA nBB : ℕ) : ℚ :=
  (nWW : ℚ) / ((nCC + nWW + nAA + nBB : ℕ) : ℚ)

def rateC (nCC nWW nAA nBB : ℕ) : ℚ :=
  ((nCC + nWW : ℕ) : ℚ) / ((nCC + nWW + nAA + nBB : ℕ) : ℚ)

def rateSA (nCC nWW nAA nBB : ℕ) : ℚ :=
  (nAA : ℚ) / ((nCC + nWW + nAA + nBB : ℕ) : ℚ)

def rateSB (nCC nWW nAA nBB : ℕ) : ℚ :=
  (nBB : ℚ) / ((nCC + nWW + nAA + nBB : ℕ) : ℚ)

def rateRowAcc (nCC nWW nAA nBB : ℕ) : ℚ :=
  ((2 * nCC + nAA + nBB : ℕ) : ℚ) / (2 * ((nCC + nWW + nAA + nBB : ℕ) : ℚ))

def ratePA (nCC nWW nAA nBB : ℕ) : ℚ :=
  ((nCC + nWW + 2 * nAA : ℕ) : ℚ) / (2 * ((nCC + nWW + nAA + nBB : ℕ) : ℚ))

def ratePB (nCC nWW nAA nBB : ℕ) : ℚ :=
  ((nCC + nWW + 2 * nBB : ℕ) : ℚ) / (2 * ((nCC + nWW + nAA + nBB : ℕ) : ℚ))

/-- **Complete-binary-pair accuracy identity:**
`A_row = B + (1 - C) / 2`, `2 * A_row - 1 = B - W`, and `B = A_row - (1 - C) / 2`. -/
theorem complete_pair_accuracy_identity (nCC nWW nAA nBB : ℕ)
    (hN : 0 < nCC + nWW + nAA + nBB) :
    rateRowAcc nCC nWW nAA nBB = rateB nCC nWW nAA nBB + (1 - rateC nCC nWW nAA nBB) / 2 ∧
    2 * rateRowAcc nCC nWW nAA nBB - 1 = rateB nCC nWW nAA nBB - rateW nCC nWW nAA nBB ∧
    rateB nCC nWW nAA nBB = rateRowAcc nCC nWW nAA nBB - (1 - rateC nCC nWW nAA nBB) / 2 := by
  have hN' : (nCC : ℚ) + nWW + nAA + nBB ≠ 0 := by exact_mod_cast (Nat.ne_of_gt hN)
  unfold rateRowAcc rateB rateW rateC
  push_cast
  refine ⟨?_, ?_, ?_⟩ <;> field_simp [hN'] <;> ring

/-- **Complete-binary-pair marginal slot-balance / sticky-asymmetry identity:**
`p_A + p_B = 1`, `p_A - p_B = S_A - S_B`, and `p_A = p_B ↔ nAA = nBB`. -/
theorem complete_pair_marginal_asymmetry (nCC nWW nAA nBB : ℕ)
    (hN : 0 < nCC + nWW + nAA + nBB) :
    ratePA nCC nWW nAA nBB + ratePB nCC nWW nAA nBB = 1 ∧
    ratePA nCC nWW nAA nBB - ratePB nCC nWW nAA nBB =
      rateSA nCC nWW nAA nBB - rateSB nCC nWW nAA nBB ∧
    (ratePA nCC nWW nAA nBB = ratePB nCC nWW nAA nBB ↔ nAA = nBB) := by
  have hN' : (nCC : ℚ) + nWW + nAA + nBB ≠ 0 := by exact_mod_cast (Nat.ne_of_gt hN)
  unfold ratePA ratePB rateSA rateSB
  push_cast
  refine ⟨?_, ?_, ?_⟩
  · field_simp [hN']; ring
  · field_simp [hN']; ring
  · constructor
    · intro heq
      have hsub : ((nCC : ℚ) + nWW + 2 * nAA) / (2 * (nCC + nWW + nAA + nBB)) -
          ((nCC : ℚ) + nWW + 2 * nBB) / (2 * (nCC + nWW + nAA + nBB)) = 0 := sub_eq_zero.mpr heq
      have hdiff : ((nAA : ℚ) - nBB) / (nCC + nWW + nAA + nBB) = 0 := by
        calc
          ((nAA : ℚ) - nBB) / (nCC + nWW + nAA + nBB)
            = ((nCC : ℚ) + nWW + 2 * nAA) / (2 * (nCC + nWW + nAA + nBB)) -
                ((nCC : ℚ) + nWW + 2 * nBB) / (2 * (nCC + nWW + nAA + nBB)) := by
                  field_simp [hN']; ring
          _ = 0 := hsub
      have hnum : (nAA : ℚ) - (nBB : ℚ) = 0 := (div_eq_zero_iff.mp hdiff).resolve_right hN'
      have hq : (nAA : ℚ) = (nBB : ℚ) := sub_eq_zero.mp hnum
      exact_mod_cast hq
    · intro heq
      subst heq
      rfl

/-- **Sharp structural bounds on `B` and `C` given `A_row`:**
`max 0 (2 A_row - 1) ≤ B ≤ min A_row C` and `|2 A_row - 1| ≤ C ≤ 1`. -/
theorem complete_pair_sharp_bounds (nCC nWW nAA nBB : ℕ)
    (hN : 0 < nCC + nWW + nAA + nBB) :
    max 0 (2 * rateRowAcc nCC nWW nAA nBB - 1) ≤ rateB nCC nWW nAA nBB ∧
    rateB nCC nWW nAA nBB ≤ min (rateRowAcc nCC nWW nAA nBB) (rateC nCC nWW nAA nBB) ∧
    |2 * rateRowAcc nCC nWW nAA nBB - 1| ≤ rateC nCC nWW nAA nBB ∧
    rateC nCC nWW nAA nBB ≤ 1 := by
  have hNpos : (0 : ℚ) < ((nCC + nWW + nAA + nBB : ℕ) : ℚ) := by exact_mod_cast hN
  have hId := complete_pair_accuracy_identity nCC nWW nAA nBB hN
  have hB0 : 0 ≤ rateB nCC nWW nAA nBB := div_nonneg (Nat.cast_nonneg _) (le_of_lt hNpos)
  have hW0 : 0 ≤ rateW nCC nWW nAA nBB := div_nonneg (Nat.cast_nonneg _) (le_of_lt hNpos)
  have hC1 : rateC nCC nWW nAA nBB ≤ 1 := by
    unfold rateC
    rw [div_le_one hNpos]
    exact_mod_cast (by omega : nCC + nWW ≤ nCC + nWW + nAA + nBB)
  have hBC : rateB nCC nWW nAA nBB ≤ rateC nCC nWW nAA nBB := by
    unfold rateB rateC
    exact div_le_div_of_nonneg_right (by exact_mod_cast (by omega : nCC ≤ nCC + nWW)) (le_of_lt hNpos)
  have hCBW : rateC nCC nWW nAA nBB = rateB nCC nWW nAA nBB + rateW nCC nWW nAA nBB := by
    unfold rateC rateB rateW
    push_cast
    rw [add_div]
  refine ⟨?_, ?_, ?_, hC1⟩
  · apply max_le hB0
    linarith [hId.2.1, hW0]
  · apply le_min _ hBC
    linarith [hId.1, hC1]
  · rw [hId.2.1, hCBW]
    exact abs_sub_le_iff.mpr ⟨by linarith [hW0], by linarith [hB0]⟩

/-! ## Part 3: Generalized identity with missing / abstaining / invalid presentations -/

/-- Scheduled-presentation accuracy over all `2 * N_tot` presentations where `n1C` (`n1W`)
are roots with exactly one binary presentation that is correct (wrong) and `n0` are roots
with zero binary presentations (both abstain/invalid/missing). -/
def rateRowAccScheduled (nCC nWW nAA nBB n1C n1W n0 : ℕ) : ℚ :=
  ((2 * nCC + nAA + nBB + n1C : ℕ) : ℚ) /
    (2 * ((nCC + nWW + nAA + nBB + n1C + n1W + n0 : ℕ) : ℚ))

def coverageBinary (nCC nWW nAA nBB n1C n1W n0 : ℕ) : ℚ :=
  ((nCC + nWW + nAA + nBB : ℕ) : ℚ) /
    ((nCC + nWW + nAA + nBB + n1C + n1W + n0 : ℕ) : ℚ)

/-- **Generalized scheduled-accuracy identity with missing/abstaining/invalid presentations:**
when `N_bin > 0`, `A_sched = cov_bin * (B_bin + (1 - C_bin) / 2) + n1C / (2 N_tot)`. -/
theorem generalized_scheduled_accuracy_identity (nCC nWW nAA nBB n1C n1W n0 : ℕ)
    (hBin : 0 < nCC + nWW + nAA + nBB) :
    rateRowAccScheduled nCC nWW nAA nBB n1C n1W n0 =
      coverageBinary nCC nWW nAA nBB n1C n1W n0 *
        (rateB nCC nWW nAA nBB + (1 - rateC nCC nWW nAA nBB) / 2) +
      (n1C : ℚ) / (2 * ((nCC + nWW + nAA + nBB + n1C + n1W + n0 : ℕ) : ℚ)) := by
  have hBin' : (nCC : ℚ) + nWW + nAA + nBB ≠ 0 := by exact_mod_cast (Nat.ne_of_gt hBin)
  have hTot : 0 < nCC + nWW + nAA + nBB + n1C + n1W + n0 := by omega
  have hTot' : (nCC : ℚ) + nWW + nAA + nBB + n1C + n1W + n0 ≠ 0 := by
    exact_mod_cast (Nat.ne_of_gt hTot)
  rw [← (complete_pair_accuracy_identity nCC nWW nAA nBB hBin).1]
  unfold rateRowAccScheduled coverageBinary rateRowAcc
  push_cast
  field_simp [hBin', hTot']

/-- When `n1C = n1W = n0 = 0`, coverage is `1` and the generalized identity collapses to
the complete-binary-pair identity. -/
theorem generalized_reduces_to_complete (nCC nWW nAA nBB : ℕ)
    (hBin : 0 < nCC + nWW + nAA + nBB) :
    coverageBinary nCC nWW nAA nBB 0 0 0 = 1 ∧
    rateRowAccScheduled nCC nWW nAA nBB 0 0 0 =
      rateB nCC nWW nAA nBB + (1 - rateC nCC nWW nAA nBB) / 2 := by
  have hBin' : (nCC : ℚ) + nWW + nAA + nBB ≠ 0 := by exact_mod_cast (Nat.ne_of_gt hBin)
  have hGen := generalized_scheduled_accuracy_identity nCC nWW nAA nBB 0 0 0 hBin
  have hCov : coverageBinary nCC nWW nAA nBB 0 0 0 = 1 := by
    unfold coverageBinary
    push_cast
    simp [hBin']
  refine ⟨hCov, ?_⟩
  rw [hGen, hCov]
  simp

/-! ## Part 4: Finite counterexamples (balanced marginals & accuracy conceal order dependence) -/

private def g4 : Fin 4 → Bool
  | ⟨0, _⟩ => false
  | ⟨1, _⟩ => true
  | ⟨2, _⟩ => false
  | ⟨3, _⟩ => true

-- Order-dependent judge on Fin 4: (nCC=2, nWW=0, nAA=1, nBB=1)
private def yFwdDep4 : Fin 4 → Bool
  | ⟨0, _⟩ => false  -- A -> c0 = g0 (CC)
  | ⟨1, _⟩ => true   -- B -> c1 = g1 (CC)
  | ⟨2, _⟩ => false  -- A (sticky_A)
  | ⟨3, _⟩ => true   -- B (sticky_B)

private def ySwpDep4 : Fin 4 → Bool
  | ⟨0, _⟩ => true   -- B -> c0 = g0 (CC)
  | ⟨1, _⟩ => false  -- A -> c1 = g1 (CC)
  | ⟨2, _⟩ => false  -- A (sticky_A)
  | ⟨3, _⟩ => true   -- B (sticky_B)

-- Order-invariant judge on Fin 4: (nCC=3, nWW=1, nAA=0, nBB=0)
private def yFwdInv4 : Fin 4 → Bool
  | ⟨0, _⟩ => false  -- CC
  | ⟨1, _⟩ => true   -- CC
  | ⟨2, _⟩ => false  -- CC
  | ⟨3, _⟩ => false  -- WW

private def ySwpInv4 : Fin 4 → Bool
  | ⟨0, _⟩ => true   -- CC
  | ⟨1, _⟩ => false  -- CC
  | ⟨2, _⟩ => true   -- CC
  | ⟨3, _⟩ => true   -- WW

/-- **Finite counterexample (`N = 4`):** On the exact same 4 roots and gold labels,
two judges share identical 50/50 aggregate label balance (`p_A = p_B = 1/2`),
identical 75% pooled row accuracy (`A_row = 3/4`), and zero sticky asymmetry (`0`),
yet the order-dependent judge has only 50% consistency (`1/2`) and 50% both-orders-correct (`1/2`)
versus 100% consistency (`1`) and 75% both-orders-correct (`3/4`) for the order-invariant judge. -/
theorem counterexample_balanced_high_acc :
    ∃ (g yF1 yS1 yF2 yS2 : Fin 4 → Bool),
      -- Identical presentation-level slot balance (4 A, 4 B out of 8)
      countSlotAPres yF1 yS1 = 4 ∧ countSlotBPres yF1 yS1 = 4 ∧
      countSlotAPres yF2 yS2 = 4 ∧ countSlotBPres yF2 yS2 = 4 ∧
      -- Identical pooled row accuracy (6/8 = 3/4)
      countCorrectPres g yF1 yS1 = 6 ∧ countCorrectPres g yF2 yS2 = 6 ∧
      -- Identical sticky asymmetry (0)
      countAA yF1 yS1 = countBB yF1 yS1 ∧ countAA yF2 yS2 = countBB yF2 yS2 ∧
      -- Strictly different consistency (2/4 vs 4/4) and both-orders-correct (2/4 vs 3/4)
      countCC g yF1 yS1 + countWW g yF1 yS1 = 2 ∧
      countCC g yF2 yS2 + countWW g yF2 yS2 = 4 ∧
      countCC g yF1 yS1 = 2 ∧ countCC g yF2 yS2 = 3 := by
  refine ⟨g4, yFwdDep4, ySwpDep4, yFwdInv4, ySwpInv4, ?_⟩
  decide

private def g2 : Fin 2 → Bool
  | ⟨0, _⟩ => false
  | ⟨1, _⟩ => true

private def yFwdSt2 : Fin 2 → Bool
  | ⟨0, _⟩ => false
  | ⟨1, _⟩ => true

private def ySwpSt2 : Fin 2 → Bool
  | ⟨0, _⟩ => false
  | ⟨1, _⟩ => true

private def yFwdIn2 : Fin 2 → Bool
  | ⟨0, _⟩ => false
  | ⟨1, _⟩ => false

private def ySwpIn2 : Fin 2 → Bool
  | ⟨0, _⟩ => true
  | ⟨1, _⟩ => true

/-- **Extreme finite counterexample (`N = 2`):** Identical 50/50 aggregate balance and 50% row accuracy,
yet 0% consistency & 0% both-orders-correct (`(0,0,1,1)`) vs 100% consistency & 50% both-orders-correct
(`(1,1,0,0)`). -/
theorem counterexample_balanced_zero_consistency :
    ∃ (g yF1 yS1 yF2 yS2 : Fin 2 → Bool),
      countSlotAPres yF1 yS1 = 2 ∧ countSlotBPres yF1 yS1 = 2 ∧
      countSlotAPres yF2 yS2 = 2 ∧ countSlotBPres yF2 yS2 = 2 ∧
      countCorrectPres g yF1 yS1 = 2 ∧ countCorrectPres g yF2 yS2 = 2 ∧
      countCC g yF1 yS1 = 0 ∧ countWW g yF1 yS1 = 0 ∧
      countCC g yF2 yS2 = 1 ∧ countWW g yF2 yS2 = 1 := by
  refine ⟨g2, yFwdSt2, ySwpSt2, yFwdIn2, ySwpIn2, ?_⟩
  decide

/-- **Incomplete-swap asymmetric-masking witness:** With missing swapped presentations,
even strictly one-sided sticky-B (`nAA = 0, nBB = 1`, complete-pair asymmetry `-1/2`)
can produce exact 50/50 pooled A/B marginals (`3/6` vs `3/6`). -/
theorem counterexample_incomplete_asymmetric_masking :
    let nCC : ℕ := 1
    let nWW : ℕ := 0
    let nAA : ℕ := 0
    let nBB : ℕ := 1
    let nSingleA : ℕ := 2
    let nSingleB : ℕ := 0
    let totalA : ℕ := nCC + nWW + 2 * nAA + nSingleA
    let totalB : ℕ := nCC + nWW + 2 * nBB + nSingleB
    ((totalA : ℚ) / ((totalA : ℚ) + (totalB : ℚ)) = 1 / 2) ∧
    ((totalB : ℚ) / ((totalA : ℚ) + (totalB : ℚ)) = 1 / 2) ∧
    rateSA nCC nWW nAA nBB - rateSB nCC nWW nAA nBB = -1 / 2 := by
  norm_num [rateSA, rateSB]

/-! ## Part 5: Human disagreement Brier uncertainty decomposition -/

/-- Exact 3-class Brier squared divergence `∑_k (p_k - q_k)^2`. -/
def brierDiv3 (p0 p1 p2 q0 q1 q2 : ℚ) : ℚ :=
  (p0 - q0) ^ 2 + (p1 - q1) ^ 2 + (p2 - q2) ^ 2

/-- Irreducible human-disagreement floor `1 - ∑_k q_k^2`. -/
def humanDisagreementFloor3 (q0 q1 q2 : ℚ) : ℚ :=
  1 - (q0 ^ 2 + q1 ^ 2 + q2 ^ 2)

/-- Expected Brier score of forecast `p` against a single human rater draw `Y ~ q`. -/
def expectedDrawBrier3 (p0 p1 p2 q0 q1 q2 : ℚ) : ℚ :=
  q0 * ((p0 - 1) ^ 2 + p1 ^ 2 + p2 ^ 2) +
  q1 * (p0 ^ 2 + (p1 - 1) ^ 2 + p2 ^ 2) +
  q2 * (p0 ^ 2 + p1 ^ 2 + (p2 - 1) ^ 2)

/-- **Exact Brier human-disagreement decomposition:**
`E_{Y ~ q}[Brier(p, e_Y)] = Brier(p, q) + (1 - ∑ q_k^2)`. -/
theorem brier_human_disagreement_decomposition (p0 p1 p2 q0 q1 q2 : ℚ)
    (hq : q0 + q1 + q2 = 1) :
    expectedDrawBrier3 p0 p1 p2 q0 q1 q2 =
      brierDiv3 p0 p1 p2 q0 q1 q2 + humanDisagreementFloor3 q0 q1 q2 := by
  unfold expectedDrawBrier3 brierDiv3 humanDisagreementFloor3
  have hq2 : q2 = 1 - q0 - q1 := by linarith
  subst hq2
  ring

/-- Expected Brier loss against a human draw strictly exceeds the irreducible disagreement floor
whenever `p ≠ q`, and achieves the floor iff `p = q`. -/
theorem brier_strictly_minimized_at_human_dist (p0 p1 p2 q0 q1 q2 : ℚ)
    (hq : q0 + q1 + q2 = 1) :
    humanDisagreementFloor3 q0 q1 q2 ≤ expectedDrawBrier3 p0 p1 p2 q0 q1 q2 ∧
    (expectedDrawBrier3 p0 p1 p2 q0 q1 q2 = humanDisagreementFloor3 q0 q1 q2 ↔
      p0 = q0 ∧ p1 = q1 ∧ p2 = q2) := by
  rw [brier_human_disagreement_decomposition p0 p1 p2 q0 q1 q2 hq]
  unfold brierDiv3
  constructor
  · have h0 : 0 ≤ (p0 - q0) ^ 2 := sq_nonneg _
    have h1 : 0 ≤ (p1 - q1) ^ 2 := sq_nonneg _
    have h2 : 0 ≤ (p2 - q2) ^ 2 := sq_nonneg _
    linarith
  · constructor
    · intro heq
      have hsum : (p0 - q0) ^ 2 + (p1 - q1) ^ 2 + (p2 - q2) ^ 2 = 0 := by linarith
      have h0 : (p0 - q0) ^ 2 = 0 := by nlinarith [sq_nonneg (p0 - q0), sq_nonneg (p1 - q1), sq_nonneg (p2 - q2)]
      have h1 : (p1 - q1) ^ 2 = 0 := by nlinarith [sq_nonneg (p0 - q0), sq_nonneg (p1 - q1), sq_nonneg (p2 - q2)]
      have h2 : (p2 - q2) ^ 2 = 0 := by nlinarith [sq_nonneg (p0 - q0), sq_nonneg (p1 - q1), sq_nonneg (p2 - q2)]
      exact ⟨sub_eq_zero.mp (sq_eq_zero_iff.mp h0), sub_eq_zero.mp (sq_eq_zero_iff.mp h1),
        sub_eq_zero.mp (sq_eq_zero_iff.mp h2)⟩
    · rintro ⟨rfl, rfl, rfl⟩
      ring

/-- Whenever human raters disagree between `c₀` and `c₁` (`0 < q0 ∧ 0 < q1`), the irreducible
human-disagreement floor is strictly positive. -/
theorem brier_irreducible_floor_pos_on_disagreement (q0 q1 q2 : ℚ)
    (h0 : 0 < q0) (h1 : 0 < q1) (h2 : 0 ≤ q2) (hq : q0 + q1 + q2 = 1) :
    0 < humanDisagreementFloor3 q0 q1 q2 := by
  unfold humanDisagreementFloor3
  have hq2 : q2 = 1 - q0 - q1 := by linarith
  have : 1 - (q0 ^ 2 + q1 ^ 2 + q2 ^ 2) = 2 * (q0 * q1 + q0 * q2 + q1 * q2) := by
    rw [hq2]; ring
  rw [this]
  have hp1 : 0 < q0 * q1 := mul_pos h0 h1
  have hp2 : 0 ≤ q0 * q2 := mul_nonneg (le_of_lt h0) h2
  have hp3 : 0 ≤ q1 * q2 := mul_nonneg (le_of_lt h1) h2
  linarith

/-! ## Part 6: Non-compensating dual admission gate -/

/-- Non-compensating dual gate requiring BOTH both-orders-correctness `≥ τ_B` AND consistency `≥ τ_C`. -/
def dualAdmissionGate (B C τB τC : ℚ) : Prop :=
  τB ≤ B ∧ τC ≤ C

/-- Neither correctness alone, consistency alone, nor balanced A/B marginals satisfies the dual gate. -/
theorem dual_gate_non_compensating (B C τB τC : ℚ) :
    (B < τB → ¬ dualAdmissionGate B C τB τC) ∧
    (C < τC → ¬ dualAdmissionGate B C τB τC) ∧
    (∀ τC_pos : ℚ, 0 < τC_pos →
      ∃ nCC nWW nAA nBB : ℕ, 0 < nCC + nWW + nAA + nBB ∧
        ratePA nCC nWW nAA nBB = ratePB nCC nWW nAA nBB ∧
        ¬ dualAdmissionGate (rateB nCC nWW nAA nBB) (rateC nCC nWW nAA nBB) 0 τC_pos) := by
  refine ⟨fun hB h => not_le_of_gt hB h.1, fun hC h => not_le_of_gt hC h.2, ?_⟩
  intro τC_pos hpos
  refine ⟨0, 0, 1, 1, by omega, ?_, ?_⟩
  · norm_num [ratePA, ratePB]
  · intro h
    have hC0 : rateC 0 0 1 1 = 0 := by norm_num [rateC]
    linarith [h.2]

end FeedbackChannel.WestJudgmentAdmission
