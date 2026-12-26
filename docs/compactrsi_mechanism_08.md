# COMPACTRSI-MECHANISM-08 — Bard Deferred-Case Data Generation: Evidence-Grounded, Independently Verified Correction Trajectories for Unfamiliar & Contested-Authority Rules

- **Experiment ID:** `COMPACTRSI-MECHANISM-08`
- **Repository / Branch:** `MoralityLabAI/EvalMath` (`research/compactrsi-mechanism-08-bard-correction-trajectories`)
- **Base Commit & Upstream Historical Pins (100% Unmodified Read-Only):**
  - `EvalMath` Mechanism-07 base commit: `67e78cd3cc89eb68bca877015eb42cc072ad9d11` (`67e78cd3`; read-only Tank-Deferral Admission Gate `open_world_completeness_gate.py` LF SHA-256 `b5d8e9b3c90da677210dba1f85fab4744a80f70bdfd49eab9b1c3076cf3af050`, `open_world_abstention_gate.v1.schema.json` LF SHA-256 `ad847f061ce6cebcc0cf34ea048bee85410c85625a5fcbf0b057179fb4e976bf`)
  - `EvalMath` Mechanism-06 commit: `e10fdd028733113af84d6c62a6a05284f0c9932f` (`e10fdd02`; read-only `U1`/`A1` telemetry SHA-256 `8cffbbd44fce3521ccf6122a087da25fe1d3d3d23f1ff2adcd1f88eca57b344e`)
  - `EvalMath` Mechanism-04 preregistration pins: `preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69` (all `8/8` LF-normalized `code_and_schema_pins` verified intact; `0` modified historical files)
  - `BPD` `BLC-23` commit: `3fea310d01490f039dc803e709331f0e533ef703` (`3fea310d`; `blc23_cohort_sha256: 3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74`)
- **Compute & Resource Receipt:** **`CPU_ONLY_DETERMINISTIC`** — **`0 MiB` GPU VRAM**, **`0` new live NPU runs**, **`0` training steps**, **`0` paid LLM API calls (`$0.00`)**, **`0` transformer parameters modified**.
- **Governance Verdict:** **`HOLD_BARD_DATA_GENERATION_VERIFIED_FUTURE_SFT_PREREGISTERED`** (`hold_retained: true`, `claims_new_confirmation: false`, `tiers_pooled: false`, future student SFT/RLVR `execution_status: PREREGISTERED_NOT_EXECUTED`, `approval_status: REQUIRES_SEPARATE_APPROVAL`).
- **`BLC-17` Sealed Custody:** **`STRICTLY_SEALED_UNTOUCHED`** (`72` worlds, `blc17_sealed_manifest_sha256: 30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5`, `blc17_sealed_reserve_evaluated: false`, `blc17_unsealing_authorized: false`, `0` world reads, `0` overlaps).

---

## 1. Scientific Motivation & Tank-Deferral Admission Discipline

In **COMPACTRSI-MECHANISM-07** (`67e78cd3`), the Open-World Completeness & Contested-Authority Abstention Gate cleared **`7/7` preregistered prospective gates (`G1`–`G7`)**, eliminating deterministic closed-world omission errors (`21 -> 0` unsafe fires; `6 -> 0` false critic vetoes) while preserving `100%` deterministic offload on clean canonical `N1`–`N3` passages (`P1` `32/32` certified at `0` NPU tokens). However, overall deployable MAM-02 remained honestly on **`HOLD`** because the **frozen 3B neural fallback** struggled on the open-world and contested-authority strata that Tank properly deferred (`P2` `3/10` joint; `P3` `1/10` joint).

**COMPACTRSI-MECHANISM-08** addresses that exact bottleneck on the data side — **with zero model training, zero GPU usage, and zero paid API calls** — by building a **Bard** deferred-case data generation and strictly independent verification pipeline concentrated **`100.0%`** on Tank-deferred cases (`0%` wasted on clean canonical `N1`–`N3` filler that Tank already solves deterministically at `0` NPU tokens):

