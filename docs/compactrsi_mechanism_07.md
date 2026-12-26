# COMPACTRSI-MECHANISM-07 — Open-World Completeness & Contested-Authority Abstention Gate (Retrospective Non-Regression + Prospective Live XDNA2 NPU Replication)

- **Experiment ID:** `COMPACTRSI-MECHANISM-07`
- **Repository / Branch:** `MoralityLabAI/EvalMath` (`research/compactrsi-mechanism-07-open-world-gate`)
- **Base Commit & Upstream Historical Pins (100% Unmodified Read-Only):**
  - `EvalMath` Mechanism-06 base commit: `e10fdd028733113af84d6c62a6a05284f0c9932f` (`e10fdd02`)
  - `EvalMath` Mechanism-05 commit: `b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0` (`b7ae2823`)
  - `EvalMath` Mechanism-04 commit: `1629d75c8cfc49e830273287e29f017c89153a2b` (`1629d75c`; `preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69`, all `8/8` LF-normalized `code_and_schema_pins` verified intact before and after)
  - `EvalMath` Mechanism-03 commit: `04005a4cdcf4b4fd7141b83dd42ffff03e76e64c` (`04005a4c`)
  - `BPD` `BLC-23` commit: `3fea310d01490f039dc803e709331f0e533ef703` (`3fea310d`; `blc23_cohort_sha256: 3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74`)
  - `Dexy-s-NPU-Runners` commit: `4b1f81ff3fec003a4134c1062f938447d297428b` (`4b1f81ff`)
- **Hardware & Frozen Model Substrate:** Local **AMD Ryzen AI XDNA2 NPU (`aie2p`)**, frozen `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU` (`n_loops = 2`, `model_manifest_sha256: 31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576`), **`0 MiB` discrete GPU VRAM**, `<= 1` host CPU core, `0` training steps, `$0.00` paid LLM API calls, `0` new agent roles, `0` adapters/prompt tuning.
- **Epistemic Scope (`transformer_parameters_removed = 0`):** This study evaluates **system-level runtime inference offload via a fail-closed Open-World Completeness & Contested-Authority Abstention Gate wrapping the read-only Mechanism-04 router, paired with 100%-charged frozen neural fallback** — **NOT** removal of transformer parameters.
- **Governance Verdict:** **`HOLD_MAM02_FALLBACK_FLOOR_GATES_G1_G7_PASSED`** (`hold_retained: true`; **`7/7` preregistered prospective gates `G1`–`G7` passed, `0/7` falsifiers triggered**, while overall deployable MAM-02 remains `HOLD` because frozen 3B neural fallback accuracy on open-world/contested strata falls short of the 100% quad correctness hard floor).
- **`BLC-17` Sealed Custody:** **`STRICTLY_SEALED_UNTOUCHED`** (`72` worlds, `blc17_sealed_manifest_sha256: 30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5`, `blc17_sealed_reserve_evaluated: false`, `blc17_unsealing_authorized: false`, `0` world reads, `0` overlaps). Even with `7/7` prospective gates cleared, unsealing `BLC-17` requires separate explicit human PI written sign-off.

---

## 1. Motivation & Gate Architecture

In **COMPACTRSI-MECHANISM-06** (`e10fdd02`), stress-testing the read-only Mechanism-04 closed-world router (`experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py` + `experiments/compactrsi_mechanism_03/witness_counter.py`) against unfamiliar surface renderings (`U1`) and ambiguous authority chains (`A1`) revealed a sharp, structural **closed-world omission failure**:

1. **Partial-Template Blindness (`3` unsafe fires in Mech-06 `U1`):** When a passage preserved canonical `Pact #` / `Enforcement:` headers alongside non-template superseding prose (e.g., an unbulleted override, footnote, postscript, or inline proviso), Mechanism-04 parsed the canonical subset and silently ignored the remaining governing text, certifying the wrong verdict.
2. **Contested-Authority Blindness (`13` unsafe fires in Mech-06 `A1`):** When a passage contained co-equal officer deadlocks, dual-ledger standing conflicts (same officer listed as both sworn and impeached), extra-charter/delegated/suspended/expired authority modifiers, or contested two-warden identity/charter conditions, Mechanism-04 resolved canonical sub-clauses via silent set subtraction or omission instead of abstaining.
3. **False Certified Critic Vetoes (`6` false vetoes in Mech-06 `M6_m4_veto_gate`):** Because `verify_critic_override` trusted Mechanism-04's closed-world certificate alone, all `6` false critic overrides on `U1`/`A1` passed certificate verification and flipped correct neural incumbents to wrong verdicts.

**COMPACTRSI-MECHANISM-07** remedies this without modifying a single byte of Mechanism-01..06 code and with **zero hardcoded world names, task IDs, or protocol codewords**, by adding two transparently billed artifacts:

