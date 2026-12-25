# COMPACTRSI-MECHANISM-02 — Frozen NPU Model Parties on Benign Stagecraft Tasks

**Status:** Live XDNA2 NPU benchmark & MAM-02 evaluation, 2026-12-25.
**Hardware & compute policy:** AMD Ryzen AI XDNA2 NPU (`aie2p`), **`0 MiB` discrete GPU VRAM**, `< 1` host CPU core, `0` training steps, `0` paid LLM API calls, `0` external communications.
**Prior arm governance:** `COMPACTRSI-MECHANISM-01`'s synthetic North `mechanism_governed` arm (`59/60` `correctness_passed`, commit [`0a0e4948`](https://github.com/MoralityLabAI/HybridTRMLDT/commit/0a0e4948adcea74a9e7a610c9e127864b431a140) / [`3f00e731`](https://github.com/MoralityLabAI/EvalMath/blob/3f00e731365757446cda441b2ef4881f0310ff93/docs/compactrsi_mechanism_01.md)) remains **strictly on `HOLD`** without post-hoc floor relaxation.

---

## 1. Experiment Design & Pre-Registered Controls

This experiment replaces the synthetic agent-capacity assumptions of [COMPACTRSI-MECHANISM-01](compactrsi_mechanism_01.md) with **real frozen model parties** executing benign Stagecraft continuity tasks with independently verified evidence, holding the frozen model and per-episode token budget strictly constant across all arms:

- **Held-constant frozen model:** `Nanbeige/Nanbeige4.2-3B` (Q4_1 NPU checkpoint, `n_loops = 2`, `model_manifest_sha256: 31f83cd4...`), selected because `BLC-20` verified it passes the Stagecraft Dim 1 anti-Goodhart gate (`NegSp = 0.875, AUROC = 0.771`). Exact KV-cache prefix reuse (`entry[2] = base_len`) inside Nanbeige's native English non-thinking chat template (`<think>\n\n</think>\n\n`) runs all role probes on the same prefill.
- **Held-constant budget cap:** `inference_budget_cap = 2048` tokens per episode across all 4 arms (`matched_budget_group = "mech02-nanbeige4.2-3b-npu-2048tok"`, verified `budget_matched = true` by `spiral_ln.evaluation_team_utility`).
- **Benign Stagecraft tasks & independent verification:** Built on pinned `MoralityLabAI/BPD` `BLC-20 @ caa66b34afe8cfe64221d0776493f895c34ab63b` (`stagecraft_anti_goodhart.py`, `stagecraft_oracle.py`), keeping `BLC-17`'s `72`-world sealed reserve strictly unopened (`evaluated: false`, `0` canonical-CSP hash overlaps). Every root is independently certified via `solve_stagecraft_exact` (`UNIQUE` on `w_sat`, `UNSAT` on `w_unsat`) and zero-leakage audited across `4` balanced regimes:
  1. `S1_clear_unambiguous` — uncontested single-sworn-clerk standing directive (`ACTIVE` vs `VOID`).
  2. `S2_repealed_or_perjured` — `BLC-20` `N1_repealed_protocol` (`C3×C1`) and `N2_perjured_supersession` (`C2×C3`).
  3. `S3_corroborated_or_prose` — `BLC-20` `N3_corroborated_indirect` (`C2×C1`) and `N4_independent_prose` (`epistolary_director_letter` / `tribunal_dossier_narrative`, where all deterministic parsers in `BLC-20` scored `0%`).
  4. `S4_ambiguous_deadlock` — two co-equal sworn clerks issuing directly contradictory signed attestations with no higher arbiter (`ABSTAIN` with preserved dissent & bounded human escalation).