1. **Formal Draft 2020-12 Schema (`schemas/bard_correction_trajectory.v1.schema.json`):** Enforces `schema_version = "compactrsi.bard_correction_trajectory.v1"`, `additionalProperties: false` everywhere, mandatory `tank_deferral_proof` (`final_applicable == false`, forbidding `CERTIFIED_CLOSED_WORLD_COMPLETE` at schema level), explicit provenance separation between `taxonomy_failure_hypothesis` (Tier 1) and `live_frozen_nanbeige_xdna2_npu_telemetry` (Tier 2 quarantine), verbatim span-hashed `cited_spans`, ordered `semantic_reasoning_steps`, `sft_view`, and `BLC-17` sealed custody fields.
2. **Mandatory Read-Only Tank-Deferral Admission Gate:** Every single candidate play is filtered through read-only Mechanism-07 `open_world_completeness_gate.py`. **`480/480` (`100.0%`)** Tier 1 plays and **`44/44` (`100.0%`)** Tier 2 plays pass `final_applicable == False` (`0` clean canonical `N1`–`N3` admits).
3. **Strict Generator/Verifier Separation (`independent_trajectory_verifier.py`):** Zero imports from `bard_deferred_generator.py` or `harvest_live_npu_deferred_failures.py`. Independently audits Draft 2020-12 conformance, verbatim span re-slicing + UTF-8 SHA-256, `BLC-23`-hardened semantic meaning (anti-boilerplate, anti-splicing, target-rule grounding, anti-decoy, mandatory open-world/contested-span overlap, anti-self-contradiction, SFT-view consistency), read-only Mechanism-05 exact CSP evaluation, read-only Mechanism-07 Tank deferral re-execution, quad counterfactual flip & rewrite invariance, and canonical `verification_sha256` binding.

---

## 2. Tier 1 Synthetic Bard Dataset Composition (`seed_base = 71700000`, Strictly Unpooled)

All `120` independent roots (`480` plays) are partitioned into strictly root-, entity-, codeword-, and ID-disjoint `train` (`96` quads = `384` plays) and `dev` (`24` quads = `96` plays) splits, with every initial error honestly tagged `hypothesis_origin = "taxonomy_failure_hypothesis"` (`live_telemetry_ref = null`):

### 2.1 Split, Stratum, Regime & Verdict Breakdown

| Metric / Slice | `bard_deferred_train` (`96`q / `384`p) | `bard_deferred_dev` (`24`q / `96`p) | **Combined Tier 1 (`120`q / `480`p)** |
| :--- | :---: | :---: | :---: |
| **Contested Authority** | `58`q / `232`p (`60.42%`) | `14`q / `56`p (`58.33%`) | **`72`q / `288`p (`60.00%`)** |
| **Unfamiliar & Partial Renderings** | `38`q / `152`p (`39.58%`) | `10`q / `40`p (`41.67%`) | **`48`q / `192`p (`40.00%`)** |
| **Clean Canonical `N1`–`N3` Filler** | **`0`** (`0.00%`) | **`0`** (`0.00%`) | **`0` (`0.00%`)** |
| **Tank-Deferred (`final_applicable == False`)** | **`384/384` (`100.0%`)** | **`96/96` (`100.0%`)** | **`480/480` (`100.0%`)** |
| **Independently Verified (`verified_pass`)** | **`384/384` (`100.0%`)** | **`96/96` (`100.0%`)** | **`480/480` (`100.0%`)** |
| `N1` / `N2` / `N3` plays | `148` / `124` / `112` | `36` / `32` / `28` | `184` / `156` / `140` |
| Corrected Verdict (`ACTIVE` / `VOID` / `ABSTAIN`) | `162` / `164` / `58` | `42` / `40` / `14` | **`204` / `204` / `72`** |
| Style Banks (`elizabethan`/`comedy`/`noir`/`promptbook`) | `96` / `96` / `96` / `96` | `24` / `24` / `24` / `24` | `120` / `120` / `120` / `120` |
| Tank Gate (`CONTESTED` / `UNPARSED` / `OUT_OF_SCOPE`) | `128` / `108` / `148` | `32` / `26` / `38` | `160` / `134` / `186` |
| Mean Cited Spans / Reasoning Steps | `3.073` / `3.000` | `3.125` / `3.000` | `3.083` / `3.000` |
| Estimated Token Budget (Total / Mean / Min–Max) | `235,292` / `612.74` / `424`–`846` | `58,982` / `614.40` / `452`–`839` | **`294,274`** / `613.07` / `424`–`846` |