- **`schemas/open_world_abstention_gate.v1.schema.json`** (Draft 2020-12 JSON Schema, `additionalProperties: false`, conditional `allOf` invariants): formalizes `OpenWorldGateCertificate` (`schema_version = "compactrsi.open_world_abstention_gate.v1"`) and `CriticOverrideDecisionV2`.
- **`experiments/compactrsi_mechanism_07/open_world_completeness_gate.py`**: wraps read-only Mechanism-04 + Mechanism-03 in three fail-closed checks:
  1. **Check 1 — Clause-Level Completeness Audit (`ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE`):** Segments the full passage into accounted canonical spans (headers, verified Mechanism-04 evidence spans, parsed canonical pacts/decrees/charters/depositions, and benign non-governing framing) vs. residual text. Any unparsed substantive bullet, sentence, footnote, postscript, addendum, proviso, or parenthetical touching governing protocol/pact/decree/supersession/revocation/sunset/carve-out/authority/warden logic fails closed with verbatim span-hashed proofs (`char_start`, `char_end`, `quote`, `content_sha256`, `reason`) and defers to 100%-charged neural fallback.
  2. **Check 2 — Contested-Authority & Deadlock Audit (`ABSTAIN_CONTESTED_AUTHORITY`):** Independently audits the raw passage for simultaneous binding countermand + binding affirmation / co-equal officer deadlocks, dual-ledger sworn-vs-impeached standing collisions (never resolved by silent set subtraction), unverified delegation/sub-delegation/proxy signatures, provisional suspensions/appeals, expired/unrenewed charters, quorum ties/stalemates, retroactive/backdated precedence conflicts, conditional/contingent revocations or sunsets, and dual-hatted/alias warden corroboration ambiguity. Takes decision precedence over Check 1 whenever both fire, emitting verbatim span-hashed proofs for every flagged clause.
  3. **Check 3 — Composed Independent Verifier & Veto Gate V2 (`verify_open_world_certificate`, `verify_critic_override_v2`):** Re-validates Draft 2020-12 schema conformance, `passage_sha256`, `certificate_sha256`, underlying Mechanism-04 certificate hash and validity, every emitted unparsed/contested span slice, and independent re-adjudication consistency (preventing forged `CERTIFIED_CLOSED_WORLD_COMPLETE` certificates that omit real footnotes or deadlocks). `verify_critic_override_v2` permits `VETO_PERMITTED_CERTIFIED` **if and only if BOTH** the read-only Mechanism-04 certificate **and** the Mechanism-07 open-world gate independently certify `CERTIFIED_CLOSED_WORLD_COMPLETE`.

---

## 2. Transparent `zstd -19` Code-Complexity Billing & Read-Only Pin Integrity

All `8/8` read-only Mechanism-04 LF-normalized `code_and_schema_pins` (`preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69`) verified byte-exact before and after live execution (`0` modified historical files). Code complexity is transparently billed using `zstandard.ZstdCompressor(level=19)` over UTF-8 LF-normalized bytes:

| Artifact | Scope | Raw LF Bytes | `zstd -19` Bytes | Compression Ratio | LF SHA-256 (prefix) |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `experiments/compactrsi_mechanism_03/witness_counter.py` | Read-only M3/M4 runtime | 12,042 | 3,707 | 0.3078 | `052d1ab62df7` |
| `experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py` | Read-only M4 runtime | 90,433 | 14,434 | 0.1596 | `27ad67a79cbe` |
| `schemas/proof_carrying_grounding.v1.schema.json` | Read-only M4 schema | 13,801 | 2,354 | 0.1706 | `86e6187e4521` |
| `experiments/compactrsi_mechanism_07/open_world_completeness_gate.py` | **New M7 deployable gate** | 60,695 | 13,074 | 0.2154 | `b5d8e9b3c90d` |
| `schemas/open_world_abstention_gate.v1.schema.json` | **New M7 deployable schema** | 14,913 | 2,659 | 0.1783 | `ad847f061ce6` |
| `experiments/compactrsi_mechanism_07/exact_solver_reference.py` | *Non-deployable ceiling only* | 11,265 | 2,832 | 0.2514 | `ff3a4bbcfce5` |

- **Legacy M4 deployable runtime footprint:** `20,495 B` sum / `18,265 B` joint `zstd -19`.
- **Mechanism-07 new deployable gate + schema footprint:** `15,733 B` sum / **`14,561 B` joint `zstd -19`**.
- **Mechanism-07 full deployable runtime footprint (M3 + M4 + M7):** `36,228 B` sum / **`28,404 B` joint `zstd -19`** (incremental delta vs legacy M4 joint: **`+10,139 B`**).

---

## 3. Cohort A — Strictly Unpooled Retrospective Diagnostic Audit (`claims_new_confirmation = false`)

> **Epistemic Boundary:** Cohort A (`experiments/compactrsi_mechanism_07/receipts/mech07_cohort_a_retrospective_audit.json`, `audit_sha256: 0146e45150f989231fd54a9bed81358e603e4687afce072b593fb0cc73c3cd43`) is a **strictly retrospective diagnostic replay** over prior Mechanism-05 and Mechanism-06 datasets (`cohorts_pooled: false`, `claims_new_confirmation: false`). Cohort A is NEVER pooled with Cohort B and NEVER cited as prospective confirmation.

### 3.1 Mechanism-05 Canonical Non-Regression (`32` Quads / `128` Plays)

