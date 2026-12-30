import Mathlib

namespace FeedbackChannel.LDTComp

-- Candidate formalization. Run lake env lean before adding to verified claims.

theorem contrast_eq_iff_offset {ι : Type*} (v w : ι → ℚ) (ref : ι) :
    (∀ i, v i - v ref = w i - w ref) ↔
      ∃ k : ℚ, ∀ i, v i = w i + k := by
  constructor
  · intro h
    refine ⟨v ref - w ref, ?_⟩
    intro i
    have hi := h i
    linarith
  · rintro ⟨k, h⟩ i
    rw [h i, h ref]
    ring

theorem contrast_eq_iff_regret {ι : Type*} (v w : ι → ℚ)
    (ref imax jmax : ι) (hv : ∀ i, v i ≤ v imax)
    (hw : ∀ i, w i ≤ w jmax) :
    (∀ i, v i - v ref = w i - w ref) ↔
      (∀ i, v imax - v i = w jmax - w i) := by
  constructor
  · intro h i
    have h₁ := h imax
    have h₂ := h jmax
    have h₃ := h i
    have h₄ := hv jmax
    have h₅ := hw imax
    linarith
  · intro h i
    have h₁ := h i
    have h₂ := h ref
    linarith

theorem approximate_optimizer_regret {ι : Type*} (v w : ι → ℚ)
    (j : ι) (ε : ℚ) (hopt : ∀ i, w i ≤ w j)
    (hcontrast : ∀ a b, v a - v b ≤ w a - w b + ε) :
    ∀ i, v i - v j ≤ ε := by
  intro i
  have h₁ := hopt i
  have h₂ := hcontrast i j
  linarith

theorem interval_regret {ι : Type*} (v L U : ι → ℚ) (j : ι) (ε : ℚ)
    (hn : 0 ≤ ε) (hL : ∀ i, L i ≤ v i) (hU : ∀ i, v i ≤ U i)
    (hc : ∀ i, i ≠ j → U i - L j ≤ ε) :
    ∀ i, v i - v j ≤ ε := by
  intro i
  classical
  by_cases h : i = j
  · subst i
    linarith
  · have h₁ := hU i
    have h₂ := hL j
    have h₃ := hc i h
    linarith

theorem prune_strict {ι : Type*} (v L U : ι → ℚ) (i j : ι)
    (hL : L j ≤ v j) (hU : v i ≤ U i) (h : U i < L j) :
    v i < v j := by
  linarith

end FeedbackChannel.LDTComp

#print axioms FeedbackChannel.LDTComp.contrast_eq_iff_offset
#print axioms FeedbackChannel.LDTComp.contrast_eq_iff_regret
#print axioms FeedbackChannel.LDTComp.approximate_optimizer_regret
#print axioms FeedbackChannel.LDTComp.interval_regret
#print axioms FeedbackChannel.LDTComp.prune_strict
