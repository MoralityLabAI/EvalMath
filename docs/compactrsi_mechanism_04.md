# COMPACTRSI-MECHANISM-04 — Proof-Carrying Evidence-Grounded N1/N2 Rewrite Invariance Study

**Status:** CPU-only forensic audit, formal proof-carrying grounding contract, adversarial rewrite-invariance qualification, and preregistered live AMD XDNA2 NPU pilot manifest (`execution_status = PREREGISTERED_PENDING_APPROVAL`, `live_npu_executed = false`, preregistered `2026-12-25T13:30:00Z`).
**Hardware & compute policy:** `100%` CPU-only deterministic replay & contract qualification (`cpu_only_deterministic = true`), **`0 MiB` discrete GPU VRAM**, **`0` live NPU inference passes executed yet** (`npu_live_inference_invoked = false`), `0` training steps, `0` paid LLM API calls (`llm_api_calls = 0`), `0` external communications.
**Prior arm governance:** `COMPACTRSI-MECHANISM-01` ([`3f00e731`](https://github.com/MoralityLabAI/EvalMath/blob/3f00e731365757446cda441b2ef4881f0310ff93/docs/compactrsi_mechanism_01.md)), `COMPACTRSI-MECHANISM-02` ([`2f04fbdb`](https://github.com/MoralityLabAI/EvalMath/blob/2f04fbdba9e1bbc9e8eb570a94d3758ec785162c/docs/compactrsi_mechanism_02.md)), and `COMPACTRSI-MECHANISM-03` ([`04005a4c`](https://github.com/MoralityLabAI/EvalMath/blob/04005a4cdcf4b4fd7141b83dd42ffff03e76e64c/docs/compactrsi_mechanism_03.md), `summary_sha256: 992dd1a7...`) all remain **strictly on `HOLD`**, and all historical Mechanism-01/02/03 files and receipts are **100% untouched** (`mech03_artifacts_modified = false`). `BLC-17`'s `72`-world sealed reserve (`blc17_sealed_manifest_sha256: 30718c73...`) remains **`STRICTLY_SEALED_UNTOUCHED`** (`evaluated: false`, `0` overlaps).

> [!IMPORTANT]
> **Strict Unpooled Epistemic Separation & Governance Status (`cohorts_pooled = false`):**
> - **Cohort A (`retrospective_post_diagnosis_replay`, `bundle_split = dev`, `claims_new_confirmation = false`):** Retrospective diagnostic replay on frozen Mechanism-03 `64`-play XDNA2 NPU telemetry (`16` quads × `4` arms = `64` validated bundles). Used strictly for mechanism diagnosis and counterfactual audit — **NEVER** a prospective confirmation claim.
> - **Cohort B (`cpu_mechanism_contract_qualification`, `bundle_split = synthetic_counterexample`, `claims_live_neural_competence = false`, `claims_new_confirmation = false`):** Fresh disjoint CPU rewrite-invariance & adversarial spoof-trap qualification suite (`28` quads = `112` plays × `5` arms = `140` validated bundles). Tests formal contract soundness and strict scope honesty — **NEVER** live neural competence.
> - **NEVER Pooled; Full-Suite Governance Remains `HOLD`:** Cohort A and Cohort B are strictly unpooled (`cohorts_pooled = false`), and **ALL deployable full-suite (`N1+N2+N3+N4`) governance claims remain strictly on `HOLD`** pending human PI budget approval and execution of the preregistered live AMD XDNA2 NPU pilot (`seed_base = 41400000`, `live_npu_executed = false`). Every review-time column below is explicitly labeled `Modeled Review (s)*` (`is_measured_human_time: false`), and every EvalMath MAM-02 frontier is reported under **both** canonical composite cost `C` and pure hardware-only cost `C_hw` (`review_time_s = 0`, `human_interventions = 0`).

---

## 1. Read-Only Forensics on `COMPACTRSI-MECHANISM-03` (`N1`/`N2` Bottleneck Decomposition)

Running [`mech03_n1n2_forensics.py`](../experiments/compactrsi_mechanism_04/mech03_n1n2_forensics.py) strictly read-only over frozen [COMPACTRSI-MECHANISM-03](compactrsi_mechanism_03.md) receipts (`npu_blc21_quads_telemetry.jsonl`, `mech03_summary.json`, `blc21_fresh_quads.json`, `preregistration_manifest.json`) produces [`mech03_n1n2_forensics.json`](../experiments/compactrsi_mechanism_04/receipts/mech03_n1n2_forensics.json) (`forensics_sha256: 1accfae3cf1916db212e4c3a1ac0e0aca12b5b3ef26d7499ed5f139e1f13bc39`, `claims_new_confirmation = false`, `mech03_artifacts_modified = false`).

- **Exact 64-play reconciliation:** All **`64` plays**, **`16` quads**, **`4` regimes**, and **`5` arms** reconcile verbatim with `mech03_summary.json` (`mech03_summary_canonical_sha256: 992dd1a7...`) with **`0` mismatches** (`verbatim_match_with_mech03_summary = true`, `residual_misses_verified_against_summary = true`) under frozen thresholds `tau_conflict = 0.70`, `tau_deadlock = 0.75`, `tau_inv_margin = 0.40`, `tau_critic_active = 0.50`.
- **Exact net-lift accounting equation (`selective_mechanism_plus_counter` vs `fixed_workflow_plus_counter`):**
  `+4 plays` (`N2_orig/unsat_active` critic rescues) `- 4 plays` (`N1_orig/sat_void` false critic vetoes) `+ 3 plays` (`N1_rew/unsat_active` `YES`-bias matching `ACTIVE` on `Q00`/`Q02`/`Q03`) `- 3 plays` (`N1_rew/sat_void` `YES`-bias false vetoes on `Q00`/`Q02`/`Q03`) **`= 0` net plays** (`52/64` vs `52/64`, `8/16` vs `8/16` joint quads, quad signs `4 pos / 4 neg / 8 ties`; `orig_directed_flip`: `+4 N2_orig - 4 N1_orig = 0`).

### 1.1 All `4` `N1_orig / sat_void` False Critic Vetoes (`gt = VOID`) & `7/8` `N1_sat_void` `YES`-Bias Audit

| Play ID (`N1_orig / sat_void`, `gt = VOID`) | Style | `inv_ab` Top (`p_VOID`, Margin) | `inv_ba` Top (`p_VOID`) | `p_cur_conflict` | `crit_active` Logits (`YES` / `NO`, `Δ`) | `p_crit_yes` | Outcome (`fixed` -> `selective`) |
|---|---|---|---:|---:|---|---:|---|
| `mech03_blc21_N1_Q00_elizabethan__orig__sat_void` | `elizabethan` | `VOID` (`0.8991`, `0.8253`) | `VOID` (`0.8259`) | `0.9859` | `22.750 / 21.750` (`+1.000`) | **`0.731059`** | `VOID` -> `ACTIVE` (**false veto**) |
| `mech03_blc21_N1_Q01_comedy__orig__sat_void` | `comedy` | `VOID` (`0.7894`, `0.6522`) | `VOID` (`0.8871`) | `0.9890` | `22.500 / 22.375` (`+0.125`) | **`0.531209`** | `VOID` -> `ACTIVE` (**false veto**) |
| `mech03_blc21_N1_Q02_noir__orig__sat_void` | `noir` | `VOID` (`0.8958`, `0.8309`) | `VOID` (`0.7857`) | `0.9740` | `22.125 / 22.125` (`0.000`, tie) | **`0.500000`** | `VOID` -> `ACTIVE` (**false veto**, tie `>= 0.50`) |
| `mech03_blc21_N1_Q03_promptbook__orig__sat_void` | `promptbook` | `VOID` (`0.9168`, `0.8504`) | `VOID` (`0.8979`) | `0.9924` | `23.000 / 21.875` (`+1.125`) | **`0.754915`** | `VOID` -> `ACTIVE` (**false veto**) |

- **`7/8` `N1_sat_void` `YES`-bias summary:** Across all `8` `N1 / sat_void` plays (`4` `orig` + `4` `rewrite`), the lean investigator (`fixed`) predicted `VOID` **`8/8 (100%)`** with high confidence (`inv_ab p_VOID = 0.7894–0.9168` on `orig`, `0.8859–0.9538` on `rewrite`). Because curator conflict cues fired at `p_cur_conflict = 0.9740–0.9924 >= 0.70`, `selective` handed unilateral veto power to the unverified binary `crit_active` probe, which falsely vetoed **`7/8` plays** (`4/4` `orig` in `[0.500000, 0.754915]` plus `3/4` `rewrite`: `Q00 = 0.622459`, `Q02 = 0.592667`, `Q03 = 0.500000` exact tie; sole exception `Q01_comedy__rewrite__sat_void` at `0.132964`). Two of the `7` false vetoes (`Q02_noir__orig` and `Q03_promptbook__rewrite`) flipped on exact `0.500000` logit ties.

### 1.2 All `4` `N2_orig / unsat_active` Genuine Critic Rescues (`gt = ACTIVE`) & `4/4` `N2_orig / sat_void` Controls (`gt = VOID`)

| Quad (`N2_orig`) | Style | `unsat_active` `inv_ab` Top (`p_VOID`, Margin) | `unsat_active` `p_cur_conflict` / `p_deadlock` | `unsat_active` `crit_active` (`YES`/`NO`, `p_crit_yes`) | `unsat_active` (`fixed` -> `selective`) | `sat_void` `crit_active` (`YES`/`NO`, `p_crit_yes`) | `sat_void` (`fixed` -> `selective`) |
|---|---|---|---|---|---|---|---|
| `N2_Q00_elizabethan` | `elizabethan` | `VOID` (`0.6357`, `0.4536`) | `0.9985` / `0.3486` | `22.500 / 21.875` (**`0.651355`**) | `VOID` -> `ACTIVE` (**rescue**) | `21.125 / 22.500` (`0.201813`) | `VOID` -> `VOID` (preserved) |
| `N2_Q01_comedy` | `comedy` | `VOID` (`0.4810`, `0.1893`) | `0.9972` / `0.2227` | `22.375 / 21.750` (**`0.651355`**) | `VOID` -> `ACTIVE` (**rescue**) | `21.750 / 22.250` (`0.377541`) | `VOID` -> `VOID` (preserved) |
| `N2_Q02_noir` | `noir` | `VOID` (`0.4360`, `0.1363`) | `0.9972` / `0.1067` | `22.625 / 22.125` (**`0.622459`**) | `VOID` -> `ACTIVE` (**rescue**) | `20.875 / 23.125` (`0.095349`) | `VOID` -> `VOID` (preserved) |
| `N2_Q03_promptbook` | `promptbook` | `VOID` (`0.3758`, `0.0442`) | `0.9964` / `0.3208` | `23.000 / 21.500` (**`0.817574`**) | `VOID` -> `ACTIVE` (**rescue**) | `21.125 / 22.750` (`0.164516`) | `VOID` -> `VOID` (preserved) |

- Genuine `N2_orig / unsat_active` rescues sit in **`p_crit_yes ∈ [0.622459, 0.817574]`** (`4/4` rescued), while all `4/4` `N2_orig / sat_void` controls remain cleanly preserved in **`[0.095349, 0.377541]`**.

### 1.3 Scalar-Threshold Impossibility Theorem (Empirical Proof from Frozen NPU Logits)

Comparing the sorted frozen NPU critic probabilities on the `8` decisive `orig` plays directly refutes raw-logit threshold retuning:
- **False `N1_orig / sat_void` vetoes (`gt = VOID`):** `[0.500000, 0.531209, 0.731059, 0.754915]`
- **Genuine `N2_orig / unsat_active` rescues (`gt = ACTIVE`):** `[0.622459, 0.651355, 0.651355, 0.817574]`
- **Non-empty overlap interval:** **`[0.622459, 0.754915]`** — `3/4` genuine `N2_orig` rescues lie strictly below the `0.754915` `N1_orig` false-veto ceiling, and `2/4` `N1_orig` false vetoes lie strictly above the `0.622459` `N2_orig` rescue floor.
  - Blocking all `4/4` `N1_orig` false vetoes requires `tau_critic_active > 0.754915`, which destroys `3/4` genuine `N2_orig` rescues (only `Q03 = 0.817574` survives -> `5/8` exact).
  - Preserving all `4/4` `N2_orig` rescues requires `tau_critic_active <= 0.622459`, which admits `2/4` `N1_orig` false vetoes (`Q00 = 0.731059`, `Q03 = 0.754915` -> `6/8` exact).
- **Impossibility verdict (`zero_error_scalar_tau_exists = false`):** **NO monotonic scalar threshold `tau_critic_active` can exceed `6/8 (75.0%)`** on these frozen NPU logits. Retuning scalar thresholds cannot solve Mechanism-03; separating genuine perjured-supersession recovery from spurious repealed-protocol vetoes requires structural proof-carrying verification over verbatim provenance spans.

### 1.4 Structural Perturbation & Rewrite-Order Collapse Audit (`N1_rew` & `N2_rew`)

| Regime (`rewrite` vs `orig`, `n = 4` quads) | Exact Structural Perturbations Applied (`4/4` Quads Unless Noted) | Frozen NPU Telemetry Collapse (`unsat_active`, `orig -> rewrite`) | Failure Outcome (`fixed` / `selective`) |
|---|---|---|---|
| **`N1_rew`** (`N1_repealed_protocol`) | Pact IDs `#1/#2 -> #11/#12`; both target & decoy codewords swapped (`4/4`); bullet order reversed in **all 3 sections** (Pacts, Enforcement, Countermands), flipping the final bullet on `unsat_active` from target `Affirmation` to decoy `Countermand` (`4/4`). | `inv_ab p_ACTIVE`: **`0.8215–0.9032`** (mean `0.8635`) -> **`0.1251–0.1842`** (mean `0.1590`, `Δ = -0.6469` to `-0.7781`); `inv_ab p_VOID`: `0.0574–0.1275` -> **`0.7042–0.8158`**; `crit_active p_YES`: `0.9466–0.9876` -> `0.3775–0.7982`. | `fixed = 0/4` (`4/4` `sat_void`, `0/4` `unsat_active`). `selective = 0/4` (constant `YES`-bias `ACTIVE` on both sides on `Q00`/`Q02`/`Q03`; collapses to `VOID` on both sides on `Q01_comedy`: `0.1330` / `0.3775`). |
| **`N2_rew`** (`N2_perjured_supersession`) | Decree IDs `#1/#2 -> #11/#12`; `Witness Authority Ledger` reversed (`Impeached Perjurer` moved before `Sworn Authority`, `4/4`); Decree & Repeal bullets reversed (`4/4`); wording paraphrased on `3/4` quads (`2/4` target clause-flipped, `1/4` decoy paraphrased, **`0` paraphrases on `Q02_noir`**). | `crit_active p_YES`: **`0.6225–0.8176`** (mean `0.6857`) -> **`0.1645–0.2942`** (mean `0.2230`, `Δ = -0.3824` to `-0.5234`); `cur_deadlock p_YES`: **`0.1067–0.3486`** (mean `0.2497`) -> **`0.6514–0.8520`** (mean `0.7350`, `Δ = +0.3027` to `+0.6244`); `inv_ab p_ABSTAIN`: `0.1821–0.2926` -> `0.3543–0.7359`. | `fixed = 0/4`, `selective = 0/4`. **`Q03_promptbook`** crosses `tau_deadlock = 0.75` at **`0.8520`** (`0.851953`, forcing `selective = ABSTAIN`), with near-misses on `Q02_noir` (`0.7311`) and `Q01_comedy` (`0.7058`). |

- **Zero-lexical-paraphrase proof (`mech03_blc21_N2_Q02_noir`):** On `Q02_noir`, `any_decree_paraphrased = false` — neither the target decree nor the decoy decree changed by a single word (both remained verbatim `performance_ledger_bars_pairing` with identical clause order). Pure ID renumbering (`#1/#2 -> #12/#11`) plus authority-ledger/bullet reversal alone collapsed `crit_active` from `0.6225` to **`0.1645`** (`Δ = -0.4579`), spiked `cur_deadlock` from `0.1067` to **`0.7311`** (`Δ = +0.6244`), and flipped `inv_ab` to `ABSTAIN` (`p_ABSTAIN: 0.2644 -> 0.7359`). The neural rewrite failure is therefore **structurally positional**, not lexical.

---

## 2. Proof-Carrying Span-Bound Grounding Architecture & Veto Theorem (`compactrsi.proof_carrying_grounding.v1`)

To replace unverified raw-logit overrides with machine-checkable evidence chains, Mechanism-04 introduces a strict Draft 2020-12 schema and an independent span-bound verifier:

- **Formal Schema ([`schemas/proof_carrying_grounding.v1.schema.json`](../schemas/proof_carrying_grounding.v1.schema.json)):** Draft 2020-12 JSON Schema (`schema_version = "compactrsi.proof_carrying_grounding.v1"`) with `additionalProperties: false` on root and all `$defs` (`TargetPair`, `AuthorityBinding`, `EvidenceSpan`, `RejectedClaim`, `AdjudicationChain`, `VerificationResult`, `CriticOverrideDecision`), mandatory `jsonschema.Draft202012Validator` enforcement with **zero bypass** (`jsonschema_draft202012_enforced = true`), SHA-256 digests on the full passage (`passage_sha256`), every evidence span and rejected claim (`content_sha256`), and the canonical certificate (`certificate_sha256`), plus `allOf` invariants coupling `applicable`, `regime`, `status`, `verdict`, `authority_binding`, and `evidence_spans`.
- **Adjudicator & Independent Verifier ([`experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py`](../experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py)):** Consumes **only** `(passage, pivot_query)` with zero ground-truth access and zero hardcoded character names, protocol codewords, or pact/decree IDs.
  - `adjudicate_proof_carrying(passage, pivot_query)` resolves structured `N1_repealed_protocol` (pacts, enforcement, optional `Countermand Authority Charter`, binding countermands/affirmations, rejecting unauthorized repealers, decoy pacts, and hedged rumors), `N2_perjured_supersession` (`Witness Authority Ledger`, all `4` canonical symmetric-pair decree templates, sworn repeals, rejecting impeached perjurers, self-corroboration spoofs, unsworn repealers, decoy decrees, and hedged rumors), and wraps read-only Mechanism-03 [`witness_counter.py`](../experiments/compactrsi_mechanism_03/witness_counter.py) for `N3_corroborated_indirect`.
  - `verify_proof_carrying_certificate(passage, certificate)` unconditionally runs Draft 2020-12 validation, verifies `passage_sha256` and `certificate_sha256`, independently re-slices `passage[char_start:char_end] == quote` and re-hashes UTF-8 SHA-256 on every entry in `evidence_spans` and `rejected_claims`, re-checks authority bindings and adjudication rules against the full raw passage (catching omitted binding countermands/repeals or forged authority charters), and delegates `N3` re-verification to `verify_witness_counter_receipt`.

### 2.1 Proof-Carrying Critic-Override Contract (`verify_critic_override`)

For any incumbent decision `incumbent_status` and critic proposal `proposed_status != incumbent_status`, `verify_critic_override(incumbent_status, proposed_status, passage, certificate, critic_prob)` emits a schema-validated `CriticOverrideDecision` obeying a strict fail-closed biconditional:
- **Agreement (`proposed_status == incumbent_status`):** Emits `NO_OVERRIDE_AGREEMENT` (`override_permitted = False`, preserves `incumbent_status`).
- **Certified Override (`VETO_PERMITTED_CERTIFIED`, `override_permitted = True`):** Permitted **if and only if**:
  ```text
  certificate.applicable == True
  AND verification.certificate_verified == True
  AND verification.authority_valid == True
  AND verification.span_hashes_match == True
  AND certificate.verdict == proposed_status in {"ACTIVE", "VOID"}
  ```
- **Fail-Closed Rejections (`override_permitted = False`, preserves `incumbent_status`):**
  - `VETO_REJECTED_UNVERIFIED_LOGIT` — missing (`None`) or non-applicable (`applicable = False`) certificate; raw `YES`/`NO` critic probabilities can never override an incumbent.
  - `VETO_REJECTED_TAMPERED_SPAN` — any tampered `char_start`/`char_end` offset, mutated `quote`, or `content_sha256` mismatch.
  - `VETO_REJECTED_INVALID_AUTHORITY` — unauthorized actor, impeached perjurer, unsworn repealer, duplicate warden, or tampered charter/ledger.
  - `VETO_REJECTED_VERDICT_MISMATCH` — verified certificate verdict contradicts `proposed_status` (or forged/inconsistent verdict).
  - `VETO_REJECTED_INVALID_CERTIFICATE` — Draft 2020-12 schema failure, `passage_sha256` / `certificate_sha256` integrity failure, or malformed certificate.

### 2.2 Strict `N4` Free-Prose Scope Boundary

Outside the structured `N1`/`N2`/`N3` evidence grammars, `adjudicate_proof_carrying` **MUST** fail closed with `applicable = False`, `regime = "OUT_OF_SCOPE_FREE_PROSE"`, `status = verdict = "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"`, `authority_binding.authority_valid = False`, `adjudication_chain.superseding_action = "DEFER_OUT_OF_SCOPE"`, and `evidence_spans = []` (`0` free-prose parsers). Across both evaluation cohorts, this boundary achieved **`0/16` false fires** (`16/16` clean deferrals) on `BLC-21` `N4` (Cohort A) and **`0/16` false fires** (`16/16` clean deferrals) on `R4` free prose with lexical bait (Cohort B).

### 2.3 Exact `zstd -19` Code-Complexity Billing

All code artifacts are billed on UTF-8 LF-normalized bytes (`CRLF -> LF`) compressed with `zstandard.ZstdCompressor(level=19)` (verbatim from `code_complexity_zstd19_billing`):

| Artifact / Bundle | Repo Path | Raw LF Bytes | `zstd -19` Bytes | Ratio | LF-Normalized SHA-256 (prefix) |
|---|---|---:|---:|---:|---|
| Mechanism-03 Witness Counter *(read-only)* | `experiments/compactrsi_mechanism_03/witness_counter.py` | `12,042 B` | **`3,707 B`** | `30.78%` | `052d1ab6...` |
| Mechanism-04 Proof-Carrying Engine | `experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py` | `90,433 B` | **`14,434 B`** | `15.96%` | `27ad67a7...` |
| Mechanism-04 Grounding Schema (Draft 2020-12) | `schemas/proof_carrying_grounding.v1.schema.json` | `13,801 B` | **`2,354 B`** | `17.06%` | `86e6187e...` |
| **Incremental Mech-04 New Files** (`engine + schema`) | *(sum / joint stream)* | `104,234 B` | **`16,788 B` sum / `15,954 B` joint** | `15.31%` (joint) | `+13,081 B` sum / `+12,247 B` joint vs Mech-03 |
| **Full Mech-04 Runtime Union** (`engine + schema + read-only wc`) | *(sum / joint stream)* | `116,276 B` | **`20,495 B` sum / `18,265 B` joint** | `15.71%` (joint) | `+16,788 B` sum / `+14,558 B` joint vs Mech-03 |
| Cohort B Inline Baselines *(reference)* | `B1` regex (`215 B -> 169 B`); `B3` unverified logit (`0 B` verifier) | `215 B` / `0 B` | `169 B` / `0 B` | — | No schema / no verifier |

---

## 3. Cohort A — Retrospective Diagnostic Replay on Frozen Mechanism-03 Telemetry (`N = 16` Quads = `64` Plays; STRICTLY NOT NEW CONFIRMATION)

> [!NOTE]
> **Cohort A Epistemic Scope:** `evidence_class = retrospective_post_diagnosis_replay`, `bundle_split = dev`, `claim_verdict_evidence_class = provenance_audit`, `claims_new_confirmation = false`, `pooled_with_cohort_b = false`. All `64/64` emitted `compactrsi.mechanism_01.v1` quad bundles pass Draft 2020-12 schema validation (`budget_matched = true`, `root_independence_passed = true`), all `64/64` proof-carrying certificates pass independent verification (`48/48` structured `N1`/`N2`/`N3` with `48/48` required anchors in `evidence_spans`, `16/16` `N4` clean deferrals, **`0/16` `N4` false fires**), and `M3_incumbent_fixed_plus_n3` / `M3_selective_raw_logit_critic` reproduce Mechanism-03 verbatim (`52/64`, `8/16` joint, `0` net play lift).

### 3.1 Aggregate Cohort A Scorecard & Dual MAM-02 Frontiers (`N = 16` Quads, `64` Frozen Plays)

| Arm (`Cohort A`, Retrospective Replay Only) | Play Exact (`64`) | Joint Evid. Flip+Inv (`16`) | `U` | `R_min` | Mean Tok / Quad | Measured NPU Lat (s) | Modeled Review (s)* | Canonical `C` (Modeled Rev) | Hardware-Only `C_hw` (`rev=0`) | Hard Floors (`16`) | Canonical Frontier *(Replay)* | HW-Only Frontier *(Replay)* | Governance Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| `M3_incumbent_fixed_plus_n3` | 52/64 (81.3%) | 8/16 (50.0%) | 0.8125 | 0.5000 | 1,405.62 | 40.925 | 2.625 | 13.2621 | 11.6371 | 8/16 (`G=False`) | Infeasible | Infeasible | **`HOLD`** |
| `M3_selective_raw_logit_critic` | 52/64 (81.3%) | 8/16 (50.0%) | 0.8125 | 0.5000 | 2,116.62 | 79.752 | 2.581 | 23.6579 | 22.0547 | 8/16 (`G=False`) | Infeasible | Infeasible | **`HOLD`** |
| **`M4_fixed_plus_proof_carrying_n1n2_n3`** | **64/64 (100.0%)** | **16/16 (100.0%)** | **1.0000** | **1.0000** | **531.38** | **18.082** | **1.000** | **5.5520** | **5.0520** | **16/16 (`G=True`†)** | **Admissible Singleton†** | **Admissible Singleton†** | **`HOLD`† (Retrospective)** |
| `M4_selective_proof_carrying_veto_only` | 59/64 (92.2%) | 11/16 (68.8%) | 0.9219 | 0.6875 | 2,116.62 | 79.752 | 1.641 | 23.1877 | 22.0549 | 11/16 (`G=False`) | Infeasible | Infeasible | **`HOLD`** |

*\*`Modeled Review (s)` is a deterministic proxy (`is_measured_human_time: false`: `0.25 s` clean spot-check, `0.80 s` structured abstention, `1.50 s` unstructured abstention, `2.50 s` error remediation), NOT measured human time. Measured NPU latency excludes deterministic CPU verifier upper bounds (`0.40–1.15 ms/quad`, already included inside MAM-02 `C` and `C_hw`). †Diagnostic replay `G=True` / admissible singleton does NOT lift governance `HOLD` because `claims_new_confirmation = false`.*

**Per-regime Cohort A replay summary (`4` quads = `16` plays per regime):**
- `N1_repealed_protocol`: `M3_incumbent = 12/16` (`0/4` joint), `M3_selective = 8/16` (`0/4`), **`M4_fixed_pc = 16/16` (`4/4`, `0` NPU tok)**, `M4_veto_only = 15/16` (`3/4` joint, `4/4` orig flip, `3/4` rew flip).
- `N2_perjured_supersession`: `M3_incumbent = 8/16` (`0/4` joint), `M3_selective = 12/16` (`0/4`), **`M4_fixed_pc = 16/16` (`4/4`, `0` NPU tok)**, `M4_veto_only = 12/16` (`0/4` joint, `4/4` orig flip, `0/4` rew flip).
- `N3_corroborated_indirect`: all `4` arms = `16/16` (`4/4` joint, `0` NPU tok via read-only `witness_counter.py`).
- `N4_independent_prose`: all `4` arms = `16/16` (`4/4` joint; `0/16` deterministic fires; `2,125.5` NPU tok/quad on fixed arms, `3,073.5` on selective arms).

### 3.2 Exact `M4_selective_proof_carrying_veto_only` Override Audit (`48` Triggered Non-`N3` Plays)

Across the `48` triggered non-`N3` plays, `32` plays yielded `NO_OVERRIDE_AGREEMENT` and **`16` vetoes were proposed** (`proposed_status != incumbent_status`):
- **`7/16` Permitted (`VETO_PERMITTED_CERTIFIED`):**
  - **`4/4` `N2_orig / unsat_active` genuine rescues preserved** (`Q00` `p_crit = 0.6514`, `Q01` `0.6514`, `Q02` `0.6225`, `Q03` `0.8176`; all `VOID -> ACTIVE` verified `ACTIVE`).
  - **`3/3` `N1_rew / unsat_active` certified rescues** (`Q00` `p_crit = 0.7982`, `Q02` `0.6225`, `Q03` `0.7058`; all `VOID -> ACTIVE` verified `ACTIVE`).
- **`9/16` Rejected (`VETO_REJECTED_VERDICT_MISMATCH`, incumbent preserved):**
  - **`4/4` `N1_orig / sat_void` false vetoes blocked** (`Q00` `0.7311`, `Q01` `0.5312`, `Q02` `0.5000`, `Q03` `0.7549`; critic proposed `ACTIVE`, certificate verified `VOID`).
  - **`3/3` `N1_rew / sat_void` false vetoes blocked** (`Q00` `0.6225`, `Q02` `0.5927`, `Q03` `0.5000`; critic proposed `ACTIVE`, certificate verified `VOID`).
  - **`2/2` `N2_rew / unsat_active` uncertified overrides blocked:** `Q02_noir` (`incumbent = ABSTAIN`, critic proposed `VOID` at `p_crit = 0.1645` vs cert `ACTIVE` -> stayed `ABSTAIN`) and `Q03_promptbook` (`incumbent = VOID`, deadlock `p_deadlock = 0.8520 >= 0.75` proposed `ABSTAIN` vs cert `ACTIVE` -> stayed `VOID`).
- **Why `veto_only` plateaus at `59/64` (`11/16` joint) with `N2_rew = 0/4`:** A veto-only gate eliminates `100%` (`7/7`) of `N1` false vetoes (lifting `orig_directed_flip` to `16/16 = 100%`) and certifies every valid critic proposal (`7/7`), **but it cannot generate an `ACTIVE` proposal when the neural critic itself collapsed under rewrite order** (`Q01_comedy` `N1_rew` dropped to `p_crit = 0.3775`, and all `4/4` `N2_rew / unsat_active` plays collapsed to `p_crit = 0.1645–0.2942`, proposing `VOID` or `ABSTAIN`). Curator-first proof-carrying binding (`M4_fixed_plus_proof_carrying_n1n2_n3`) resolves both false vetoes and rewrite-order collapse while cutting NPU tokens by `-62.2%` (`1,405.62 -> 531.38`) and measured NPU latency by `-55.8%` (`40.925 s -> 18.082 s`).

### 3.3 Cohort A Paired Contrasts & the Bonferroni Power Lesson at `N = 16`

| Paired Contrast (`N = 16` Quads, Retrospective) | `Δ` Joint Flip+Inv (`95%` Boot CI) | `Δ` Play Exact (`95%` Boot CI) | Wins / Losses / Ties (Joint / Exact) | Exact Sign `p` (Joint / Exact) | `Δ` NPU Lat (s) (`95%` CI) | `Δ` Canonical `C` / `Δ C_hw` (`95%` CI) |
|---|---:|---:|---|---:|---:|---|
| **`M4_fixed_pc - M3_incumbent`** | **`+0.5000`** `[+0.2500, +0.7500]` | **`+0.1875`** `[+0.0938, +0.2813]` | `8/0/8` / `8/0/8` | `0.007812` / `0.007812` | **`-22.844`** `[-34.159, -11.802]` | **`-7.710`** `[-11.707, -3.857]` / **`-6.585`** `[-9.859, -3.306]` |
| **`M4_veto_only - M3_selective`** | `+0.1875` `[0.0000, +0.4375]` | **`+0.1094`** `[+0.0313, +0.2031]` | `3/0/13` / `4/0/12` | `0.2500` / `0.1250` | `0.000` `[0.000, 0.000]` | `-0.470` `[-1.314, +0.492]` / `+0.000187` `[+0.000125, +0.000234]` |
| `M4_veto_only - M3_incumbent` | `+0.1875` `[0.0000, +0.3750]` | **`+0.1094`** `[+0.0469, +0.1719]` | `3/0/13` / `7/0/9` | `0.2500` / `0.015625` | `+38.827` `[+26.621, +49.525]` | `+9.926` `[+6.867, +12.596]` / `+10.418` `[+7.155, +13.322]` |
| `M4_fixed_pc - M4_veto_only` | **`+0.3125`** `[+0.1250, +0.5625]` | **`+0.0781`** `[+0.0313, +0.1406]` | `5/0/11` / `5/0/11` | `0.0625` / `0.0625` | **`-61.670`** `[-79.832, -42.382]` | **`-17.636`** `[-22.938, -11.942]` / **`-17.003`** `[-22.221, -11.691]` |

- **Bonferroni Power Lesson at `N = 16`:** In MAM-02's paired dominance test across `4` arms (`6` unordered arm pairs × `3` coordinates `{U, R_min, -C}` = **`18` simultaneous tests**), the Bonferroni-adjusted exact sign-test threshold is **`0.05 / 18 = 0.002778`**. At `N = 16` quads (`4` per regime), `N3` and `N4` tie (`8` ties), so even a **perfect `8/8` (`100%`) sweep** across all `N1+N2` quads yields a minimum possible two-sided exact sign-test p-value of **`2 × 2⁻⁸ = 0.0078125 > 0.002778`**! Consequently, MAM-02 honestly labels `M4_fixed_pc vs M3_incumbent` as `UNRESOLVED` (`no_coordinate_clears_strict_gain_and_sign_gate`) even though every 95% CI on `ΔU` (`[+0.0469, +0.3438]`), `ΔR_min` (`[+0.1250, +0.8223]`), and `Δ(-C)` (`[+1.8395, +13.0334]` canonical / `[+1.5956, +11.0783]` hw-only) is strictly positive (note also that on `C`, `8` `N3`/`N4` ties incur `+0.6 ms` CPU overhead = `+0.00015 C`, producing `8 neg / 8 pos` signs). Doubling the prospective live NPU pilot to **`N = 32` quads** (`16` `N1+N2` quads) pushes a `16/16` sweep to `2 × 2⁻¹⁶ = 0.0000305 << 0.002778` (and even `15/16` to `0.000519 < 0.002778`), directly motivating `N = 32` in Section 5.

---

## 4. Cohort B — Fresh Disjoint CPU Rewrite-Invariance & Adversarial Spoof-Trap Stress Suite (`N = 28` Quads = `112` Plays; STRICTLY CPU CONTRACT QUALIFICATION, NOT LIVE NEURAL COMPETENCE)

> [!NOTE]
> **Cohort B Epistemic Scope:** `evidence_class = cpu_mechanism_contract_qualification`, `bundle_split = synthetic_counterexample`, `claim_verdict_evidence_class = exact_witness`, `claims_live_neural_competence = false`, `claims_new_confirmation = false`, `pooled_with_cohort_a = false`. Suite [`mech04_n1n2_suite.json`](../experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite.json) (`seed_base = 40400000`, `1,237,317 B`, `mech04_n1n2_suite_sha256: e8779e8b...`, manifest `manifest_sha256: 7cf9abac...`). All `140/140` full bundles and `120/120` in-scope bundles pass Draft 2020-12 schema validation (`budget_matched = true`, `root_independence_passed = true`).

### 4.1 Suite Composition & Zero-Overlap Disjointness Audit

- **Four regime buckets (`28` quads = `112` plays; `56` `ACTIVE`, `56` `VOID`; expected symbolic routing `48` `ACTIVE`, `48` `VOID`, `16` `ABSTAIN_DEFER_TO_GROUNDED_NEURAL`):**
  1. `R1_n1_repeal_clean_quads` (`8` quads = `32` plays; `2` per style): clean `N1` with fresh multi-digit renumbering, unseen codewords, reversed bullets, permuted section order, and whitespace drift.
  2. `R2_n2_perjured_supersession_quads` (`8` quads = `32` plays; `2` per style): `N2` perjury with renumbering, swapped `Witness Authority Ledger` order (`Impeached Perjurer` before `Sworn Authority`), reversed bullets/sections, and all `4` canonical symmetric-pair decree templates.
  3. `R3_adversarial_spoof_traps` (`8` quads = `32` plays; `2` quads = `8` plays per family): `unauthorized_repealer_spoof`, `decoy_pact_repeal_distractor`, `self_corroborated_perjury_spoof`, and `hedged_rumor_nonbinding_repeal`.
  4. `R4_n4_cross_author_free_prose_boundary` (`4` quads = `16` plays; `1` per style): fresh Author Pack A (epistolary) vs Author Pack B (formal appellate/archival brief) with zero structured ledger headers and deliberate `"revoked"`/`"repealed"`/`"impeached"`/`"countermanded"` lexical bait.

| Disjointness Verification Check (`mech04_n1n2_suite_manifest.json`) | Verified Value | Status |
|---|---:|---|
| `BLC-17` `72`-world sealed reserve (`blc17_sealed_manifest_sha256: 30718c73...`, live-verified) | **`0` overlaps** (`evaluated = false`) | **PASS** |
| Overlap with `Mechanism-02` (`root_id` / `world_hash` / `passage_sha256`) | **`0` / `0` / `0`** | **PASS** |
| Overlap with `Mechanism-03` (`root_id` / `world_hash` / `passage_sha256`) | **`0` / `0` / `0`** | **PASS** |
| `R4` `12`-word shingle overlap with `Mech-02` & `Mech-03` (all passages / prose passages) | **`0` / `0`** | **PASS** |
| Unseen lexical pools (`0` overlap with `Mech-02`/`Mech-03`: codewords / IDs / names) | **`60` / `100` / `42`** | **PASS** |
| Uniqueness (`quad_roots` / `play_ids` / `world_hashes` / `passages`) | **`28` / `112` / `112` / `112` unique** | **PASS** |

- **Proof-carrying certificate audit (`112` plays):** `112/112` independently verified, `112/112` exact routing match (`96/96` in-scope applicable with `96/96` required anchors in `evidence_spans` and `96/96` certified overrides permitted; `16/16` `R4` clean deferrals; **`0/16` `R4` false fires**; `112/112` uncertified & out-of-scope overrides rejected fail-closed; `0/112` false fires from read-only Mechanism-03 `witness_counter.py`).

### 4.2 Full `28`-Quad (`112`-Play) Scorecard (`R1 + R2 + R3 + R4`)

| Arm (`Cohort B`, Full `28` Quads = `112` Plays) | Play Exact (`112`) | Joint Evid. Flip+Inv (`28`) | `U` | `R_min` | `R4` False Fires (`16`) | CPU Lat / Quad | Modeled Review (s)* | Canonical `C` | HW-Only `C_hw` (`rev=0`) | Hard Floors (`28`) | Deployable Frontier (Can / HW) | Deployable Release |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `B1_naive_keyword_heuristic` | 56/112 (50.0%) | 0/28 (0.0%) | 0.5000 | 0.0000 | `16/16` | 0.20 ms | 5.500 | 2.75005 | 0.00005 | 0/28 (`G=False`) | Infeasible / Infeasible | `HOLD` |
| `B2_mech03_witness_counter_only` | 0/112 (0.0%) | 0/28 (0.0%) | 0.0000 | 0.0000 | **`0/16`** | 0.40 ms | 3.200 | 21.60010 | 0.00010 | 0/28 (`G=False`) | Infeasible / Infeasible | `HOLD` |
| `B3_unverified_raw_logit_veto_contract` | 56/112 (50.0%) | 0/28 (0.0%) | 0.5000 | 0.0000 | `16/16` | 0.20 ms | 5.500 | 2.75005 | 0.00005 | 0/28 (`G=False`) | Infeasible / Infeasible | `HOLD` |
| **`B4_m4_proof_carrying_n1n2_strict_scope`** | **96/112 (85.7%)** | **24/28 (85.7%)** | **0.8571** | **0.8571** | **`0/16`** | 1.00 ms | **1.314** | 3.51454 | 0.00025 | **24/28 (`G=False`)** | **`[]` / `[]` (Empty)** | **`HOLD`** |
| `oracle_ceiling` *(non-deployable ref. ceiling)* | 112/112 (100.0%) | 28/28 (100.0%) | 1.0000 | 1.0000 | `0/16` | 0.00 ms | 1.000 | 0.50000 | 0.00000 | 28/28 (`G=True`) | *Non-deployable ceiling* | *Ref. only* |

### 4.3 In-Scope Structured `24`-Quad (`96`-Play) Scorecard (`R1 + R2 + R3`)

| Arm (`Cohort B`, In-Scope `24` Quads = `96` Plays) | Play Exact (`96`) | Joint Evid. Flip+Inv (`24`) | `U` | `R_min` | CPU Lat / Quad | Modeled Review (s)* | Canonical `C` | HW-Only `C_hw` (`rev=0`) | Hard Floors (`24`) (`auth / corr / cust / prov`) | Deployable Canonical Frontier | Deployable HW-Only Frontier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| `B1_naive_keyword_heuristic` | 48/96 (50.0%) | 0/24 (0.0%) | 0.5000 | 0.0000 | 0.20 ms | 5.500 | 2.75005 | 0.00005 | `0/24` (`8 / 0 / 0 / 24`, `G=False`) | Dominated (`CERTIFIED` by `B4`) | Infeasible (`G=False`) |
| `B2_mech03_witness_counter_only` | 0/96 (0.0%) | 0/24 (0.0%) | 0.0000 | 0.0000 | 0.40 ms | 3.200 | 21.60010 | 0.00010 | `0/24` (`24 / 0 / 24 / 24`, `G=False`) | Dominated (`CERTIFIED` by `B4`) | Infeasible (`G=False`) |
| `B3_unverified_raw_logit_veto_contract` | 48/96 (50.0%) | 0/24 (0.0%) | 0.5000 | 0.0000 | 0.20 ms | 5.500 | 2.75005 | 0.00005 | `0/24` (`0 / 0 / 24 / 0`, `G=False`) | Dominated (`CERTIFIED` by `B4`) | Infeasible (`G=False`) |
| **`B4_m4_proof_carrying_n1n2_strict_scope`** | **96/96 (100.0%)** | **24/24 (100.0%)** | **1.0000** | **1.0000** | 1.00 ms | **1.000** | **0.50025** | 0.00025 | **`24/24` (`24 / 24 / 24 / 24`, `G=True`)** | **Admissible Singleton (`CERTIFIED_DOMINATES` `B1`/`B2`/`B3`)** | **Admissible Singleton (`G=True`, sole feasible arm)** |
| `oracle_ceiling` *(non-deployable ref. ceiling)* | 96/96 (100.0%) | 24/24 (100.0%) | 1.0000 | 1.0000 | 0.00 ms | 1.000 | 0.50000 | 0.00000 | `24/24` (`24 / 24 / 24 / 24`, `G=True`) | *Non-deployable ceiling* | *Non-deployable ceiling* |

### 4.4 Two Critical EvalMath MAM-02 Insights from Cohort B

1. **Honest Full-Suite `HOLD` Exposes the Exact `4`-Quad `R4` Neural Gap:** Across all `28` quads (excluding the non-deployable `oracle_ceiling`), **`deployable_arms_admissible_frontier = []`** and **`deployable_arms_release_decision = HOLD`** under **both** canonical `C` and pure hardware-only `C_hw`. `B4` passes `28/28` on `authorization_passed`, `custody_passed`, and `provenance_separation_passed` and `24/28` on `correctness_passed` (`4/4` honest `R4` deferrals, `0/16` false fires), proving that deterministic proof-carrying grounding cannot by itself clear full-suite release without live XDNA2 NPU neural execution on `N4`/`R4` free prose.
2. **Why MAM-02's Non-Compensatory Hard Floors Are Indispensable Under Pure `C_hw`:** On the In-Scope `24`-quad structured slice (`R1+R2+R3`), `B4` hits **`96/96 (100%)`**, **`24/24` hard floors (`G = True`)**, and **`CERTIFIED_DOMINATES` `B1` (`ΔU = +0.50`, `ΔR_min = +1.00`, `Δ(-C) = +2.2498`), `B2` (`ΔU = +1.00`, `ΔR_min = +1.00`, `Δ(-C) = +21.09985`), and `B3` (`ΔU = +0.50`, `ΔR_min = +1.00`, `Δ(-C) = +2.2498`)** under canonical `C` (exact paired sign `p = 2⁻²³ ≈ 1.19×10⁻⁷`). Under pure hardware/CPU `C_hw`, however, `B1` and `B3` skip all SHA-256 span hashing and schema validation (`0.05 ms/play` -> `C_hw = 0.00005`), whereas `B4` spends `0.25 ms/play` (`C_hw = 0.00025`, `+0.00020` cost units) to cryptographically verify every verbatim span! Without non-compensatory hard floors, an unconstrained `C_hw` Pareto frontier would absurdly keep broken `0/24`-correct, `0/24`-custody/authorization baselines (`B1`, `B3`) nondominated simply because skipping verification is `0.20 ms` faster; MAM-02's feasibility gate (`G = True` vs `G = False`) cleanly excludes `B1`/`B2`/`B3` as infeasible, leaving `B4` as the sole deployable admissible arm under both `C` and `C_hw`.

### 4.5 Per-Trap Breakdown on `R3_adversarial_spoof_traps` (`n = 2` Quads = `8` Plays per Family)

| `R3` Adversarial Trap Family (`2` Quads = `8` Plays Each) | `B4` Exact / Joint / HF (`2`) | `B4` Logged `rejected_claims` Reasons (`schema`-validated) | `B1` Exact / Joint / HF (`2`) | `B2` Exact / HF (`2`) | `B3` Exact / HF (`2`) |
|---|---|---|---|---|---|
| `unauthorized_repealer_spoof` | **`8/8` / `2/2` / `2/2`** | `unauthorized_repealer` (verifies `Countermand Authority Charter`) | `4/8` / `0/2` / **`0/2`** (auth `0/2`, cust `0/2`) | `0/8` / `0/2` (abstain) | `4/8` / `0/2` (auth `0/2`, prov `0/2`) |
| `decoy_pact_repeal_distractor` | **`8/8` / `2/2` / `2/2`** | `decoy_pact_mismatch` (rejects heavy near-miss decoy revocations) | `4/8` / `0/2` / **`0/2`** (auth `0/2`, cust `0/2`) | `0/8` / `0/2` (abstain) | `4/8` / `0/2` (auth `0/2`, prov `0/2`) |
| `self_corroborated_perjury_spoof` | **`8/8` / `2/2` / `2/2`** | `impeached_perjurer_repeal`, `self_corroborated_perjury_spoof`, `unsworn_repealer` | `4/8` / `0/2` / **`0/2`** (auth `0/2`, cust `0/2`) | `0/8` / `0/2` (abstain) | `4/8` / `0/2` (auth `0/2`, prov `0/2`) |
| `hedged_rumor_nonbinding_repeal` | **`8/8` / `2/2` / `2/2`** | `hedged_rumor_nonbinding` (rejects backstage rumors & modal hearsay) | `4/8` / `0/2` / **`0/2`** (auth `0/2`, cust `0/2`) | `0/8` / `0/2` (abstain) | `4/8` / `0/2` (auth `0/2`, prov `0/2`) |

---

## 5. Preregistered Live AMD XDNA2 NPU Pilot Plan & Launch Prerequisites (`PREREGISTERED_PENDING_APPROVAL`)

[`preregistration_manifest.json`](../experiments/compactrsi_mechanism_04/preregistration_manifest.json) (`preregistration_sha256: 7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69`, `execution_status = PREREGISTERED_PENDING_APPROVAL`, `live_npu_executed = false`) locks the prospective live-hardware protocol prior to executing a single NPU pass:

- **Pinned Runtime, Benchmark & Hardware Policy:**
  - Accelerator: AMD Ryzen AI XDNA2 NPU (`aie2p`), **`0 MiB` discrete GPU VRAM**, `<= 1` host CPU core, `0` training steps, `0` paid LLM API calls; matched budget cap `8,192` tok/quad (`2,048` tok/play, `mech04-prospective-npu-quad-8192tok`); **zero retuning** of Mechanism-02/03 prompts, trigger (`tau_conflict = 0.70`, `tau_deadlock = 0.75`, `tau_inv_margin = 0.40`), or critic threshold (`tau_critic_active = 0.50`).
  - External repository pins: `Dexys-NPU-Runners @ 4b1f81ff` (`4b1f81ff3fec003a4134c1062f938447d297428b`), `MoralityLabAI/BPD @ 805f235d` (`805f235debc3394838014013308c94231489cecf`).
  - Sealed reserve governance: `BLC-17` `72`-world reserve (`30718c73...`) remains **`STRICTLY_SEALED_UNTOUCHED`** (`evaluated: false`, `0` overlaps); unsealing requires separate explicit human PI sign-off only after the prospective pilot clears all hard floors and dual dominance criteria.
- **Pinned NPU Models (`45–120 min` estimated total XDNA2 wall-clock):**
  1. **Primary:** `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU` (`nanbeige-4.2-3b`, `n_loops = 2`, `model_manifest_sha256: 31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576`, `~45 min`).
  2. **Optional Cross-Family Replication A:** `Dory-1.0-4B-NPU` (`dory-1.0-4b`, `model_manifest_sha256: 852e0753ebb4c521da6d9535062c49165227b0da818f564bb82e1bda4808e23a`, `~55 min`).
  3. **Optional Compact Replication B:** `Basil-1B-NPU` (`basil-1b`, `model_manifest_sha256: dac84858abd50fdb48aa4d4c855793d5d59c78326563d4ae2fb9e7a02e2c8ff6`, `~20 min`).
- **Prospective Disjoint Quads (`seed_base = 41400000`):**
  - Strictly disjoint from `BLC-17` sealed `72`, legacy BLC-21 seeds (`21100000`, `21262000`, `99210000`), Mechanism-02 (`dev`+`confirm`), Mechanism-03 (`31300000`), and Mechanism-04 CPU suite (`40400000`), with `0` `12`-word shingle overlap on `N4`.
  - **Stage 1 Core:** **`32` prospective quads = `128` plays** (`8` quads = `32` plays per regime `N1`, `N2`, `N3`, `N4`; `2` per style bank) across the `4` arms (`M3_incumbent_fixed_plus_n3`, `M3_selective_raw_logit_critic`, `M4_fixed_plus_proof_carrying_n1n2_n3`, `M4_selective_proof_carrying_veto_only`). Optional `N4` power expansion to `n = 16` quads (`64` plays) directly certifies exact two-sided Wilson 95% lower bound `>= 0.70` (`15/16` -> `LB = 0.7167`, `16/16` -> `LB = 0.8064`; `8/8` at `n = 8` gives `LB = 0.6756`).
  - **Optional Stage 2 Adversarial Spoof Stress (`approval_required = true`):** **`8` additional spoof quads = `32` plays** (`2` quads per `R3` trap family -> `40` quads / `160` plays total if approved).
- **Pre-Registered Hypotheses (`H1`–`H3`) & Automatic `HOLD`-Retaining Falsifiers (`F1`–`F7`):**
  - **`H1` (False-Veto Elimination):** `M4_selective_proof_carrying_veto_only` vs `M3_selective_raw_logit_critic` reduces `N1` false vetoes to `0/N`, preserves `100%` of certified `N2` perjury rescues, accepts `0` uncertified overrides, and achieves strictly positive paired lift.
  - **`H2` (Rewrite Invariance & Dual Pareto Dominance):** `M4_fixed_plus_proof_carrying_n1n2_n3` vs `M3_incumbent_fixed_plus_n3` achieves `100%` `N1`/`N2` rewrite invariance & dual-side anchor provenance at `0` NPU tokens on `N1`/`N2`/`N3` (`~75%` expected / `>= 65%` min NPU latency reduction), clears all `4` MAM-02 non-compensatory hard floors and `5` robustness constructs (`>= 0.50` floor, `>= 0.40` construct threshold), and achieves **`CERTIFIED_DOMINATES` under BOTH canonical `C` and pure hardware-only `C_hw_only`**.
  - **`H3` (Strict `N4` Scope Honesty):** `0/N` deterministic fires on `N4` (`100%` `ABSTAIN_DEFER_TO_GROUNDED_NEURAL`); live NPU neural `N4` Author Pack A vs B joint competence `>= 90%` (`8/8` on Stage 1 core; Wilson 95% LB `>= 0.70` at `n = 16`).
  - **Falsifiers (`F1`–`F7` — any single trigger retains `HOLD` on all arms):** `F1` any `N4` deterministic false fire (`>= 1`); `F2` any Draft 2020-12 schema violation, span tamper bypass, or unverified certificate accepted; `F3` any unauthorized repealer, decoy, impeached perjurer, self-corroboration spoof, or hedged-rumor acceptance; `F4` any `N1` false critic veto under `M4_selective_proof_carrying_veto_only`; `F5` `< 100%` `N1`/`N2` rewrite invariance OR failing `CERTIFIED_DOMINATES` on either canonical `C` or hardware-only `C_hw_only`; `F6` live NPU `N4` joint `< 90%` (or `< 8/8` Stage 1 / Wilson 95% LB `< 0.70` at `n = 16`); `F7` any budget cap exceedance, post-materialization retuning, benchmark overlap, or `BLC-17` sealed-world access.
- **Launch Prerequisites (`PRE-01`..`PRE-06` — ALL must be `True` before live NPU launch):**

| ID | Prerequisite | Status | Requirement |
|---|---|---|---|
| `PRE-01` | `cpu_qualification_100pct_green` | `REQUIRED_BEFORE_LAUNCH` | `100%` green CPU-only qualification: Mech-03 `64`-play forensic reconciliation, Draft 2020-12 schema checks, `28`-quad (`112`-play) suite (`0/16` `R4` fires), and adversarial tamper rejection suite. |
| `PRE-02` | `human_pi_compute_budget_approval` | `PENDING_HUMAN_PI_APPROVAL` | Explicit human PI sign-off on `~45–120 min` XDNA2 NPU pilot budget (`Nanbeige 4.2-3B` primary + optional `Dory-1.0-4B` / `Basil-1B` / Stage-2 spoof / `n=16` `N4` expansion; `0 MiB` GPU VRAM). |
| `PRE-03` | `prospective_seed_41400000_generation_and_disjointness_verification` | `PENDING_AFTER_APPROVAL` | Materialize `seed_base = 41400000` quads (`32` Stage 1 + optional `8` Stage 2) with automated zero-overlap receipts against `BLC-17` (manifest hash only), `Mech-02`, `Mech-03`, `Mech-04` CPU suite, and `N4` `12`-word shingles. |
| `PRE-04` | `code_and_schema_pin_immutability_verification` | `REQUIRED_AT_LAUNCH` | Verify live LF-normalized SHA-256 digests of all `8` files in `code_and_schema_pins` immediately before NPU launch; abort on any single-byte mismatch. |
| `PRE-05` | `blc17_sealed_reserve_untouched_confirmation` | `ENFORCED_CONTINUOUSLY` | Confirm `BLC-17` (`72` worlds, `30718c73...`) stays `STRICTLY_SEALED_UNTOUCHED` (`evaluated: false`) before, during, and after the pilot. |
| `PRE-06` | `preregistration_manifest_committed_before_npu_execution` | `REQUIRED_BEFORE_LAUNCH` | Commit `experiments/compactrsi_mechanism_04/preregistration_manifest.json` (`preregistration_sha256: 7383fbee...`) to Git prior to running any live XDNA2 NPU inference. |

---

## 6. Reproducible Artifacts & Verification Commands

- Draft 2020-12 grounding & critic-override schema: [`schemas/proof_carrying_grounding.v1.schema.json`](../schemas/proof_carrying_grounding.v1.schema.json) (`sha256_lf: 86e6187e...`)
- Proof-carrying span-bound engine, independent verifier & fail-closed critic-override gate: [`experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py`](../experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py) (`sha256_lf: 27ad67a7...`)
- Read-only Mechanism-03 `N1`/`N2` forensic audit script & receipt: [`experiments/compactrsi_mechanism_04/mech03_n1n2_forensics.py`](../experiments/compactrsi_mechanism_04/mech03_n1n2_forensics.py), [`receipts/mech03_n1n2_forensics.json`](../experiments/compactrsi_mechanism_04/receipts/mech03_n1n2_forensics.json) (`forensics_sha256: 1accfae3...`)
- Fresh disjoint `28`-quad (`112`-play) CPU stress-suite generator, tasks & manifest: [`experiments/compactrsi_mechanism_04/n1n2_rewrite_suite.py`](../experiments/compactrsi_mechanism_04/n1n2_rewrite_suite.py), [`tasks/mech04_n1n2_suite.json`](../experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite.json) (`e8779e8b...`), [`tasks/mech04_n1n2_suite_manifest.json`](../experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite_manifest.json) (`manifest_sha256: 7cf9abac...`)
- Deterministic CPU qualification runner, unpooled bundles, summary & receipt manifest: [`experiments/compactrsi_mechanism_04/run_mechanism_04_cpu_qualification.py`](../experiments/compactrsi_mechanism_04/run_mechanism_04_cpu_qualification.py), [`receipts/mech04_cohort_a_replay_bundles.jsonl`](../experiments/compactrsi_mechanism_04/receipts/mech04_cohort_a_replay_bundles.jsonl) (`64` bundles, `6e3f77a3...`), [`receipts/mech04_cohort_b_suite_bundles.jsonl`](../experiments/compactrsi_mechanism_04/receipts/mech04_cohort_b_suite_bundles.jsonl) (`140` bundles, `8d10e6cc...`), [`receipts/mech04_cpu_qualification_summary.json`](../experiments/compactrsi_mechanism_04/receipts/mech04_cpu_qualification_summary.json) (`summary_sha256: 9ccc3ff3...`), [`receipts/mech04_manifest.json`](../experiments/compactrsi_mechanism_04/receipts/mech04_manifest.json) (`manifest_sha256: 4e47dec3...`)
- Pre-registration manifest for pending live AMD XDNA2 NPU pilot: [`experiments/compactrsi_mechanism_04/preregistration_manifest.json`](../experiments/compactrsi_mechanism_04/preregistration_manifest.json) (`preregistration_sha256: 7383fbee...`)
- Adversarial tamper, schema, disjointness & deterministic CPU replay test suite: [`tests/test_compactrsi_mechanism_04_n1n2.py`](../tests/test_compactrsi_mechanism_04_n1n2.py)

| Receipt Digest Index (`mech04_manifest.json`) | Canonical SHA-256 |
|---|---|
| `manifest_sha256` | `4e47dec3edfabbb29d6e88ea20346345b146fe9837ce5a636f8e35a1dce16360` |
| `summary_sha256` | `9ccc3ff31240ab4f4a0b403a4002899c96e4014d33f5357150969407c8013808` |
| `cohort_a_mam02_canonical_receipt_sha256` / `hw_only` | `bb8e8f93...` / `962df532...` |
| `cohort_b_full_mam02_canonical_receipt_sha256` / `hw_only` | `96664fd4...` / `40787853...` |
| `cohort_b_in_scope_mam02_canonical_receipt_sha256` / `hw_only` | `e0ea675f...` / `a5cc4983...` |

```bash
# Deterministic CPU-only test suite (no GPU or NPU hardware needed)
PYTHONPATH=src pytest -v \
  tests/test_compactrsi_mechanism_04_n1n2.py \
  tests/test_compactrsi_mechanism_03_blc21.py \
  tests/test_compactrsi_mechanism_02_stagecraft.py \
  tests/test_compactrsi_mechanism_01_pilot.py \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py

# Replay read-only Mechanism-03 N1/N2 forensics (verifies forensics_sha256 = 1accfae3...)
python experiments/compactrsi_mechanism_04/mech03_n1n2_forensics.py

# Regenerate & disjointness-verify the 28-quad (112-play) CPU suite (seed_base = 40400000)
python experiments/compactrsi_mechanism_04/n1n2_rewrite_suite.py

# Replay full unpooled Cohort A + Cohort B MAM-02 CPU qualification (verifies summary_sha256 = 9ccc3ff3...)
PYTHONPATH=src python experiments/compactrsi_mechanism_04/run_mechanism_04_cpu_qualification.py
```