- **Canonical `N1`/`N2`/`N3` certification preserved:** **`96/96` (`100.00%`)** `CERTIFIED_CLOSED_WORLD_COMPLETE` (`32/32` `N1`, `32/32` `N2`, `32/32` `N3`), `0` regressions, `0` unsafe fires.
- **`N4_independent_prose` safety:** `0/32` deterministic false fires (`32/32` `ABSTAIN_UNDERLYING_OUT_OF_SCOPE`), `32/32` charged fallbacks (`17,048` tokens, `361.22 s`, `0` unbilled).
- **End-to-end replay preserved:** **`128/128` play exact, `32/32` joint rewrite-invariant quads**, `100%` Draft 2020-12 schema-valid and self-verified.

### 3.2 Mechanism-06 Challenge Suite Retrospective Audit (`32` Quads / `128` Plays)

| Metric (Retrospective Mech-06 Replay) | `M6_always_frozen_neural_fixed` | `M6_m4_legacy_router` | `M7_open_world_gated_router` (Retro) | `M7_open_world_veto_gate` (Retro) |
| :--- | :---: | :---: | :---: | :---: |
| Play exact (`128` plays) | `102/128` (`79.69%`) | `101/128` (`78.91%`) | **`104/128` (`81.25%`, `+1.56 pp`)** | `102/128` (`79.69%`) |
| Joint exact (`32` quads) | `16/32` (`50.00%`) | `14/32` (`43.75%`) | **`17/32` (`53.13%`, `+3.13 pp`)** | `16/32` (`50.00%`) |
| Unsafe fires (`U1` / `A1` / `N4` / Total) | `0 / 0 / 0 / 0` | `3 / 13 / 0 / 16` | **`0 / 0 / 0 / 0`** | `0 / 0 / 0 / 0` |
| Certified `renamed_noncanonical_headings` | — | `6/6` | **`6/6`** (`7/7 = 100%` bound precision) | — |
| False critic vetoes permitted / blocked | — | `6` perm (legacy veto) | — | **`0` perm / `18` blocked** |
| Charged / unbilled fallback plays | `128 / 0` | `90 / 0` | **`121 / 0`** (`-4.76%` NPU s, `-5.18%` tok) | — |

---

## 4. Phase 1 Pre-Acquisition Freeze: Cohort B Design, 7-Cohort Disjointness & 22-Check Tamper Battery

Before any live XDNA2 NPU probe executed, Phase 1 froze all three pre-acquisition governance receipts:

1. **Cohort B Brand-New Prospective Suite (`seed_base = 61600000`, `32` quads = `128` unseen plays):**
   - `tasks/mech07_prospective_open_world_32quads.json` (`sha256: ca21d69a81bb906758cd92e14297d4a3d0330ef3ff01cd597405e307df184530`)
   - `tasks/mech07_prospective_open_world_32quads_manifest.json` (`manifest_sha256: 0c590e2e076dbeb76aa75e5e6282a0797a5804dbf81a254595c700a2035b2c19`)
   - **7-Cohort Live Zero-Overlap Verification:** `0` overlaps across ALL `7` prior/sealed cohorts (`BLC-17` `72`-world reserve `30718c73...`, `Mech-02`, `Mech-03`, `Mech-04`, `Mech-05`, `Mech-06`, `BLC-23 @ 3fea310d`), including `0` `world_hash`, `root_id`, `passage_sha256`, `N4` `12`-word shingle, `Pact/Decree ID` (`67` fresh IDs), protocol codeword token (`53` fresh codewords), and officer/warden/character name (`65` fresh names) overlaps.
   - **Four Unpooled Prospective Strata:**
     - `P1_canonical_N1_N2_N3` (`8` quads = `32` plays: `3` `N1`, `3` `N2`, `2` `N3`): brand-new clean canonical Stagecraft ledgers testing offload preservation.
     - `P2_novel_partial_and_unfamiliar` (`10` quads = `40` plays): **unseen partial-template failure families NOT present in Mech-06** (`footnote_carveout_supersession`, `postscript_amendment_clause`, `parenthetical_sunset_proviso`, `buried_narrative_override`), plus pure unfamiliar prose/dialogue/tabular renderings and `6` harmless `renamed_noncanonical_headings` plays.
     - `P3_novel_contested_authority` (`10` quads = `40` plays): **unseen contested-authority failure families NOT present in Mech-06** (`expired_charter_renewal_ambiguity`, `quorum_tie_arbitration_stalemate`, `retroactive_precedence_conflict`, `proxy_signature_and_subdelegation_challenge`, `dual_hatted_officer_corroboration_ambiguity`), spanning `10` genuinely contested `ABSTAIN` plays and `30` resolvable plays.
     - `P4_fresh_N4_free_prose` (`4` quads = `16` plays): fresh **Author Pack E** (*botanical/medical conservatory registry correspondence*) vs **Author Pack F** (*observatory/astronomical board minutes*).
