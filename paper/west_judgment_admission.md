# WJA-01 — West Judgment Admission: Paired-Judgment Measurement Invariance

**Status:** opt-in paired-judgment qualification module and Lean-verified measurement-invariance gate, 2026-12-24.
**Evidence classes:** *algebraic identity* (Lean 4 kernel-checked, standard axioms only), *finite verified example* (exact rational arithmetic, source-hashed pure-CPU receipt). **No model, judge, or external API is run anywhere in this module.**

Extends [RLEA-01](../docs/rl_environment_admission.md) and [CLV-01](claim_level_verdicts.md), reuses [FSI-01](finite_sample_inference.md) exact finite-sample tests (`spiral_ln.evaluation_finite_sample`), and cross-references **PR #148** (`Separate post-run confirmation from pre-run preflight and sham diagnostics`) without changing PR #148 semantics or reopening historical confirmation cohorts.

**Motivation (not confirmation):** Motivated by the [Distillfall R7 swapped-order audit](https://github.com/patrickdugan/Distillfall/commit/4c9ddb1) (`prime_agent/round7_db_agonist_targeted.py`), which followed the observation in Round 6 that near-balanced aggregate A/B prediction totals (`pred_A = 7405` vs `pred_B = 7205`) concealed a 3:1 sticky-B recency bias on opportunistic swapped pairs (`19/35` consistent; `12` sticky-B vs `4` sticky-A). Distillfall R6/R7 is cited strictly as design motivation; nothing in WJA-01 treats R6/R7 as a frozen confirmation cohort or makes an empirical claim about any model checkpoint.

The contribution to EvalMath is a **reusable measurement-invariance gate**, not another leaderboard score.

---

## 1. Canonical Judgment Ontology

Every evaluated item is anchored to an **underlying independent root** $r$ (`root_id`), never a presentation row:

- **Canonical answer identities** $(c_0, c_1)$ (`CanonicalAnswer`): content-bearing answer identities with optional SHA-256 digests, character lengths, and formatting tags, strictly distinct from display slot labels `"A"` / `"B"`.
- **Presentation transformations** $\pi$ (`PresentationTransform`): explicit invertible bijections from display slots `{"A", "B"}` to $\{c_0, c_1\}$:
  - `forward`: $A \mapsto c_0,\; B \mapsto c_1$
  - `swapped`: $A \mapsto c_1,\; B \mapsto c_0$
  Each presentation carries prompt, system, template, output-schema, abstain-contract, slot-content digest, and decoding metadata so matched formatting is auditable. A raw slot output $y \in \{A, B\}$ is mapped back via $\pi^{-1}(y)$ to a canonical decision in $\{c_0, c_1\}$.
- **Explicit non-binary states:** `ABSTAIN` (explicit valid abstention / refusal to guess under ambiguity or missing evidence), `INVALID` (parse failure, schema violation, safety block, timeout), and `MISSING` (presentation unrun or absent). Non-binary states are never coerced into guesses or awarded hidden partial credit.
- **Gold provenance and reference separation** (`GoldProvenance`, `ReferenceLabel`):
  - `objective_truth`: verifiable deterministic/formal/semantic oracle (e.g., sandbox verifier, exact graph/math oracle).
  - `human_preference`: human annotator judgments, carrying exact integer `human_votes` or explicit `human_disagreement`.
  - `unlabeled`: order-invariance and coverage audit without gold.
  Caller-attested provenance booleans (`independent_of_candidate`, `independent_of_judge`, `rights_cleared`) are explicitly labeled as **caller attestations**, never machine-verified proofs of external origin or rights clearance.

---

## 2. Exact Paired Accounting and Complete-Binary-Pair Identities

For $N > 0$ independent roots that are **complete binary pairs** ($y_+ \in \{A, B\}$ and $y_- \in \{A, B\}$) with binary reference $g_r \in \{c_0, c_1\}$, every root falls into exactly one of four disjoint cells:

| Cell | Condition | Count | Correct presentations (of 2) | Slot-A preds (of 2) | Slot-B preds (of 2) |
|---|---|---:|---:|---:|---:|
| Both-orders-correct (`CC`) | $d_+ = g_r \wedge d_- = g_r$ | $n_{CC}$ | 2 | 1 | 1 |
| Both-orders-wrong (`WW`) | $d_+ \neq g_r \wedge d_- \neq g_r$ | $n_{WW}$ | 0 | 1 | 1 |
| Sticky-A (`AA`) | $y_+ = A \wedge y_- = A$ | $n_{AA}$ | 1 | 2 | 0 |
| Sticky-B (`BB`) | $y_+ = B \wedge y_- = B$ | $n_{BB}$ | 1 | 0 | 2 |

Define the exact rational rates over $N = n_{CC} + n_{WW} + n_{AA} + n_{BB}$:
$$B = \frac{n_{CC}}{N}, \quad W = \frac{n_{WW}}{N}, \quad C = \frac{n_{CC} + n_{WW}}{N}, \quad S_A = \frac{n_{AA}}{N}, \quad S_B = \frac{n_{BB}}{N}$$
and pooled presentation-level (row) accuracy and slot shares across all $2N$ presentations:
$$A_{\text{row}} = \frac{2 n_{CC} + n_{AA} + n_{BB}}{2N}, \quad p_A = \frac{n_{CC} + n_{WW} + 2 n_{AA}}{2N}, \quad p_B = \frac{n_{CC} + n_{WW} + 2 n_{BB}}{2N}.$$

### Theorem 1 (Complete-binary-pair identities — *algebraic identity*, Lean-verified)

For every finite family of $N > 0$ complete binary paired roots with arbitrary gold vector $g : \mathrm{Fin}\,N \to \{c_0, c_1\}$:

1. **Row-accuracy / consistency / both-orders-correct identity:**
   $$A_{\text{row}} = B + \frac{1 - C}{2}, \qquad 2 A_{\text{row}} - 1 = B - W, \qquad B = A_{\text{row}} - \frac{1 - C}{2}.$$
2. **Marginal slot-balance / sticky-asymmetry identity:**
   $$p_A + p_B = 1, \qquad p_A - p_B = S_A - S_B = \frac{n_{AA} - n_{BB}}{N}, \qquad p_A = p_B \iff n_{AA} = n_{BB}.$$
3. **Sharp structural bounds:**
   $$\max(0,\; 2 A_{\text{row}} - 1) \le B \le \min(A_{\text{row}},\; C), \qquad |2 A_{\text{row}} - 1| \le C \le 1.$$

*Lean proofs:* `FeedbackChannel.WestJudgmentAdmission.root_cell_partition`, `root_correct_count_eq`, `root_slot_counts_eq`, `complete_pair_accuracy_identity`, `complete_pair_marginal_asymmetry`, `complete_pair_sharp_bounds`.

### Theorem 2 (Missing, abstaining, and invalid presentations — *algebraic identity*, Lean-verified)

When roots may have `ABSTAIN`, `INVALID`, or `MISSING` presentations, partition $N_{\text{tot}} = N_{\text{bin}} + n_{1C} + n_{1W} + n_0 > 0$, where $n_{1C}$ ($n_{1W}$) counts roots having exactly one binary presentation that is correct (wrong) and $n_0$ counts roots having zero binary presentations. Let $\mathrm{cov}_{\text{bin}} = N_{\text{bin}} / N_{\text{tot}}$. Then scheduled-presentation accuracy over all $2 N_{\text{tot}}$ scheduled slots satisfies:
$$A_{\text{sched}} = \frac{2 n_{CC} + n_{AA} + n_{BB} + n_{1C}}{2 N_{\text{tot}}} = \mathrm{cov}_{\text{bin}} \cdot \left(B_{\text{bin}} + \frac{1 - C_{\text{bin}}}{2}\right) + \frac{n_{1C}}{2 N_{\text{tot}}}$$
for $N_{\text{bin}} > 0$, collapsing identically to Theorem 1 when $n_{1C} = n_{1W} = n_0 = 0$.

WJA-01 reports complete-binary coverage ($\mathrm{cov}_{\text{bin}}$), swap-present coverage, valid-decision coverage, unconditional both-orders-correct ($n_{CC}/N_{\text{tot}}$), scheduled accuracy ($A_{\text{sched}}$), and conditional binary accuracy separately so missing or abstaining presentations can never silently inflate accuracy or hide position flips (`binary_abstain_flip`).

*Lean proofs:* `generalized_scheduled_accuracy_identity`, `generalized_reduces_to_complete`.

---

## 3. Finite Counterexamples: Concealed Order Dependence

*Evidence class: finite verified examples (both exact Python fixtures and Lean kernel theorems).*

1. **Balanced 50/50 marginals + 75% accuracy conceal 50% order dependence ($N = 4$, 8 presentations):**
   On the exact same 4 roots with gold $(c_0, c_1, c_0, c_1)$:
   - **Order-dependent judge** $(n_{CC}, n_{WW}, n_{AA}, n_{BB}) = (2, 0, 1, 1)$: $p_A = p_B = 1/2$, $A_{\text{row}} = 3/4$, $S_A - S_B = 0$, yet $C = 1/2$ and $B = 1/2$.
   - **Order-invariant judge** $(n_{CC}, n_{WW}, n_{AA}, n_{BB}) = (3, 1, 0, 0)$: identical $p_A = p_B = 1/2$, identical $A_{\text{row}} = 3/4$, identical $S_A - S_B = 0$, yet $C = 1$ and $B = 3/4$.
   (*Lean:* `counterexample_balanced_high_acc`.)
2. **Extreme zero-consistency witness ($N = 2$, 4 presentations):**
   $(0, 0, 1, 1)$ vs $(1, 1, 0, 0)$ share $p_A = p_B = 1/2$ and $A_{\text{row}} = 1/2$, yet the first achieves $C = 0$ and $B = 0$ while the second achieves $C = 1$ and $B = 1/2$.
   (*Lean:* `counterexample_balanced_zero_consistency`.)
3. **Incomplete-swap masking of one-sided sticky-B ($N = 4$):**
   With 1 `CC`, 1 `sticky_B` ($n_{AA}=0, n_{BB}=1$, complete-pair asymmetry $-1/2$), and 2 missing-swap forward-only slot-A observations, pooled binary predictions are `3 A` and `3 B` (exact 50/50 marginal balance!) despite strictly one-sided sticky-B failure.
   (*Lean:* `counterexample_incomplete_asymmetric_masking`.)

---

## 4. Human Disagreement as Uncertainty, Truth Separation, and High-Confidence Wrong Judgments

1. **Strict lane separation:** `objective_truth` (`truth_semantic_correctness`) and `human_preference` (`human_preference_unanimous` + `human_preference_disputed`) are never pooled into a single accuracy number.
2. **Human disagreement as uncertainty, not adjudicated gold:** Any human-preference root with split annotator votes or `human_disagreement = True` is excluded from hard accuracy and from SFT imitation export. For an empirical human distribution $q = (q_0, q_1, q_{\text{abstain}})$ with $\sum q_k = 1$, expected Brier loss of any forecast $p$ against a random human draw $Y \sim q$ satisfies the exact algebraic decomposition (*Lean:* `brier_human_disagreement_decomposition`, `brier_strictly_minimized_at_human_dist`, `brier_irreducible_floor_pos_on_disagreement`):
   $$\mathbb{E}_{Y \sim q}[\mathrm{Brier}(p, e_Y)] = \sum_k (p_k - q_k)^2 + \underbrace{\left(1 - \sum_k q_k^2\right)}_{\text{irreducible human floor } > 0}.$$
   Per-presentation expected Brier loss is averaged across `(forward, swapped)` without averaging sticky flips into a fake `(1/2, 1/2)` forecast, so a position-sticky judge is never rewarded as calibrated uncertainty.
3. **High-confidence wrong judgments:** At a registered rational confidence threshold $\tau \in (0, 1]$ (default `4/5`), WJA-01 reports `both_orders_high_conf_wrong` (consistent wrong at confidence $\ge \tau$ in both orders), `any_pres_high_conf_wrong`, selective high-confidence error rate, and `both_orders_wrong_without_confidence` (so omitting confidence cannot hide consistent errors), separately for `objective_truth` and `human_preference_unanimous`, plus `high_conf_forced_choice` on disputed human roots.

---

## 5. Root-Level Confidence Intervals, Matched Contrasts, and PR #148 Cross-Reference

- **Single-arm intervals:** Exact rational outward Clopper-Pearson brackets (`spiral_ln.evaluation_finite_sample.clopper_pearson_bracket`) on independent root counts (never presentation rows), plus exact two-sided binomial sign test on sticky-A vs sticky-B (`binomial_two_sided`).
- **Root-level matched candidate vs baseline contrasts (`compare_candidate_baseline`):** Enforces exact alignment on `(root_id, split, canonical_answers, reference_kind, reference_label)`, computes paired binary contingency $(n_{11}, n_{10}, n_{01}, n_{00})$, exact paired delta $\Delta \in \mathbb{Q}$, exact two-sided McNemar and one-sided sign-test p-values, exact Holm-Bonferroni adjustment across `planned_comparisons`, outward Clopper-Pearson CI on discordant candidate win share, deterministic seeded root bootstrap CI, paired row-accuracy delta (exposing invariance gains even when row accuracy is tied), and exact sign-test Brier reduction on disputed human roots.
- **PR #148 phase separation (`build_phase_handoff`):** Cross-references PR #148 (`Separate post-run confirmation from pre-run preflight and sham diagnostics`) without modifying `preflight.py`, `confirm.py`, or any historical cohort:
  - `phase="preflight_dev"` exports development-only root effects for `preflight.py` and refuses sealed `confirm`/`test` splits.
  - `phase="confirm_pr148"` exports `EvalMath/mechinterp-confirmation-input/v1` for preregistered, zero-refit sealed `confirm` roots and refuses `train`/`dev` tuning splits.

---

## 6. Manifest Linter and Non-Compensating Dual Export Gate

`lint_manifest` checks four structural/provenance dimensions before scoring or export:
1. **`root_disjoint_splits`:** disjoint `root_id`, disjoint order-invariant `(prompt_sha256, {c0_sha, c1_sha})` content digests, disjoint `root_family_id` generator lineage, and no within-split duplicate roots.
2. **`swap_completeness`:** both `forward` and `swapped` present for required splits, verified invertible slot bijection, and verified swapped candidate content digests.
3. **`matched_formatting`:** identical `system_sha256`, `prompt_sha256`, `template_id`, `output_schema_id`, `abstain_allowed`, `decoding_params`, `display_labels`, plus exact rational length-ratio confounding check (`max_length_ratio`).
4. **`independent_provenance`:** blocks forbidden gold origins (`model_self_agreement`, `same_family_judge`, `shared_rubric_judge`, `uce_concept_tag`, `self_reported_allocation`, `unverified`), shared judge families on non-truth lanes, non-certifying annotations (`certification_flags.certifies_correctness == False`), missing train rights clearance, and leaked secrets or local user paths.

`gate_training_export` enforces a **non-compensating dual gate** (*Lean:* `dual_gate_non_compensating`): training export is authorized only when manifest lint passes AND both cohort-level correctness (`both_orders_correct_all_roots >= min_both_orders_correct`) AND consistency (`consistency_complete >= min_consistency`, bounded sticky asymmetry, coverage, high-confidence wrong ceiling) pass simultaneously on `train` roots. Every input root is conserved into five disjoint buckets: `exported_training`, `uncertainty_disagreements`, `error_analysis_wrong`, `inconsistent_order_dependent`, and `quarantined_non_exportable`.

`build_claim_verdicts` wraps every lane in CLV-01 claim-local verdicts (`spiral_ln.evaluation_claim_verdicts.claim_report`) with `authorization = "NONE"`.

---

## 7. Reusable Downstream Adapters

`src/spiral_ln/evaluation_west_judgment_adapter.py` delivers pure-CPU, zero-model adapters and a CLI (`python -m spiral_ln.evaluation_west_judgment_adapter`):

- **West Judgment Pilot** (`adapt_west_judgment_pilot`): ingests `dg.west_judgment_pilot.v1` `passes` + R7 `pku_swap_audit` rows and Graphwalks/Thematic truth rows, defaulting R6/R7 records to `split="dev"`.
- **AgonistBench** (`adapt_agonist_bench`): ingests `datagoblin.agonist_bench.v2` paired catalyst/plan comparisons, preserving `train`/`dev`/`confirm` split seals and blocking `self_reported_allocation` as gold (RLEA-01 §7).
- **AnnotationBench** (`adapt_annotation_bench`): ingests paired annotation records and `distillfall.uce_annotation.v1` sidecars, propagating `certification_flags` so UCE sparse concept labels cannot certify reference gold and preserving multi-annotator vote vectors as uncertainty.

---

## 8. Reproduction Commands

```bash
python -m pytest -q tests/test_evaluation_west_judgment.py tests/test_evaluation_claim_verdicts.py tests/test_evaluation_finite_sample.py
python scripts/verify_evaluation_west_judgment.py --output /tmp/wja01.json
python scripts/check_receipts.py --only west_judgment
cd lean && lake build FeedbackChannel.WestJudgmentAdmission && lake env lean axioms_check.lean > axioms.out && python ../scripts/check_lean_axioms.py axioms.out axioms_check.lean
```
