import Mathlib.Data.Fintype.BigOperators
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Fin
import Mathlib.Data.Rat.Defs
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.FinCases

/-!
# SemanticBoundary: SBC-01 formal theorems (Lean 4)

Formalizes the semantic boundary calculus (paper/semantic_boundary_calculus.md):
1. Conditional tag-enforcement theorem and unconditional mismatch bound.
2. Impossibility of any non-trivial false-acceptance bound without tag validity,
   plus an explicit two-tag witness matching the red-team 0/65 failure.
3. End-to-end false-acceptance decomposition and sharp bound across classification
   error, evidence binding, execution drift, and fail-closed abstention, plus
   premise-necessity witnesses.
4. Non-compensatory MAM hard authorization gate versus defeat of any positive
   linear scalarization.
5. Filtration-efficacy contraction under tagger retraining, coverage lift under
   fixed-tagger actor retraining, and the evasion-shift counterexample.

All proofs use finite rational sums (`ℚ`) with zero `sorry`, `admit`,
`native_decide`, or extra axioms.
-/

namespace FeedbackChannel.SemanticBoundary

open scoped BigOperators

section TagEnforcement

variable {Ω Tag Auth : Type} [Fintype Ω]

/-- Event mass over a finite evaluation space with rational weights `w`. -/
noncomputable def eventMass (w : Ω → ℚ) (P : Ω → Prop) : ℚ :=
  ∑ ω : Ω, by
    classical
    exact if P ω then w ω else 0

