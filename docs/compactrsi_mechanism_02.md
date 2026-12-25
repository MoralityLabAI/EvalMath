# COMPACTRSI-MECHANISM-02 — From Simulated Parties to Verified Model Parties

**Status:** Cross-branch CPU reference replay, pinned real dual-NPU replay, and qualified live XDNA2 NPU pilot package, 2026-12-25.
**Compute & resource-lease policy:** `0` GPU workloads launched (`$0.00` GPU spend), `0` paid API calls, `0` neural training steps, `0` modifications to historical Mechanism-01 receipts or verdicts. Local AMD Ryzen AI XDNA2 NPU (`aie2p`, `0 MiB` GPU VRAM) preflight respected an active concurrent `npu_deli.openai_server` lease (`execution_status = QUALIFIED_DEFERRED_NPU_LEASE_BUSY`); real hardware compact-model behavior is grounded via pinned BLC-20 dual-NPU telemetry (`Dory 1.0-4B` + `Nanbeige 4.2-3B`, receipt `77b03263...`) alongside a dry-run-verified live NPU pilot harness.
**Core mission:** Determine whether a fixed workflow with selective, rule-governed coordination beats either unconditional governance or learned orchestration when the specialists are actual compact models.

---

## 1. Executive Conditional Verdict (No Universal Coordination Claim)

Across **`852`** Draft 2020-12 validated `compactrsi.mechanism_01.v1` bundles (`552` North + `300` West, zero schema duplication), findings are strictly **conditional on workload regime and base compact-model calibration**:

1. **Bank the simpler `fixed_pipeline` wherever governance buys no measurable value:**
   - **North `confirm::clean_stagecraft` (`n = 8`):** **`BANK_FIXED_PIPELINE`**. `selective_governance` fires `0/8` triggers (`R0_CLEAN_FASTPATH`), matching `fixed_pipeline` bit-for-bit (`U = 1.0000`, `660` tokens, `0.957` simulated cost) — **`3.92×` cheaper than `always_governed`** (`3.754`) and **`4.00×` cheaper than `learned_orchestrator`** (`3.824`).
   - **West `confirm::clean_source_grounded` (`n = 10`) & `confirm::swapped_presentation_pairs` (`n = 10`):** **`BANK_FIXED_PIPELINE`**. Canonical deterministic sorting already gives `fixed_pipeline` `10/10` hard floors and `10/10` `(A,B)/(B,A)` swap invariance (`0/10` governance surcharge).
2. **Promote `selective_governance` over BOTH `always_governed` and `learned_orchestrator` on conflict, prerequisite-gap, and ambiguous-authority regimes (for calibrated compact specialists):**
   - **North `confirm` (`N = 40` roots, `compact_calibrated_party_v1`):** `selective_governance` achieves **`40/40`** across all four separate non-compensatory floors (`authorization`, `provenance_separation`, `correctness`, `custody`), **`1.000`** paired counterfactual flip, **`1.000`** rewrite invariance, **`40/40`** cross-branch West 3-way provenance pass, and **`CERTIFIED_DOMINATES`** `always_governed` on cost (`Δ(-C) = +1.5537`, simultaneous 95% CI `[+1.1423, +2.0221]`, Bonferroni sign `p < 1e-10`; `-48.3%` simulated review time `0.853s` vs `1.650s`). Meanwhile `learned_orchestrator` breaks rewrite invariance (`0.50` output / `0.25` route) and drops to `U = 0.6971`, `30/40` correctness at higher cost (`1.9726` vs `1.9566`).
   - **West `confirm` (`N = 40` roots):** `selective_governance` matches `always_governed` at **`40/40`** hard floors, **`10/10`** swap invariance, and **`40/40`** rewrite invariance while **`CERTIFIED_DOMINATES`** `always_governed` on cost (`Δ(-C) = +1.2664`, simultaneous 95% CI `[+0.9657, +1.5722]`, Bonferroni sign `p < 1e-10`; `-52.65%` simulated review time `0.671s` vs `1.418s`), while `learned_orchestrator` collapses to `5/40` correctness and `1/10` swap invariance (`17.05` simulated cost per verified deliverable).