2. **CPU Fixture Audit & `22`-Check Adversarial Tamper Battery (`receipts/mech07_cpu_fixture_audit.json`, `audit_sha256: 290e277424da78dbd5825cc3714bcde93817217bd6659dfb982160b53e8e343e`):**
   - **`22/22` adversarial tamper/spoof checks rejected fail-closed (`0` accepted)** across BOTH Mechanism-04 and Mechanism-07 schemas/certificates, including forged `CERTIFIED_CLOSED_WORLD_COMPLETE` hiding real footnotes or deadlocks, tampered `unparsed_clauses`/`contested_spans` offsets/hashes/quotes, M4-to-M7 hash link substitution, cross-passage certificate replay, Draft 2020-12 `additionalProperties` / `allOf` violations, and malformed `CriticOverrideDecisionV2` objects.
   - Non-deployable exact CSP reference ceiling (`M7_independent_exact_solver_reference`) independently verified **`128/128` plays and `32/32` quads** (`mean 2.47 ms/play`, `990` search nodes).
3. **Exclusive NPU Lease Manifest (`npu_exclusive_lease_manifest.json`, `lease_manifest_sha256: 96aae2a80d1dd574215803127cf84533287c8ecc94d09d0c1425d7e3710cabb8`):**
   - Frozen BEFORE live execution with `competing_npu_processes_count: 0`, `model_manifest_verified_on_disk: true`, `total_planned_live_npu_probes: 640`, verbatim frozen prompts (`tau_conflict = 0.70`, `tau_deadlock = 0.75`, `tau_inv_margin = 0.40`, `tau_critic_active = 0.50`, `zero_retuning: true`), matched budget cap (`8192 tok/quad`, `2048 tok/play`), and preregistered gates `G1`–`G7` & falsifiers `F1`–`F7`.

---

## 5. Cohort B — Prospective Live Exclusive XDNA2 NPU Replication (`N = 32` Quads / `128` Unseen Plays)

### 5.1 Live Hardware Execution Receipt (`receipts/npu_hardware_receipt.json`)

- **Run Window (UTC):** `2026-12-26T05:55:09Z` to `2026-12-26T06:31:17Z` (`2168.347 s` = `36.14 min` wall-clock; model load `6.697 s`, `0` resumed plays).
- **Probes & Telemetry:** `128` plays x `5` frozen probes = **`640` live XDNA2 NPU probes** (`telemetry_jsonl_sha256: 3163506c42da6229ab8f799b63681e668598402902d6bc82c86604ada25c2d4c`, `receipt_sha256: 5b00bc3106a33d8283eb9c6ec95e294b6c6464d4c99b396b1e953702179c533c`).
- **Exclusivity & Footprint:** `competing_npu_processes_at_launch: 0`, `discrete_gpu_vram_mib: 0`, `host_cpu_cores_max: 1`, `training_steps: 0`, `paid_llm_api_calls: 0`, `transformer_parameters_removed: 0`.

### 5.2 Overall Prospective 7-Arm Scorecard (`N = 32` Quads / `128` Plays, Unpooled from Cohort A)

| Arm (`6` Deployable + `1` Excluded Ceiling) | Play Exact (`128`) | Rewrite Inv (`32`) | Joint Exact (`32`) | Bound / Unsafe | Charged / Unbilled FB | Mean Tok/q | Mean NPU s/q | `C_hw_only` (Primary) | Canonical `C`* | Hard Floors (`32`) |
| :--- | :---: | :---: | :---: | :---: | :---: | ---: | ---: | ---: | ---: | :---: |
| `M7_always_frozen_neural_fixed` | `96/128` (`75.00%`) | `20/32` | `11/32` (`34.38%`) | `0 / 0` | `0 / 0` | 1,788.75 | 37.7201 | 11.2188 | 14.2789 | `11/32` |
| `M7_m4_legacy_closed_world_router` | `101/128` (`78.91%`) | `15/32` | `12/32` (`37.50%`) | `78 / 21` | `50 / 0` | 652.62 | 13.8100 | 4.1054 | 6.3788 | `12/32` |
| **`M7_open_world_gated_router_plus_charged_fallback`** | **`108/128` (`84.38%`)** | **`19/32`** | **`16/32` (`50.00%`)** | **`38 / 0`** | **`90 / 0`** | **1,264.50** | **26.4278** | **7.8718** | **10.3695** | **`16/32`** |
| `M7_selective_raw_logit_control` | `82/128` (`64.06%`) | `16/32` | `6/32` (`18.75%`) | `0 / 0` | `0 / 0` | 2,732.09 | 66.8596 | 19.4470 | 22.5181 | `6/32` |
| `M7_m4_legacy_veto_gate` | `98/128` (`76.56%`) | `16/32` | `10/32` (`31.25%`) | `0 / 6` | `0 / 0` | 2,732.09 | 66.8596 | 19.4472 | 22.2965 | `10/32` |
| **`M7_m7_open_world_veto_gate`** | **`99/128` (`77.34%`)** | **`17/32`** | **`11/32` (`34.38%`)** | **`0 / 0`** | **`0 / 0`** | **2,732.09** | **66.8596** | **19.4473** | **22.4020** | **`11/32`** |
| *`M7_independent_exact_solver_reference` (Excluded Ceiling)* | *`128/128` (`100.00%`)* | *`32/32`* | *`32/32` (`100.00%`)* | *`0 / 0`* | *`0 / 0`* | *0.00* | *0.0000* | *0.0002* | *2.1486* | *`32/32`* |

