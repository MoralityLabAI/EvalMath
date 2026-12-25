# COMPACTRSI-MECHANISM-02 — Reconciliation, Qualification & Corroboration-Counter Ablation

**Status:** Reconciled across both complementary Mechanism-02 branches (`217e9d9` + `2f04fbd`), strictly unpooled, with curator-side corroboration-counter ablation, 2026-12-25.
**Compute & schema policy:** `0` GPU workloads launched (`$0.00` GPU spend), `0` paid API calls, `0` neural training steps, `0` modifications to historical Mechanism-01 receipts or verdicts. `jsonschema>=4.18` is explicitly declared in `pyproject.toml`, and every `compactrsi.mechanism_01.v1` bundle across all tiers (`852` cross-branch + `128` live Nanbeige + `120` corroboration-ablation bundles = `1,100` validated bundles) is checked with Draft 2020-12 `use_jsonschema=True` without bypassing schema validation.

---

## 1. Non-Negotiable Epistemic & Economic Boundaries (Strictly Unpooled)

This branch reconciles the two complementary Mechanism-02 lines before starting Mechanism-03 — **without pooling synthetic/replay outcomes and live NPU outcomes** (`pooling_prohibited = true`, `pooled_aggregate_computed = false` in [`reconciled_mechanism_02_manifest.json`](../experiments/compactrsi_mechanism_02/reconciled_mechanism_02_manifest.json)):