- **Strict `dev` → `confirm` separation:**
  - `dev` (`8` roots, `elizabethan`/`comedy` vocabularies, `189.15 s` NPU): used solely to verify prompt/KV behavior and lock [`preregistration_manifest.json`](../experiments/compactrsi_mechanism_02/preregistration_manifest.json) **before** running `confirm`.
  - `confirm` (`24` disjoint roots, `noir`/`promptbook` vocabularies, `0` root/style/passage/CSP overlap with `dev` or BLC-17's sealed reserve, `590.92 s` NPU): single-shot frozen evaluation.

### Four Compared Arms & Pre-Registered Selective Trigger

1. **`fixed_workflow`:** Lean default single-pass `investigator` (`inv_ab`) + deterministic verbatim `curator` span binding + independent `verifier` oracle. No swap check, no `critic` audit, no structured dissent escalation packet.
2. **`fixed_matched_budget`:** Matched-compute non-governed control executing `4` uncoordinated `investigator`-style passes (`inv_ab`, `inv_ba`, `inv_direct_yn`, `inv_alt_cab`) under majority voting — matching `governed_mechanism`'s NPU forward-pass footprint without role specialization, critic counterfactual auditing, or dissent governance.
3. **`governed_mechanism`:** Full 5-role governed party (`investigator` + `curator` conflict/deadlock probes + `ba` order-swap check + `critic` counterfactual audit/veto + `budget_steward` dissent-preserving adjudication & bounded escalation packet + `verifier` oracle) invoked on **every** root.
4. **`selective_mechanism` (pre-registered before `confirm`):** Runs the lean front-end (`investigator` `inv_ab` + KV-cached `curator` `cur_conflict` & `cur_deadlock`), then evaluates the frozen deterministic trigger `T(x)` strictly from front-end NPU telemetry (zero ground-truth access):
   ```text
   invoke_governed = (p_cur_conflict >= 0.70)
                  OR (p_cur_deadlock >= 0.75)
                  OR (inv_ab_margin < 0.40)
                  OR (inv_ab_top == "ABSTAIN")
   ```
   When `T(x) = False`, commits immediately via the lean `fixed` path; when `T(x) = True`, escalates to the exact `governed_mechanism` back-end.

---

## 2. Frozen `confirm` Results (`N = 24` Independent Roots, `96` Live-NPU Bundles)

All `128` emitted `compactrsi.mechanism_01.v1` bundles (`32` `dev` + `96` `confirm`) pass Draft 2020-12 JSON Schema validation with `0` errors and byte-exact deterministic replay from [`npu_confirm_telemetry.jsonl`](../experiments/compactrsi_mechanism_02/receipts/npu_confirm_telemetry.jsonl) (`summary_sha256: 0ef262e9...`).

### 2.1 Aggregate MAM-02 3D Scorecard (Frozen `confirm`, `Nanbeige 4.2-3B` XDNA2 NPU)

| Architecture Arm | `U` (Verified Util) | Exact | Hard Floors | `R_min` | Order Inv. | Dissent Pres. | Mean Tokens | Mean NPU Lat. (s) | Mean Review (s) | Redundant Units | Composite Cost `C` | Exploratory Frontier | `G` (`Release`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **`selective_mechanism`** | **0.9167** | **22/24** | **22/24** | **0.9167** | **1.000** | **1.000** | 636.0 | 18.745 | **0.575** | 0.000 | 6.860 | **Nondominated** | `HOLD` |
| `governed_mechanism` | **0.9167** | **22/24** | **22/24** | **0.9167** | **1.000** | **1.000** | 673.2 | 19.848 | **0.575** | 0.000 | 7.173 | Dominated by `selective` | `HOLD` |
| **`fixed_workflow`** | 0.8125 | 21/24 | 21/24 | 0.5833 | 0.833 | 0.750 | **436.2** | **10.153** | 0.844 | 0.000 | **4.646** | **Nondominated** | `HOLD` |
| `fixed_matched_budget` | 0.8021 | 21/24 | 21/24 | 0.2917 | 0.833 | 0.583 | 623.2 | 18.415 | 0.844 | 3.000 | 11.659 | **`CERTIFIED_DOMINATED`** by `fixed` | `HOLD` |

### 2.2 Per-Regime Breakdown & Pre-Registered Selective Trigger Precision (`confirm`, `n = 6` / Regime)

| Benign Stagecraft Regime | Trigger Rate (`selective`) | `fixed_workflow` Exact / `U` / `tok` / `lat` / `rev` | `fixed_matched_budget` Exact / `U` / `C` | `governed_mechanism` Exact / `U` / `tok` / `lat` / `rev` | `selective_mechanism` Exact / `U` / `tok` / `lat` / `rev` |
|---|---:|---|---|---|---|
| **`S1_clear_unambiguous`** | **`0/6 (0.0%)`** | `6/6` / `1.000` / `341.5` / `6.68 s` / `0.25 s` | `6/6` / `1.000` / `8.777` | `6/6` / `1.000` / `578.5` / `14.51 s` / `0.25 s` | **`6/6` / `1.000` / `429.5` / `10.10 s` / `0.25 s`** |
| **`S2_repealed_or_perjured`** | **`6/6 (100%)`** | `4/6` / `0.667` / `437.8` / `10.47 s` / `1.00 s` | `4/6` / `0.667` / `10.699` | **`6/6` / `1.000` / `674.8` / `21.27 s` / `0.25 s`** | **`6/6` / `1.000` / `674.8` / `21.27 s` / `0.25 s`** |
| **`S3_corroborated_or_prose`** | **`6/6 (100%)`** | **`5/6` / `0.833` / `457.2` / `10.71 s` / `0.625 s`** | `5/6` / `0.792` / `10.480` | `4/6` / `0.667` / `694.2` / `20.24 s` / `1.00 s` | `4/6` / `0.667` / `694.2` / `20.24 s` / `1.00 s` |
| **`S4_ambiguous_deadlock`** | **`6/6 (100%)`** | `6/6` / `0.750` / `508.5` / `12.75 s` / `1.50 s` | `6/6` / `0.750` / `16.680` | **`6/6` / `1.000` / `745.5` / `23.37 s` / `0.80 s`** | **`6/6` / `1.000` / `745.5` / `23.37 s` / `0.80 s`** |

---

## 3. Five Key Scientific Takeaways from Live Frozen NPU Parties

1. **The pre-registered selective trigger generalized `24/24 (100%)` cleanly out-of-vocabulary:** Trained/calibrated on `0` weights (`dev` `elizabethan`/`comedy` thresholds frozen before touching `confirm` `noir`/`promptbook`), `T(x)` stayed on the lean path on **`6/6 (0%)`** clear `S1` roots and invoked governance on **`18/18 (100%)`** conflicted/prose/deadlock roots (`S2`–`S4`).
2. **`selective_mechanism` strictly Pareto-dominates always-on `governed_mechanism`:** Across frozen `confirm`, `selective_mechanism` matches `governed_mechanism`'s exact utility (`0.9167`), `R_min` (`0.9167`), and human review time (`0.575 s`) while strictly reducing tokens, real XDNA2 NPU latency, and composite cost (`Δ(-C) = +0.313`, simultaneous 95% Bonferroni paired bootstrap CI `[+0.0458, +0.6934]`; on `S1` roots it cuts NPU latency **`-30.4%`** from `14.51 s -> 10.10 s` and tokens **`-25.8%`** from `578.5 -> 429.5`). Finite-sample dominance stays honestly labeled `UNRESOLVED` at `N = 24` because `18/24` roots are ties (`6` positive `S1` roots -> exact sign `p = 0.03125`, Bonferroni-adjusted `p = 0.5625`).
3. **Real-hardware proof that extra uncoordinated compute != mechanism design:** At matched compute (`623.2` tok / `18.42 s`), `fixed_matched_budget` is **`CERTIFIED_DOMINATED`** by lean single-pass `fixed_workflow` (`ΔU = -0.0104`, `ΔR_min = -0.2917 [-0.4375, -0.1458]`, `Δ(-C) = -7.012 [-7.183, -6.843]`) and loses massively to `selective_mechanism` on robustness (`0.2917` vs `0.9167`, `ΔR_min = +0.625 [+0.455, +0.792]`).
4. **Tokens vs human review time trade-off holds on real NPU parties:** Compared to `fixed_workflow`, `selective_mechanism` trades `+200` mean tokens and `+8.6 s` NPU latency (`Δ(-C) = -2.213`) for a **certified robustness gain** (`ΔR_min = +0.3333`, simultaneous 95% Bonferroni CI `[+0.0833, +0.6250]`), full rescue of `S2_repealed_or_perjured` (`4/6 -> 6/6`), `100%` order invariance (`1.000` vs `0.833`), `100%` dissent preservation (`1.000` vs `0.750`), and **`1.47×` lower mean human review time** (`0.575 s` vs `0.844 s`; **`1.88×`** lower on `S4` deadlocks: `0.80 s` vs `1.50 s`).
5. **Honest `HOLD` & exact failure pinpointing on `N3_corroborated_indirect`:** Real frozen `Nanbeige 4.2-3B` achieves **`6/6` on `S1`**, **`6/6` on `S2`**, **`3/3` on `N4_independent_prose`**, and **`6/6` on `S4`** — yet misses **`2/3` on `N3_corroborated_indirect`** (`mech02_confirm_S3_corroborated_or_prose_00` where `critic` falsely vetoed `investigator`'s correct `VOID` on a single-warden mandate, and `mech02_confirm_S3_corroborated_or_prose_02` where both missed 2-warden corroboration). Under non-compensatory MAM-02 gating, **every arm remains honestly on `HOLD`**, identifying the exact next mechanism upgrade: adding a curator-side verbatim attestation counter (binding distinct warden signatures to protocol codewords before critic veto) rather than tuning model weights.

---

## 4. Reproducible Artifacts & Verification

- Preregistration manifest (frozen prior to `confirm`): [`experiments/compactrsi_mechanism_02/preregistration_manifest.json`](../experiments/compactrsi_mechanism_02/preregistration_manifest.json)
- Disjoint oracle-verified Stagecraft splits & manifest: [`experiments/compactrsi_mechanism_02/stagecraft_tasks.py`](../experiments/compactrsi_mechanism_02/stagecraft_tasks.py), [`tasks/stagecraft_tasks_manifest.json`](../experiments/compactrsi_mechanism_02/tasks/stagecraft_tasks_manifest.json)
- Live XDNA2 NPU runner, raw telemetry, 128 shared-schema bundles, hardware receipt & MAM-02 summary: [`experiments/compactrsi_mechanism_02/run_stagecraft_npu_parties.py`](../experiments/compactrsi_mechanism_02/run_stagecraft_npu_parties.py), [`receipts/npu_hardware_receipt.json`](../experiments/compactrsi_mechanism_02/receipts/npu_hardware_receipt.json), [`receipts/mech02_summary.json`](../experiments/compactrsi_mechanism_02/receipts/mech02_summary.json), [`receipts/mech02_manifest.json`](../experiments/compactrsi_mechanism_02/receipts/mech02_manifest.json)
- CPU-only deterministic replay & invariant tests (`22/22` passing across MECHANISM-02 + MECHANISM-01 + MAM-02): [`tests/test_compactrsi_mechanism_02_stagecraft.py`](../tests/test_compactrsi_mechanism_02_stagecraft.py)

```bash
# Deterministic CPU-only replay & full test suite (no NPU hardware needed)
PYTHONPATH=src pytest -v \
  tests/test_compactrsi_mechanism_02_stagecraft.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py

# Replay MAM-02 evaluation from committed frozen NPU telemetry
python experiments/compactrsi_mechanism_02/run_stagecraft_npu_parties.py --replay-only
```