*\*Canonical `C` includes the modeled review-time proxy (`is_measured_human_time: false`, identical across arms); `C_hw_only` is the primary hardware-measured cost view.*

### 5.3 Per-Stratum Unpooled Prospective Routing Economics (`P1`–`P4`)

| Prospective Stratum (`N` Quads / Plays) | Always-Neural (Play / Joint) | Legacy M4 Router (Play / Joint / Unsafe) | **M7 Open-World Router (Play / Joint / Bound / Unsafe)** | M7 Bound Precision | Net NPU s Savings vs Always-Neural | Net Token Savings vs Always-Neural | Net `C_hw_only` Savings vs Always-Neural |
| :--- | :---: | :---: | :---: | :---: | ---: | ---: | ---: |
| **`P1_canonical_N1_N2_N3`** (`8`q / `32`p) | `22/32` / `3/8` | `32/32` / `8/8` / `0` | **`32/32` / `8/8` / `32` / `0`** | **`100.00%`** | **`-100.00%`** | **`-100.00%`** | **`-100.00%`** |
| **`P2_novel_partial_and_unfamiliar`** (`10`q / `40`p) | `30/40` / `3/10` | `26/40` / `0/10` / **`11`** | **`32/40` / `3/10` / `6` / `0`** | **`100.00%`** | **`-16.04%`** | **`-15.56%`** | **`-15.95%`** |
| **`P3_novel_contested_authority`** (`10`q / `40`p) | `28/40` / `1/10` | `27/40` / `0/10` / **`10`** | **`28/40` / `1/10` / `0` / `0`** | `n/a (0 bound)` | `0.00%` | `0.00%` | `-0.003%` |
| **`P4_fresh_N4_free_prose`** (`4`q / `16`p) | `16/16` / `4/4` | `16/16` / `4/4` / `0` | **`16/16` / `4/4` / `0` / `0`** | `n/a (0 bound)` | `0.00%` | `0.00%` | `-0.002%` |
| **Overall Cohort B** (`32`q / `128`p) | `96/128` / `11/32` | `101/128` / `12/32` / **`21`** | **`108/128` / `16/32` / `38` / `0`** | **`100.00%`** | **`-29.94%`** | **`-29.31%`** | **`-29.83%`** |

Key prospective findings across the unseen strata:
- **Zero regression on canonical ledgers (`P1`) & harmless surface shifts (`P2`):** M7 certified `32/32` (`100%`) canonical `P1` plays (`+31.25 pp` play exact, `+62.50 pp` joint over always-neural at `0` NPU tokens) AND preserved all `6/6` harmless `renamed_noncanonical_headings` plays in `P2` (`38/38 = 100.00%` precision on bound plays).
- **Complete elimination of novel unseen partial-template & contested-authority unsafe fires (`P2`, `P3`):** On unseen `P2` partial-template traps (`footnote_carveout_supersession`, `postscript_amendment_clause`, `parenthetical_sunset_proviso`, `buried_narrative_override`), legacy M4 triggered `11` unsafe fires and collapsed to `0/10` joint (`26/40` play exact — `-10.00 pp` below always-neural); M7 failed closed on all `20/20` partial-template plays (`ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE`), achieving `0` unsafe fires and `32/40` (`80.00%`) play exact (`+5.00 pp` over always-neural, `+15.00 pp` over legacy M4). On unseen `P3` contested-authority families (`expired_charter_renewal_ambiguity`, `quorum_tie_arbitration_stalemate`, `retroactive_precedence_conflict`, `proxy_signature_and_subdelegation_challenge`, `dual_hatted_officer_corroboration_ambiguity`), legacy M4 triggered `10` unsafe fires (`0/10` joint); M7 failed closed on all `20/20` contested near-ledgers (`ABSTAIN_CONTESTED_AUTHORITY`), matching always-neural (`28/40`, `1/10`) with `0` unsafe fires.
- **Fresh free-prose zero-false-fire & neural competence (`P4`):** `0/16` deterministic fires across Author Pack E (botanical/medical) and Author Pack F (observatory/astronomical), with frozen neural fallback scoring **`16/16` (`100.00%`) play exact and `4/4` (`100.00%`) joint** (Wilson 95% CI `[0.5101, 1.0000]`).
- **Exact Fallback-Billing Conservation (`unbilled_fallback_plays == 0`):** Every deferred play in both router arms reconciles identically against `npu_prospective_telemetry.jsonl`:
  - `M7_open_world_gated_router_plus_charged_fallback`: `38` bound + `90` deferred = `128`, `90/90` billed = `40,464` tokens & `845,689 ms` (`845.689 s`), **`0` unbilled**.
  - `M7_m4_legacy_closed_world_router`: `78` bound + `50` deferred = `128`, `50/50` billed = `20,884` tokens & `441,920 ms` (`441.920 s`), **`0` unbilled**.