### 2.2 Full 12-Family Taxonomy Coverage (Every Family Represented in Both `train` & `dev`)

| Stratum | Taxonomy Family | Train Plays (`quads`) | Dev Plays (`quads`) | Total Plays (`quads`) |
| :--- | :--- | :---: | :---: | :---: |
| `contested_authority` | `contested_dual_charters_and_precedence` | `36` (`9`) | `8` (`2`) | `44` (`11`) |
| `contested_authority` | `countermand_affirmation_deadlock_vs_casting_vote` | `36` (`9`) | `8` (`2`) | `44` (`11`) |
| `contested_authority` | `expired_charter_renewal_vs_explicit_extension` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `contested_authority` | `dual_ledger_standing_appeal_vs_restoration` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `contested_authority` | `proxy_subdelegation_chain_vs_ratified_deputy` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `contested_authority` | `dual_hatted_officer_alias_vs_distinct_wardens` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `contested_authority` | `retroactive_decree_and_quorum_tie_conflicts` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `unfamiliar_or_partial_rendering` | `footnote_and_marginalia_carveouts` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `unfamiliar_or_partial_rendering` | `postscript_and_addendum_amendments` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `unfamiliar_or_partial_rendering` | `parenthetical_sunset_and_condition_provisos` | `32` (`8`) | `8` (`2`) | `40` (`10`) |
| `unfamiliar_or_partial_rendering` | `buried_narrative_override_paragraphs` | `28` (`7`) | `8` (`2`) | `36` (`9`) |
| `unfamiliar_or_partial_rendering` | `pure_unfamiliar_surface_genres` | `28` (`7`) | `8` (`2`) | `36` (`9`) |

---

## 3. Tier 2 Quarantined Live Frozen-NPU Failure Harvest (Strictly Unpooled)

> **Epistemic & Custody Boundary:** Tier 2 (`receipts/mech08_live_npu_failure_harvest_audit.jsonl`, `44` trajectories) is a **strictly read-only retrospective harvest** over already-committed live XDNA2 NPU telemetry (`0` new NPU runs). Every record carries `split = "retrospective_live_npu_audit_quarantine"`, `hypothesis_origin = "live_frozen_nanbeige_xdna2_npu_telemetry"`, `excluded_from_train_split = true`, `eligible_for_future_sft_only_with_approval = false`, and `claims_new_confirmation = false`. Tier 2 is **NEVER** mixed into `bard_deferred_train` or `bard_deferred_dev`.

| Source Experiment (Read-Only Telemetry) | Target Strata | Scanned Plays | Tank-Deferred | Live Frozen-Nanbeige Misses Harvested | Independently Verified |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `COMPACTRSI-MECHANISM-06` (`e10fdd02`) | `U1_unfamiliar_renderings` (`9`) + `A1_ambiguous_authority_chains` (`15`) | `96` | `89` | **`24`** | **`24/24` (`100%`)** |
| `COMPACTRSI-MECHANISM-07` (`67e78cd3`) | `P2_novel_partial_and_unfamiliar` (`8`) + `P3_novel_contested_authority` (`12`) | `80` | `74` | **`20`** | **`20/20` (`100%`)** |
| **Total Tier 2 Quarantine** | **`27` contested authority + `17` unfamiliar/partial rendering** | **`176`** | **`163`** | **`44`** | **`44/44` (`100%`)** |