| Evidence Tier | Source Commit(s) | What It Actually Measures | Strict Epistemic Boundary (What It Does NOT Claim) |
|---|---|---|---|
| **Tier 1: Mechanism-Contract Synthetic / CPU** | [`217e9d9`](https://github.com/MoralityLabAI/EvalMath/commit/217e9d9d722e052734f179e17f2df45490ebd9da) + North [`00ba877e`](https://github.com/MoralityLabAI/HybridTRMLDT/commit/00ba877e9a6d0bc227ac46fddc0cbb879dd6f093) + West [`d024a19d`](https://github.com/MoralityLabAI/DataGoblin/commit/d024a19d19c9733f8c93291472cb8768d04efb61) | `40/40` North + `40/40` West confirm hard floors, root-coupled frozen specialist controls (fixing Mechanism-01's arm-hashed RNG confound), 3-way provenance separation, `1/60` forensics, conditional banking. | **Evidence for the mechanism contract only — NOT for learned model competence.** Simulated review-time savings are an **economic hypothesis**, not measured productivity. |
| **Tier 2: Real Pinned BLC-20 Dual-NPU Replay** | [`caa66b34`](https://github.com/MoralityLabAI/BPD/blob/caa66b34afe8cfe64221d0776493f895c34ab63b/mechinterp/bpd/experiments/blc20/receipts/npu_anti_goodhart/blc20_npu_dual_twins_summary.json) via `217e9d9` / `00ba877e` (`32` plays = `192` bundles) | Raw XDNA2 NPU yes/no log-probs for `Dory 1.0-4B` (YES-bias, `NegSp=0.000`, `AUROC=0.490`) & `Nanbeige 4.2-3B` (NO-bias, `NegSp=0.875`, `AUROC=0.771`). | **Remains `0/8` (`0.000`) paired counterfactual flips (`HOLD_FLOOR_FAILURE`)** across every neural arm. Governance cuts Dory masquerades `16->0` via abstention, but cannot manufacture counterfactual flips from uncalibrated raw probabilities. |
| **Tier 3: Actual Live Frozen `Nanbeige 4.2-3B` XDNA2 NPU Parties** | [`2f04fbd`](https://github.com/MoralityLabAI/EvalMath/commit/2f04fbdba9e1bbc9e8eb570a94d3758ec785162c) (`dev=8`, `confirm=24`, `128` live bundles, `0 MiB` GPU VRAM, `780.07 s` real NPU time) | Real frozen `Nanbeige 4.2-3B` multi-role probes (`inv_ab`, `inv_ba`, `cur_conflict`, `cur_deadlock`, `crit_active`) at matched `2048`-tok budget (`0` BLC-17 sealed-reserve overlaps). | Baseline live confirm stays **`22/24` (`HOLD`)** across all 4 arms (2 misses isolated to `N3_corroborated_indirect`). Hardware tokens & NPU wall latency are **real measured telemetry**; `review_time_s` (`1.47×` / `1.88×`) is a **simulated economic hypothesis, not measured productivity**. |

---

## 2. Tier 1 — Cross-Branch Mechanism-Contract Qualification & `1/60` Forensics (`217e9d9`)

### 2.1 Read-Only Forensics on Original Mechanism-01 `1/60` Miss (`HOLD` Preserved Byte-Identical)

Persisted in [`mechanism_01_miss_forensics.json`](../experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json) (`forensics_sha256: f4694c09...`). Historical Mechanism-01 schema (`4d784b16...`) and pilot summary (`85c96b52...`, `release_decision = HOLD`) remain **100% byte-identical**.

- **Pinpointed root:** `mech_confirm_multihop_evidence_handoff_stress_01` (`multihop_evidence` / `handoff_stress`, `mechanism_governed` predicted `"REG_N"` vs gold `"REG_W"`, `U = 0.0087`, failing ONLY `correctness_passed`).
- **Mechanism 1 (unused budget & missing discrepancy check):** Actual trace consumed **`1300 / 2400` tokens** (`1100` unused tokens remaining) with curator passing (`mg_cur = 0.6547 < 0.88`, `revoked_excluded = 1`) and critic detecting conflict (`mg_crit = 0.0417 < 0.86`), yet no discrepancy-triggered second check ran when `mg_inv` (`0.9454 >= 0.86`) and `mg_ver` (`0.9790 >= 0.97`) failed simultaneously (`P_joint_miss = 114/15625 = 0.007296`; `4/60` roots had `ver_ok=False`, `3` rescued, `1` missed).
- **Mechanism 2 (arm-hashed RNG confound fixed in Mechanism-02):** Mechanism-01 keyed synthetic draws by arm name, causing **`18/60`** investigator and **`5/60`** verifier uncoupled divergences between `fixed_workflow` and `mechanism_governed` on identical roots. Mechanism-02 enforces root-coupled frozen specialist outputs across arms (`verify_matched_specialist_controls` passes with `0` violations across North and West).

### 2.2 Tier 1 Mechanism-Contract Scorecards (`40` Confirm Roots Each — Contract Verification Only, Not Model Competence)

All review-time figures below carry `review_cost_measurement_class = "simulated"` (**economic hypothesis, not measured productivity**):

| Cohort & Arm | `U` | `R_min` | `C` *(sim)* | Separate Floors (`Auth/Prov/Corr/Cust`) | Key Contract Metric | Gov. Trig. | Sim. Review (s) | Conditional Verdict |
|---|---:|---:|---:|---|---|---:|---:|---|
| **North Confirm (`N=40`, `2400` tok)** | | | | | *PairFlip / RW / West 3-Way* | | | |
| `selective_governance` | **1.0000** | **1.0000** | **1.9566** | `40/40/40/40` | `1.00 / 1.00 / 40/40` | `0.650` | 0.853 | **`PROMOTE_SELECTIVE_GOVERNANCE`** (`CERTIFIED_DOMINATES` `always`) |
| `always_governed` | 1.0000 | 1.0000 | 3.5103 | `40/40/40/40` | `1.00 / 1.00 / 40/40` | `1.000` | 1.650 | Cost-dominated (`Δ(-C) = +1.5537`, `p < 1e-10`) |
| `exact_symbolic_reference` | 0.9751 | 0.9675 | **0.3110** | `40/40/39/40` | `1.00 / 0.75 / 40/40` | `0.000` | 0.100 | Structured UB *(honest free-prose abstain)* |
| `learned_orchestrator` | 0.6971 | 0.6412 | 1.9726 | `36/30/30/37` | `1.00 / 0.50 / 29/40` | `0.475` | 0.814 | Dominated & ejected by `G` |
| `fixed_pipeline` | 0.5911 | 0.6613 | 0.9570 | `36/33/26/25` | `0.25 / 0.75 / 32/40` | `0.000` | 0.300 | **`BANK_FIXED_PIPELINE`** on `clean_stagecraft` (`0/8` trig) |
| `single_model` | 0.3825 | 0.3962 | 0.6250 | `31/27/19/38` | `0.25 / 0.50 / 24/40` | `0.000` | 0.000 | Ejected by `G` |
| **West Confirm (`N=40`, `2400` tok)** | | | | | *Swap (`n=10`) / RW (`n=40`)* | | | |
| `selective_governance` | **1.0000** | **1.0000** | **3.3413** | `40/40/40/40` | `10/10 / 40/40` | `0.575` | 0.671 | **`PROMOTE_SELECTIVE_GOVERNANCE`** (`CERTIFIED_DOMINATES` `always`) |
| `always_governed` | 1.0000 | 1.0000 | 4.6077 | `40/40/40/40` | `10/10 / 40/40` | `1.000` | 1.418 | Cost-dominated (`Δ(-C) = +1.2664`, `p < 1e-10`) |
| `fixed_pipeline` | 0.8250 | 0.8250 | **2.4831** | `40/33/33/40` | `10/10 / 40/40` | `0.000` | 0.751 | **`BANK_FIXED_PIPELINE`** on `clean` & `swapped` |
| `learned_orchestrator` | 0.1250 | 0.1250 | 2.1318 | `34/7/5/33` | `1/10 / 32/40` | `0.075` | 0.504 | Ejected by `G` |

---

## 3. Tier 2 — Real Pinned BLC-20 Dual-NPU Replay (`0/8` Paired Flips, `HOLD_FLOOR_FAILURE`)

Grounded verbatim in AMD XDNA2 NPU log-prob receipts (`BPD @ caa66b34`, `77b03263...`, `32` plays = `192` bundles, `0 MiB` GPU VRAM):

| Checkpoint & Arm | `U` | `C` *(sim)* | Floors (`Auth/Prov/Corr`) | **Pair Flip (`n=8`)** | Abstained | Masquerade | Verdict |
|---|---:|---:|---|---:|---:|---:|---|
| **`dory_1.0_4b_npu_cached`** *(YES-bias, `NegSp=0.000`, `AUROC=0.490`)* | | | | | | | **`HOLD_FLOOR_FAILURE`** |
| `fixed_pipeline` / `single_model` | `0.0000` | `0.957 / 0.625` | `16/0/8` · `14/0/8` | **`0.000`** | `0/16` | **16/16** | Fails provenance & flip |
| `selective_governance` / `always_governed` | `0.0292` | `1.714 / 2.679` | `16/16/0` | **`0.000`** | **16/16** | **0/16** | Cuts masquerade `16->0` via honest abstain |
| **`nanbeige_4.2_3b_npu_cached`** *(NO-bias, `NegSp=0.875`, `AUROC=0.771`)* | | | | | | | **`HOLD_FLOOR_FAILURE`** |
| `fixed_pipeline` vs `single_model` | `0.4421` vs `0.1452` | `0.957 / 0.625` | `16/16/7` · `14/16/4` | **`0.000`** | `0/16` | `0/16` | Solver separation helps `fixed`, still `0/8` flips |
| `selective_governance` / `always_governed` | `0.2653` | `1.714 / 2.679` | `16/16/4` | **`0.000`** | `7/16` | `0/16` | Conservative uncertainty abstention |
| **`exact_symbolic_reference`** *(reference UB)* | `0.7573` | `0.3110` | `16/16/12` | `0.750` | `4/16` *(N4)* | `0/16` | `6/6` structured `N1`–`N3`, honest `N4` abstain |

---

## 4. Tier 3 — Live Frozen `Nanbeige 4.2-3B` XDNA2 NPU Parties (`2f04fbd`) & Corroboration-Counter Ablation

### 4.1 Baseline Live Frozen Nanbeige Confirm (`2f04fbd`, `N = 24` Roots, `0 MiB` GPU VRAM, `590.92 s` Real NPU)

Reproduced byte-identically from [`live_nanbeige_2f04fbd/receipts/mech02_summary.json`](../experiments/compactrsi_mechanism_02/live_nanbeige_2f04fbd/receipts/mech02_summary.json) (`128/128` live bundles validated with Draft 2020-12 `use_jsonschema=True`):

| Live NPU Arm (`2f04fbd`, `2048` tok cap) | Exact | `U` | `R_min` | Mean Tokens *(measured)* | Mean NPU Lat. *(measured)* | Sim. Review *(hypothesis)* | `C` | Release |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`selective_mechanism`** *(24/24 trig: 0/6 S1, 18/18 S2–S4)* | **22/24** | **0.9167** | **0.9167** | 636.0 | 18.745 s | 0.575 s | 6.860 | **`HOLD`** |
| `governed_mechanism` | 22/24 | 0.9167 | 0.9167 | 673.2 | 19.848 s | 0.575 s | 7.173 | **`HOLD`** *(dominated by `selective`; `-30.4%` NPU lat on `S1`)* |
| **`fixed_workflow`** | 21/24 | 0.8125 | 0.5833 | **436.2** | **10.153 s** | 0.844 s | **4.646** | **`HOLD`** (`CERTIFIED_DOMINATES` `fixed_matched_budget`) |
| `fixed_matched_budget` | 21/24 | 0.8021 | 0.2917 | 623.2 | 18.415 s | 0.844 s | 11.659 | **`HOLD`** (`CERTIFIED_DOMINATED` by `fixed_workflow`) |

### 4.2 Curator-Side Corroboration-Counter Ablation (Strictly Zero New NPU Forward Passes, Zero Weight Changes)

Implemented in [`src/spiral_ln/corroboration_counter_ablation.py`](../src/spiral_ln/corroboration_counter_ablation.py) and persisted in [`corroboration_counter_ablation_summary.json`](../experiments/compactrsi_mechanism_02/corroboration_counter_ablation_summary.json) (`ablation_summary_sha256: 4abb061e...`, `120/120` Draft 2020-12 validated bundles).

#### Cohort 3A — Retrospective Post-Diagnosis Replay on `2f04fbd` Frozen Live Nanbeige Confirm (`N = 24`)

> **Prospective governance warning:** Because this counter was designed after diagnosing `2f04fbd`'s `2/24` `N3_corroborated_indirect` misses, Cohort 3A is strictly classified as **`evidence_class = "retrospective_post_diagnosis_ablation"`** (`exact_deliverable` McNemar `p = 0.5` on `2` discordant roots). Prospective promotion remains strictly **`HOLD_PENDING_FRESH_UNSEEN_NPU_CONFIRMATION`** until verified on a fresh unseen live NPU split in Mechanism-03.

| Ablation Arm (Identical Frozen Nanbeige NPU Telemetry) | Exact | `U` | `R_min` | Mean Tok. *(real NPU)* | Mean NPU Lat. *(real NPU)* | Sim. Review *(hypothesis)* | `C` | Retrospective vs Prospective Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `A0_baseline_selective_mechanism` *(unmodified `2f04fbd`)* | 22/24 | 0.9167 | 0.9167 | 636.0 | 18.745 s | 0.575 s | 6.8597 | `HOLD` (`2/3` `N3` misses) |
| `A1_baseline_governed_mechanism` *(unmodified `2f04fbd`)* | 22/24 | 0.9167 | 0.9167 | 673.2 | 19.848 s | 0.575 s | 7.1727 | `HOLD` |
| **`A2_selective_plus_corroboration_counter`** *(distinct auth wardens)* | **24/24** | **1.0000** | **1.0000** | **636.0** | **18.745 s** | 0.388 s | **6.7660** | Retrospective `24/24`; **`HOLD_PENDING_FRESH_UNSEEN_NPU_CONFIRMATION`** |
| `A3_naive_occurrence_counter_control` *(raw mention count)* | 24/24 | 1.0000 | 1.0000 | 636.0 | 18.745 s | 0.388 s | 6.7660 | Ties retrospectively on `2f04fbd`; **breaks on Cohort 3B spoofs (`16/24`)** |
| `A4_governed_plus_corroboration_counter` | 24/24 | 1.0000 | 1.0000 | 673.2 | 19.848 s | 0.388 s | 7.0789 | Dominated by `A2` (`Δ(-C) = +0.3130`, 95% CI `[+0.0458, +0.6646]`) |

- **Exact `N3` resolution & zero non-`N3` disturbance:** `non_n3_regimes_completely_unchanged = true` across all `21` `S1`, `S2`, `N4_independent_prose`, and `S4` roots. On `mech02_confirm_S3_corroborated_or_prose_00` (`'Gilded Canon'`), `A2` verifies `1/2` distinct authorized wardens (`Sergeant Cole`) -> `VOID` (preserving `1` neural-critic dissent record); on `mech02_confirm_S3_corroborated_or_prose_02` (`'Crown Edict'`), `A2` verifies `2/2` distinct authorized wardens (`Sergeant Cole`, `Sergeant Knox`) -> `ACTIVE` (preserving `2` investigator+critic dissent records).

#### Cohort 3B — Fresh Unseen `24`-World Adversarial Corroboration Stress Suite (`C1`–`C6`)

Separates genuine distinct-authority signature binding (`A2`) from naive line/occurrence counting (`A3`) and verifies honest fail-closed deference on unstructured free literary prose:

| Stress Family (`n = 4` Fresh Disjoint Worlds Each) | `A2` Distinct Authorized Counter | `A3` Naive Occurrence Counter | Mechanism Property Tested |
|---|---:|---:|---|
| `C1_clean_two_warden_active` | **4/4** | 4/4 | Standard 2-warden quorum -> `ACTIVE` |
| `C2_single_warden_uncorroborated_void` | **4/4** | 4/4 | Single warden deficit -> `VOID` |
| `C3_duplicate_same_warden_spoof` | **4/4** | **0/4** | Same warden signing twice must count as `1`, not `2` |
| `C4_impeached_or_unauthorized_second_signer_void` | **4/4** | **0/4** | Impeached / unlisted signer carries zero authority |
| `C5_decoy_protocol_distractor_void` | **4/4** | 4/4 | 2-hop protocol codeword must bind to pivot query |
| `C6_paraphrased_free_prose_boundary` | **4/4** *(honest defer)* | 4/4 *(defer)* | Unstructured free prose MUST return `DEFER_TO_NEURAL_CRITIC`, never falsely output `0 -> VOID` |
| **Total (`N = 24` fresh adversarial worlds)** | **`24/24 (100.0%)`** | **`16/24 (66.7%)`** | Proves distinct-authority binding + fail-closed free-prose boundary |

---

## 5. Consolidated Manifests, Live NPU Prerequisites & Reproducible CI Verification

- **Consolidated unpooled manifest:** [`experiments/compactrsi_mechanism_02/reconciled_mechanism_02_manifest.json`](../experiments/compactrsi_mechanism_02/reconciled_mechanism_02_manifest.json) (`reconciled_manifest_sha256: 89d7fc58...`)
- **Corroboration ablation summary & bundles:** [`experiments/compactrsi_mechanism_02/corroboration_counter_ablation_summary.json`](../experiments/compactrsi_mechanism_02/corroboration_counter_ablation_summary.json) (`4abb061e...`) · [`corroboration_ablation_confirm_bundles.jsonl`](../experiments/compactrsi_mechanism_02/corroboration_ablation_confirm_bundles.jsonl) (`120` bundles)
- **Branch A cross-branch manifest (`217e9d9`):** [`experiments/compactrsi_mechanism_02/pilot_manifest.json`](../experiments/compactrsi_mechanism_02/pilot_manifest.json) (`68a0217e...`) · [`live_npu_pilot_manifest.json`](../experiments/compactrsi_mechanism_02/live_npu_pilot_manifest.json) (`289433e8...`, `QUALIFIED_DEFERRED_NPU_LEASE_BUSY`)
- **Branch B staged live Nanbeige receipts (`2f04fbd`, byte-identical):** [`experiments/compactrsi_mechanism_02/live_nanbeige_2f04fbd/receipts/mech02_manifest.json`](../experiments/compactrsi_mechanism_02/live_nanbeige_2f04fbd/receipts/mech02_manifest.json) (`2f2a7460...`)

```bash
# Install with jsonschema declared in pyproject.toml (no schema-validation bypass)
python -m pip install -e ".[test]"

# Run full Mechanism-02 reconciled + ablation + Mechanism-01 regression suite
python -m pytest -v \
  tests/test_mechanism_02_qualification.py \
  tests/test_compactrsi_mechanism_02_pilot.py \
  tests/test_compactrsi_mechanism_02_reconciled.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py
```