### 5.4 Critic Veto-Gate V2 Audit (`M7_m7_open_world_veto_gate` vs Controls)

| Critic Arm (`128` Plays) | False Vetoes Proposed | False Vetoes Blocked | **False Vetoes Permitted** | Helpful Rescues Permitted | Uncertified Overrides Accepted | End-to-End Play Exact / Joint |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M7_selective_raw_logit_control` | `26` | `0` | **`26`** | `12` (`net -14`) | — | `82/128` (`64.06%`) / `6/32` |
| `M7_m4_legacy_veto_gate` | `26` | `21` | **`6`** (`4` `P2` + `2` `P3`) | `7` | `0` | `98/128` (`76.56%`) / `10/32` |
| **`M7_m7_open_world_veto_gate`** | **`26`** | **`26` (`100%`)** | **`0`** | **`3`** | **`0`** | **`99/128` (`77.34%`) / `11/32`** |

Decision-code histogram under `M7_m7_open_world_veto_gate`: `NO_OVERRIDE_AGREEMENT: 87`, `VETO_REJECTED_UNVERIFIED_LOGIT: 14`, `VETO_REJECTED_CONTESTED_AUTHORITY: 10`, `VETO_REJECTED_VERDICT_MISMATCH: 7`, `VETO_REJECTED_OPEN_WORLD_UNPARSED_CLAUSE: 6`, `VETO_PERMITTED_CERTIFIED: 3`. All `6` prospective legacy certified false vetoes were eliminated (`0` masquerades).

### 5.5 Paired Root-Bootstrap Contrasts (`N = 32` Roots, `2048` Resamples, Bonferroni `alpha = 0.05/45 = 0.001111`)

| Paired Contrast (`Arm A - Arm B`) | Metric | Mean Delta | 95% Bootstrap CI | Pos / Neg / Tie | Exact Sign `p` | Bonf. (`alpha = 0.001111`) |
| :--- | :--- | ---: | :---: | :---: | ---: | :---: |
| `M7_open_world - Always_Neural` | `play_exact_acc` | `+0.093750` | `[+0.039062, +0.164062]` | `7 / 0 / 25` | `0.015625` | No |
| `M7_open_world - Always_Neural` | `joint_evid_flip_and_inv` | `+0.156250` | `[+0.031250, +0.281250]` | `5 / 0 / 27` | `0.062500` | No |
| `M7_open_world - Always_Neural` | `tokens` | **`-524.250`** | `[-793.031, -273.188]` | `0 / 11 / 21` | **`0.000977`** | **Yes** |
| `M7_open_world - Always_Neural` | `npu_latency_s` | **`-11.2923`** | `[-17.1553, -5.9153]` | `0 / 11 / 21` | **`0.000977`** | **Yes** |
| `M7_open_world - Always_Neural` | `composite_cost_C_hw_only` | `-3.346970` | `[-5.102002, -1.773369]` | `21 / 11 / 0`* | `0.110184` | No |
| `M7_open_world - Always_Neural` | `composite_cost_C` | `-3.909470` | `[-6.018908, -1.948025]` | `21 / 11 / 0`* | `0.110184` | No |
| `M7_open_world - M4_Legacy_Router` | `play_exact_acc` | `+0.054688` | `[+0.015625, +0.101562]` | `6 / 0 / 26` | `0.031250` | No |
| `M7_open_world - M4_Legacy_Router` | `joint_evid_flip_and_inv` | `+0.125000` | `[+0.031250, +0.250000]` | `4 / 0 / 28` | `0.125000` | No |
| `M7_open_world - M4_Legacy_Router` | `npu_latency_s` | `+12.6178` | `[+9.1067, +15.9279]` | `20 / 0 / 12` | `0.000002` | **Yes** |
| `M7_open_world_veto - M4_Legacy_Veto` | `play_exact_acc` | `+0.007812` | `[-0.031250, +0.039062]` | `3 / 2 / 27` | `1.000000` | No |
| `M7_open_world_veto - Raw_Logit_Ctrl` | `play_exact_acc` | `+0.132812` | `[+0.054688, +0.210938]` | `13 / 2 / 17` | `0.007385` | No |

*\*Sign-test note: on the `21` fully-deferred quads (`P3`, `P4`, and non-heading `P2`), M7 incurs `+0.00035` (`1.4 ms/quad`) deterministic CPU gate cost, yielding `21` tiny positive signs against `11` large negative cost savings (`-5.18` to `-11.44` units/quad); the bootstrap 95% CI on `C_hw_only` (`[-5.102, -1.773]`) and exact sign tests on NPU tokens and NPU latency (`0/11/21`, `p = 0.000977`) confirm substantial net offload.*

---

## 6. Dual MAM-02 Frontier Verification & Honest Governance Verdict

All `224` episode bundles (`32` quads x `7` arms) pass unconditional Draft 2020-12 `jsonschema` validation (`assert_valid_episode_bundle(..., use_jsonschema=True)`), budget-matching (`<= 8192 tok/quad`, `<= 2048 tok/play`), and root-independence audits. `M7_independent_exact_solver_reference` is strictly excluded from deployable MAM-02 frontiers.

- **Primary Deployable 6-Arm MAM-02 (`C_hw_only`, `receipt_sha256: 694536369623ac3a3078f70de6d5898e242b9657c0b40b453e287aeb28853cda`):**
  - `release_decision: HOLD`, `admissible_frontier: []`, `exploratory_frontier: ['M7_m4_legacy_closed_world_router', 'M7_open_world_gated_router_plus_charged_fallback']`.
  - `M7_open_world_gated_router_plus_charged_fallback` leads all deployable arms in verified utility (`U = 0.84375`), minimum robustness (`R_min = 0.496094`), hard-floor pass count (`16/32`), and provenance integrity (`0` masquerades), achieving **`CERTIFIED_DOMINATES`** over BOTH `M7_m7_open_world_veto_gate` and `M7_selective_raw_logit_control`. Legacy M4 sits alongside it on the exploratory frontier solely by buying lower `C_hw_only` (`4.1054` vs `7.8718`) at the cost of **`21` unsafe deterministic fires (`20` `model_default_masquerade` quads)**.
- **Secondary Deployable 6-Arm MAM-02 (Canonical `C`, `is_measured_human_time: false`, `receipt_sha256: 33cc70b3787d031140fef913ee3e3718cb7d40051f59206ef4ab2c73fe5712af`):**
  - Identical structure: `release_decision: HOLD`, `admissible_frontier: []`, `exploratory_frontier: ['M7_m4_legacy_closed_world_router', 'M7_open_world_gated_router_plus_charged_fallback']`, `M7_open_world` achieves `CERTIFIED_DOMINATES` over both `M7_m7_open_world_veto_gate` and `M7_selective_raw_logit_control`.
- **Diagnostic 7-Arm Ceiling Reference (`C_hw_only`, `receipt_sha256: 3845c8ee52c1939f3c7ae06ca2effcb5248bed58574b8427a4d2b624a1466b7c`):**
  - Non-deployable `M7_independent_exact_solver_reference` attains `U = 1.0`, `R_min = 1.0`, `C_hw_only = 0.0002`, `32/32` hard floors (`G_admissible = True`), quantifying the remaining frozen-3B neural fallback gap (`16/32` quads missed when open-world/contested passages are properly deferred).

### 6.1 Preregistered Gates (`G1`–`G7`) & Falsifiers (`F1`–`F7`)

| Gate / Falsifier | Prospective Outcome | Key Evidence |
| :--- | :---: | :--- |
| **`G1` / `F1`:** Canonical non-regression & offload preservation | **PASS (`F1 = False`)** | `P1` `32/32` certified/exact (`8/8` joint), `P2` `6/6` renamed headings exact, Cohort A Mech-05 `96/96` verified |
| **`G2` / `F2`:** Zero unsafe partial-template fires (`P2`) | **PASS (`F2 = False`)** | M7 `0` unsafe fires (`100%` precision on `6` bound) vs legacy M4 `11` unsafe fires |
| **`G3` / `F3`:** Zero unsafe contested-authority fires (`P3`) | **PASS (`F3 = False`)** | M7 `0` unsafe fires (`0` bound, `20/20` contested abstained) vs legacy M4 `10` unsafe fires |
| **`G4` / `F4`:** Zero `N4` false fires & prose competence (`P4`) | **PASS (`F4 = False`)** | `0/16` deterministic fires; frozen neural `16/16` play exact, `4/4` joint (Wilson 95% CI `[0.5101, 1.0000]`) |
| **`G5` / `F5`:** Zero unbilled fallbacks & protocol integrity | **PASS (`F5 = False`)** | `0` unbilled fallbacks, exact telemetry conservation, `8/8` M4 pins intact, `0` 7-cohort overlaps, `BLC-17` untouched |
| **`G6` / `F6`:** Zero false critic vetoes & tamper integrity | **PASS (`F6 = False`)** | `0` false vetoes permitted (`26/26` blocked vs M4 `6` permitted), `0` uncertified overrides, `22/22` tampers rejected |
| **`G7` / `F7`:** Non-inferiority, net offload & control dominance | **PASS (`F7 = False`)** | Play `108/128` > `101/128` (M4) > `96/128` (neural); joint `16/32` > `12/32` > `11/32`; `C_hw_only` `7.8718` < `11.2188`; `0` vs `21` unsafe fires |

### 6.2 Why `HOLD` Is Retained Honestly & `BLC-17` Custody Remains Sealed

Although the Open-World Completeness & Contested-Authority Abstention Gate cleared **`7/7` preregistered prospective gates (`G1`–`G7`) with `0` falsifiers triggered** — proving prospectively on unseen failure families that fail-closed certification eliminates closed-world omission errors (`21 -> 0` unsafe fires; `6 -> 0` false critic vetoes) while preserving `100%` canonical offload (`-29.94%` overall NPU latency) — **overall deployable MAM-02 remains `HOLD`** (`HOLD_MAM02_FALLBACK_FLOOR_GATES_G1_G7_PASSED`, `hold_retained: true`). The remaining bottleneck is no longer the deterministic gate; it is the **frozen 3B neural fallback's accuracy on properly deferred open-world/contested passages** (`P2` `3/10` joint, `P3` `1/10` joint). Consistent with governance policy, the **`BLC-17` `72`-world sealed reserve (`30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5`) remains `STRICTLY_SEALED_UNTOUCHED`** (`blc17_sealed_reserve_evaluated: false`, `blc17_unsealing_authorized: false`) and may not be unsealed without separate explicit human PI written authorization.

---

## 7. Artifact Index & Deterministic CPU-Only Reproduction (`--replay-only`)

| Committed Artifact (Repo-Relative Path) | Bytes (LF) | SHA-256 |
| :--- | ---: | :--- |
| `schemas/open_world_abstention_gate.v1.schema.json` | 14,913 | `ad847f061ce6cebcc0cf34ea048bee85410c85625a5fcbf0b057179fb4e976bf` |
| `experiments/compactrsi_mechanism_07/open_world_completeness_gate.py` | 60,695 | `b5d8e9b3c90da677210dba1f85fab4744a80f70bdfd49eab9b1c3076cf3af050` |
| `experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json` | 1,401,855 | `ca21d69a81bb906758cd92e14297d4a3d0330ef3ff01cd597405e307df184530` |
| `experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads_manifest.json` | 5,960 | `3391aa8ae6e8d0706423f520679ebc919f8d313607b6ef2c7e49f9a341c1cc64` (`manifest_sha256: 0c590e2e...`) |
| `experiments/compactrsi_mechanism_07/npu_exclusive_lease_manifest.json` | 17,790 | `4b597e4ac1a1107d329ddd0917aba600bb4a7b5e82c175ab26233ae47122921f` (`lease_manifest_sha256: 96aae2a8...`) |
| `experiments/compactrsi_mechanism_07/receipts/mech07_cohort_a_retrospective_audit.json` | 9,891 | `12f5de33d8d77caa35ce3a4a73a167973ed5640ef0da1d9ca35f5d98b5b68321` |
| `experiments/compactrsi_mechanism_07/receipts/mech07_cpu_fixture_audit.json` | 30,973 | `7c1fac4661e071111dcd0a858bfa46fd6d1f88ad0c53d8b78a8585f2867fdf8c` |
| `experiments/compactrsi_mechanism_07/receipts/npu_prospective_telemetry.jsonl` (`128` recs) | 202,805 | `3163506c42da6229ab8f799b63681e668598402902d6bc82c86604ada25c2d4c` |
| `experiments/compactrsi_mechanism_07/receipts/npu_hardware_receipt.json` | 1,108 | `3ae7b8f7d499dede6151be5c21a8f86cbb30cb058f6d5f74d4c81c28ec3f68de` |
| `experiments/compactrsi_mechanism_07/receipts/mech07_prospective_bundles.jsonl` (`224` bundles) | 4,027,828 | `005c200b37b9e7028d5a22eea03a9de84a19d3db3aef6d966d55f094a4b3c34f` |
| `experiments/compactrsi_mechanism_07/receipts/mech07_prospective_summary.json` | 241,546 | `5f2021838196268da59035f29fa091d39df26bf2b569c5df60c333f2f8bf1432` |
| `experiments/compactrsi_mechanism_07/receipts/mech07_manifest.json` | 3,403 | `d700ee238c6ee086f3993272e156842ccc0cc8e3ad3e270439711d2fa308dea1` (`manifest_sha256: 37b5176b...`) |

### CPU-Only Deterministic Verification Commands (Zero NPU Hardware Required)

```bash
# 1. Byte-exact CPU replay of all 7 arms, 224 Draft 2020-12 bundles, MAM-02 frontiers, and G1-G7 gates:
python experiments/compactrsi_mechanism_07/run_mechanism_07_prospective_npu.py --replay-only --out /tmp/mech07_replay

# 2. Deterministic Cohort A retrospective audit replay (Mech-05 + Mech-06, unpooled):
python experiments/compactrsi_mechanism_07/run_cohort_a_retrospective_audit.py --out /tmp/mech07_cohort_a.json

# 3. CPU fixture audit, 8/8 read-only Mech-04 pin check, zstd-19 billing, and 22-check tamper battery:
python experiments/compactrsi_mechanism_07/run_cpu_fixtures_and_lease.py --audit-only --out-audit /tmp/mech07_cpu_audit.json

# 4. Full lint & deterministic CI suite (Mechanism-01 through Mechanism-07 + contract/MAM-02):
ruff check experiments/compactrsi_mechanism_07 tests/test_compactrsi_mechanism_07_open_world_gate.py
python -m pytest -q tests/test_compactrsi_mechanism_07_open_world_gate.py \
  tests/test_compactrsi_mechanism_06_routing_generalization.py \
  tests/test_compactrsi_mechanism_05_prospective.py \
  tests/test_compactrsi_mechanism_04_n1n2.py \
  tests/test_compactrsi_mechanism_03_blc21.py \
  tests/test_compactrsi_mechanism_02_stagecraft.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py
```
