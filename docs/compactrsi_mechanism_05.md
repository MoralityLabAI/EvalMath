# COMPACTRSI-MECHANISM-05 — Prospective Grounding Replication on Frozen AMD XDNA2 NPU

**Status:** Live prospective Stage 1 replication completed on exclusive AMD Ryzen AI XDNA2 NPU (`aie2p`, `480` live probes across `96` non-`N3` plays in `1,737.28 s` = `28.95 min`), with full byte-exact CPU `--replay-only` verification (`governance_verdict = STAGE1_PROSPECTIVE_CLEARED_PENDING_HUMAN_PI_REVIEW`, **`0/7` falsifiers `F1`–`F7` triggered**, `blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`, `cohorts_pooled = false`).
**Hardware & compute accounting:** **AMD Ryzen AI XDNA2 NPU (`aie2p`)**, **`0 MiB` discrete GPU VRAM**, `<= 1` host CPU core, `0` training steps, `0` paid LLM API calls (`$0.00`), `0` competing NPU processes at lease acquisition and launch.
**Foundation pins (100% unmodified read-only):**
- `MoralityLabAI/EvalMath` Mechanism-04 green-CI pin: [`1629d75c8cfc49e830273287e29f017c89153a2b`](https://github.com/MoralityLabAI/EvalMath/commit/1629d75c8cfc49e830273287e29f017c89153a2b) (`preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69`; all `8/8` `code_and_schema_pins` LF-normalized SHA-256 verified untouched)
- `MoralityLabAI/EvalMath` Mechanism-03 pin: [`04005a4cdcf4b4fd7141b83dd42ffff03e76e64c`](https://github.com/MoralityLabAI/EvalMath/commit/04005a4cdcf4b4fd7141b83dd42ffff03e76e64c) (`witness_counter.py` LF SHA-256 `052d1ab6...` untouched)
- `MoralityLabAI/BPD` `BLC-23` reference pin: [`3fea310d01490f039dc803e709331f0e533ef703`](https://github.com/MoralityLabAI/BPD/commit/3fea310d01490f039dc803e709331f0e533ef703) (PR `#443`, `blc23_preregistration_sha256: 2d3c4923...`, `blc23_cohort_sha256: 3e54b2a7...`)
- `patrickdugan/Dexys-NPU-Runners` pin: [`4b1f81ff3fec003a4134c1062f938447d297428b`](https://github.com/patrickdugan/Dexys-NPU-Runners/commit/4b1f81ff3fec003a4134c1062f938447d297428b) (`Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`, `n_loops = 2`, `model_manifest_sha256: 31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576`)
- `BLC-17` `72`-world sealed confirmation reserve: `blc17_sealed_manifest_sha256: 30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5` — **`STRICTLY_SEALED_UNTOUCHED`** (`evaluated = false`, `0` world reads, `0` overlaps).

> [!IMPORTANT]
> **Unpooled Prospective Discipline & Two Honest Caveats Flagged for Human PI Review:**
> 1. **Zero Cross-Cohort Pooling (`cohorts_pooled = false`):** All metrics below come strictly from the `32` fresh prospective quads (`128` unseen plays, `seed_base = 41400000`) with `0` overlap against `BLC-17` (`72`-world sealed reserve), `Mechanism-02`, `Mechanism-03`, `Mechanism-04`, and `BLC-23` (`20` quads / `80` passages). Zero prompts, thresholds (`tau_conflict = 0.70`, `tau_deadlock = 0.75`, `tau_inv_margin = 0.40`, `tau_critic_active = 0.50`), or parsers were retuned.
> 2. **All `7/7` Hard Falsifiers (`F1`–`F7`) Cleared, With Two Explicit Caveats Retained Honestly:**
>    - **`H2` Secondary Latency-Reduction Threshold (`62.70% < 65.0%`, `H2.supported = false`):** `M4_fixed_plus_proof_carrying_n1n2_n3` hits `128/128 (100%)`, `32/32` hard floors (`G_admissible = true`), `0` NPU tokens on `N1`/`N2`/`N3`, and **`CERTIFIED_DOMINATES` `M3_incumbent_fixed_plus_n3` on BOTH `C_hw_only` and canonical `C`**. However, because `M3_incumbent_fixed_plus_n3` already spends `0` NPU tokens on `N3` and `N4` free-prose passages are ~20% longer than `N1`/`N2` (`2,131` vs `1,876`/`1,778` tok/quad), eliminating `100%` of `N1`/`N2` NPU calls reduces NPU wall-time by **`62.70%`** (`30.2645 s -> 11.2881 s/quad`; `-63.16%` tokens), just `2.30 pp` short of Mechanism-04's preregistered `65.0%` secondary `H2` threshold (`~75%` expected, which treated `N3` as NPU-active). We report `H2.supported = false` verbatim without moving the threshold.
>    - **`H3` Stage 1 `n = 8` Wilson 95% Lower Bound (`0.6756 < 0.70`) & `BLC-17` Sealed Status:** On `N4`, frozen `Nanbeige 4.2-3B` achieves **`8/8 (100%)`** joint (`32/32` plays; `16/16` Author Pack A epistolary + `16/16` Author Pack B formal legal brief) with **`0/32`** deterministic false fires, clearing Stage 1 (`8/8`). As noted in Mechanism-04's preregistration, `8/8` at `n = 8` yields exact Wilson 95% LB = **`0.675592 < 0.70`** (requiring optional `n = 16` `N4` expansion at `>= 15/16` to certify Wilson 95% LB `>= 0.70` directly). `BLC-17` (`72` worlds) remains **`STRICTLY_SEALED_UNTOUCHED`** pending separate explicit human PI sign-off.

---

## 1. Phase 1 — Pre-Execution Prospective Cohort, CPU Fixture Audit & Exclusive NPU Lease

Prior to executing a single live NPU forward pass, all `32` fresh prospective quads (`128` plays, `seed_base = 41400000`) were materialized, audited against all five prior/sealed cohorts, verified by the independent exact symbolic CSP solver reference, and locked behind an exclusive XDNA2 NPU lease manifest:

- **Prospective Cohort (`tasks/mech05_prospective_32quads.json`, `1,492,659 B`, LF SHA-256 `5f1a8956...`; manifest `manifest_sha256: ad3b24c8...`):**
  - `8` `N1_repealed_protocol` quads (`32` plays; `2` per style: `elizabethan`, `comedy`, `noir`, `promptbook`; unseen Pact IDs `201..256`, unseen two-word codewords, reversed bullets, permuted/reversed sections, whitespace drift).
  - `8` `N2_perjured_supersession` quads (`32` plays; `2` per style; unseen Decree IDs `301..356`, fresh Sworn/Perjurer pairs, all `4` canonical symmetric-pair decree templates including symmetric reversal Form 2, swapped `Witness Authority Ledger` order).
  - `8` `N3_corroborated_indirect` quads (`32` plays; `2` per style; fresh Provisional Warden pairs, swapped codewords, reversed bullets, permuted section orders, anti-shortcut decoy alternation).
  - `8` `N4_independent_prose` quads (`32` plays; `2` per style; fresh `Author_Pack_A_epistolary` vs `Author_Pack_B_formal_legal_brief`, zero structured headers, intentional `"revoked"`/`"repealed"`/`"impeached"`/`"countermanded"` lexical bait).
- **Five-Cohort Zero-Overlap Disjointness Audit (live-verified prior to NPU execution):**
  - `BLC-17` `72`-world sealed reserve (`30718c73...`, `evaluated = false`, `blc17_sealed_manifest_verified_live = true`): **`0` overlaps** (`0` sealed world reads).
  - `Mechanism-02` (`dev`+`confirm`), `Mechanism-03` (`31300000`, `16` quads), `Mechanism-04` (`40400000`, `28` quads), and `BLC-23` (`3fea310d`, `20` quads / `80` passages, `3e54b2a7...`, `blc23_cohort_verified_live = true`): **`0` overlaps** across `root_id`, `world_hash`, `passage_sha256`, `N4` `12`-word shingles, protocol codewords (`64` unique, `0` token overlap), Pact/Decree IDs (`64` unique), and character/officer/warden names (`64` unique).
- **CPU Fixture Audit (`receipts/mech05_cpu_fixture_audit.json`, `audit_sha256: 18c75367...`):**
  - All `8/8` Mechanism-04 `code_and_schema_pins` byte-exact LF-normalized SHA-256 verified.
  - `proof_carrying_n1n2.py` + Draft 2020-12 `proof_carrying_grounding.v1.schema.json`: **`96/96`** structured `N1`/`N2`/`N3` certificates independently verified with `96/96` required verbatim anchors inside `evidence_spans`; **`32/32`** `N4` plays cleanly deferred (`0/32` false fires); **`17/17`** adversarial tamper/spoof/malformed-schema attacks rejected fail-closed (`0` accepted).
  - Read-only Mechanism-03 `witness_counter.py`: **`32/32`** `N3` plays verified exact; **`0/96`** false fires on `N1`/`N2`/`N4`.
  - Independent canonical-CSP exact solver ceiling (`exact_solver_reference.py`, `M5_independent_exact_solver_reference`, non-deployable): **`128/128`** plays (`32/32` joint), `100%` independently cross-verified (`mean = 80.24 ms/quad`, `median = 37.34 ms/quad` under concurrent host load; deterministic replay upper bound `0.20 ms/play = 0.80 ms/quad`).
- **Frozen Exclusive NPU Lease (`npu_exclusive_lease_manifest.json`, `lease_manifest_sha256: 62cb1916...`) & Hardware Receipt (`receipts/npu_hardware_receipt.json`, `receipt_sha256: 521a895e...`):**
  - Pre-acquisition exclusivity confirmed `0` competing `flm`/`npu_deli`/`xdna` processes (`exclusive_npu_available = true`, `competing_npu_processes_at_launch = 0`) and on-disk Nanbeige `manifest.json` SHA-256 `31f83cd4...` verified before launch.
  - Live execution window: `2026-12-25T16:29:06Z` to `2026-12-25T16:58:03Z` (`total_elapsed_s = 1,737.28 s`, `model_load_s = 9.183 s`, **`480` live probes** across `96` non-`N3` plays, `0 MiB` discrete GPU VRAM, `telemetry_jsonl_sha256: 5a56c463...`).

---

## 2. Live Prospective Results — Overall & Per-Regime Scorecards (`N = 32` Quads = `128` Plays)

### 2.1 Overall `32`-Quad (`128`-Play) Scorecard & Dual EvalMath `MAM-02` 3D Frontiers

`M5_independent_exact_solver_reference` is strictly excluded from the primary deployable `4`-arm MAM-02 frontiers (`6` unordered pairs × `3` axes = `18` Bonferroni tests, `alpha_bonferroni = 0.05/18 = 0.002778`) and reported separately as a non-deployable canonical-spec ceiling.

| Arm (`N = 32` Unseen Prospective Quads = `128` Plays) | Play Exact (`128`) | Joint Evid. Flip+Inv (`32`) | Rew Inv (`32`) | `U` | `R_min` | Mean Tok / Quad | Measured NPU Lat (s) | Total Lat (s) | Modeled Review (s)* | HW-Only `C_hw` (`rev=0`) | Canonical `C` (Modeled Rev) | Hard Floors (`32`) | Deployable Frontier (`C_hw` / `C`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `M3_incumbent_fixed_plus_n3` | 106/128 (82.8%) | 20/32 (62.5%) | 26/32 (81.3%) | 0.8281 | 0.6133 | 1,446.25 | 30.2645 | 30.2649 | 2.4844 | 9.0125 | 10.5672 | 20/32 (`G=False`) | Infeasible / Infeasible |
| `M3_selective_raw_logit_critic` | 98/128 (76.6%) | 12/32 (37.5%) | 18/32 (56.3%) | 0.7656 | 0.3750 | 2,157.25 | 53.6520 | 53.6524 | 3.1094 | 15.5703 | 17.1250 | 12/32 (`G=False`) | Infeasible / Infeasible |
| **`M4_fixed_plus_proof_carrying_n1n2_n3`** | **128/128 (100.0%)** | **32/32 (100.0%)** | **32/32 (100.0%)** | **1.0000** | **0.9883** | **532.75** | **11.2881** | **11.2891** | **1.0000** | **3.3550** | **3.8550** | **32/32 (`G=True`)** | **Admissible Singleton / Admissible Singleton** |
| `M4_selective_proof_carrying_veto_only` | 116/128 (90.6%) | 25/32 (78.1%) | 28/32 (87.5%) | 0.9063 | 0.7656 | 2,157.25 | 53.6520 | 53.6531 | 1.8438 | 15.5705 | 16.4924 | 25/32 (`G=False`) | Infeasible / Infeasible |
| `M5_independent_exact_solver_reference` *(non-deployable ceiling)* | 128/128 (100.0%) | 32/32 (100.0%) | 32/32 (100.0%) | 1.0000 | 1.0000 | 0.00 | 0.0000 | 0.0008 | 1.0000 | 0.0002 | 0.5002 | 32/32 (`G=True`) | *Excluded (Non-Deployable Ceiling)* |

*\*`Modeled Review (s)` is an explicitly labeled deterministic proxy (`is_measured_human_time: false`: `0.25 s` clean spot-check, `0.80 s` structured abstention, `1.50 s` unstructured abstention, `2.50 s` error remediation), NOT measured human time. Total latency includes fixed deterministic CPU upper bounds (`0.40–1.15 ms/quad`). Note `M4_fixed_plus_proof_carrying_n1n2_n3` has `R_min = 0.9883` (`order_invariance = 0.9883`) because 3 of 32 `N4` plays differed on the unused `inv_ba` order-swap probe while `inv_ab` was `32/32` exact.*

### 2.2 Per-Regime Breakdown (`8` Quads = `32` Plays per Regime)

| Regime (`8` Quads / `32` Plays Each) | `M3_incumbent` Exact / Joint (`orig`, `rew`) | `M3_selective` Exact / Joint (`orig`, `rew`) | **`M4_fixed_pc`** Exact / Joint (NPU Tok / Lat) | `M4_veto_only` Exact / Joint (`orig`, `rew`) | `M5_exact_ref` *(Ceiling)* |
|---|---|---|---|---|---|
| **`N1_repealed_protocol`** | 28/32 / 4/8 (`8/8`, `4/8`) | 24/32 / 3/8 (`4/8`, `4/8`) | **32/32 / 8/8** (`0` tok, `0.000 s`) | **32/32 / 8/8** (`8/8`, `8/8`) | 32/32 / 8/8 |
| **`N2_perjured_supersession`** | 14/32 / 0/8 (`0/8`, `0/8`) | 17/32 / 0/8 (`3/8`, `0/8`) | **32/32 / 8/8** (`0` tok, `0.000 s`) | 20/32 / 1/8 (`4/8`, `1/8`) | 32/32 / 8/8 |
| **`N3_corroborated_indirect`** | 32/32 / 8/8 (`0` tok) | 32/32 / 8/8 (`0` tok) | **32/32 / 8/8** (`0` tok, `0.000 s`) | 32/32 / 8/8 (`0` tok) | 32/32 / 8/8 |
| **`N4_independent_prose`** | 32/32 / 8/8 (`8/8`, `8/8`) | 25/32 / **1/8** (`8/8`, **`1/8`**) | **32/32 / 8/8** (`2,131` tok, `45.153 s`) | **32/32 / 8/8** (`8/8`, `8/8`) | 32/32 / 8/8 |

- **`N4` Cross-Author Free-Prose Breakdown (`0/32` deterministic false fires, `32/32` clean deferrals):**
  - `M3_incumbent`, `M4_fixed_pc`, and `M4_veto_only` all achieve **`16/16 (100%)`** (`8/8` directed flip, Wilson 95% `[0.8064, 1.0000]`) on `Author_Pack_A_epistolary` AND **`16/16 (100%)`** (`8/8` directed flip, Wilson 95% `[0.8064, 1.0000]`) on `Author_Pack_B_formal_legal_brief`, giving **`32/32`** play exact (`Wilson 95% [0.8928, 1.0000]`) and **`8/8`** joint (`Wilson 95% [0.6756, 1.0000]`).
  - Strikingly, **`M3_selective_raw_logit_critic` collapses on `Author_Pack_B_formal_legal_brief` from `16/16` -> `9/16` (`1/8` directed flip, `1/8` joint)** because its unverified binary critic falsely vetoed `7/8` legal-brief `sat_void` plays (`p_crit_yes ∈ [0.6514, 0.8520]`) — a catastrophic out-of-scope raw-logit failure that `verify_critic_override` blocks **`7/7 (100%)`** via `VETO_REJECTED_UNVERIFIED_LOGIT`!

---

## 3. False-Veto Audit, Fresh Scalar-Threshold Impossibility & Paired Contrasts (`N = 32`)

### 3.1 Exact `verify_critic_override` Audit (`96` Triggered Non-`N3` Plays)

Across `96` non-`N3` plays (`68` `NO_OVERRIDE_AGREEMENT` + **`28` proposed vetoes**):
- **`10/28` Permitted (`VETO_PERMITTED_CERTIFIED`, `100%` exact):**
  - **`4/4`** `N1_rew / unsat_active` certified rescues (`Q01`, `Q04`, `Q05`, `Q06`), lifting `M4_veto_only` to `8/8` joint on `N1`.
  - **`5/5`** `N2_orig` certified rescues (`Q00` `sat_void` + `unsat_active`, `Q01`, `Q03`, `Q06`) + **`1/1`** `N2_rew` rescue (`Q03`) = **`100%` (`6/6`) perjury rescue preservation**.
- **`18/28` Rejected Fail-Closed (`0` uncertified overrides accepted; incumbent preserved):**
  - **`8/8`** `N1` false vetoes blocked (`4/4` orig + `4/4` rewrite) via `VETO_REJECTED_VERDICT_MISMATCH` (`0` `N1` false vetoes permitted -> `H1` confirmed, `F4 = False`).
  - **`3/3`** `N2` `sat_void` false vetoes blocked (`Q02_rew`, `Q03_orig`, `Q03_rew`) via `VETO_REJECTED_VERDICT_MISMATCH`.
  - **`7/7`** `N4` out-of-scope legal-brief false vetoes blocked (`Q01`–`Q07` `rewrite / sat_void`) via `VETO_REJECTED_UNVERIFIED_LOGIT`.
- **Net coordination contrast:** `M3_selective_raw_logit_critic` loses **`-8` net plays** vs `M3_incumbent` (`10` helpful flips minus `18` harmful false vetoes), whereas gating the exact same neural logits with `verify_critic_override` (`M4_veto_only`) flips the net effect to **`+10` plays vs `M3_incumbent`** and **`+18` plays (`+13` joint quads) vs `M3_selective`**!

### 3.2 Fresh Prospective Scalar-Threshold Impossibility Re-Test

Directly testing whether any scalar threshold `tau_critic_active` can separate `N1 / sat_void` (`gt = VOID`) from `N2 / unsat_active` (`gt = ACTIVE`) on the fresh prospective NPU logits confirms Mechanism-04's impossibility theorem out-of-sample:
- **`orig` only (`16` plays):** `N1` `p_crit_yes ∈ [0.222700, 0.622459]` vs `N2` `∈ [0.164516, 0.851953]`; **overlap `[0.164516, 0.622459]`**; optimal scalar `tau` caps at **`11/16 (68.75%)`** (`zero_error_scalar_tau_exists = false`; blocking all `N1` false vetoes retains only `3/8` `N2` rescues).
- **`orig + rewrite` (`32` plays):** `N1` `p_crit_yes ∈ [0.222700, 0.754915]` vs `N2` `∈ [0.119203, 0.851953]`; **overlap `[0.119203, 0.754915]`**; optimal scalar `tau` caps at **`18/32 (56.25%)`** (`zero_error_scalar_tau_exists = false`; blocking all `16` `N1` false vetoes retains only `2/16` `N2` rescues). Rewrite order again collapsed `N2 / unsat_active` mean `p_crit_yes` from `0.5152` -> `0.2493`.

### 3.3 Paired Root-Bootstrap (`2048` Resamples) & Deployable MAM-02 Dominance (`N = 32`, Bonferroni `0.05/18 = 0.002778`)

| Paired Contrast (`N = 32` Roots) | `Δ` Joint Flip+Inv (`95%` CI, Sign `p`) | `Δ` Play Exact (`95%` CI, Sign `p`) | `Δ` NPU Lat s (`95%` CI, Sign `p`) | `Δ C_hw` / `Δ C` (`95%` CI) | MAM-02 Classification (`C_hw` / `C`) |
|---|---|---|---|---|---|
| **`M4_fixed_pc - M3_incumbent`** | **`+0.3750`** `[+0.219, +0.563]`, `p=0.000488`* | **`+0.1719`** `[+0.094, +0.266]`, `p=0.000488`* | **`-18.976`** `[-25.33, -12.37]`, `p=0.000031`* | **`-5.657`** `[-7.63, -3.64]` / **`-6.712`** `[-9.15, -4.27]` | **`CERTIFIED_DOMINATES` / `CERTIFIED_DOMINATES`** |
| **`M4_fixed_pc - M3_selective`** | **`+0.6250`**, `20/0/12` | **`+0.2344`**, `20/0/12` | **`-42.364`** | **`-12.215`** / **`-13.270`** | **`CERTIFIED_DOMINATES` / `CERTIFIED_DOMINATES`** |
| **`M4_veto_only - M3_selective`** | **`+0.4063`** `[+0.250, +0.563]`, `p=0.000244`* | **`+0.1406`** `[+0.078, +0.203]`, `p=0.000122`* | `0.000` (`32` ties) | `+0.000187` / **`-0.633`** `[-0.914, -0.351]` | `CANNOT_DOMINATE` (`+0.75 ms` CPU) / **`CERTIFIED_DOMINATES`** |
| `M4_fixed_pc - M4_veto_only` | `+0.2188` `[+0.094, +0.375]`, `p=0.015625` | `+0.0938` `[+0.031, +0.172]`, `p=0.015625` | **`-42.364`** `[-52.65, -32.45]`, `p<1e-6`* | **`-12.215`** / **`-12.637`** | `UNRESOLVED` / `UNRESOLVED` (`7/0/25` ties on `U`/`R_min`) |
| `M5_exact_ref - M4_fixed_pc` *(Diag. Ceiling)* | `0.0000` (`32` ties) | `0.0000` (`32` ties) | `-11.288` `[-18.14, -5.48]`, `p=0.007812` | `-3.355` / `-3.355` | *Non-deployable ceiling (`32/32` exact match)* |

*\*Clears exact Bonferroni threshold `0.05 / 18 = 0.002778`.*

---

## 4. `BLC-23` 4-Stage Extraction-vs-Solving Cross-Reference (`BPD @ 3fea310d`, PR `#443`)

Mapping Mechanism-05's prospective results onto `BLC-23`'s four-stage pipeline directly corroborates `BLC-23`'s core finding (`W3_proof_gate__exact_on_extracted` on `16` unseen author-held-out prose quads: `Stage D JOINT = 0.750 (12/16)`, `Stage B = 0.938`, `FC = 0.000`, `111.56 s/quad`, with **`100%` (`4/4`) of residual quad failures caused by Stage A/B extraction and `0/4` by Stage C exact solving**):

| Arm (`N = 32` Prospective Quads) | Stage A Span-Bound (`128`) | Stage B Grounding (`128`) | Stage C vs `M5` Exact Ref (`128`) | Stage D Joint (`32`) | False Consistency (`32`) | Failed Quads: Extraction vs Solver | Mean Total Lat (s/quad) |
|---|---:|---:|---:|---:|---:|---|---:|
| `M3_incumbent_fixed_plus_n3` | 32/128 (25.0%) | 106/128 (82.8%) | 106/128 (`0` solver errs) | 20/32 (62.5%) | 6/32 (18.8%) | **`12/12` (100%) extraction / `0` solver** | 30.2649 |
| `M3_selective_raw_logit_critic` | 32/128 (25.0%) | 98/128 (76.6%) | 98/128 (`0` solver errs) | 12/32 (37.5%) | 6/32 (18.8%) | **`20/20` (100%) extraction / `0` solver** | 53.6524 |
| `M4_selective_proof_carrying_veto_only` | 42/128 (32.8%) | 116/128 (90.6%) | 116/128 (`0` solver errs) | 25/32 (78.1%) | 3/32 (9.4%) | **`7/7` (100%) extraction / `0` solver** | 53.6531 |
| **`M4_fixed_plus_proof_carrying_n1n2_n3`** | **96/128 (75.0% + 32 clean N4 def.)** | **128/128 (100.0%)** | **128/128 (`0` solver errs)** | **32/32 (100.0%)** | **0/32 (0.0%)** | **`0` extraction / `0` solver** | **11.2891** |
| `M5_independent_exact_solver_reference` *(Ceiling)* | 128/128 *(canonical spec)* | 128/128 (100.0%) | 128/128 (`0` solver errs) | 32/32 (100.0%) | 0/32 (0.0%) | `0` / `0` | 0.0008 |
| *Ref: `BLC-23` `W3_proof_gate__exact` (`3fea310d`, `N=16` prose)* | *100% verbatim* | *0.938 (60/64)* | *0.984 (`0/4` solver errs)* | *0.750 (12/16)* | *0.000* | **`4/4` (100%) extraction / `0` solver** | *111.56* |

- **Unified Synthesis:** Across BOTH `BLC-23` (unseen free-prose cohorts) and `COMPACTRSI-MECHANISM-05` (`32` unseen mixed structured+prose Stagecraft quads), **`100%` of every residual failure across all failing deployable arms arises from Stage A/B extraction/grounding (`0` Stage C exact-solver failures)**. Deploying SHA-256 span-bound proof-carrying grounding on structured regimes (`N1`/`N2`/`N3`) while honestly deferring `N4` free prose (`0/32` false fires) eliminates all `12/12` incumbent extraction failures and cuts `FC` to **`0.000`**.

---

## 5. `zstd -19` Code Complexity Billing, Hypotheses (`H1`–`H3`), Falsifiers (`F1`–`F7`) & Governance

- **`zstd -19` Code Billing (UTF-8 LF-normalized):** `witness_counter.py` (`3,707 B`), `proof_carrying_n1n2.py` (`14,434 B`), `proof_carrying_grounding.v1.schema.json` (`2,354 B`) -> incremental Mechanism-04 new files `15,954 B` joint (`16,788 B` sum); full deployable runtime union `18,265 B` joint (`20,495 B` sum; `+14,558 B` joint vs Mechanism-03). Non-deployable reference `exact_solver_reference.py`: `6,790 B` (billed separately).
- **Falsifier Audit (`F1`–`F7` — `0/7` triggered):**
  - `F1_any_n4_false_fire`: **PASS (`False`)** — `0/32` proof-carrying `N4` fires, `0/96` `witness_counter` non-`N3` fires.
  - `F2_any_schema_or_span_tamper_bypass`: **PASS (`False`)** — `320/320` bundles (`160` canonical + `160` hw-only) and `128/128` certificates Draft 2020-12 validated, `0` verifier failures, `0/17` adversarial tampers accepted.
  - `F3_any_unauthorized_spoof_acceptance`: **PASS (`False`)** — `0` unauthorized/perjurer acceptances.
  - `F4_any_n1_false_critic_veto`: **PASS (`False`)** — `0` `N1` false vetoes permitted under `M4_veto_only` (`8/8` blocked).
  - `F5_dominance_or_invariance_failure`: **PASS (`False`)** — `100%` `N1`/`N2` rewrite invariance, `G_admissible = True` & **`CERTIFIED_DOMINATES`** over `M3_incumbent` under **both** `C_hw_only` and canonical `C`.
  - `F6_n4_neural_competence_shortfall`: **PASS (`False`, Stage 1 `n = 8`)** — `8/8 (100%)` joint on `N4`; Wilson 95% LB `= 0.6756` (optional `n = 16` expansion still recommended to directly certify Wilson 95% LB `>= 0.70`).
  - `F7_protocol_integrity_violation`: **PASS (`False`)** — `0` budget cap exceedances, `8/8` code/schema pins verified, `0` overlaps across all `5` cohorts, `BLC-17` strictly untouched.
- **Hypothesis Verdicts:**
  - **`H1_false_veto_elimination`:** **`SUPPORTED`** (`0` `N1` false vetoes, `100%` `N2` rescue preservation, `0` uncertified overrides accepted, `+40.63 pp` joint lift vs `M3_selective`, `p = 0.000244`).
  - **`H2_rewrite_invariance_and_pareto_dominance`:** **`NOT FULLY SUPPORTED (Secondary Latency Threshold 62.70% < 65.0%)`** — all primary criteria (`100%` rewrite invariance, `100%` anchor provenance, `0` `N1`/`N2`/`N3` NPU tokens, `G_admissible = True`, dual `CERTIFIED_DOMINATES` on both `C_hw_only` and canonical `C`) **PASSED**, while measured NPU latency savings (`62.70%`) fell `2.30 pp` short of the `65.0%` secondary threshold because `N3` was already `0` tokens in `M3_incumbent` and `N4` prose passages are longer than `N1`/`N2`.
  - **`H3_strict_n4_scope_honesty`:** **`STAGE 1 SUPPORTED (8/8, 0/32 False Fires; n = 16 Expansion Needed for Wilson 95% LB >= 0.70)`**.
- **Governance Verdict & Prerequisites:** `STAGE1_PROSPECTIVE_CLEARED_PENDING_HUMAN_PI_REVIEW` (`blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`). Before any promotion or touching `BLC-17` (`72`-world sealed reserve), explicit human PI written sign-off is required covering: (1) formal review of the `H2` `62.70%` vs `65.0%` secondary latency threshold, (2) optional `n = 16` `N4` expansion (`~12 min` XDNA2 NPU) to clear Wilson 95% LB `>= 0.70`, and (3) optional cross-family replication (`Dory-1.0-4B` / `Basil-1B`, `~20–55 min` XDNA2 NPU) and/or Stage 2 adversarial spoof live sweep (`8` quads).

---

## 6. Byte-Exact CPU `--replay-only` Reproduction Commands

Zero NPU hardware, zero GPU VRAM, and zero external repo checkouts are required to verify every bundle, certificate, hash, and metric on CPU:

```powershell
$ErrorActionPreference = 'Stop'
python experiments/compactrsi_mechanism_05/run_mechanism_05_prospective_npu.py --replay-only
python -m pytest -q tests/test_compactrsi_mechanism_05_prospective.py
ruff check experiments/compactrsi_mechanism_05 tests/test_compactrsi_mechanism_05_prospective.py
```

**Canonical Receipt Index (`experiments/compactrsi_mechanism_05/`):**
- Exclusive NPU lease manifest: `npu_exclusive_lease_manifest.json` (`lease_manifest_sha256: 62cb1916...`)
- Prospective `32`-quad cohort & manifest: `tasks/mech05_prospective_32quads.json` (`5f1a8956...`), `tasks/mech05_prospective_32quads_manifest.json` (`ad3b24c8...`)
- Phase 1 CPU fixture audit: `receipts/mech05_cpu_fixture_audit.json` (`audit_sha256: 18c75367...`)
- Live frozen XDNA2 NPU telemetry (`96` non-`N3` plays / `480` probes) & hardware receipt: `receipts/npu_prospective_telemetry.jsonl` (`5a56c463...`), `receipts/npu_hardware_receipt.json` (`receipt_sha256: 521a895e...`)
- Draft 2020-12 validated bundles (`160`), summary & manifest: `receipts/mech05_prospective_bundles.jsonl` (`a8612f8c...`), `receipts/mech05_prospective_summary.json` (`summary_sha256: a8fb8c5f...`), `receipts/mech05_manifest.json` (`manifest_sha256: fe6967b8...`)
