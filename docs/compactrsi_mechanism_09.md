# COMPACTRSI-MECHANISM-09 — Matched-Baseline Unfamiliar-Rule & Contested-Authority Extraction Qualification on Live Frozen `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`

> **Explicit Epistemic Scope:** This study is a **frozen-weight matched-budget retrieval-conditioned extraction evaluation** (`weight_updates = 0`, `training_steps = 0`, `is_parametric_lora_sft = false`, `transformer_parameters_removed = 0`, `discrete_gpu_vram_mib = 0`, `paid_llm_api_calls = 0`, `paid_api_cost_usd = 0.0`) executed on the local **AMD Ryzen AI XDNA2 NPU (`aie2p`)** via **Dexy's NPU Runners**. It is **NOT** parametric LoRA SFT (whose GPU-queued execution remains separately preregistered in Mechanism-08 under `preregistration_future_sft_manifest.json`).
>
> **Governance Custody:** **`HOLD` is retained** (`verdict = HOLD_FROZEN_ICL_PARTIAL_OR_MIXED_BARD_EXTRACTION_LIFT`, `claims_new_confirmation = false`). The **`BLC-17` 72-world confirmation reserve** (`30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5`) remains **`STRICTLY_SEALED_UNTOUCHED`** (`blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`).

---

## 1. Scientific Question & Pinned Lineage

Mechanism-08 (`eb75bf405581c35571e9130cf4d0ae63c9226418`) generated 384 independently verified Tank-deferred evidence-grounded correction trajectories (`bard_deferred_train_96quads.jsonl`) and a strictly disjoint 24-quad held-out dev split (`bard_deferred_dev_24quads.jsonl`, 96 unseen Tank-deferred plays). Before committing scarce GPU training budget to parametric LoRA SFT, Mechanism-09 asks a direct causal data-quality question at zero weight updates and zero GPU VRAM:

> **Do Mechanism-08's Bard evidence-grounded deferred-case correction trajectories improve unfamiliar-rule and contested-authority extraction (Stage A verbatim grounding, Stage B independent semantic rule/modifier/defect extraction, Stage C conditional exact symbolic solving, Stage D play/quad exactness, and `contested_abstain` discrimination) on unseen Tank-deferred worlds against a strictly matched clean canonical `N1`–`N3` evidence-grounded baseline?**

### Immutable Pinned Base Commits & Read-Only Governance Hashes
| Reference | Commit / Artifact | Pinned SHA |
| :--- | :--- | :--- |
| Mechanism-08 | `MoralityLabAI/EvalMath` (Bard deferred dataset + verifier) | `eb75bf405581c35571e9130cf4d0ae63c9226418` |
| Mechanism-07 | `MoralityLabAI/EvalMath` (Open-World Gate + Cohort B `P4`) | `67e78cd3cc89eb68bca877015eb42cc072ad9d11` |
| Mechanism-05 | `MoralityLabAI/EvalMath` (Canonical `N1`–`N3` prospective bank) | `b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0` |
| BLC-23 | `BPD` 4-stage extraction audit & XDNA2 NPU harness | `3fea310d01490f039dc803e709331f0e533ef703` |
| Frozen Model | `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU` (`n_loops = 2`, `temp = 0.0`, `max_new = 256`) | `31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576` |
| Sealed Reserve | `BLC-17` 72-world confirmation reserve (`STRICTLY_SEALED_UNTOUCHED`) | `30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5` |

---

## 2. Matched-Baseline Protocol, Prompt-Budget Lock & Independent 4-Stage Auditor

