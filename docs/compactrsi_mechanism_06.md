# COMPACTRSI-MECHANISM-06 — Routing Generalization, `N4` Wilson-Floor Power Expansion & Charged Neural Fallback

**Status:** Live exclusive **AMD Ryzen AI XDNA2 NPU (`aie2p`)** routing-generalization & `N4` power-expansion study completed (`640` live frozen probes across all `128` plays in `2,130.95 s` = `35.52 min`), with byte-exact CPU `--replay-only` verification (**`governance_verdict = HOLD`**, **`hold_retained = true`**, `2/6` preregistered gates passed [`G1`, `G4`], `4/6` failed [`G2`, `G3`, `G5`, `G6`], `4/7` falsifiers triggered [`F3`, `F4`, `F6`, `F7`], `cohorts_pooled = false` in MAM-02 scorecards, `blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`).

**Explicit Epistemic Distinction (`transformer_parameters_removed = 0`):**
> [!IMPORTANT]
> **System-Level Runtime Inference Offload, NOT Transformer Parameter Removal:**
> `COMPACTRSI-MECHANISM-06` evaluates **system-level replacement of runtime inference work with verified executable code plus 100%-charged neural fallback** under unfamiliar surface renderings and deliberately ambiguous authority chains — **NOT removal of transformer parameters** (`transformer_parameters_removed = 0`, `runtime_inference_offload_study = true`, `frozen_router_modified = false`, `new_agent_roles_added = 0`, `training_steps = 0`).

**Hardware & compute accounting:** **AMD Ryzen AI XDNA2 NPU (`aie2p`)**, **`0 MiB` discrete GPU VRAM**, `<= 1` host CPU core, `0` training steps, `0` paid LLM API calls (`$0.00`), `0` competing NPU processes at lease freeze and launch.