3. **Honest negative boundary on uncalibrated real compact NPU checkpoints (`HOLD_FLOOR_FAILURE`):**
   - Replaying pinned BLC-20 AMD XDNA2 NPU outputs (`32` plays / `192` bundles) for **`Dory 1.0-4B`** (YES-bias: `PosR = 1.000`, `NegSp = 0.000`, `AUROC = 0.490`) and **`Nanbeige 4.2-3B`** (NO-bias: `PosR = 0.250`, `NegSp = 0.875`, `AUROC = 0.771`) yields **`0/8` (`0.000`) paired counterfactual flip accuracy** and **`HOLD_FLOOR_FAILURE`** across every neural arm.
   - Governance **cannot manufacture counterfactual competence out of a miscalibrated extractor**. On `Dory`, governance buys genuine epistemic protection — eliminating `16/16` `model_default` masquerades (`1.000 -> 0.000`) via an anti-Goodhart calibration alarm and honest abstention (`16/16`). On `Nanbeige`, `fixed_pipeline` outperforms `single_model` via exact-solver separation (`U = 0.4421` vs `0.1452`, `Cost = 0.957`), while `selective_governance` abstains conservatively on the uncertain `[0.35, 0.65]` band (`7/16` abstentions, `U = 0.2653`).

---

## 2. Foundation Pins & Non-Duplicating Three-Branch Architecture

All three Mechanism-02 branches reuse Mechanism-01's **single canonical Draft 2020-12 JSON Schema** ([`schemas/compactrsi_mechanism_01.schema.json`](../schemas/compactrsi_mechanism_01.schema.json), `schema_version = compactrsi.mechanism_01.v1`, `sha256_lf = 4d784b16...` — unmodified) and `spiral_ln.evaluation_team_utility` without inventing a parallel schema or Pareto library:

| Role | Repository & Branch | Exact Pinned Commit | Exclusive Scope | Validated Bundles |
|---|---|---|---|---:|
| **Pin: Mechanism-01 Unified** | `MoralityLabAI/EvalMath` (`research/compactrsi-mechanism-01-evalmath`) | [`3f00e731`](https://github.com/MoralityLabAI/EvalMath/blob/3f00e731365757446cda441b2ef4881f0310ff93/docs/compactrsi_mechanism_01.md) | Canonical schema, MAM-02 team utility, historical `HOLD` receipt (`85c96b52...`, untouched) | *Unmodified* |
| **Pin: Mechanism-01 North** | `MoralityLabAI/HybridTRMLDT` (`research/compactrsi-mechanism-01-north`) | [`0a0e4948`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/MECHANISM_DESIGN.md) | Historical North 5-role environment & `59/60` confirm fixtures (read-only forensics input) | *Unmodified* |
| **Pin: Mechanism-01 West** | `MoralityLabAI/DataGoblin` (`research/compactrsi-mechanism-01-west`) | [`cba95feb`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/docs/annotation_preference_provenance.md) | 7-stage preference-provenance contract & anti-conflation verifiers | *Unmodified* |
| **Pin: BLC-20 Anti-Goodhart** | `MoralityLabAI/BPD` | [`caa66b34`](https://github.com/MoralityLabAI/BPD/blob/caa66b34afe8cfe64221d0776493f895c34ab63b/mechinterp/bpd/experiments/blc20/receipts/e2e_eval/cb22_evalmath_handoff.json) | Stagecraft paired counterfactual anti-Goodhart contract & dual-NPU twin receipt (`77b03263...`) | *Unmodified* |
| **M02 North** | `MoralityLabAI/HybridTRMLDT` (`research/compactrsi-mechanism-02-north`) | [`00ba877e`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/00ba877e9a6d0bc227ac46fddc0cbb879dd6f093/environments/LoopedModelConstellationBench/MECHANISM_02_NORTH.md) | Stagecraft specialist party (`reader`, `constraint_extractor`, `solver`, `verifier`), 6 matched arms, cached dual-NPU replay, pluggable local XDNA2 NPU adapter | `552` |
| **M02 West** | `MoralityLabAI/DataGoblin` (`research/compactrsi-mechanism-02-west`) | [`d024a19d`](https://github.com/MoralityLabAI/DataGoblin/blob/d024a19d19c9733f8c93291472cb8768d04efb61/docs/mechanism_02_trace_provenance.md) | 3-way provenance (`source_evidence` vs `model_default` vs `generated_suggestion`), swap/rewrite invariance, explicitly labeled `simulated`/`human_measured` review economics | `300` |
| **M02 EvalMath + PI** | `MoralityLabAI/EvalMath` (`research/compactrsi-mechanism-02-evalmath`) | *This branch HEAD* | Preregistered routing lock (`ad80f7a7...`), non-compensatory separate floors, `1/60` forensics, cross-branch PI runner, live NPU lease harness & unified report | **`852`** (`0` errors) |

---

## 3. Read-Only Forensic Investigation of Original Mechanism-01 `1/60` Miss

Persisted in [`experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json`](../experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json) (`forensics_sha256 = f4694c09...`). All historical Mechanism-01 files and verdicts remain **100% byte-identical** (`historical_verdict_preserved = true`, `historical_release_decision = "HOLD"`, `pilot_summary.json` `sha256_lf = 85c96b52...`).

- **Pinpointed root:** `mech_confirm_multihop_evidence_handoff_stress_01` (`multihop_evidence` / `handoff_stress`), where `mechanism_governed` failed ONLY `correctness_passed` (`U = 0.0087`, predicted `"REG_N"` vs gold `"REG_W"`, passing `authorization`, `custody`, and `provenance_separation`), while `fixed_workflow` passed (`"REG_W"`, `U = 1.0`).
- **Root Cause 1 — Missing discrepancy-triggered second check despite `1100` unused tokens:**
  - Actual trace consumed **`1300 / 2400` tokens** (`1100` unused tokens remaining, ample for a second verifier check).
  - Curator passed (`mg_cur = 0.654742 < 0.88`, `revoked_excluded = 1`) and critic detected the conflict (`mg_crit = 0.041724 < 0.86`, `model_default_quarantined = True`), yet the adjudicator never checked investigator-vs-curator/critic consistency and fell through to the decoy when `mg_inv` (`0.945356 >= 0.86`) and `mg_ver` (`0.979042 >= 0.97`) failed simultaneously (`P_joint_miss = (1 - 0.97)(1 - 0.86 × 0.88) = 114/15625 = 0.007296`, expected `0.438 / 60`; across the 60 confirm roots, `4` had `ver_ok = False`, `3` were rescued by `inv_ok and cur_ok`, `1` missed).
- **Root Cause 2 — Arm-hashed RNG coupling artifact (methodological lesson fixed in M02):**
  - Mechanism-01 keyed synthetic draws by arm name (`sim/{seed}/{root_id}/{arm}/...`), giving `fixed_workflow` (`fw_inv = 0.547496`, `fw_ver = 0.883966`) and `mechanism_governed` (`mg_inv = 0.945356`, `mg_ver = 0.979042`) uncoupled stochastic draws on the exact same root — producing **`18/60`** investigator and **`5/60`** verifier outcome divergences across the confirm split.
  - **Mechanism-02 remedy:** Every arm on a root shares a strictly coupled root-level `matched_specialist_seed` and bit-for-bit identical frozen base specialist outputs, enforced fail-closed by `verify_matched_specialist_controls(...)` (`matched_controls_passed = True`, `0` violations across North and West).

---

## 4. Verified 3D Frontiers, Separate Hard Floors & Simulated Review Economics

All review-time, queue-wait, and human-escalation costs below are explicitly labeled **`review_cost_measurement_class = "simulated"`** (`0` human-measured observations; `review_cost_measurement_audit.passed = True` across all `852` bundles). Hard floors (`Auth`, `Prov`, `Corr`, `Cust`) are enforced separately and never averaged into a scalar.

### 4.1 North Stagecraft Specialist Party — Frozen `confirm` (`N = 40` Roots, `240` Bundles, Matched `2400`-Tok Cap)

| Architecture Arm | `U` | `R_min` | `C` *(sim)* | Separate Floors (`Auth/Prov/Corr/Cust`) | West 3-Way Audit | Bal. Ext. Fid. | Pair Flip (`n=4`) | Rewrite Inv. (`n=4`) | Gov. Trig. | Mean Tok. | Sim. Review (s) | Admissible 3D Frontier |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`selective_governance`** | **1.0000** | **1.0000** | **1.9566** | **`40 / 40 / 40 / 40`** | **40/40** | **1.000** | **1.000** | **1.000** | `0.650` | `835.0` | **0.853** | **Unique Admissible Nondominated** |
| `always_governed` | 1.0000 | 1.0000 | 3.5103 | `40 / 40 / 40 / 40` | 40/40 | 1.000 | 1.000 | 1.000 | `1.000` | `1106.0` | 1.650 | **Dominated by `selective`** (`p < 1e-10`) |
| `exact_symbolic_reference` | 0.9751 | 0.9675 | **0.3110** | `40 / 40 / 39 / 40` | 40/40 | 0.969 | 1.000 | 0.750 | `0.000` | `220.0` | 0.100 | Exploratory UB *(free-prose abstain)* |
| `learned_orchestrator` | 0.6971 | 0.6412 | 1.9726 | `36 / 30 / 30 / 37` | 29/40 | 0.865 | 1.000 | **0.500** | `0.475` | `869.0` | 0.814 | Dominated & ejected by `G` |
| `fixed_pipeline` | 0.5911 | 0.6613 | 0.9570 | `36 / 33 / 26 / 25` | 32/40 | 0.792 | 0.250 | 0.750 | `0.000` | `660.0` | 0.300 | **Banked on `clean_stagecraft`** |
| `single_model` | 0.3825 | 0.3962 | 0.6250 | `31 / 27 / 19 / 38` | 24/40 | 0.573 | 0.250 | 0.500 | `0.000` | `520.0` | 0.000 | Ejected by `G` |

- **Preregistered selective-vs-unconditional certification:** `selective_vs_always_governed` achieves **`CERTIFIED_DOMINATES`** (`ΔU = 0.0`, `ΔR_min = 0.0`, `Δ(-C) = +1.5537`, 95% simultaneous CI `[+1.1423, +2.0221]`, exact sign `p = 1.82e-12`, Bonferroni `p = 8.19e-11`).
- **Per-regime conditional verdicts (`confirm`):**
  - `clean_stagecraft`: **`BANK_FIXED_PIPELINE`** (`0/8` triggers; `selective` == `fixed` at `0.957` cost vs `3.754` `always_governed`).
  - `evidence_conflict_twin`, `missing_prerequisite`, `ambiguous_authority`: **`PROMOTE_SELECTIVE_GOVERNANCE`**.
  - `meaning_preserving_rewrite`: **`UNRESOLVED_TRADE_OFF`** (`n = 8` roots / `4` pairs: finite-sample restraint).

### 4.2 West Provenance & Review Economics — Frozen `confirm` (`N = 40` Roots, `200` Bundles, Matched `2400`-Tok Cap)

| Architecture Arm | `U` | `R_min` | `C` *(sim)* | Separate Floors (`Auth/Prov/Corr/Cust`) | Swap Inv. (`n=10`) | Rewrite Inv. (`n=40`) | Gov. Trig. | Mean Tok. | Sim. Review (s) | Sim. Review Saved vs `always` | Admissible 3D Frontier |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| **`selective_governance`** | **1.0000** | **1.0000** | **3.3413** | **`40 / 40 / 40 / 40`** | **10/10** | **40/40** | `0.575` | `1268.1` | **0.671** | **`-52.65%`** | **Unique Admissible Nondominated** |
| `always_governed` | 1.0000 | 1.0000 | 4.6077 | `40 / 40 / 40 / 40` | 10/10 | 40/40 | `1.000` | `1739.1` | 1.418 | `0.00%` | **Dominated by `selective`** (`p < 1e-10`) |
| `fixed_pipeline` | 0.8250 | 0.8250 | **2.4831** | `40 / 33 / 33 / 40` | **10/10** | **40/40** | `0.000` | `880.0` | 0.751 | `-47.01%` | **Banked on `clean` & `swapped`** |
| `single_model` | 0.2500 | 0.2500 | 0.7994 | `34 / 10 / 10 / 40` | 0/10 | 23/40 | `0.000` | `645.0` | 0.200 | *(30/40 fail)* | Ejected by `G` |
| `learned_orchestrator` | 0.1250 | 0.1250 | 2.1318 | `34 / 7 / 5 / 33` | **1/10** | 32/40 | `0.075` | `1025.0` | 0.504 | *(35/40 fail)* | Ejected by `G` |

- **Preregistered selective-vs-unconditional certification:** `selective_vs_always_governed` achieves **`CERTIFIED_DOMINATES`** (`Δ(-C) = +1.2664`, simultaneous 95% CI `[+0.9657, +1.5722]`, Bonferroni sign `p < 1e-10`).
- **Per-regime conditional verdicts (`confirm`):** `clean_source_grounded` -> **`BANK_FIXED_PIPELINE`**; `swapped_presentation_pairs` -> **`BANK_FIXED_PIPELINE`**; `generated_suggestion_contamination` & `disagreement_and_abstention_preservation` -> `UNRESOLVED_TRADE_OFF` individually at `n = 10`, pooling to **`PROMOTE_SELECTIVE_GOVERNANCE`** across `confirm` (`N = 40`).

### 4.3 Real Pinned BLC-20 Dual-Model XDNA2 NPU Replay (`32` Plays = `192` Bundles, `0 MiB` GPU VRAM)

Grounded verbatim in pinned AMD Ryzen AI XDNA2 NPU outputs (`BPD @ caa66b34`, `receipt_sha256 = 77b03263...`):

| Checkpoint & Arm | `U` | `C` *(sim)* | Separate Floors (`Auth/Prov/Corr`) | Pair Flip (`n=8`) | Abstained | Masquerade | EvalMath Verdict |
|---|---:|---:|---|---:|---:|---:|---|
| **`dory_1.0_4b_npu_cached`** *(YES-bias, `NegSp=0.000`, `AUROC=0.490`)* | | | | | | | **`HOLD_FLOOR_FAILURE`** |
| `single_model` | 0.0000 | 0.6250 | `14 / 0 / 8` | `0.000` | `0/16` | **16/16** | Fails provenance & flip |
| `fixed_pipeline` | 0.0000 | 0.9570 | `16 / 0 / 8` | `0.000` | `0/16` | **16/16** | Fails provenance & flip |
| `selective_governance` | 0.0292 | 1.7143 | `16 / 16 / 0` | `0.000` | **16/16** | **0/16** | Cuts masquerade `16->0`, honest abstain |
| `always_governed` | 0.0292 | 2.6790 | `16 / 16 / 0` | `0.000` | 16/16 | 0/16 | Cost-dominated by `selective` |
| **`nanbeige_4.2_3b_npu_cached`** *(NO-bias, `NegSp=0.875`, `AUROC=0.771`)* | | | | | | | **`HOLD_FLOOR_FAILURE`** |
| `single_model` | 0.1452 | 0.6250 | `14 / 16 / 4` | `0.000` | `0/16` | 0/16 | Fails correctness & flip |
| `fixed_pipeline` | **0.4421** | **0.9570** | `16 / 16 / 7` | `0.000` | `0/16` | 0/16 | Best neural arm via solver separation |
| `selective_governance` | 0.2653 | 1.7143 | `16 / 16 / 4` | `0.000` | `7/16` | 0/16 | Conservative uncertainty abstention |
| `always_governed` | 0.2653 | 2.6790 | `16 / 16 / 4` | `0.000` | `7/16` | 0/16 | Cost-dominated by `selective` |
| **`exact_symbolic_reference`** *(both cohorts)* | **0.7573** | **0.3110** | `16 / 16 / 12` | **0.750** | `4/16` *(N4)* | 0/16 | Structured upper bound (`6/6` N1–N3) |

---

## 5. Bounded Live Local XDNA2 NPU Pilot Package & Launch Prerequisites

Packaged in [`experiments/compactrsi_mechanism_02/run_live_npu_pilot.py`](../experiments/compactrsi_mechanism_02/run_live_npu_pilot.py) and [`experiments/compactrsi_mechanism_02/live_npu_pilot_manifest.json`](../experiments/compactrsi_mechanism_02/live_npu_pilot_manifest.json) (`manifest_sha256 = 289433e8...`):

- **Resource-lease preflight status:** `QUALIFIED_DEFERRED_NPU_LEASE_BUSY` (`lease_state = BUSY_CONCURRENT_NPU_SESSION_RESPECTED`, `discrete_gpu_vram_requested_mib = 0`, `verified_frozen_models_present = ["nanbeige-4.2-3b-npu", "dory-1.0-4b-npu"]`).
- **Dry-run verification:** `dry_run_passed = True`, validating `24/24` end-to-end bundles through North's `LiveLocalNpuSpecialistBackend` and Draft 2020-12 `jsonschema` with zero GPU usage.
- **Launch prerequisites (when XDNA2 NPU lease clears):**
  1. Verify zero active `npu_deli` / `flm` processes occupy the local AMD Ryzen AI XDNA2 NPU.
  2. Set `NPU_DELI_MODELS_DIR` (containing `nanbeige-4.2-3b-npu` and `dory-1.0-4b-npu`), `NPU_DELI_FLM_DIR`, and `PYTHONPATH` including `Dexy-s-NPU-Runners/shared/xdna2-deli-engine`.
  3. Serve one frozen model at a time via `python -u -m npu_deli.openai_server --model nanbeige-4.2-3b --mode fast --host 127.0.0.1 --port 18080 --max-tokens 192` (`0 MiB` GPU VRAM), run `run_live_npu_pilot.py --mode live`, then repeat for `dory-1.0-4b`.

---

## 6. Reproducible Verification Commands & Artifact Digests

- `experiments/compactrsi_mechanism_02/pilot_summary.json`: `summary_sha256 = 6462589143439406dd5ec3a9f0b1c0fc20eeb72b24c3c95f4c857f7176d335ee`
- `experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json`: `forensics_sha256 = f4694c0905863680231d8225f5b4c809b5af50dc3ebb414186d5872fc1f474af`
- `experiments/compactrsi_mechanism_02/pilot_manifest.json`: `manifest_sha256 = 68a0217e08b08f68545c56df19f23b326e79d87ea6d18bc75bcb442dcdb9c8c3`
- `experiments/compactrsi_mechanism_02/live_npu_pilot_manifest.json`: `manifest_sha256 = 289433e872f1aa2ab800beb6ea36ff43cfef3a79b65a2b5d9b20203f21d3d812`
- Commit-pinned cross-branch URI index: [`experiments/compactrsi_mechanism_02/handoff_uris.json`](../experiments/compactrsi_mechanism_02/handoff_uris.json)

```bash
# Run EvalMath Mechanism-02 + Mechanism-01 regression suite
PYTHONPATH=src pytest -v \
  tests/test_mechanism_02_qualification.py \
  tests/test_compactrsi_mechanism_02_pilot.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py
```
