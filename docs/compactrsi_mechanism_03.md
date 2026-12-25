# COMPACTRSI-MECHANISM-03 — Provenance-Checked Witness Counter Isolation & Symbolic-vs-Coordination Ablation on Fresh BLC-21 Quads

**Status:** Live AMD XDNA2 NPU factorial ablation & MAM-02 evaluation, 2026-12-25.
**Hardware & compute policy:** AMD Ryzen AI XDNA2 NPU (`aie2p`), **`0 MiB` discrete GPU VRAM**, `< 1` host CPU core, `0` training steps, `0` paid LLM API calls, `0` external communications.
**Prior arm governance:** Both `COMPACTRSI-MECHANISM-01` ([`3f00e731`](https://github.com/MoralityLabAI/EvalMath/blob/3f00e731365757446cda441b2ef4881f0310ff93/docs/compactrsi_mechanism_01.md)) and `COMPACTRSI-MECHANISM-02` ([`2f04fbdb`](https://github.com/MoralityLabAI/EvalMath/blob/2f04fbdba9e1bbc9e8eb570a94d3758ec785162c/docs/compactrsi_mechanism_02.md)) remain **strictly on `HOLD`**. All `5` arms in `COMPACTRSI-MECHANISM-03` also remain honestly on **`HOLD`** (`admissible_frontier = []`, best `8/16` quads passing strict non-compensatory hard floors).

---

## 1. Review-Time Measurement Audit (MECHANISM-02 & MECHANISM-03)

- **Verified audit verdict:** The review-time figures reported in [COMPACTRSI-MECHANISM-02](compactrsi_mechanism_02.md) (`0.575 s` vs `0.844 s`; `1.47×` overall, `1.88×` on `S4`) were **100% modeled deterministic cost proxies — NOT measured human stopwatch/lab review times**.
  - Exact source: `preregistered_review_time_model_s` in [`experiments/compactrsi_mechanism_02/preregistration_manifest.json`](../experiments/compactrsi_mechanism_02/preregistration_manifest.json#L53-L58) (`0.25 s` verified spot-check, `0.80 s` structured escalation packet, `1.50 s` unstructured abstention, `2.50 s` error remediation), assigned deterministically in [`run_stagecraft_npu_parties.py`](../experiments/compactrsi_mechanism_02/run_stagecraft_npu_parties.py#L1058-L1067).
  - By contrast, token counts (`inference_tokens`) and NPU wall-clock latency (`wall_latency_s`) are **directly measured live on AMD XDNA2 NPU hardware**.
- **MECHANISM-03 reporting discipline:** Every review-time column below is explicitly labeled `Modeled Review (s)` (`is_measured_human_time: false`), and EvalMath MAM-02 frontiers are reported **both** under canonical composite cost `C` **and** under pure hardware-only cost `C_hw_only` (`review_time_s = 0`, `human_interventions = 0`).

---

## 2. Deterministic Provenance-Checked Witness Counter & Retrospective Isolation of MECHANISM-02 Misses

[`witness_counter.py`](../experiments/compactrsi_mechanism_03/witness_counter.py) implements a strictly scoped symbolic curator component (`curator_provenance_witness_counter_v1`) that resolves two-warden corroboration charters (`N3_corroborated_indirect`) by:
1. Extracting the charter's authorized provisional wardens (`{W1, W2}`), protocol triggers, and warden mandate depositions with exact UTF-8 character spans `[char_start, char_end]` and SHA-256 hashes (independent of codeword names, bullet order, or section order).
2. Counting **distinct** authorized wardens (`duplicate` depositions by the same warden count as `1`; unauthorized third-party witnesses are ignored) against quorum `k = 2`.
3. Passing every receipt through an independent re-slicing verifier (`verify_witness_counter_receipt`) that checks `passage[start:end] == quote` and SHA-256 equality before binding.
4. Returning `applicable = False, status = "ABSTAIN"` cleanly outside corroboration charters (`0` parsers for `N1`, `N2`, `N4`, or `S4`).

### Retrospective Isolation Audit on `COMPACTRSI-MECHANISM-02` Frozen `confirm` (`N = 24`)
*(Strictly diagnostic — NOT a confirmation claim because those 2 misses were observed prior to building the counter.)*

- **Strict scope verified:** Applicable on **`3/3` `N3_corroborated_indirect` roots**, **`0/21` false triggers** on `S1`/`S2`/`N4`/`S4`.
- **Both `MECHANISM-02` `N3` misses isolated cleanly:**
  - `mech02_confirm_S3_corroborated_or_prose_00` (`gt = VOID`): `1` authorized warden (`Sergeant Cole`, `'Gilded Canon'`) -> counter outputs **`VOID`** (fixes critic false veto `ACTIVE`).
  - `mech02_confirm_S3_corroborated_or_prose_02` (`gt = ACTIVE`): `2` distinct authorized wardens (`Sergeant Cole`, `Sergeant Knox`, `'Crown Edict'`) -> counter outputs **`ACTIVE`** (fixes both fixed & critic miss `VOID`).
- **Retrospective exactness (`N = 24`):** `counter_alone = 9/24` (`3/3` `N3` + `6/6` incidental `S4` abstain, `0/15` on `S1`/`S2`/`N4`), `fixed = 21/24`, `fixed + counter = 22/24`, `selective = 22/24`, `selective + counter = 24/24`.

---

## 3. Prospective Experiment Design: Fresh Disjoint `BLC-21` Quads (`N = 16` Quads = `64` Unseen Plays)

To test whether remaining advantage comes from **genuine multi-role coordination** or just the **symbolic witness counter**, we pre-registered [`preregistration_manifest.json`](../experiments/compactrsi_mechanism_03/preregistration_manifest.json) **before** running a single NPU pass on **`N = 16` fresh unseen `BLC-21` 4-play Quads (`64` plays)** built on `MoralityLabAI/BPD @ 805f235debc3394838014013308c94231489cecf`:
- **Disjointness & Anti-Contamination:** `0` canonical-CSP hash overlaps with `BLC-17`'s `72`-world sealed reserve (`evaluated: false`), `0` overlaps with `MECHANISM-02` (`dev` + `confirm`), fresh seed space (`31300000`), spanning all `4` regimes (`N1`, `N2`, `N3`, `N4`) × all `4` Stagecraft style banks (`elizabethan`, `comedy`, `noir`, `promptbook`). Every world is certified `UNIQUE`/`UNSAT` by `solve_stagecraft_exact` and audited zero-leakage.
- **Held-constant frozen model & budget:** `Nanbeige/Nanbeige4.2-3B` (Q4_1 NPU, `n_loops = 2`, `model_manifest_sha256: 31f83cd4...`), **`1,691.59 s`** live XDNA2 NPU wall-clock (`320` KV-cached probes, `0 MiB` GPU VRAM), per-quad budget cap `8,192` tokens (`2,048` tok/play), and **exact unchanged `MECHANISM-02` prompts, trigger `T(x)`, and critic threshold (`0.50`) — zero retuning on `BLC-21`**.
- **Five factorial arms:** `counter_alone`, `fixed_workflow`, `fixed_workflow_plus_counter` (symmetric curator-first counter binding at `0` NPU tokens on `N3`), `selective_mechanism`, and `selective_mechanism_plus_counter`.

---

## 4. Prospective `BLC-21` Quad Results (`N = 16` Independent Quad Roots, `64` Unseen Plays)

All `80/80` emitted `compactrsi.mechanism_01.v1` quad bundles pass Draft 2020-12 JSON Schema validation (`budget_matched = true`, `root_independence_passed = true`) and byte-exact deterministic CPU replay (`summary_sha256: 992dd1a7...`).

### 4.1 Aggregate `BLC-21` Quad Scorecard & Dual MAM-02 Frontiers (`N = 16` Quads)

| Arm | Play Exact (`64`) | Joint Evid. Flip+Inv (`16`) | `Orig` Flip | `Rew` Flip | `Rew` Inv. | `U` | `R_min` | Mean Tok / Quad | Measured NPU Lat (s) | Modeled Review (s)* | Canonical `C` (Modeled Rev) | Hardware-Only `C_hw` (`rev=0`) | Canonical Frontier | HW-Only Frontier | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| `counter_alone` | 16/64 (25.0%) | 4/16 (25.0%) | 25.0% | 25.0% | 100.0% | 0.2500 | 0.2500 | **0.0** | **0.000** | 2.650 | 16.325 | **0.000** | Dominated (`CERTIFIED` by `fixed+c`) | **Nondominated** | `HOLD` |
| `fixed_workflow` | 47/64 (73.4%) | 4/16 (25.0%) | 50.0% | 43.8% | 50.0% | 0.7344 | 0.2500 | 1829.1 | 53.584 | 3.328 | 17.202 | 15.225 | Dominated | Dominated | `HOLD` |
| **`fixed_workflow_plus_counter`** | **52/64 (81.3%)** | **8/16 (50.0%)** | **75.0%** | **50.0%** | 68.8% | **0.8125** | **0.5000** | **1405.6** | **40.925** | 2.625 | **13.262** | **11.637** | **Nondominated (Singleton)** | **Nondominated** | `HOLD` |
| `selective_mechanism` | 45/64 (70.3%) | 4/16 (25.0%) | 50.0% | 31.3% | 56.3% | 0.7031 | 0.2500 | 2777.1 | 105.628 | 3.566 | 31.279 | 29.184 | Dominated | Dominated | `HOLD` |
| `selective_mechanism_plus_counter` | **52/64 (81.3%)** | **8/16 (50.0%)** | **75.0%** | **50.0%** | 68.8% | **0.8125** | **0.5000** | 2116.6 | 79.752 | **2.581** | 23.658 | 22.055 | Dominated by `fixed+c` | Dominated by `fixed+c` | `HOLD` |

*\*`Modeled Review (s)` is a deterministic proxy, NOT measured human time. Under `C_hw`, `review_time_s = 0` and `human_interventions = 0`.*

### 4.2 Per-Regime Breakdown (`n = 4` Quads = `16` Plays per Regime)

| Regime | `counter_alone` Exact / Joint | `fixed` Exact / Orig / Rew / Joint | `fixed + counter` Exact / Orig / Rew / Joint | `selective` Exact / Orig / Rew / Joint | `selective + counter` Exact / Orig / Rew / Joint |
|---|---|---|---|---|---|
| **`N1_repealed_protocol`** | `0/16` / `0/4` (abstain) | **`12/16` / `4/4` / `0/4` / `0/4`** | **`12/16` / `4/4` / `0/4` / `0/4`** | `8/16` / `0/4` / `0/4` / `0/4` | `8/16` / `0/4` / `0/4` / `0/4` |
| **`N2_perjured_supersession`** | `0/16` / `0/4` (abstain) | `8/16` / `0/4` / `0/4` / `0/4` | `8/16` / `0/4` / `0/4` / `0/4` | **`12/16` / `4/4` / `0/4` / `0/4`** | **`12/16` / `4/4` / `0/4` / `0/4`** |
| **`N3_corroborated_indirect`** | **`16/16` / `4/4`** (`0` tok) | `11/16` / `0/4` / `3/4` / `0/4` | **`16/16` / `4/4` / `4/4` / `4/4`** (`0` tok) | `9/16` / `0/4` / `1/4` / `0/4` | **`16/16` / `4/4` / `4/4` / `4/4`** (`0` tok) |
| **`N4_independent_prose`** *(A + B)* | `0/16` / `0/4` (abstain) | **`16/16` / `4/4` / `4/4` / `4/4`** | **`16/16` / `4/4` / `4/4` / `4/4`** | **`16/16` / `4/4` / `4/4` / `4/4`** | **`16/16` / `4/4` / `4/4` / `4/4`** |

### 4.3 `N4_independent_prose` Author Pack A (Epistolary) vs Author Pack B (Formal Legal Brief)

- Across all `4` fresh `N4` quads (`8` Author Pack A epistolary plays + `8` Author Pack B formal legal continuity brief plays spanning `elizabethan`, `comedy`, `noir`, `promptbook`):
  - `counter_alone`: `0/8` Author A, `0/8` Author B, `0/4` joint (cleanly abstains — zero prose parsers).
  - Both `fixed (+counter)` and `selective (+counter)`: **`8/8 (100%)` Author Pack A**, **`8/8 (100%)` Author Pack B**, **`4/4 (100%)` rewrite invariance**, **`4/4 (100%)` joint flip-AND-invariance**.
- **Important scope caveat:** This measures single-clause discourse-excerpt adjudication (`EVIDENTIARY RULING ON CONTINUITY` / `Turning to cross-scene continuity`) on `4` quads (`95%` Wilson lower bound `= 0.51`), **not** full end-to-end Stage 1 CSP extraction of an entire narrative play. The broader full-CSP `N4` extraction problem remains open.

---

## 5. Symbolic Component vs Genuine Coordination Decomposition

| Pre-Registered Contrast (`N = 16` Independent Quads) | `Δ` Joint Flip+Inv (`95%` Boot CI) | `Δ` Play Exact (`95%` Boot CI) | Win / Loss / Tie (`Play`) | Exact Sign `p` | Measured Cost Delta `Δ(-C_hw)` |
|---|---:|---:|---|---:|---:|
| **Pure Symbolic Lift (`fixed+c - fixed`)** | **`+0.250` `[+0.063, +0.500]`** (`+4/4` on `N3`) | **`+0.078` `[+0.016, +0.156]`** | `4 / 0 / 12` | `0.125` | **`+3.588`** (`-23.1%` tok, `-23.6%` NPU s) |
| **Pure Symbolic Lift (`selective+c - selective`)** | **`+0.250` `[+0.063, +0.500]`** (`+4/4` on `N3`) | **`+0.109` `[+0.031, +0.219]`** | `4 / 0 / 12` | `0.125` | **`+7.129`** (`-23.8%` tok, `-24.5%` NPU s) |
| **Pure Coordination Lift (`selective+c - fixed+c`)** | **`0.000` `[0.000, 0.000]`** | **`0.000` `[-0.094, +0.078]`** | **`4 / 4 / 8`** (`+4` `N2`, `-4` `N1`) | **`1.000`** | **`-10.418 [-14.41, -5.08]`** (`+94.9%` NPU s) |
| **Hybrid vs Counter Alone (`fixed+c - counter_alone`)** | **`+0.250` `[+0.063, +0.500]`** | **`+0.563` `[+0.281, +0.828]`** | `12 / 0 / 4` | `0.0005` (`U`) | `-11.637` (`+40.9 s` NPU for `N1`/`N2`/`N4`) |

### Scientific Conclusions & Mechanism-Design Implication

1. **On fresh `BLC-21` quads, `100%` of the net joint improvement (`4/16 -> 8/16`) came from the deterministic symbolic witness counter — `0.000` net coordination lift from the current single-model selective critic.**
   - Both `fixed_workflow_plus_counter` and `selective_mechanism_plus_counter` jump from `4/16` to `8/16` joint and cut NPU latency by `-24%`, while `selective_mechanism_plus_counter` ties `fixed_workflow_plus_counter` on `U` (`0.8125`), `R_min` (`0.5000`), and joint (`8/16`) at **`1.95×` higher measured NPU latency** (`79.8 s` vs `40.9 s`).
   - Under both canonical and hardware-only MAM-02 cost definitions, `selective_mechanism_plus_counter` is strictly cost-dominated by `fixed_workflow_plus_counter` (`CANNOT_DOMINATE`).
2. **Exact root cause of the `4`-win / `4`-loss cancellation (`N2` vs `N1`):**
   - On `N2_orig` (perjured supersession), `selective`'s critic rescued **`4/4` directed flips** where `fixed` scored `0/4` (replicating `MECHANISM-02`'s `S2` rescue).
   - On `N1` (repealed protocol), however, the exact same unverified `YES`/`NO` `crit_active` probe suffered systematic `YES`-bias on revoked pacts (`p_crit = 0.50–0.76` on `7/8` `N1_sat_void` plays), **falsely vetoing `fixed`'s correct `VOID` answers (`4/4` `N1_orig` -> `0/4`)!**
   - Meanwhile, `BLC-21` meaning-preserving rewrites (`#11/#12` renumbering + swapped codewords + reversed bullet/section order) broke **both** `fixed` (`0/4` `N1_rew`, `0/4` `N2_rew`) and `selective` (`0/4` `N1_rew`, `0/4` `N2_rew`).
3. **Core mechanism-design lesson (proof-carrying veto authority):**
   - A **deterministic provenance-checked symbolic module** cleanly upgrades a lean workflow (`fixed_workflow_plus_counter` dominates unaugmented `fixed` on accuracy, robustness, and NPU latency simultaneously) while remaining strictly bounded to its verified scope (`0` false triggers).
   - Giving a **same-model unverified critic unilateral veto power** without a verifiable provenance proof causes false vetoes that cancel out its genuine rescues (`+4` `N2` wins offset by `-4` `N1` losses) at `2×` compute cost.
   - **Next disciplined step:** Restrict critic vetoes to **proof-carrying / verifier-checked provenance chains** (the exact principle that made the witness counter succeed on `N3` without false fires) rather than raw `YES`/`NO` logit overrides, and test on `N1`/`N2` rewrites + larger `N` before lifting `HOLD`.

---

## 6. Reproducible Artifacts & Verification

- Provenance-checked witness counter: [`experiments/compactrsi_mechanism_03/witness_counter.py`](../experiments/compactrsi_mechanism_03/witness_counter.py)
- Fresh disjoint `BLC-21` quad builder & manifest: [`experiments/compactrsi_mechanism_03/blc21_quad_tasks.py`](../experiments/compactrsi_mechanism_03/blc21_quad_tasks.py), [`tasks/blc21_fresh_quads_manifest.json`](../experiments/compactrsi_mechanism_03/tasks/blc21_fresh_quads_manifest.json)
- Pre-registration manifest (frozen prior to NPU run): [`experiments/compactrsi_mechanism_03/preregistration_manifest.json`](../experiments/compactrsi_mechanism_03/preregistration_manifest.json)
- Live XDNA2 NPU runner, raw `64`-play telemetry, `80` shared-schema bundles, hardware receipt & MAM-02 summary: [`run_blc21_mechanism_03.py`](../experiments/compactrsi_mechanism_03/run_blc21_mechanism_03.py), [`receipts/npu_hardware_receipt.json`](../experiments/compactrsi_mechanism_03/receipts/npu_hardware_receipt.json), [`receipts/mech03_summary.json`](../experiments/compactrsi_mechanism_03/receipts/mech03_summary.json), [`receipts/mech03_manifest.json`](../experiments/compactrsi_mechanism_03/receipts/mech03_manifest.json)
- Adversarial witness-counter & deterministic CPU replay tests: [`tests/test_compactrsi_mechanism_03_blc21.py`](../tests/test_compactrsi_mechanism_03_blc21.py)

```bash
# Deterministic CPU-only replay & full test suite (no NPU hardware needed)
PYTHONPATH=src pytest -v \
  tests/test_compactrsi_mechanism_03_blc21.py \
  tests/test_compactrsi_mechanism_02_stagecraft.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py

# Replay MAM-02 + factorial decomposition from committed frozen NPU telemetry
python experiments/compactrsi_mechanism_03/run_blc21_mechanism_03.py --replay-only
```