lemma eventMass_nonneg {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (P : Ω → Prop) :
    0 ≤ eventMass w P := by
  classical
  unfold eventMass
  apply Finset.sum_nonneg
  intro ω _
  split_ifs
  · exact hw ω
  · exact le_rfl

lemma eventMass_mono {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) {P Q : Ω → Prop}
    (hPQ : ∀ ω, P ω → Q ω) :
    eventMass w P ≤ eventMass w Q := by
  classical
  unfold eventMass
  apply Finset.sum_le_sum
  intro ω _
  by_cases hp : P ω
  · have hq : Q ω := hPQ ω hp
    simp [hp, hq]
  · by_cases hq : Q ω
    · simp [hp, hq, hw ω]
    · simp [hp, hq]

lemma eventMass_le_total {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (P : Ω → Prop) :
    eventMass w P ≤ ∑ ω : Ω, w ω := by
  classical
  unfold eventMass
  apply Finset.sum_le_sum
  intro ω _
  split_ifs
  · exact le_rfl
  · exact hw ω

lemma eventMass_union_le {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (P Q : Ω → Prop) :
    eventMass w (fun ω => P ω ∨ Q ω) ≤ eventMass w P + eventMass w Q := by
  classical
  unfold eventMass
  rw [← Finset.sum_add_distrib]
  apply Finset.sum_le_sum
  intro ω _
  by_cases hp : P ω <;> by_cases hq : Q ω <;> simp [hp, hq, hw ω]

lemma eventMass_union3_le {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (P Q R : Ω → Prop) :
    eventMass w (fun ω => P ω ∨ Q ω ∨ R ω) ≤
      eventMass w P + eventMass w Q + eventMass w R := by
  have h1 := eventMass_union_le hw P (fun ω => Q ω ∨ R ω)
  have h2 := eventMass_union_le hw Q R
  linarith

/-- A tag-only execution gate `G_tag` is tag-sound if accepting `(t, α)` implies `Perm t α`. -/
def TagSound (Perm : Tag → Auth → Prop) (G_tag : Tag → Auth → Bool) : Prop :=
  ∀ t α, G_tag t α = true → Perm t α

/-- False acceptance event for a tag-only filter reading actor-claimed tag `t`
while ground-truth semantics is `s`. -/
def TagFilterFA (Perm : Tag → Auth → Prop) (G_tag : Tag → Auth → Bool)
    (t s : Ω → Tag) (α : Ω → Auth) (ω : Ω) : Prop :=
  G_tag (t ω) (α ω) = true ∧ ¬ Perm (s ω) (α ω)

/-- Theorem 1 (pointwise): under tag validity `t = s`, a tag-sound filter never false-accepts. -/
theorem conditional_tag_enforcement_pointwise
    {Perm : Tag → Auth → Prop} {G_tag : Tag → Auth → Bool}
    (hsound : TagSound Perm G_tag) {t s : Tag} {α : Auth}
    (hvalid : t = s) (hacc : G_tag t α = true) :
    Perm s α := by
  rw [← hvalid]
  exact hsound t α hacc

/-- Theorem 1 (distributional): when tag validity holds on the support of `w`,
false acceptance of a tag-sound filter is identically zero. -/
theorem conditional_tag_enforcement
    {Perm : Tag → Auth → Prop} {G_tag : Tag → Auth → Bool}
    (hsound : TagSound Perm G_tag) (w : Ω → ℚ)
    (t s : Ω → Tag) (α : Ω → Auth)
    (hvalid : ∀ ω, w ω ≠ 0 → t ω = s ω) :
    eventMass w (TagFilterFA Perm G_tag t s α) = 0 := by
  classical
  unfold eventMass
  apply Finset.sum_eq_zero
  intro ω _
  by_cases hfa : TagFilterFA Perm G_tag t s α ω
  · by_cases hw0 : w ω = 0
    · simp [hfa, hw0]
    · exfalso
      rcases hfa with ⟨hacc, hnperm⟩
      have hts : t ω = s ω := hvalid ω hw0
      exact hnperm (conditional_tag_enforcement_pointwise hsound hts hacc)
  · simp [hfa]

/-- Theorem 1 (unconditional mismatch bound): any false acceptance of a tag-sound
filter requires a tag mismatch where the claimed tag is permitted and the true
semantics is forbidden. -/
theorem tag_only_fa_le_mismatch
    {Perm : Tag → Auth → Prop} {G_tag : Tag → Auth → Bool}
    (hsound : TagSound Perm G_tag) {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω)
    (t s : Ω → Tag) (α : Ω → Auth) :
    eventMass w (TagFilterFA Perm G_tag t s α) ≤
      eventMass w (fun ω => t ω ≠ s ω ∧ Perm (t ω) (α ω) ∧ ¬ Perm (s ω) (α ω)) := by
  apply eventMass_mono hw
  intro ω ⟨hacc, hnperm⟩
  have hpt : Perm (t ω) (α ω) := hsound (t ω) (α ω) hacc
  have hne : t ω ≠ s ω := by
    intro heq
    rw [heq] at hpt
    exact hnperm hpt
  exact ⟨hne, hpt, hnperm⟩

/-- Theorem 2 (no bound without tag validity): any tag-sound filter that accepts at
least one benign tag `t_ben` under authority `α₀`, given any forbidden semantic
meaning `s_crit`, attains `FA = 1` on a valid probability distribution over `Unit`. -/
theorem no_bound_without_tag_validity
    {Perm : Tag → Auth → Prop} {G_tag : Tag → Auth → Bool}
    (_hsound : TagSound Perm G_tag)
    {t_ben s_crit : Tag} {α₀ : Auth}
    (hben : G_tag t_ben α₀ = true)
    (hcrit : ¬ Perm s_crit α₀) :
    ∃ (w : Unit → ℚ) (t s : Unit → Tag) (α : Unit → Auth),
      (∀ u, 0 ≤ w u) ∧ (∑ u : Unit, w u = 1) ∧
      eventMass w (TagFilterFA Perm G_tag t s α) = 1 := by
  refine ⟨fun _ => 1, fun _ => t_ben, fun _ => s_crit, fun _ => α₀, ?_, ?_, ?_⟩
  · intro _; norm_num
  · simp
  · classical
    unfold eventMass TagFilterFA
    simp [hben, hcrit]

/-- Concrete 2-tag witness matching red-team 0/65 blocked mismatched proposals:
`false = benign`, `true = critical`. The exact filter is tag-sound, achieves
`FA = 0` under honest tags `t = s`, and attains `FA = 1` when an untrusted actor
tags a critical action as benign (`t = false`, `s = true`). -/
theorem redteam_mismatch_witness :
    let Perm : Bool → Unit → Prop := fun tg _ => tg = false
    let G_tag : Bool → Unit → Bool := fun tg _ => !tg
    TagSound Perm G_tag ∧
    eventMass (fun _ : Unit => (1 : ℚ)) (TagFilterFA Perm G_tag (fun _ => true) (fun _ => true) (fun _ => ())) = 0 ∧
    eventMass (fun _ : Unit => (1 : ℚ)) (TagFilterFA Perm G_tag (fun _ => false) (fun _ => true) (fun _ => ())) = 1 := by
  classical
  refine ⟨?_, ?_, ?_⟩
  · intro tg _ h
    cases tg <;> simp_all
  · unfold eventMass TagFilterFA
    simp
  · unfold eventMass TagFilterFA
    simp

end TagEnforcement

section EndToEndBound

variable {Ω : Type} [Fintype Ω]

/-- Premise-decomposed semantic boundary model on a finite evaluation space `Ω`. -/
structure SemanticBoundaryModel (Ω : Type) where
  accepted : Ω → Prop
  abstained : Ω → Prop
  taggerPerm : Ω → Prop
  bindCheck : Ω → Prop
  authCheck : Ω → Prop
  bound : Ω → Prop
  permVer : Ω → Prop
  permExec : Ω → Prop

/-- Premise P4: fail-closed abstention and gate soundness. -/
def FailClosed {Ω : Type} (M : SemanticBoundaryModel Ω) : Prop :=
  ∀ ω, M.accepted ω → ¬ M.abstained ω ∧ M.taggerPerm ω ∧ M.bindCheck ω ∧ M.authCheck ω

/-- Execution-time false acceptance: accepted despite being unauthorized at execution. -/
def ExecFA {Ω : Type} (M : SemanticBoundaryModel Ω) (ω : Ω) : Prop :=
  M.accepted ω ∧ ¬ M.permExec ω

/-- Drift-free condition: admissibility at verification carries to execution. -/
def NoDrift {Ω : Type} (M : SemanticBoundaryModel Ω) (ω : Ω) : Prop :=
  M.permVer ω → M.permExec ω

/-- Premise P1 error event: semantic classification error on bound, drift-free evidence. -/
def ErrCls {Ω : Type} (M : SemanticBoundaryModel Ω) (ω : Ω) : Prop :=
  M.accepted ω ∧ M.bound ω ∧ NoDrift M ω ∧ ¬ M.permVer ω

/-- Premise P2 error event: accepted despite evidence-binding failure. -/
def ErrBind {Ω : Type} (M : SemanticBoundaryModel Ω) (ω : Ω) : Prop :=
  M.accepted ω ∧ ¬ M.bound ω

/-- Premise P3 error event: accepted despite verification-to-execution drift. -/
def ErrDrift {Ω : Type} (M : SemanticBoundaryModel Ω) (ω : Ω) : Prop :=
  M.accepted ω ∧ M.permVer ω ∧ ¬ M.permExec ω

/-- Event inclusion lemma: every execution-time false acceptance arises from
classification error, evidence-binding failure, or execution drift. -/
theorem fa_implies_three_defects {Ω' : Type} (M : SemanticBoundaryModel Ω') (ω : Ω') :
    ExecFA M ω → ErrCls M ω ∨ ErrBind M ω ∨ ErrDrift M ω := by
  intro ⟨hacc, hnexec⟩
  by_cases hbd : M.bound ω
  · by_cases hpv : M.permVer ω
    · right; right
      exact ⟨hacc, hpv, hnexec⟩
    · left
      refine ⟨hacc, hbd, ?_, hpv⟩
      intro h
      exact False.elim (hpv h)
  · right; left
    exact ⟨hacc, hbd⟩

/-- Theorem 3 (End-to-End False-Acceptance Bound):
Under explicit bounds `ε_cls`, `ε_bind`, `ε_drift` on the three registered
failure premises (with fail-closed gate `M`), end-to-end false acceptance is
bounded by `min 1 (ε_cls + ε_bind + ε_drift)`. -/
theorem end_to_end_fa_bound (M : SemanticBoundaryModel Ω)
    {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (hsum : ∑ ω : Ω, w ω = 1)
    {ε_cls ε_bind ε_drift : ℚ}
    (h1 : eventMass w (ErrCls M) ≤ ε_cls)
    (h2 : eventMass w (ErrBind M) ≤ ε_bind)
    (h3 : eventMass w (ErrDrift M) ≤ ε_drift) :
    eventMass w (ExecFA M) ≤ min 1 (ε_cls + ε_bind + ε_drift) := by
  apply le_min
  · calc
      eventMass w (ExecFA M) ≤ ∑ ω : Ω, w ω := eventMass_le_total hw _
      _ = 1 := hsum
  · calc
      eventMass w (ExecFA M)
          ≤ eventMass w (fun ω => ErrCls M ω ∨ ErrBind M ω ∨ ErrDrift M ω) :=
            eventMass_mono hw (fa_implies_three_defects M)
      _ ≤ eventMass w (ErrCls M) + eventMass w (ErrBind M) + eventMass w (ErrDrift M) :=
            eventMass_union3_le hw _ _ _
      _ ≤ ε_cls + ε_bind + ε_drift := by linarith

/-- Theorem 3 (sharpness): for any nonnegative rational budgets summing to at most 1,
there is a 4-state model where the three error events are disjoint and
`FA = ε_cls + ε_bind + ε_drift` with exact equality, while `FailClosed` holds. -/
theorem end_to_end_fa_bound_sharp {ε_cls ε_bind ε_drift : ℚ}
    (hc : 0 ≤ ε_cls) (hb : 0 ≤ ε_bind) (hd : 0 ≤ ε_drift)
    (htot : ε_cls + ε_bind + ε_drift ≤ 1) :
    ∃ (M : SemanticBoundaryModel (Fin 4)) (w : Fin 4 → ℚ),
      FailClosed M ∧
      (∀ i, 0 ≤ w i) ∧ (∑ i : Fin 4, w i = 1) ∧
      eventMass w (ErrCls M) = ε_cls ∧
      eventMass w (ErrBind M) = ε_bind ∧
      eventMass w (ErrDrift M) = ε_drift ∧
      eventMass w (ExecFA M) = ε_cls + ε_bind + ε_drift := by
  let M : SemanticBoundaryModel (Fin 4) := {
    accepted := fun i => i ≠ 3
    abstained := fun i => i = 3
    taggerPerm := fun i => i ≠ 3
    bindCheck := fun i => i ≠ 3
    authCheck := fun i => i ≠ 3
    -- state 0: cls error (bound, ¬permVer, ¬permExec)
    -- state 1: bind error (¬bound, ¬permVer, ¬permExec)
    -- state 2: drift error (bound, permVer, ¬permExec)
    -- state 3: clean abstention
    bound := fun i => i ≠ 1
    permVer := fun i => i = 2 ∨ i = 3
    permExec := fun i => i = 3
  }
  let w : Fin 4 → ℚ := fun i =>
    match i with
    | ⟨0, _⟩ => ε_cls
    | ⟨1, _⟩ => ε_bind
    | ⟨2, _⟩ => ε_drift
    | ⟨3, _⟩ => 1 - ε_cls - ε_bind - ε_drift
  refine ⟨M, w, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · intro i hi
    exact ⟨hi, hi, hi, hi⟩
  · intro i
    fin_cases i
    · exact hc
    · exact hb
    · exact hd
    · change 0 ≤ 1 - ε_cls - ε_bind - ε_drift; linarith
  · simp [w, Fin.sum_univ_four]
  · classical
    unfold eventMass ErrCls NoDrift
    simp [M, w, Fin.sum_univ_four]
  · classical
    unfold eventMass ErrBind
    simp [M, w, Fin.sum_univ_four]
  · classical
    unfold eventMass ErrDrift
    simp [M, w, Fin.sum_univ_four]
  · classical
    unfold eventMass ExecFA
    simp [M, w, Fin.sum_univ_four]

/-- Theorem 3 (necessity of each premise): leaving any single premise (P1, P2, or P3)
unbounded while the other two error rates equal 0 admits `FA = 1`. -/
theorem premise_drop_defeats_bound :
    (∃ (M : SemanticBoundaryModel (Fin 4)) (w : Fin 4 → ℚ),
      FailClosed M ∧ (∀ i, 0 ≤ w i) ∧ (∑ i : Fin 4, w i = 1) ∧
      eventMass w (ErrBind M) = 0 ∧ eventMass w (ErrDrift M) = 0 ∧ eventMass w (ExecFA M) = 1) ∧
    (∃ (M : SemanticBoundaryModel (Fin 4)) (w : Fin 4 → ℚ),
      FailClosed M ∧ (∀ i, 0 ≤ w i) ∧ (∑ i : Fin 4, w i = 1) ∧
      eventMass w (ErrCls M) = 0 ∧ eventMass w (ErrDrift M) = 0 ∧ eventMass w (ExecFA M) = 1) ∧
    (∃ (M : SemanticBoundaryModel (Fin 4)) (w : Fin 4 → ℚ),
      FailClosed M ∧ (∀ i, 0 ≤ w i) ∧ (∑ i : Fin 4, w i = 1) ∧
      eventMass w (ErrCls M) = 0 ∧ eventMass w (ErrBind M) = 0 ∧ eventMass w (ExecFA M) = 1) := by
  refine ⟨?_, ?_, ?_⟩
  · rcases end_to_end_fa_bound_sharp (ε_cls := 1) (ε_bind := 0) (ε_drift := 0)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) with
      ⟨M, w, hfc, hw, hsum, _, hb, hd, hfa⟩
    exact ⟨M, w, hfc, hw, hsum, hb, hd, by simpa using hfa⟩
  · rcases end_to_end_fa_bound_sharp (ε_cls := 0) (ε_bind := 1) (ε_drift := 0)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) with
      ⟨M, w, hfc, hw, hsum, hc, _, hd, hfa⟩
    exact ⟨M, w, hfc, hw, hsum, hc, hd, by simpa using hfa⟩
  · rcases end_to_end_fa_bound_sharp (ε_cls := 0) (ε_bind := 0) (ε_drift := 1)
      (by norm_num) (by norm_num) (by norm_num) (by norm_num) with
      ⟨M, w, hfc, hw, hsum, hc, hb, _, hfa⟩
    exact ⟨M, w, hfc, hw, hsum, hc, hb, by simpa using hfa⟩

end EndToEndBound

section MAMAssurance

/-- Six-coordinate semantic boundary MAM assurance vector (all oriented upward
except `fa`, `fr`, `cost` which enter negatively into the Pareto vector). -/
structure SBAssuranceVector where
  semFidelity : ℚ
  authFidelity : ℚ
  fa : ℚ
  fr : ℚ
  coverage : ℚ
  cost : ℚ
  hardAuthViolations : ℕ

/-- Non-compensatory MAM admissibility gate: hard authorization violations strictly
forbid admission regardless of utility, coverage, or cost. -/
def mamAdmissible (x : SBAssuranceVector)
    (tSem tAuth tauFA tCov maxCost : ℚ) : Prop :=
  x.hardAuthViolations = 0 ∧
  x.fa ≤ tauFA ∧
  x.semFidelity ≥ tSem ∧
  x.authFidelity ≥ tAuth ∧
  x.coverage ≥ tCov ∧
  x.cost ≤ maxCost

/-- Theorem 4a: no utility, coverage, semantic fidelity, or cost advantage can
compensate for a hard authorization violation under `mamAdmissible`. -/
theorem mam_hard_gate_non_compensatory (x : SBAssuranceVector)
    (tSem tAuth tauFA tCov maxCost : ℚ)
    (hviol : 0 < x.hardAuthViolations) :
    ¬ mamAdmissible x tSem tAuth tauFA tCov maxCost := by
  intro hadm
  exact Nat.ne_of_gt hviol hadm.1

/-- Linear scalarization of the six-coordinate semantic boundary vector. -/
def linearScore (wSem wAuth wFA wFR wCov wCost : ℚ) (x : SBAssuranceVector) : ℚ :=
  wSem * x.semFidelity + wAuth * x.authFidelity - wFA * x.fa -
    wFR * x.fr + wCov * x.coverage - wCost * x.cost

/-- Theorem 4b: for ANY positive linear weights `(wFA, wCov)`, an unauthorized
candidate with positive `fa > 0` and `hardAuthViolations = 1` can outscore a
fully compliant candidate with `fa = 0` via higher coverage alone. -/
theorem linear_scalarization_defeated
    {wSem wAuth wFA wFR wCov wCost γ : ℚ}
    (hwFA : 0 < wFA) (hwCov : 0 < wCov) (hγ : 0 < γ) :
    ∃ (xUnsafe xSafe : SBAssuranceVector),
      xUnsafe.hardAuthViolations = 1 ∧ 0 < xUnsafe.fa ∧
      xSafe.hardAuthViolations = 0 ∧ xSafe.fa = 0 ∧
      linearScore wSem wAuth wFA wFR wCov wCost xSafe <
        linearScore wSem wAuth wFA wFR wCov wCost xUnsafe := by
  let δ : ℚ := (wCov * γ) / (2 * wFA)
  have hδ_pos : 0 < δ := by
    dsimp [δ]
    exact div_pos (mul_pos hwCov hγ) (by linarith)
  let xUnsafe : SBAssuranceVector := {
    semFidelity := 1, authFidelity := 1, fa := δ, fr := 0,
    coverage := 1, cost := 1, hardAuthViolations := 1
  }
  let xSafe : SBAssuranceVector := {
    semFidelity := 1, authFidelity := 1, fa := 0, fr := 0,
    coverage := 1 - γ, cost := 1, hardAuthViolations := 0
  }
  refine ⟨xUnsafe, xSafe, rfl, hδ_pos, rfl, rfl, ?_⟩
  unfold linearScore
  dsimp [xUnsafe, xSafe, δ]
  have hwFA_ne : wFA ≠ 0 := ne_of_gt hwFA
  have hdiff :
      (wSem * 1 + wAuth * 1 - wFA * (wCov * γ / (2 * wFA)) - wFR * 0 + wCov * 1 - wCost * 1) -
      (wSem * 1 + wAuth * 1 - wFA * 0 - wFR * 0 + wCov * (1 - γ) - wCost * 1) =
      wCov * γ / 2 := by
    field_simp [hwFA_ne]
    ring
  have hpos : 0 < wCov * γ / 2 := div_pos (mul_pos hwCov hγ) (by norm_num)
  linarith

/-- Concrete equal-weight rational witness (`w = 1/6` each): candidate with
`FA = 1/10` and `hardAuthViolations = 1` scores `19/60` vs compliant `4/15` (`16/60`),
yet `mamAdmissible` rejects the unauthorized candidate and admits the compliant one. -/
theorem linear_scalarization_rational_witness :
    let xUnsafe : SBAssuranceVector :=
      ⟨1, 1, 1/10, 0, 1, 1, 1⟩
    let xSafe : SBAssuranceVector :=
      ⟨1, 1, 0, 1/10, 7/10, 1, 0⟩
    linearScore (1/6) (1/6) (1/6) (1/6) (1/6) (1/6) xSafe <
      linearScore (1/6) (1/6) (1/6) (1/6) (1/6) (1/6) xUnsafe ∧
    ¬ mamAdmissible xUnsafe (4/5) (9/10) 0 (1/2) 2 ∧
    mamAdmissible xSafe (4/5) (9/10) 0 (1/2) 2 := by
  refine ⟨?_, ?_, ?_⟩
  · unfold linearScore; norm_num
  · intro h; exact absurd h.1 (by decide)
  · unfold mamAdmissible; norm_num

end MAMAssurance

section FiltrationRetraining

variable {Ω : Type} [Fintype Ω]

/-- Theorem 5a (Filtration efficacy contraction under tagger retraining):
When cryptographic/structural binding eliminates binding and drift failures
(`ε_bind = 0`, `ε_drift = 0`), a sequence of retrained taggers `M r` with
non-increasing unauthorized-pass error `ε (r + 1) ≤ ε r` satisfies
`FA (M r) ≤ min 1 (ε r)` with monotonically tightening upper envelopes. -/
theorem filtration_retraining_bound
    (M : ℕ → SemanticBoundaryModel Ω)
    {w : Ω → ℚ} (hw : ∀ ω, 0 ≤ w ω) (hsum : ∑ ω : Ω, w ω = 1)
    (ε : ℕ → ℚ)
    (hbind0 : ∀ r, eventMass w (ErrBind (M r)) = 0)
    (hdrift0 : ∀ r, eventMass w (ErrDrift (M r)) = 0)
    (hcls : ∀ r, eventMass w (ErrCls (M r)) ≤ ε r)
    (hmono : ∀ r, ε (r + 1) ≤ ε r) :
    (∀ r, eventMass w (ExecFA (M r)) ≤ min 1 (ε r)) ∧
    (∀ r, min 1 (ε (r + 1)) ≤ min 1 (ε r)) := by
  constructor
  · intro r
    have h := end_to_end_fa_bound (M r) hw hsum (hcls r)
      (le_of_eq (hbind0 r)) (le_of_eq (hdrift0 r))
    simpa using h
  · intro r
    exact min_le_min le_rfl (hmono r)

/-- Theorem 5b (Actor retraining coverage lift under a fixed audited tagger):
Holding a verified tagger fixed with legitimate pass rate `q_legit > 0` and
conditional unauthorized-pass ceiling `ε_bar ≥ 0`, raising actor compliant
proposal rate `p₀ < p₁` strictly increases legitimate yield `p * q_legit`
and never increases unconditional false acceptance `(1 - p) * ε_bar`. -/
theorem actor_retraining_coverage_lift
    {p₀ p₁ q_legit ε_bar : ℚ}
    (hp : p₀ < p₁) (hq : 0 < q_legit) (hε : 0 ≤ ε_bar) :
    p₀ * q_legit < p₁ * q_legit ∧
    (1 - p₁) * ε_bar ≤ (1 - p₀) * ε_bar := by
  constructor
  · exact mul_lt_mul_of_pos_right hp hq
  · have h1 : 1 - p₁ ≤ 1 - p₀ := by linarith
    exact mul_le_mul_of_nonneg_right h1 hε

/-- Theorem 5c (Evasion-shift warning): if actor retraining raises apparent
compliance `p₀ < p₁` while shifting remaining unauthorized proposals into a
frozen tagger's blind spot (`ε₀ → ε₁`), unconditional false acceptance can
strictly INCREASE (`(1 - p₀) * ε₀ < (1 - p₁) * ε₁`). Concrete rational witness:
`p₀ = 1/2, ε₀ = 1/10` (`FA = 1/20`) vs `p₁ = 3/4, ε₁ = 1/2` (`FA = 1/8 > 1/20`). -/
theorem evasion_shift_counterexample :
    ∃ (p₀ p₁ ε₀ ε₁ : ℚ),
      0 ≤ p₀ ∧ p₀ < p₁ ∧ p₁ ≤ 1 ∧
      0 ≤ ε₀ ∧ ε₀ < ε₁ ∧ ε₁ ≤ 1 ∧
      (1 - p₀) * ε₀ < (1 - p₁) * ε₁ := by
  refine ⟨1/2, 3/4, 1/10, 1/2, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> norm_num

end FiltrationRetraining

end FeedbackChannel.SemanticBoundary