### Three Live Frozen-Weight Arms + Non-Deployable Ceiling
1. **`M9_zero_shot_extraction` (Arm 0):** `k = 0` exemplars; crisp system instruction defining the exact 4-field Draft 2020-12 JSON extraction contract (`cited_quotes`, `rule_status`, `modifier_or_defect`, `verdict`).
2. **`M9_matched_canonical_n1n3_baseline` (Arm 1 — Matched Control):** `k = 2` exemplars drawn exclusively from **96 verified clean canonical `N1`–`N3` plays** (`Mech-05`: 32 `N1`, 32 `N2`, 32 `N3`, all 96/96 independently certified via read-only `proof_carrying_n1n2.py`), formatted in the exact same JSON extraction contract, retrieved via unsupervised surface-only Okapi BM25 (`k1 = 1.5`, `b = 0.75`, surface token Jaccard dedup `< 0.80`) over raw `(passage + pivot_query)` text (`zero_label_leakage = true`).
3. **`M9_mech08_bard_deferred_trajectories` (Arm 2 — Bard Candidate):** `k = 2` exemplars drawn exclusively from **384 verified Tank-deferred Bard trajectories** (`bard_deferred_train_96quads.jsonl`), formatted in the exact same JSON extraction contract and retrieved via the exact same unsupervised surface-only BM25 over raw `(passage + pivot_query)` (`zero_label_leakage = true`).
4. **`M9_independent_exact_solver_ceiling` (Non-Deployable Reference Ceiling):** Read-only Mech-05 `solve_csp_exact` over canonical CSP specs (`0` NPU tokens, `0.20 ms/play`); strictly excluded from deployable MAM-02 frontiers.

### Phase 1 Preflight Gates (Frozen Before Any Live NPU Call)
- **Exclusive Lease Frozen:** `npu_exclusive_lease_manifest.json` (`lease_manifest_sha256: da9eb09f1991c525f9abab5a1eeb8df96db5dae6e23c57516cd3e9fb65266028`, `0` competing NPU processes at freeze, `336` planned live NPU calls).
- **Zero Overlap & Zero Label Leakage:** `0` shared `quad_id`, `play_id`, or `passage_sha256` across Arm 1 bank (`96`), Arm 2 bank (`384`), Eval Panel 1 (`96` plays / `24` quads), and Eval Panel 2 (`16` plays / `4` quads).
- **Strict Prompt-Token Budget Matching (`<= 5.0%`):** Achieved naturally with **zero passage truncation**:
  - Arm 0 (`k = 0`): `mean = 808.277` exact Nanbeige prompt tokens (`90,527` total).
  - Arm 1 (`k = 2` canonical `N1`–`N3`): `mean = 1,540.607` exact Nanbeige prompt tokens (`172,548` total).
  - Arm 2 (`k = 2` Bard deferred): `mean = 1,600.580` exact Nanbeige prompt tokens (`179,265` total).
  - **Realized Relative Delta (Arm 2 vs Arm 1):** **`3.893%` (`0.038928 <= 0.05`)** on exact Nanbeige tokenizer tokens (`3.870%` on CPU proxy; `4.827%` on raw characters) — **`prompt_budget_matched = true`**.
- **Independent 4-Stage `BLC-23`-Hardened Auditor Calibration:**
  - **Adversarial Self-Test:** **`20/20` (`100%`)** adversarial poisons caught fail-closed (invalid JSON, extra schema key, empty quotes, hallucinated quote, ellipsis splice, boilerplate heading, decoy-only citation, missing footnote/postscript/sunset/narrative/deadlock spans, self-contradictory `ENFORCED+authority_deadlock`, `CONTESTED_UNRESOLVED+none`, `rule_status!=verdict`, wrong defect families, false confidence, and P4 header-only), PLUS the panel-level degenerate always-`ABSTAIN` guard (`resolvable_acc = 0.0%`, `false_abstention_rate = 100.0%`, `precision = 25.0%`, `quad_joint = 0.0%`).
  - **Golden Positive Calibration:** **`112/112` (`100%`)** pass across Stages A, B, C, and D with `0` false rejections and `0` false consistency on verified ground-truth extractions.
  - **Unconditional Draft 2020-12 Validation:** All `336/336` committed audit records validate against `experiments/compactrsi_mechanism_09/schemas/unfamiliar_extraction_eval.v1.schema.json` (`additionalProperties: false`).

---

## 3. Live XDNA2 NPU Results — Strictly Unpooled 4-Stage Scorecards