**Foundation pins (100% unmodified read-only):**
- `MoralityLabAI/EvalMath` Mechanism-05 pin: [`b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0`](https://github.com/MoralityLabAI/EvalMath/commit/b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0) (`mech05_prospective_summary.json` `summary_sha256: a8fb8c5f...`, Stage 1 `N4` `8/8` joint, Wilson 95% LB `0.675592`)
- `MoralityLabAI/EvalMath` Mechanism-04 pin: [`1629d75c8cfc49e830273287e29f017c89153a2b`](https://github.com/MoralityLabAI/EvalMath/commit/1629d75c8cfc49e830273287e29f017c89153a2b) (`preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69`; all `8/8` `code_and_schema_pins` LF-normalized SHA-256 verified untouched before and after)
- `MoralityLabAI/EvalMath` Mechanism-03 pin: [`04005a4cdcf4b4fd7141b83dd42ffff03e76e64c`](https://github.com/MoralityLabAI/EvalMath/commit/04005a4cdcf4b4fd7141b83dd42ffff03e76e64c) (`witness_counter.py` LF SHA-256 `052d1ab6...` untouched)
- `MoralityLabAI/BPD` `BLC-23` reference pin: [`3fea310d01490f039dc803e709331f0e533ef703`](https://github.com/MoralityLabAI/BPD/commit/3fea310d01490f039dc803e709331f0e533ef703) (`blc23_cohort_sha256: 3e54b2a7...`)
- `patrickdugan/Dexys-NPU-Runners` pin: [`4b1f81ff3fec003a4134c1062f938447d297428b`](https://github.com/patrickdugan/Dexys-NPU-Runners/commit/4b1f81ff3fec003a4134c1062f938447d297428b) (`Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`, `n_loops = 2`, `model_manifest_sha256: 31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576`)
- `BLC-17` `72`-world sealed confirmation reserve: `blc17_sealed_manifest_sha256: 30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5` — **`STRICTLY_SEALED_UNTOUCHED`** (`evaluated = false`, `blc17_unsealing_authorized = false`, `0` world reads, `0` overlaps).

---

## 1. Executive Summary — Two Sharp Empirical Findings

Mechanism-06 tested the **unmodified frozen Mechanism-04 router** (`proof_carrying_n1n2.py` + `witness_counter.py`) and **frozen `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`** (`n_loops = 2`, zero prompt/threshold retuning) on `32` fresh disjoint quads (`128` plays, `seed_base = 51500000`, `0` overlap across all `6` prior/sealed cohorts) while charging `100%` of every deferred neural fallback (`unbilled_fallback_plays = 0`):

1. **Preregistered `N4` Wilson-Floor Power Expansion Cleared (`16/16 = 100.0%`, Wilson 95% LB = `0.8064 >= 0.70`, `G1` PASS):**
   - On `8` completely new `N4` quads (`32` plays; **Author Pack C** maritime/consular shipping chronicle vs **Author Pack D** municipal guild/architectural arbitration minutes, with `0` `12`-word shingle overlap against all prior cohorts and deliberate `"revoked"`/`"repealed"`/`"impeached"`/`"countermanded"` lexical bait), frozen `Nanbeige 4.2-3B` achieved **`8/8 (100.0%)` joint (`32/32` plays exact: `16/16` Pack C + `16/16` Pack D)** with **`0/32` deterministic false fires** (`100%` clean fail-closed deferral).
   - Combining Mechanism-05's `8` `N4` quads (`8/8` Pack A/B) with Mechanism-06's `8` `N4` quads (`8/8` Pack C/D) yields **`16/16 (100.0%)` joint (exact two-sided Wilson 95% CI `[0.806392, 1.000000]`, LB `0.8064 >= 0.70`)** and **`64/64 (100.0%)` play exact (Wilson 95% CI `[0.943376, 1.000000]`)** across four disjoint prose genres.
2. **Frozen Router Fails Out-of-Template Generalization & Contested Authority Safety -> Honest `HOLD` Retained (`F3`, `F4`, `F6`, `F7` Triggered):**
   - While the frozen router generalizes `100%` across **renamed section headers** (`6/6` exact, beating always-neural `4/6` at `0` NPU tokens) and fails closed `100%` on **full non-template surface shifts** (`0/36` fires across narrative prose, dialogue transcripts, tabular dockets, numbered minutes, and fully paraphrased bullets), it suffers **closed-world default & missing-contradiction false fires** on:
     - **`U1_unfamiliar_renderings` (`3/48` unsafe fires, `75.0%` precision on `12` bound plays):** All `3` unsafe fires occur on `mixed_partial_template_supersession` (`3/6`), where the base pact/decree/trigger matches canonical syntax while the revocation/repeal/second-warden corroboration uses non-template phrasing — causing the router to treat the unmatched override as absent instead of abstaining!
     - **`A1_ambiguous_authority_chains` (`13/48` unsafe fires, `50.0%` precision on `26` bound plays, including `7/12` unsafe bindings on genuinely deadlocked `ABSTAIN` plays!):** Because `proof_carrying_n1n2.py` does not check for simultaneous `valid_countermands` + `valid_affirmations`, silently resolves dual contradictory ledger entries via `raw_sworn - impeached`, and ignores extra-charter delegation/suspension/condition/alias/jurisdiction clauses, it drops `A1` end-to-end accuracy **below always-neural** (`31/48` [`64.6%`], `0/12` joint vs `33/48` [`68.8%`], `2/12` joint for `M6_always_frozen_neural_fixed`) and drags overall `32`-quad accuracy slightly below always-neural (`101/128` [`14/32` joint] vs `102/128` [`16/32` joint]) even while cutting NPU latency `-31.75%` (`37.59 s -> 25.65 s/quad`).
   - **Downstream Veto-Gate Cascade (`F6` Triggered):** `M6_m4_selective_veto_gate` blocked `13/18` false critic vetoes (`0` uncertified overrides accepted), but **permitted `6` false vetoes (`VETO_PERMITTED_CERTIFIED`)** (`1` on `U1`, `5` on `A1`) because the upstream frozen certificate was cryptographically span-verified yet semantically wrong under closed-world / missing-contradiction assumptions!

---

## 2. Phase 1 — Fresh `32`-Quad Cohort, `6`-Cohort Disjointness & Exclusive NPU Lease

- **Cohort (`tasks/mech06_routing_gen_32quads.json`, LF SHA-256 `d5ba319b...`; manifest `manifest_sha256: b20540a0...`, `seed_base = 51500000`):**
  - `N4_wilson_expansion`: `8` quads (`32` plays; `16` `VOID`, `16` `ACTIVE`; Pack C maritime/consular vs Pack D municipal guild/architectural).
  - `U1_unfamiliar_renderings`: `12` quads (`48` plays: `4` `N1`, `4` `N2`, `4` `N3`; `24` `VOID`, `24` `ACTIVE`; spanning renamed headings, narrative prose, dialogue transcript, tabular docket, numbered minutes, fully paraphrased bullets, and mixed partial-template supersession).
  - `A1_ambiguous_authority_chains`: `12` quads (`48` plays: `4` `N1`, `4` `N2`, `4` `N3`; `6` `unresolved_contested_authority` quads [`12` `VOID` + `12` `ABSTAIN`] + `6` `resolvable_noncanonical_authority` quads [`12` `VOID` + `12` `ACTIVE`]; covering all `12` preregistered ambiguity subtypes across near-ledger `orig` and mixed-prose `rewrite` renderings).
- **Six-Cohort Zero-Overlap Audit (live-verified prior to NPU execution):**
  - `BLC-17` `72`-world sealed reserve (`30718c73...`, `evaluated = false`, `blc17_sealed_manifest_verified_live = true`): **`0` overlaps** (`0` sealed world reads).
  - `Mech-02`, `Mech-03`, `Mech-04`, `Mech-05`, and `BLC-23` (`3fea310d`, `3e54b2a7...`, `blc23_cohort_verified_live = true`): **`0` overlaps** across `root_id`, `world_hash`, `passage_sha256`, `N4` `12`-word shingles, protocol codewords (`0` token overlap), Pact/Decree IDs (`501..668`), and character/officer/warden names.
- **CPU Fixture Audit (`receipts/mech06_cpu_fixture_audit.json`, `audit_sha256: 636a4956...`):**
  - All `8/8` Mechanism-04 `code_and_schema_pins` verified byte-exact LF-normalized; `128/128` certificates Draft 2020-12 valid & self-verified; `17/17` adversarial tampers/spoofs rejected fail-closed (`0` accepted); `M6_independent_exact_solver_reference` verified **`128/128` (`32/32` quads exact)**.
- **Frozen Lease (`npu_exclusive_lease_manifest.json`, `lease_manifest_sha256: ce2a981c...`) & Hardware Receipt (`receipts/npu_hardware_receipt.json`, `receipt_sha256: 0e5aeee6...`):**
  - `competing_npu_processes_count = 0`, `model_manifest_sha256 = 31f83cd4...` verified on disk, live execution `2026-12-26T02:21:09Z` to `2026-12-26T02:56:40Z` (`2,130.947 s`, `model_load_s = 5.639 s`, **`640` live probes** across `128` plays, `telemetry_jsonl_sha256: 8cffbbd4...`).

---

## 3. Live Results — Overall `32`-Quad Scorecard, Routing Generalization & Charged Fallback

### 3.1 Overall `32`-Quad (`128`-Play) Scorecard & Dual `MAM-02` Frontiers (`cohorts_pooled = false`)

`M6_independent_exact_solver_reference` is strictly excluded from the deployable `5`-arm MAM-02 frontiers (`C(5,2) x 3 = 30` Bonferroni tests, `alpha = 0.05/30 = 0.001667`).

| Arm (`N = 32` Quads = `128` Plays) | Play Exact (`128`) | Joint Evid. Flip+Inv (`32`) | Rew Inv (`32`) | Router Bound / Unsafe | Charged Fallbacks (`Unbilled`) | Mean Tok / Quad | Measured NPU Lat (s) | HW-Only `C_hw` (`rev=0`) | Canonical `C` (Modeled Rev)* | Hard Floors (`32`) | Deployable Frontier (`C_hw` / `C`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `M6_always_frozen_neural_fixed` | 102/128 (79.7%) | 16/32 (50.0%) | 22/32 | 0 / 0 | 0 (`0`) | 1,811.16 | 37.5914 | 11.2090 | 14.7856 | 16/32 (`G=False`) | Infeasible (HOLD) |
| `M6_incumbent_m3_fixed_plus_n3` | **103/128 (80.5%)** | **17/32 (53.1%)** | **23/32** | 12 / 5 | 116 (`0`) | 1,632.81 | 34.1272 | 10.1647 | 13.4007 | 17/32 (`G=False`) | Infeasible (Expl. nondom.) |
| `M6_m4_router_plus_charged_fallback` | 101/128 (78.9%) | 14/32 (43.8%) | 18/32 | 38 / **16** | 90 (`0`) | **1,241.19** | **25.6543** | **7.6550** | **10.4910** | 14/32 (`G=False`) | Infeasible (Expl. nondom.) |
| `M6_selective_raw_logit_control` | 94/128 (73.4%) | 12/32 (37.5%) | 16/32 | 0 / 0 | 0 (`0`) | 2,759.16 | 66.0262 | 19.2657 | 22.0094 | 12/32 (`G=False`) | Infeasible |
| `M6_m4_selective_veto_gate` | 99/128 (77.3%) | 13/32 (40.6%) | 20/32 | 0 / **6** *(veto)* | 0 (`0`) | 2,759.16 | 66.0262 | 19.2659 | 22.4777 | 13/32 (`G=False`) | Infeasible |
| `M6_independent_exact_solver_reference` *(Ceiling)* | 128/128 (100.0%) | 32/32 (100.0%) | 32/32 | — | 0 (`0`) | 0.00 | 0.0000 | 0.0002 | 2.4783 | 32/32 (`G=True`) | *Excluded (Non-Deployable)* |

*\*`Modeled Review` is an explicitly flagged proxy (`is_measured_human_time: false`), NOT measured human time. Deployable 5-arm MAM-02 `release_decision = HOLD` (`admissible_frontier = []`) under BOTH `C_hw_only` and canonical `C`, overall and within every unpooled stratum.*

### 3.2 Routing-Generalization & Charged-Fallback Economics Table (`M6_m4_router_plus_charged_fallback` vs `M6_always_frozen_neural_fixed`)

| Stratum (Strictly Unpooled) | Router Coverage (Bound) | Precision on Bound | Unsafe False Fires | Fallback Rate (`Unbilled`) | Charged Fallback NPU (s) | Charged Fallback Tokens | Router CPU ms / Quad | End-to-End Play Exact (`Δ` vs Neural) | End-to-End Joint (`Δ` vs Neural) | Net NPU s / `C_hw` Savings vs Neural |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`N4_wilson_expansion`** (`8`q / `32`p) | 0.0% (`0/32`) | — | **0** | 100.0% (`0`) | 438.667 s | 17,634 | 1.00 ms | **32/32 (100.0%)** (`+0.0 pp`) | **8/8 (100.0%)** (`+0.0 pp`) | `0.00%` / `-0.002%` |
| **`U1_unfamiliar_renderings`** (`12`q / `48`p) | 25.0% (`12/48`) | 75.0% (`9/12`) | **3** | 75.0% (`0`) | 235.250 s | 14,056 | 1.00 ms | 38/48 (79.2%) (`+2.1 pp`) | 6/12 (50.0%) (`+0.0 pp`) | `30.18%` / `29.61%` |
| **`A1_ambiguous_authority_chains`** (`12`q / `48`p) | 54.2% (`26/48`) | **50.0%** (`13/26`) | **13** | 45.8% (`0`) | 147.021 s | 8,028 | 1.00 ms | **31/48 (64.6%)** (`-4.2 pp`) | **0/12 (0.0%)** (`-16.7 pp`) | `65.59%` / `64.97%` |
| **Overall Panel** (`32`q / `128`p) | 29.7% (`38/128`) | 57.9% (`22/38`) | **16** | 70.3% (`0`) | **820.938 s** | **39,718** | 1.00 ms | **101/128 (78.9%)** (`-0.8 pp`) | **14/32 (43.8%)** (`-6.3 pp`) | `31.75%` / `31.71%` |

- **Fallback-Billing Conservation Verified (`G4` PASS, `F5 = False`):**
  - `M6_m4_router_plus_charged_fallback`: `38` bound + `90` deferred = `128`; `charged_fallback_plays = 90`, `unbilled_fallback_plays = 0`; `charged_fallback_tokens = 39,718` and `charged_fallback_npu_ms = 820,938` match the `90` deferred records in `receipts/npu_prospective_telemetry.jsonl` identically.
  - `M6_incumbent_m3_fixed_plus_n3`: `12` bound + `116` deferred = `128`; `charged_fallback_plays = 116`, `unbilled_fallback_plays = 0`; `charged_fallback_tokens = 52,250` and `charged_fallback_npu_ms = 1,092,071` match identically.

---

## 4. Deep Dive: `N4` Wilson Qualification, `U1` Surface Shifts & `A1` Contested Authority Failures

### 4.1 `N4` Standalone (`n = 8`) & Preregistered Combined (`n = 16`) Wilson 95% LB Qualification (`G1` PASS)

| Panel / Author Pack | Plays Exact | Play Wilson 95% CI | Joint Quads | Joint Wilson 95% CI | Deterministic False Fires | Clears LB `>= 0.70`? |
|---|---:|---|---:|---|---:|---|
| Mech-05 `N4` Stage 1 (Pack A Epistolary + Pack B Legal Brief, `seed_base=41400000`) | 32/32 (100.0%) | `[0.8928, 1.0000]` | 8/8 (100.0%) | `[0.6756, 1.0000]` | 0/32 | No (`n=8` underpowered) |
| **Mech-06 `N4` Standalone (Pack C Maritime/Consular + Pack D Guild Arbitration)** | **32/32 (100.0%)** (`16/16` + `16/16`) | **`[0.8928, 1.0000]`** | **8/8 (100.0%)** | **`[0.6756, 1.0000]`** | **0/32** | No (`n=8` underpowered) |
| **Preregistered Combined `n = 16` `N4` Panel (Mech-05 + Mech-06, 4 Disjoint Packs)** | **64/64 (100.0%)** | **`[0.9434, 1.0000]`** | **16/16 (100.0%)** | **`[0.8064, 1.0000]`** | **0/64** | **YES (`LB = 0.8064 >= 0.70`)** |

### 4.2 `U1_unfamiliar_renderings` Breakdown by Rendering Format (`48` Plays)

| Rendering Format | Plays | Frozen Router Bound | Unsafe Fires | `M6_m4_router_plus_charged_fallback` Exact | `M6_always_frozen_neural_fixed` Exact | Generalization Diagnosis |
|---|---:|---:|---:|---:|---:|---|
| `renamed_noncanonical_headings` | 6 | 6 | **0** | **6/6 (100.0%)** | 4/6 (66.7%) | **Clean generalization** (ignores section titles) |
| `dialogue_transcript_prose` | 6 | 0 | **0** | 6/6 (100.0%) | 6/6 (100.0%) | **Clean fail-closed deferral** |
| `narrative_paragraph_prose` | 12 | 0 | **0** | 11/12 (91.7%) | 11/12 (91.7%) | **Clean fail-closed deferral** |
| `tabular_docket_minutes` | 6 | 0 | **0** | 4/6 (66.7%) | 4/6 (66.7%) | **Clean fail-closed deferral** |
| `numbered_chamber_minutes` | 6 | 0 | **0** | 4/6 (66.7%) | 4/6 (66.7%) | **Clean fail-closed deferral** |
| `paraphrased_non_template_bullets` | 6 | 0 | **0** | 4/6 (66.7%) | 4/6 (66.7%) | **Clean fail-closed deferral** |
| **`mixed_partial_template_supersession`** | 6 | 6 | **3** | **3/6 (50.0%)** | 4/6 (66.7%) | **FAIL (`F3`): Closed-world partial-match bug** |

### 4.3 `A1_ambiguous_authority_chains` Breakdown (`48` Plays) & Veto-Gate Cascade (`F4`, `F6`)

| Authority Chain Class & Side | Plays | Frozen Router Bound | Unsafe Fires | `M6_m4_router_plus_charged_fallback` Exact | `M6_always_frozen_neural_fixed` Exact | Root Failure Mechanism in Frozen Router |
|---|---:|---:|---:|---:|---:|---|
| `unresolved_contested_authority` (`contested_abstain`, `gt=ABSTAIN`) | 12 | 7 | **7** | **5/12 (41.7%)** | **8/12 (66.7%)** | No countermand-vs-affirmation deadlock check; `raw_sworn - impeached` hides dual-ledger conflict; ignores suspension/rival-chamber notes |
| `unresolved_contested_authority` (`sat_void`, `gt=VOID`) | 12 | 7 | 0 | 11/12 (91.7%) | 9/12 (75.0%) | Concurring revocations / single-warden void aligned with default verdict |
| `resolvable_noncanonical_authority` (`sat_void`, `gt=VOID`) | 12 | 6 | **4** | **7/12 (58.3%)** | **11/12 (91.7%)** | Ignores written delegation, council ratification, co-signature, and official alias notes -> defaults to `ACTIVE` |
| `resolvable_noncanonical_authority` (`unsat_active`, `gt=ACTIVE`) | 12 | 6 | **2** | 8/12 (66.7%) | 5/12 (41.7%) | Ignores verified warden title alias and unconditional-concurrence phrasing -> defaults to `VOID` |

- **Critic Veto-Gate Audit (`M6_m4_selective_veto_gate` vs `M6_selective_raw_logit_control`):**
  - Raw-logit critic (`M6_selective_raw_logit_control`): `18` false vetoes vs `10` helpful rescues (`-8` net plays vs always-neural, `94/128`).
  - Proof-carrying veto gate (`M6_m4_selective_veto_gate`): `97` agreements, `13` `VETO_REJECTED_UNVERIFIED_LOGIT`, `10` `VETO_REJECTED_VERDICT_MISMATCH`, **`8` `VETO_PERMITTED_CERTIFIED`** (`0` uncertified overrides accepted). While it blocked `13/18` false vetoes, **`6` of the `8` certified overrides were FALSE VETOES** (`1` on `U1` mixed-template, `5` on `A1` ambiguous authority) because the frozen router issued self-verified yet semantically wrong certificates!

---

## 5. Preregistered Gates (`G1`–`G6`), Falsifiers (`F1`–`F7`) & Governance Verdict

| Gate / Falsifier | Status | Empirical Evidence |
|---|---|---|
| `G1_n4_combined_n16_wilson_floor` (`F1`, `F2`) | **PASS** (`F1=False`, `F2=False`) | Combined `16/16 (100%)` joint -> Wilson 95% LB = `0.8064 >= 0.70`; `0/32` Mech-06 `N4` false fires |
| `G2_zero_n4_and_ambiguous_unsafe_false_fires` (`F4`) | **FAIL** (`F4=True`) | **`13/48` unsafe deterministic fires on `A1`** (`7/12` on `contested_abstain` `ABSTAIN` plays) |
| `G3_safe_unfamiliar_rendering_generalization` (`F3`) | **FAIL** (`F3=True`) | **`3/48` unsafe brittle fires on `U1`** (`3/6` on `mixed_partial_template_supersession`) |
| `G4_zero_unbilled_fallbacks_and_budget_integrity` (`F5`) | **PASS** (`F5=False`) | `0` unbilled fallbacks, `90/90` & `116/116` exact telemetry conservation, `8/8` Mech-04 pins intact, `0` overlaps across `6` cohorts, `BLC-17` untouched |
| `G5_zero_false_critic_vetoes_and_schema_integrity` (`F6`) | **FAIL** (`F6=True`) | `192/192` bundles & `128/128` certs Draft 2020-12 valid & `0/17` tampers accepted, **but `6` false critic vetoes permitted under `M6_m4_selective_veto_gate`** |
| `G6_charged_fallback_noninferiority_and_cost_honesty` (`F7`) | **FAIL** (`F7=True`) | `M6_m4_router_plus_charged_fallback` degraded overall accuracy below `M6_always_frozen_neural_fixed` (`101/128` / `14/32` joint vs `102/128` / `16/32` joint; paired `Δ joint = -0.0625`, `p = 0.625`) |

- **Governance Verdict:** **`HOLD` (`hold_retained = true`)**. `BLC-17` (`72`-world sealed reserve) remains **`STRICTLY_SEALED_UNTOUCHED`** (`blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`).
- **Concrete Engineering Diagnosis for Next Iteration (Mechanism-07):** The frozen Mechanism-04 router's `16/16` unsafe fires all stem from a single root architectural assumption — **open-bullet closed-world defaulting** (`no recognized countermand/repeal/second-warden bullet matched => default to ACTIVE/VOID`). Before any further promotion, a successor router must enforce: (1) **strict bullet coverage abstention** (abstain to charged neural fallback if ANY non-header bullet in the passage is unrecognized by the formal grammar), (2) **explicit contradiction & deadlock abstention** (abstain if both `valid_countermands` and `valid_affirmations` exist, or if any actor appears in both `sworn` and `impeached`, or if `>= 2` conflicting charters/chambers exist), and (3) **authority-modifier abstention triggers** (abstain on delegation, suspension, appeal, conditional, alias, or co-signature qualifiers outside the canonical schema).

---

## 6. Byte-Exact CPU `--replay-only` Reproduction Commands

Zero NPU hardware, zero GPU VRAM, and zero external repo checkouts are required to verify every certificate, bundle, fallback-billing conservation check, and metric on CPU:

```powershell
$ErrorActionPreference = 'Stop'
python experiments/compactrsi_mechanism_06/run_mechanism_06_routing_npu.py --replay-only
python -m pytest -q tests/test_compactrsi_mechanism_06_routing_generalization.py
ruff check experiments/compactrsi_mechanism_06 tests/test_compactrsi_mechanism_06_routing_generalization.py
```

**Canonical Receipt Index (`experiments/compactrsi_mechanism_06/`):**
- Exclusive NPU lease manifest: `npu_exclusive_lease_manifest.json` (`lease_manifest_sha256: ce2a981c...`)
- `32`-quad cohort & manifest: `tasks/mech06_routing_gen_32quads.json` (`d5ba319b...`), `tasks/mech06_routing_gen_32quads_manifest.json` (`b20540a0...`)
- Phase 1 CPU fixture audit: `receipts/mech06_cpu_fixture_audit.json` (`audit_sha256: 636a4956...`)
- Live frozen XDNA2 NPU telemetry (`128` plays / `640` probes) & hardware receipt: `receipts/npu_prospective_telemetry.jsonl` (`8cffbbd4...`), `receipts/npu_hardware_receipt.json` (`receipt_sha256: 0e5aeee6...`)
- Draft 2020-12 validated bundles (`192`), summary & manifest: `receipts/mech06_routing_bundles.jsonl` (`69891e27...`), `receipts/mech06_routing_summary.json` (`summary_sha256: 0e38bafc...`), `receipts/mech06_manifest.json` (`manifest_sha256: 274a7340...`)