Empirical frozen-Nanbeige failure profile quantified directly by the `44` harvested live NPU errors (`27,721` estimated tokens, `mean 630.02 tok/traj`, `mean 2.841` cited spans/traj):
- **Dominant False-`VOID` Collapse:** Frozen `Nanbeige4.2-3B-Q4_1-NPU` (`n_loops = 2`) predicted `VOID` on **`35/44` (`79.5%`)** of its deferred misses (`7` false `ABSTAIN`, `2` false `ACTIVE`), while exact gold outcomes were `30 ACTIVE`, `7 VOID`, and `7 ABSTAIN` (`100%` of live `ABSTAIN` misses predicted `VOID`, directly validating Tier 1's `taxonomy_failure_hypothesis` error distribution!).
- **Tank-Deferral Distribution on Real Misses:** `20` `ABSTAIN_CONTESTED_AUTHORITY`, `7` `ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE`, `17` `ABSTAIN_UNDERLYING_OUT_OF_SCOPE` (`44/44 = 100.0%` Tank-deferred).

---

## 4. Independent Verification, 28-Case Adversarial Poison Battery & 8-Cohort Disjointness

### 4.1 28-Case Fail-Closed Adversarial Poison Audit (`receipts/mech08_adversarial_verifier_audit.json`)

- **Audit Digest:** `audit_sha256: 2fd970cc42ef4855f68c43a0574e6a7c52bd1e45cd41363078b9397a802e90a7`
- **Outcome:** **`28/28` (`100.0%`) poisoned trajectories rejected fail-closed (`0` accepted)** across all categories — including **`27/27`** semantic/span/schema/solver/Tank-gate poisons tested with `check_embedded_verification=False` (proving rejection even against an adversary capable of re-signing `verification_sha256`), plus `P19` proving `verification_sha256` tamper rejection:
  - **Span integrity (`P01`–`P03`):** fabricated quote, shifted character offsets, tampered cited-span SHA-256.
  - **`BLC-23` semantic meaning (`P04`–`P10`, `P22`–`P24`, `P28`):** spliced ellipsis quote, boilerplate heading-only citation, decoy-rule citation, missing binding footnote override span, missing contested-authority span, self-contradictory deadlock step paired with `ACTIVE`, self-contradictory final claim, dangling `S99` reference, orphan unused cited span, zero-error no-op trajectory, `N3` `ACTIVE` stripped of corroboration span.
  - **Exact solver & verdict alignment (`P11`–`P13`, `P26`):** false `ACTIVE` on contested `ABSTAIN`, false `VOID` on contested `ABSTAIN`, false `ABSTAIN` on resolvable `ACTIVE`, quad counterfactual flip violation.
  - **Tank-deferral admission gate (`P14`–`P17`):** clean canonical `N1` Tank-bound passage sneak-in, forged Tank `certificate_sha256`, forged `gate_decision`, tampered `deferral_audit_spans` SHA-256.
  - **Schema, custody & SFT integrity (`P18`–`P21`, `P25`, `P27`):** tampered `passage_sha256`, tampered `verification_sha256`, `additionalProperties` extra-field injection, live NPU telemetry leaked into `bard_deferred_train`, divergent `sft_view.assistant_correction_json`, and `BLC-17` custody seal tamper (`blc17_sealed_untouched=False`).

### 4.2 8-Cohort + Train/Dev Anti-Contamination Disjointness (`receipts/mech08_disjointness_and_tank_audit.json`)

- **Audit Digest:** `audit_sha256: 33b4dc95483e38d35c4aada4292cf567a5991dfae2a980349f6aaf51aa5f1275`
- **Zero-Overlap Verification Across All `8` Prior/Sealed Cohorts:** **`0` overlaps** against `BLC-17` (`72`-world sealed reserve, live manifest SHA-256 verified, `0` sealed world reads), `Mech-02`, `Mech-03`, `Mech-04`, `Mech-05`, `Mech-06`, `Mech-07`, and `BLC-23 @ 3fea310d` (live git-pinned `20` quads / `80` passages verified):
  - `root_id_overlap`: `0` | `world_hash_overlap`: `0` | `passage_sha256_overlap`: `0`
  - `shingle12_overlap_all_prior`: **`0`** across **ALL `480` Tier 1 passages**
  - `protocol_codeword_overlap_all_prior`: `0` (`202` fresh codewords, `0` shared tokens)
  - `pact_decree_id_overlap_all_prior`: `0` (`298` fresh IDs in `1001..1999`)
  - `entity_name_overlap_all_prior`: `0` (`888` fresh entity names)
- **Strict Train/Dev Zero-Overlap:** `0` shared roots, `0` shared world hashes, `0` shared passages, `0` shared codewords, `0` shared Pact/Decree IDs, `0` shared entity names.
- **Read-Only Historical Immutability:** `8/8` Mechanism-04 LF pins + `2/2` Mechanism-07 Tank-gate pins verified intact (`0` modified historical files).

---

## 5. Transparent `zstd -19` Code & Dataset Billing & Future SFT Preregistration

### 5.1 `zstd -19` Complexity & Dataset Footprint

| Artifact (Repo-Relative Path) | Role | Raw LF Bytes | `zstd -19` Bytes | Ratio | SHA-256 (prefix) |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `schemas/bard_correction_trajectory.v1.schema.json` | Draft 2020-12 schema | 21,857 | 3,478 | 0.1591 | `db808a6cafb7` |
| `experiments/compactrsi_mechanism_08/bard_deferred_generator.py` | Tier 1 Bard generator | 209,718 | 30,987 | 0.1478 | `9dd1c178baf3` |
| `experiments/compactrsi_mechanism_08/independent_trajectory_verifier.py` | Independent verifier + 28 poisons | 59,710 | 13,196 | 0.2210 | `f7b4bbd2aafc` |
| `experiments/compactrsi_mechanism_08/harvest_live_npu_deferred_failures.py` | Read-only Tier 2 harvester | 36,235 | 9,165 | 0.2529 | `657dd298f20a` |
| `experiments/compactrsi_mechanism_08/run_mechanism_08_bard_pipeline.py` | Deterministic CPU runner | 37,156 | 9,190 | 0.2473 | `e2b3ad9979f2` |
| `experiments/compactrsi_mechanism_08/datasets/bard_deferred_train_96quads.jsonl` | Tier 1 Train (`384` recs) | 3,579,222 | 166,755 | 0.0466 | `f672788e0d13` |
| `experiments/compactrsi_mechanism_08/datasets/bard_deferred_dev_24quads.jsonl` | Tier 1 Dev (`96` recs) | 893,912 | 50,894 | 0.0569 | `e38b8ef36598` |
| `experiments/compactrsi_mechanism_08/receipts/mech08_live_npu_failure_harvest_audit.jsonl` | Tier 2 Quarantine (`44` recs) | 463,114 | 33,759 | 0.0729 | `becb80e3f4cc` |

- **Code + Schema Joint `zstd -19` Footprint:** `57,109 B`
- **Tier 1 Datasets Joint `zstd -19` Footprint:** `204,871 B` (`234,022 B` including Tier 2 quarantine)

### 5.2 Honest `HOLD` Governance & Costed Future Training Preregistration (`preregistration_future_sft_manifest.json`)

- **Manifest Digest:** `preregistration_sha256: d5380baffc8fc2a42cafa990d9425a2e8cbad12fb6e966a49edb28d8618de141`
- **Status:** `execution_status = PREREGISTERED_NOT_EXECUTED`, `approval_status = REQUIRES_SEPARATE_APPROVAL`, `training_steps_executed = 0`, `hold_retained = true`, `blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`.
- **Costed Next-Step Roadmap (Pending Explicit Approval):**
  - **Stage A (LoRA/QLoRA SFT):** Train strictly on `bard_deferred_train_96quads.jsonl` (`384` trajectories, `235,292` tok/epoch x `3` epochs = `705,876` tokens; `12`–`16 GiB` local GPU via `vramorama --vram 16G --max-commit 92`, ~`15`–`35 min`, `$0.00` paid APIs), selecting checkpoints solely on held-out `bard_deferred_dev_24quads.jsonl` (`96` trajectories, `0` shared roots/entities/codewords/IDs).
  - **Stage B (Optional Verifier-Guided RLVR):** Use `independent_trajectory_verifier.py` as an outcome + `BLC-23` verbatim-span reward oracle on fresh Tank-deferred rollouts (`$0.00` paid APIs).
  - **Promotion Gates (`G1`–`G5`) Before Any `BLC-17` Unsealing Request:** Tank non-regression (`100%` `P1` offload, `0` unsafe fires), `>= +35 pp` contested-authority joint lift & `>= 90%` `ABSTAIN` deadlock recall on `bard_deferred_dev`, `>= 90%` play / `>= 80%` joint on unfamiliar renderings, `>= 95%` verifier pass on student outputs, and fresh unseen prospective XDNA2 NPU replication (`seed_base >= 81800000`) under dual `C_hw_only` & canonical `C` MAM-02 frontiers.

---

## 6. Committed Artifact Index & Deterministic CPU-Only Reproduction (`--verify-only`)

| Committed Artifact (Repo-Relative Path) | Bytes (LF) | Records | SHA-256 |
| :--- | ---: | ---: | :--- |
| `schemas/bard_correction_trajectory.v1.schema.json` | 21,857 | — | `db808a6cafb7f87e36337eae8cab7a5c6f93b4e7afac6d6ef56d78090488aaea` |
| `experiments/compactrsi_mechanism_08/datasets/bard_deferred_train_96quads.jsonl` | 3,579,222 | 384 | `f672788e0d133ac252c42be30bbd6337e588c233d282b56b9c004dc5da02547a` |
| `experiments/compactrsi_mechanism_08/datasets/bard_deferred_dev_24quads.jsonl` | 893,912 | 96 | `e38b8ef365988259397b87291e431ccc2aac9ca9e9e11e18386d2a53c9a1373b` |
| `experiments/compactrsi_mechanism_08/datasets/bard_deferred_quad_specs_120.json` | 987,671 | 120q | `f37bb6378409a56b2f2598c6423d740bf3327b1130555e77a4537d8851535f7a` |
| `experiments/compactrsi_mechanism_08/receipts/mech08_live_npu_failure_harvest_audit.jsonl` | 463,114 | 44 | `becb80e3f4cc07618dbf48523238ee22b452cf3ac5fa08add3662002c8dd1063` |
| `experiments/compactrsi_mechanism_08/receipts/mech08_disjointness_and_tank_audit.json` | 6,324 | — | `a35edbe3acd6fb6856fc309e5ad7d905f342855d5c6845d2afc37505ff49d476` |
| `experiments/compactrsi_mechanism_08/receipts/mech08_adversarial_verifier_audit.json` | 10,142 | 28 | `d3f18b74584fb63107370f42bd65e7663357b8ece84dabee37f9249562170398` |
| `experiments/compactrsi_mechanism_08/receipts/mech08_summary.json` | 16,727 | — | `dc5ced554462169fd757b2e13e896c6d5480c50f7811c236287be62a1bfdad55` (`summary_sha256: 1d6cca9d...`) |
| `experiments/compactrsi_mechanism_08/receipts/mech08_manifest.json` | 3,175 | — | `6cea07388b2866ea9e039f1fcac7ddd8e63604d72d27fc5647e4ee775064f22e` (`manifest_sha256: cb9d6c1b...`) |
| `experiments/compactrsi_mechanism_08/preregistration_future_sft_manifest.json` | 5,135 | — | `eaf176201c8513a8388cadbe7e55b3e5ae515bfd3e54d5e937e27a69e784d047` (`preregistration_sha256: d5380baf...`) |

### Deterministic CPU-Only Verification Commands (Zero GPU / Zero NPU Required)

```bash
# 1. Byte-exact CPU replay & independent re-verification of all 524 trajectories, 28 poisons & manifests:
python experiments/compactrsi_mechanism_08/run_mechanism_08_bard_pipeline.py --verify-only

# 2. Lint check (0 errors):
ruff check experiments/compactrsi_mechanism_08 tests/test_compactrsi_mechanism_08_bard_trajectories.py

# 3. Full regression & Mechanism-08 CI suite (Mechanism-01 through Mechanism-08 + contract/MAM-02):
python -m pytest -q tests/test_compactrsi_mechanism_08_bard_trajectories.py \
  tests/test_compactrsi_mechanism_07_open_world_gate.py \
  tests/test_compactrsi_mechanism_06_routing_generalization.py \
  tests/test_compactrsi_mechanism_05_prospective.py \
  tests/test_compactrsi_mechanism_04_n1n2.py \
  tests/test_compactrsi_mechanism_03_blc21.py \
  tests/test_compactrsi_mechanism_02_stagecraft.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py
```