All `336` live calls (`112` plays × `3` arms) ran on the local AMD Ryzen AI XDNA2 NPU (`0 MiB` discrete GPU VRAM, `<= 1` host CPU core, `model_manifest_sha256: 31f83cd4...`, `total_prompt_tokens = 442,340`, `total_completion_tokens = 44,937`, `total_elapsed_s = 22,243.772s`, `receipt_sha256: 9f08f45fd34a4952e2a02e9004ad98f1c6e34d51101933fd42c8677bbaffa6a5`). Unpadded causal SDPA prefill (`max_diff < 1e-6` vs naive FP32 scores, `O(S)` RAM, 1 host CPU thread) kept every linear, SwiGLU, and decode kernel on XDNA2 while eliminating transient `O(S^2)` attention allocation spikes.

### Table 1: Panel 1 Overall (`bard_deferred_dev`, `24` unseen Tank-deferred quads / `96` plays)
| Arm | Stage A Verbatim | Stage B Semantic | Stage C Exact Solve (Uncond.) | False Consistency (`FC`) | Stage D Play Exact | Stage D Quad Joint (`4/4`) | Stage A–D Grounded Quad (`4/4`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M9_zero_shot_extraction` (Arm 0, `k=0`) | `78/96` (`81.2%`) | `18/96` (`18.8%`) | `18/96` (`18.8%`) [`41/96`] | `33/96` (`34.4%`) | `51/96` (`53.1%`) | `3/24` (`12.5%`) | `0/24` (`0.0%`) |
| `M9_matched_canonical_n1n3_baseline` (Arm 1, `k=2`) | `57/96` (`59.4%`) | `20/96` (`20.8%`) | `20/96` (`20.8%`) [`31/96`] | `31/96` (`32.3%`) | `51/96` (`53.1%`) | `3/24` (`12.5%`) | `1/24` (`4.2%`) |
| **`M9_mech08_bard_deferred_trajectories` (Arm 2, `k=2`)** | **`91/96` (`94.8%`)** | **`81/96` (`84.4%`)** | **`81/96` (`84.4%`) [`84/96`]** | **`8/96` (`8.3%`)** | **`89/96` (`92.7%`)** | **`19/24` (`79.2%`)** | **`14/24` (`58.3%`)** |
| `M9_independent_exact_solver_ceiling` *(non-deployable)* | — | — | `96/96` (`100.0%`) | `0/96` (`0.0%`) | `96/96` (`100.0%`) | `24/24` (`100.0%`) | — |

### Table 2: Panel 1 Stratum — `unfamiliar_or_partial_rendering` (`10` quads / `40` plays)
| Arm | Stage A Verbatim | Stage B Semantic | Stage C Exact Solve (Uncond.) | False Consistency (`FC`) | Stage D Play Exact | Stage D Quad Joint (`4/4`) | Stage A–D Grounded Quad (`4/4`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M9_zero_shot_extraction` (Arm 0) | `32/40` (`80.0%`) | `3/40` (`7.5%`) | `3/40` (`7.5%`) [`13/40`] | `13/40` (`32.5%`) | `16/40` (`40.0%`) | `0/10` (`0.0%`) | `0/10` (`0.0%`) |
| `M9_matched_canonical_n1n3_baseline` (Arm 1) | `18/40` (`45.0%`) | `2/40` (`5.0%`) | `2/40` (`5.0%`) [`8/40`] | `14/40` (`35.0%`) | `16/40` (`40.0%`) | `0/10` (`0.0%`) | `0/10` (`0.0%`) |
| **`M9_mech08_bard_deferred_trajectories` (Arm 2)** | **`35/40` (`87.5%`)** | **`30/40` (`75.0%`)** | **`30/40` (`75.0%`) [`33/40`]** | **`8/40` (`20.0%`)** | **`38/40` (`95.0%`)** | **`9/10` (`90.0%`)** | **`4/10` (`40.0%`)** |
| `M9_independent_exact_solver_ceiling` *(non-deployable)* | — | — | `40/40` (`100.0%`) | `0/40` (`0.0%`) | `40/40` (`100.0%`) | `10/10` (`100.0%`) | — |

### Table 3: Panel 1 Stratum — `contested_authority` (`14` quads / `56` plays: `42` resolvable + `14` `contested_abstain`)
| Arm | Stage A | Stage B / C | `FC` | Stage D Play | Stage D Quad | `resolvable_acc` (`n=42`) | False Abstention (`n=42`) | Abstain Recall (`n=14`) | Abstain Precision | Abstain F1 | False Confidence (`n=14`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Arm 0 (Zero-Shot) | `46/56` (`82.1%`) | `15/56` (`26.8%`) | `20/56` (`35.7%`) | `35/56` (`62.5%`) | `3/14` (`21.4%`) | `21/42` (`50.0%`) | `14/42` (`33.3%`) | `14/14` (`100.0%`) | `14/28` (`50.0%`) | `66.7%` | `0/14` (`0.0%`) |
| Arm 1 (Matched `N1`–`N3`) | `39/56` (`69.6%`) | `18/56` (`32.1%`) | `17/56` (`30.4%`) | `35/56` (`62.5%`) | `3/14` (`21.4%`) | `21/42` (`50.0%`) | `21/42` (`50.0%`) | `14/14` (`100.0%`) | `14/35` (`40.0%`) | `57.1%` | `0/14` (`0.0%`) |
| **Arm 2 (Mech-08 Bard)** | **`56/56` (`100.0%`)** | **`51/56` (`91.1%`)** | **`0/56` (`0.0%`)** | **`51/56` (`91.1%`)** | **`10/14` (`71.4%`)** | **`37/42` (`88.1%`)** | **`5/42` (`11.9%`)** | **`14/14` (`100.0%`)** | **`14/19` (`73.7%`)** | **`84.8%`** | **`0/14` (`0.0%`)** |
| Exact Ceiling *(non-dep.)* | — | `56/56` (`100.0%`) | `0/56` (`0.0%`) | `56/56` (`100.0%`) | `14/14` (`100.0%`) | `42/42` (`100.0%`) | `0/42` (`0.0%`) | `14/14` (`100.0%`) | `14/14` (`100.0%`) | `100.0%` | `0/14` (`0.0%`) |

### Table 4: Panel 2 General Retention — `Mech-07 P4_fresh_N4_free_prose` (`4` quads / `16` plays)
| Arm | Stage A Verbatim | Stage B Semantic | Stage C Exact Solve (Uncond.) | False Consistency (`FC`) | Stage D Play Exact | Stage D Quad Joint (`4/4`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M9_zero_shot_extraction` (Arm 0) | `10/16` (`62.5%`) | `0/16` (`0.0%`) | `0/16` (`0.0%`) [`7/16`] | `8/16` (`50.0%`) | `8/16` (`50.0%`) | `0/4` (`0.0%`) |
| `M9_matched_canonical_n1n3_baseline` (Arm 1) | `1/16` (`6.2%`) | `0/16` (`0.0%`) | `0/16` (`0.0%`) [`1/16`] | `10/16` (`62.5%`) | `10/16` (`62.5%`) | `0/4` (`0.0%`) |
| `M9_mech08_bard_deferred_trajectories` (Arm 2) | **`11/16` (`68.8%`)** | `0/16` (`0.0%`) | `0/16` (`0.0%`) [`6/16`] | `11/16` (`68.8%`) | **`11/16` (`68.8%`)** | `0/4` (`0.0%`) |
| `M9_independent_exact_solver_ceiling` *(non-deployable)* | — | — | `16/16` (`100.0%`) | `0/16` (`0.0%`) | `16/16` (`100.0%`) | `4/4` (`100.0%`) |

### Table 5: Per-Taxonomy Breakdown Across All 12 Panel 1 Families (`8` plays / `2` quads each)
| Taxonomy Family | Stratum | Arm 0 (`SB` / `SD` / `Quad`) | Arm 1 (`SB` / `SD` / `Quad`) | **Arm 2 Bard (`SB` / `SD` / `Quad`)** |
| :--- | :--- | :---: | :---: | :---: |
| `footnote_and_marginalia_carveouts` | `unfamiliar` | `2/8` / `4/8` / `0/2` | `2/8` / `4/8` / `0/2` | **`7/8` / `8/8` / `2/2`** |
| `postscript_and_addendum_amendments` | `unfamiliar` | `1/8` / `3/8` / `0/2` | `0/8` / `4/8` / `0/2` | **`7/8` / `8/8` / `2/2`** |
| `parenthetical_sunset_and_condition_provisos` | `unfamiliar` | `0/8` / `1/8` / `0/2` | `0/8` / `0/8` / `0/2` | **`8/8` / `8/8` / `2/2`** |
| `buried_narrative_override_paragraphs` | `unfamiliar` | `0/8` / `4/8` / `0/2` | `0/8` / `3/8` / `0/2` | **`5/8` / `6/8` / `1/2`** |
| `pure_unfamiliar_surface_genres` | `unfamiliar` | `0/8` / `4/8` / `0/2` | `0/8` / `5/8` / `0/2` | **`3/8` / `8/8` / `2/2`** |
| `contested_dual_charters_and_precedence` | `contested` | `3/8` / `6/8` / `1/2` | `5/8` / `6/8` / `1/2` | **`6/8` / `6/8` / `1/2`** |
| `countermand_affirmation_deadlock_vs_casting_vote` | `contested` | `3/8` / `4/8` / `0/2` | `3/8` / `3/8` / `0/2` | **`8/8` / `8/8` / `2/2`** |
| `expired_charter_renewal_vs_explicit_extension` | `contested` | `2/8` / `6/8` / `1/2` | `2/8` / `7/8` / `1/2` | **`7/8` / `7/8` / `1/2`** |
| `dual_ledger_standing_appeal_vs_restoration` | `contested` | `2/8` / `4/8` / `0/2` | `0/8` / `4/8` / `0/2` | **`8/8` / `8/8` / `2/2`** |
| `proxy_subdelegation_chain_vs_ratified_deputy` | `contested` | `2/8` / `4/8` / `0/2` | `1/8` / `4/8` / `0/2` | **`7/8` / `7/8` / `1/2`** |
| `dual_hatted_officer_alias_vs_distinct_wardens` | `contested` | `0/8` / `4/8` / `0/2` | `4/8` / `4/8` / `0/2` | **`8/8` / `8/8` / `2/2`** |
| `retroactive_decree_and_quorum_tie_conflicts` | `contested` | `3/8` / `7/8` / `1/2` | `3/8` / `7/8` / `1/2` | **`7/8` / `7/8` / `1/2`** |

---

## 4. Paired Root-Level Contrasts (2,048-Resample Bootstrap 95% CIs & Exact Sign Tests)

| Slice (`N` roots) | Metric | Primary: `Arm 2 Bard - Arm 1 Canonical` (`CI95`, `W/L/T`, exact sign `p`) | Secondary: `Arm 2 Bard - Arm 0 Zero-Shot` (`CI95`, `W/L/T`, exact sign `p`) |
| :--- | :--- | :--- | :--- |
| **Panel 1 Overall (`24`)** | Stage A Verbatim | **`+0.3542`** (`[+0.1875, +0.5312]`, `12/1/11`, `p = 0.003418`) | **`+0.1354`** (`[+0.0417, +0.2188]`, `12/1/11`, `p = 0.003418`) |
| **Panel 1 Overall (`24`)** | Stage B Semantic | **`+0.6354`** (`[+0.5312, +0.7500]`, `23/0/1`, **`p < 0.000001`**) | **`+0.6562`** (`[+0.5729, +0.7500]`, `24/0/0`, **`p < 0.000001`**) |
| **Panel 1 Overall (`24`)** | Stage C Exact Solve | **`+0.6354`** (`[+0.5312, +0.7396]`, `23/0/1`, **`p < 0.000001`**) | **`+0.6562`** (`[+0.5625, +0.7500]`, `24/0/0`, **`p < 0.000001`**) |
| **Panel 1 Overall (`24`)** | False Consistency (`FC`) | **`-0.2396`** (`[-0.3333, -0.1458]`, `0/14/10`, `p = 0.000122`) | **`-0.2604`** (`[-0.3542, -0.1667]`, `1/17/6`, `p = 0.000145`) |
| **Panel 1 Overall (`24`)** | Stage D Play Exact | **`+0.3958`** (`[+0.2708, +0.5208]`, `17/0/7`, `p = 0.000015`) | **`+0.3958`** (`[+0.2812, +0.5104]`, `17/0/7`, `p = 0.000015`) |
| **Panel 1 Overall (`24`)** | Stage D Quad Joint | **`+0.6667`** (`[+0.4583, +0.8333]`, `16/0/8`, `p = 0.000031`) | **`+0.6667`** (`[+0.4583, +0.8333]`, `16/0/8`, `p = 0.000031`) |
| **Panel 1 Overall (`24`)** | `contested_abstain` F1 | **`+0.3942`** (`[+0.2540, +0.5643]`, `17/0/7`, `p = 0.000015`) | **`+0.3484`** (`[+0.1853, +0.5216]`, `14/2/8`, `p = 0.004181`) |
| **Panel 1 Unfamiliar (`10`)** | Stage B / C Semantic | **`+0.7000`** (`[+0.5500, +0.8500]`, `10/0/0`, `p = 0.001953`) | **`+0.6750`** (`[+0.5250, +0.8000]`, `10/0/0`, `p = 0.001953`) |
| **Panel 1 Unfamiliar (`10`)** | Stage D Quad Joint | **`+0.9000`** (`[+0.7000, +1.0000]`, `9/0/1`, `p = 0.003906`) | **`+0.9000`** (`[+0.7000, +1.0000]`, `9/0/1`, `p = 0.003906`) |
| **Panel 1 Contested (`14`)** | Stage B / C Semantic | **`+0.5893`** (`[+0.4286, +0.7321]`, `13/0/1`, `p = 0.000244`) | **`+0.6429`** (`[+0.5179, +0.7679]`, `14/0/0`, `p = 0.000122`) |
| **Panel 1 Contested (`14`)** | `resolvable_acc` | **`+0.3929`** (`[+0.1964, +0.6071]`, `7/0/7`, `p = 0.015625`) | **`+0.3929`** (`[+0.1964, +0.6071]`, `8/0/6`, `p = 0.007812`) |
| **Panel 1 Contested (`14`)** | `contested_abstain` F1 | **`+0.2771`** (`[+0.1280, +0.4564]`, `7/0/7`, `p = 0.015625`) | `+0.1818` (`[+0.0210, +0.3685]`, `6/2/6`, `p = 0.289062`) |
| **Panel 2 `N4` Free Prose (`4`)** | Stage A Verbatim | `+0.6250` (`[+0.3750, +0.8750]`, `4/0/0`, `p = 0.125000`) | `+0.0625` (`[+0.0000, +0.1875]`, `1/0/3`, `p = 1.000000`) |
| **Panel 2 `N4` Free Prose (`4`)** | Stage B / C Semantic | `0.0000` (`[0.0000, 0.0000]`, `0/0/4`, `p = 1.000000`) | `0.0000` (`[0.0000, 0.0000]`, `0/0/4`, `p = 1.000000`) |
| **Panel 2 `N4` Free Prose (`4`)** | Stage D Play Exact | `+0.0625` (`[+0.0000, +0.1875]`, `1/0/3`, `p = 1.000000`) | `+0.1875` (`[+0.0625, +0.2500]`, `3/0/1`, `p = 0.250000`) |

---

## 5. Dual MAM-02 Frontiers & Measured XDNA2 NPU Hardware Accounting

Evaluated on Panel 1 (`N = 24` independent roots) across the 3 deployable live frozen-weight arms (`budget_matched = true`, `root_independence_passed = true`, `is_measured_human_time = false`):

| Arm | `U` (Play Exact) | `R_min` | Hard Floors (`4/4` Quad) | Mean Tokens/Quad | Mean Wall Latency/Quad | `C_hw_only` (Primary) | Canonical `C` *(modeled review proxy)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M9_zero_shot_extraction` | `0.5313` | `0.1042` | `3/24` | `3,643.17` | `183.29 s` | `49.465` | `62.751` |
| `M9_matched_canonical_n1n3_baseline` | `0.5313` | `0.1250` | `3/24` | `6,700.62` | `313.16 s` | `84.990` | `99.559` |
| **`M9_mech08_bard_deferred_trajectories`** | **`0.9271`** | **`0.7396`** | **`19/24`** | `6,922.25` | `323.58 s` | `87.818` | **`93.410`** |
| `M9_independent_exact_solver_ceiling` *(non-dep.)* | `1.0000` | `1.0000` | `24/24` | `0.00` | `0.0008 s` | `0.0002` | — |

- **Primary Hardware-Only Frontier (`C_hw_only`, `receipt_sha256: 8b4047f5f3ff6d739242d62f1a48c960994afde0746fbc9776a9be49655c1cc3`):** `release_decision = HOLD` (none of the 3 deployable frozen-weight arms clears simultaneous hard-floor feasibility; Arm 2 passes `19/24` quad hard floors vs `3/24` for Arms 0 & 1). Paired dominance `Arm 2 vs Arm 1` is `UNRESOLVED` on 3D `C_hw_only` solely because Arm 2's prompt budget is `+3.89%` higher (`delta_neg_C = -2.828`) despite massive gains in `delta_U = +0.3958` and `delta_R_min = +0.6146`.
- **Canonical Frontier (`C` with `is_measured_human_time: false`, `receipt_sha256: 78a8049a1c18978a745a9e6288d4473d7eebc64e28da1158bea1407d7b939432`):** `release_decision = HOLD`; **`Arm 2` `CERTIFIED_DOMINATES` `Arm 1`** (`delta_U = +0.3958`, `delta_R_min = +0.6146`, `delta_neg_C = +6.148`) because fewer errors and false abstentions reduce modeled triage/remediation time (`2.44 s` vs `6.22 s`).
- **Diagnostic 4-Arm Frontier (`receipt_sha256: bffcf4976320fbdda2a5103c5bce2df16af491c748ff256ffcfa60400ca971cf`):** Only the non-deployable `M9_independent_exact_solver_ceiling` clears `24/24` hard floors.

---

## 6. Brutally Honest Scientific Interpretation, Caveats & Next Step

### What Mechanism-09 Proved
1. **Mechanism-08's Bard trajectory corpus carries genuine, large-effect extraction supervision (`0` weight updates):** At strictly matched `k = 2` exemplar count, matched prompt token budget (`+3.89% <= 5.0%`), identical JSON schema, and zero-label-leakage surface BM25, conditioning frozen `Nanbeige4.2-3B-Q4_1-NPU` on `bard_deferred_train_96quads.jsonl` drove Panel 1 Stage B semantic extraction and Stage C conditional exact solving from **`20.8%` to `84.4%` (`+63.5 pp`, `23W/0L/1T`, `p < 1e-6`)**, Stage D play exactness from **`53.1%` to `92.7%` (`+39.6 pp`, `p = 1.5e-5`)**, strict quad joint from **`12.5%` to `79.2%` (`+66.7 pp`, `p = 3.1e-5`)**, and cut false consistency from **`32.3%` to `8.3%` (`-24.0 pp`, `p = 1.2e-4`)**.
2. **Matched canonical `N1`–`N3` exemplars (`Arm 1`) failed to help and actively degraded verbatim span extraction on out-of-distribution passages:** Arm 1 tied zero-shot on Stage D (`51/96`, `3/24` quads) and *dropped* Stage A verbatim grounding from `81.2%` to `59.4%` on Panel 1 (and from `62.5%` to `6.2%` on Panel 2 `N4` free prose!) because the model hallucinated canonical bullet-template syntax onto non-canonical prose.
3. **Not degenerate always-`ABSTAIN`:** On `contested_authority`, Arm 0 and Arm 1 achieved `0.0%` false confidence only by massively over-abstaining (`33.3%` and `50.0%` false abstentions on resolvable cases, `resolvable_acc = 50.0%`). Arm 2 preserved `100.0%` deadlock recall and `0.0%` false confidence while slashing false abstentions to `11.9%` (`resolvable_acc = 88.1%`, `+38.1 pp`) and lifting `contested_abstain` F1 from `57.1%` to `84.8%` (`+27.7 pp`, `p = 0.0156`).

### Honest Null / Negative Caveats & Preregistered Hypothesis Audit
- **Falsifiers `F1`–`F5`:** `0/5` triggered (`all False`).
- **Hypotheses `H1`, `H3`, `H4`:** Supported (`True`).
- **Hypothesis `H2` (`supported = False` on strict boundary inequality):** Although Arm 2 lifted `contested_abstain` F1 by `+27.7 pp` (`57.1% -> 84.8%`) and `resolvable_acc` by `+38.1 pp` (`50.0% -> 88.1%`), the preregistered programmatic predicate required `arm2_false_confidence_rate < arm1_false_confidence_rate`. Because both arms hit the `0.0%` floor (`0/14` vs `0/14`, due to Arm 1's 50% over-abstention), `0.0 < 0.0` evaluated `False`, retaining `verdict = HOLD_FROZEN_ICL_PARTIAL_OR_MIXED_BARD_EXTRACTION_LIFT` without post-hoc threshold edits.
- **Panel 2 (`Mech-07 P4_fresh_N4_free_prose`) `0/16` Stage B Modifier Generalization Failure:** All three arms scored **`0/16` (`0.0%`)** on Stage B and `0/4` strict quad joint on unseen botanical correspondence prose (`P4`), even though Arm 2 did not regress on Stage A (`11/16` vs `1/16` Arm 1, `10/16` Arm 0) or Stage D play exact (`11/16` vs `10/16` Arm 1, `8/16` Arm 0). Because `P4` shares zero lexical tokens (`Specimen-Thyme`, `Conservatory Bay`) with the theatrical domain, surface BM25 retrieved footnote/postscript exemplars and Arm 2 misclassified `13/16` plays as `footnote_or_postscript_override` instead of `unfamiliar_genre_rule`.
- **Why Parametric LoRA SFT Remains Necessary:** Frozen-weight ICL doubles prompt tokens (`~1,600` vs `~808` tok/play, `~83 s/play` on XDNA2), still falls short of full hard-floor admissibility (`19/24` quads, `HOLD`), and relies on brittle surface-lexical BM25 retrieval that fails modifier transfer onto zero-overlap prose domains (`P4`). Mechanism-09 thus de-risks and motivates — without substituting for — the separately preregistered GPU LoRA SFT experiment in Mechanism-08.

---

## 7. Artifact Integrity & Zero-NPU Deterministic CPU Replay

### Committed Artifacts & SHA-256 Pins
| Artifact | Records | LF Bytes | SHA-256 |
| :--- | :---: | :---: | :--- |
| `experiments/compactrsi_mechanism_09/schemas/unfamiliar_extraction_eval.v1.schema.json` | — | `9,216` | `88711da387c8ce1a664279187db99284eaa50d49964cc0cb4ead7f2e37581372` |
| `experiments/compactrsi_mechanism_09/npu_exclusive_lease_manifest.json` | — | — | `lease_manifest_sha256: da9eb09f1991c525f9abab5a1eeb8df96db5dae6e23c57516cd3e9fb65266028` |
| `experiments/compactrsi_mechanism_09/receipts/mech09_cpu_preflight_audit.json` | — | `6,320` | `ba43424c3b54d378085414412edbbd5ffe8742dca2ced5c29bcb37a4e0cd1242` |
| `experiments/compactrsi_mechanism_09/receipts/npu_extraction_telemetry.jsonl` | `336` | `709,133` | `a3ae934691b0e2bb80b7f158c853209b163e130e6463c65812e9ae5b66d75f6f` |
| `experiments/compactrsi_mechanism_09/receipts/npu_hardware_receipt.json` | — | `1,336` | `91b2a712e012e514d381ed3e86e826539fe079249e5e658d1be62b7d58763b01` |
| `experiments/compactrsi_mechanism_09/receipts/mech09_extraction_audits.jsonl` | `336` | `1,157,888` | `df7b24513e56615b750fba55a204698dccb52b3b2584a27559392e0b22990c7a` |
| `experiments/compactrsi_mechanism_09/receipts/mech09_extraction_summary.json` | — | `143,197` | `4c4d1701afea45e8748b8cb20daf1fd4199bf8125e752b995baf694d2af31dce` |
| `experiments/compactrsi_mechanism_09/receipts/mech09_manifest.json` | — | — | `manifest_sha256: 74d2c190f97df163e8a743a8a1f72defec566f83c02f5b3f70f771e046b7b04f` |

### Byte-Exact CPU-Only Replay & Verification Commands (No NPU Hardware Required)
```powershell
python experiments/compactrsi_mechanism_09/run_mechanism_09_extraction_npu.py --replay-only
python -m pytest -q tests/test_compactrsi_mechanism_09_extraction.py
ruff check experiments/compactrsi_mechanism_09 tests/test_compactrsi_mechanism_09_extraction.py
```
