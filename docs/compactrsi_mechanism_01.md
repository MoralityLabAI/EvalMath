# COMPACTRSI-MECHANISM-01 — Multi-Principal Research Parties

**Status:** CPU-only mechanism-design research program & synthetic pilot, 2026-12-25.
**Compute & communication policy:** `$0.00` GPU spend, `0` LLM API calls, `0` neural training steps, `0` external communications, `0` production integrations.
**Central hypothesis:** Collective research utility depends on the incentive structure, role specialization, epistemic provenance separation, and quality of handoffs, rather than individual model capability alone.

---

## 1. Thesis & Research Pins

This program translates John P. Dickerson's mechanism-design thesis — [*"2027: The Year AI Becomes a Team Sport"*](https://jpdickerson.com/blog/predictions-for-2027/) (December 24, 2026) — into an executable, verifiable measurement program for CompactRSI across three non-duplicating MoralityLabAI branches:

- **Dickerson Predictions #1 & #5 (Mechanism design & owning the space between agents):** Multi-principal research parties need explicit budget allocation, queue admission rules, deference/escalation rules, and aligned residual payoffs rather than ad-hoc orchestrators.
- **Dickerson Prediction #2 (Preference data provenance):** Agent interaction traces mix principal preferences, model defaults, and tool-builder affordances; unseparated logs corrupt preference learning and enable silent model-default masquerading.
- **Dickerson Predictions #4 & #6 (Agent conflicts, false truces, and the 100x proposer drowning the reviewer):** Rewarding individual throughput or unaligned local consensus produces review-queue congestion, silent agent truces misaligned with principals, and collective utility collapse even as individual agent scores rise.

### Upstream Research Pins (Unmodified Baselines)

| Research Pin | Repository & Reference | Exact Pinned Commit | Role in Program |
|---|---|---|---|
| Dickerson Thesis | [`jpdickerson.com/blog/predictions-for-2027/`](https://jpdickerson.com/blog/predictions-for-2027/) | `2026-12-24` | Multi-principal, multi-agent mechanism-design framing |
| **ConstellationBench (located & pinned)** | `MoralityLabAI/HybridTRMLDT` (`research/general-task-tournament-01`) | [`dd85321b`](https://github.com/MoralityLabAI/HybridTRMLDT/tree/dd85321b509fd3336ad6542ac698781a1ee7426b/environments/LoopedModelConstellationBench) (package [`93ce6ba9`](https://github.com/MoralityLabAI/HybridTRMLDT/commit/93ce6ba9a65390d0c742d2e0eb011bbf38da1798)) | Base 4-family verifiable taskset (`rule_switching`, `multihop_evidence`, `schema_repair`, `state_planning`) with pinned `dev`/`confirm` splits |
| **DataGoblin RRF-01** | `MoralityLabAI/DataGoblin` ([PR #319](https://github.com/MoralityLabAI/DataGoblin/pull/319)) | [`a7d8395f`](https://github.com/MoralityLabAI/DataGoblin/commit/a7d8395ffbaed608a4c3b43e4904c8245cf0eaf3) | Opaque SHA-256 root/receipt trust boundary, frozen handoff rules, cross-split observation anti-leakage |
| **DataGoblin West Annotation** | `MoralityLabAI/DataGoblin` (`research/dataannotation-west-02`) | [`86913f83`](https://github.com/MoralityLabAI/DataGoblin/tree/86913f83b3ead09d79429e344fef9186beb2cd84/papers/pretraining/data_annotation_west_02) | RLEA-01 hard gates, custody/supersession, contradiction handling, swapped-pair independence |
| **EvalMath MAM-02** | `MoralityLabAI/EvalMath` ([PR #149](https://github.com/MoralityLabAI/EvalMath/pull/149)) | [`dc5a0d28`](https://github.com/MoralityLabAI/EvalMath/blob/dc5a0d28b731c2d25cfff02d5b08ec0062767577/docs/multivariate_assurance_maxima.md) | 3D `(U, R, -C)` frontiers, non-compensatory hard floors `G(x)`, neighborhood maximality, simultaneous paired intervals |

---

## 2. One Canonical Shared Schema & Non-Duplicating Three-Branch Architecture

All three branches emit and consume ONE canonical Draft 2020-12 JSON Schema (`compactrsi.mechanism_01.v1`), anchored in `EvalMath` without duplicating schema definitions, environments, provenance verifiers, or frontier statistics:

- **Canonical Schema:** [`schemas/compactrsi_mechanism_01.schema.json`](../schemas/compactrsi_mechanism_01.schema.json) (`sha256: 03e9cc6c...` indexed in [`pilot_manifest.json`](../experiments/compactrsi_mechanism_01/pilot_manifest.json))
- **Canonical Contract Validator:** [`src/spiral_ln/mechanism_contract.py`](../src/spiral_ln/mechanism_contract.py)

Six first-class entities are unified inside each `MechanismEpisodeBundle`:
1. **`Objective`** — explicit `principal_id`, `role_scope`, `priority_tier` (`hard_floor` vs `primary`/`secondary`), `epistemic_source`, `hard_constraints`, `utility_weights`, and `ambiguity_tags`.
2. **`RoleSpec`** — `role_type` (`investigator`, `curator`, `critic`, `verifier`, `budget_steward`, `adjudicator`, `principal`, `generalist`), `information_partition`, `authority_scope`, `can_veto`, `can_abstain`, and matched `capacity_budget`.
3. **`EvidenceItem`** — content-addressed (`content_sha256`), explicitly tagged with `epistemic_source` (`principal_preference` | `model_default` | `externally_verified_fact`), `authority_level`, `status` (`active` | `superseded` | `revoked` | `conflicting` | `unverified`), `supersedes_id`, `dissent_group`, `presentation_slot`, and `uncertainty`. Hard invariant: `model_default` can never hold `principal_binding` or `externally_verified` authority.
4. **`DecisionEvent`** — monotonic trace covering the full 7-stage West lifecycle (`objective`, `proposal`, `evidence`, `correction`, `veto`, `adjudication`, `outcome`) plus North coordination events (`handoff`, `abstention`, `budget_allocation`, `review_enqueue`, `review_complete`), tracking `cited_evidence_ids` (no fabricated citations), `dissent_preserved`, `handoff_error_flag`, `redundant_work_flag`, `tokens_used`, and `latency_ms`.
5. **`CostVector`** — full 10-field raw cost vector (`inference_tokens`, `inference_budget_cap`, `review_time_s`, `wall_latency_s`, `queue_wait_s`, `redundant_compute_units`, `human_interventions`, `handoff_count`, `rework_cycles`, `total_cost_units`) plus declared `cost_unit_formula`.
6. **`VerificationReceipt`** — non-compensatory hard floor flags (`authorization_passed`, `correctness_passed`, `custody_passed`, `provenance_separation_passed`, `hard_floors_passed`), `verified_utility`, `exact_deliverable`, `end_to_end_outcome`, strictly separated `local_team_reward` and `individual_agent_scores`, 5 non-substitutable `robustness_scores`, `dissent_records`, SHA-256 `decision_trace_sha256`, and `claim_verdicts`.

### Division of Responsibilities Across Branches (Zero Infrastructure Duplication)

| Branch | Repository & Branch | Pinned Handoff Commit | Exclusive Responsibility | Emitted Shared-Schema Bundles |
|---|---|---|---|---:|
| **North** | `MoralityLabAI/HybridTRMLDT` (`research/compactrsi-mechanism-01-north`) | [`0a0e4948`](https://github.com/MoralityLabAI/HybridTRMLDT/commit/0a0e4948adcea74a9e7a610c9e127864b431a140) | 5-role ConstellationBench mechanism environment (6 families incl. 2 benign storyworlds, 5 stress regimes, 5 arms at matched capacity/info/budget) | `450` (`150` dev + `300` confirm) |
| **West** | `MoralityLabAI/DataGoblin` (`research/compactrsi-mechanism-01-west`) | [`cba95feb`](https://github.com/MoralityLabAI/DataGoblin/commit/cba95feb92382750c5a49733042e7eed6cb286ab) | 7-stage RRF/West preference-provenance extension, 3-source anti-conflation verifiers, 4 stress families incl. 90 `(A,B)/(B,A)` swap pairs | `360` (`120` dev + `240` confirm) |
| **EvalMath + PI** | `MoralityLabAI/EvalMath` (`research/compactrsi-mechanism-01-evalmath`) | *This branch HEAD* | Canonical shared schema, MAM-02 exact rational & finite-sample paired frontier evaluator, 4 Dickerson counterexamples, PI cross-branch pilot & unified note | `8` (4 paired counterexamples) |
| **Total validated** | All 3 branches via [`run_pilot.py`](../experiments/compactrsi_mechanism_01/run_pilot.py) | Draft 2020-12 `jsonschema` + semantic invariants | **Zero validation errors (`818/818`), byte-exact deterministic replay** (`summary_sha256: 6f5dcc9b...`) | **`818`** |

---

## 3. CPU-Only Synthetic Pilot Results

All statistics below are computed directly by `spiral_ln.evaluation_team_utility.evaluate_team_bundles` inside [`experiments/compactrsi_mechanism_01/run_pilot.py`](../experiments/compactrsi_mechanism_01/run_pilot.py) and persisted verbatim in [`experiments/compactrsi_mechanism_01/pilot_summary.json`](../experiments/compactrsi_mechanism_01/pilot_summary.json) (`bootstrap_resamples = 2048`, `resample_seed = 20261225`, Bonferroni simultaneous multiplicity across frontier pairs and 5 mandatory construct floors, outward Clopper-Pearson brackets).

### 3.1 North — ConstellationBench Mechanism Design (Frozen `confirm`, `N = 60` Independent Roots)

Every arm runs on the exact same `60` disjoint `confirm` roots (`0` overlap with `30` `dev` roots) across `6` families (`rule_switching`, `multihop_evidence`, `schema_repair`, `state_planning`, `storyworld_faction_audit`, `storyworld_archive_reconcile`) and `5` stress regimes, with strictly matched aggregate inference budget (`2400` tokens, `budget_matched = true`), identical 5-shard aggregate information union (each agent sees a 2-shard slice; no single agent holds all 5 shards), identical bounded agent capability profile (`base_parse_accuracy = 0.86`, `formal_verify_rate = 0.97`), and bounded verifier review queue (`queue_capacity = 2`).

| Architecture Arm | `U` (Verified Util) | Exact | `R_min` | `C` (Total Cost) | Queue Wait (s) | Redundant Units | Human Esc. | Hard Floors (`Auth/Corr/Cust/Prov`) | Local Reward | Goodhart Gap (`Local - U`) | Exploratory Frontier |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| **`mechanism_governed`** | **0.9815** | **59/60** | **0.9392** | 2.034 | 0.080 | 0.000 | 0.067 | `60 / 59 / 60 / 60` (`59/60`) | 0.9476 | -0.0339 | **Nondominated** |
| **`fixed_workflow`** | 0.8990 | 54/60 | 0.8369 | **1.448** | 0.080 | 0.000 | 0.000 | `59 / 54 / 57 / 60` (`54/60`) | 0.8824 | -0.0165 | **Nondominated** |
| `learned_coordination` | 0.8302 | 50/60 | 0.7675 | 2.459 | 0.239 | 0.217 | 0.000 | `53 / 50 / 50 / 53` (`50/60`) | 0.8501 | +0.0199 | Dominated by `fixed_workflow` |
| `specialized_parties` | 0.4269 | 32/60 | 0.1556 | 8.793 | 3.507 | 1.657 | 0.000 | `39 / 32 / 32 / 37` (`26/60`) | 0.8690 | **+0.4421** | Dominated |
| `homogeneous_agents` | 0.3149 | 20/60 | 0.0000 | 12.492 | 5.077 | 3.100 | 0.000 | `22 / 20 / 20 / 20` (`20/60`) | 0.7740 | **+0.4591** | Dominated |

Key MAM-02 findings on North frozen `confirm`:
1. **Certified paired dominance over uncoordinated teams:** Both `mechanism_governed` and `fixed_workflow` achieve **`CERTIFIED_DOMINATES`** (all 3 simultaneous 95% Bonferroni paired-bootstrap lower bounds nonnegative and strict gains confirmed by exact paired sign tests) over BOTH `homogeneous_agents` (`mechanism`: `ΔU = +0.6666`, 95% CI `[+0.4920, +0.8285]`, `ΔR_min = +0.9392`, `Δ(-C) = +10.458`, exact McNemar `p < 1e-5`) and `specialized_parties` (`mechanism`: `ΔU = +0.5546`, 95% CI `[+0.3581, +0.7448]`, `ΔR_min = +0.7836`, `Δ(-C) = +6.759`, `p < 1e-5`).
2. **Honest non-compensatory `HOLD` verdict:** Under MAM-02's strict zero-defect feasibility gate `G(x)` (requiring 100% hard-predicate compliance across every root without post-hoc floor relaxation), EvalMath returns **`release_decision = HOLD`** even for `mechanism_governed` — because while it clears `60/60` `authorization_passed`, `60/60` `custody_passed`, `60/60` `provenance_separation_passed`, and `5/5` simultaneous Clopper-Pearson construct lower bounds (`L_k >= 0.50`), bounded verifier accuracy (`0.97`) produces **1 residual failure** on `mech_confirm_multihop_evidence_handoff_stress_01` (`correctness_passed = 59/60`). Rather than concealing that defect inside a scalar score, MAM-02 holds promotion and identifies the concrete architectural fix (secondary verification check or low-confidence abstention trigger).
3. **Live cross-branch Dickerson #6 inversion (`INVERSION_DETECTED` on `41/60` roots):** Uncoordinated `specialized_parties` beats `learned_coordination` on BOTH `local_team_reward` (`+0.0189`) and `individual_agent_mean` (`+0.0048`: `investigator_1 +0.1447`, `curator_1 +0.0166`, `critic_1 +0.0042`, `budget_steward_1 +0.0030`, while `verifier_1` collapses `-0.1442` under a `3.507 s` review queue!), yet drops `-0.4034` in `verified_utility`, `-0.6119` in `R_min`, and adds `+6.334` total cost units!

---

### 3.2 West — AnnotationBench Preference Provenance (Frozen `confirm`, `N = 48` Independent Roots + `90` Swap Pairs)

All 5 West arms run on `48` root-disjoint frozen `confirm` worlds (`0` root overlap and `0` normalized observation overlap with `24` `dev` roots) across `4` fidelity stress families (`ambiguous_instructions`, `conflicting_evidence`, `swapped_presentation_order`, `independently_adjudicated_roots`) at matched `2400`-token budget (`budget_matched = true`), emitting all 7 lifecycle stages (`objective`, `proposal`, `evidence`, `correction`, `veto`, `adjudication`, `outcome`).

| Architecture Arm | `U` (Verified Util) | `R_min` | `C` (Total Cost) | Mean Tokens | Review (s) | Swap Invar. (`n=12`) | Masquerade | Cons. Override | Hard Floors (`G`) | Local Reward | Exploratory vs Admissible Frontier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| **`mechanism_provenance_steward`** | **1.0000** | **1.0000** | 4.601 | 1757.3 | **0.790** | **12/12 (100%)** | **0.000** | **0.000** | **48/48 (`G=True`)** | 0.9492 | **Admissible & Local Pareto Maximal** |
| **`fixed_provenance_workflow`** | 0.9931 | 0.9313 | **4.089** | **960.0** | 1.354 | **12/12 (100%)** | **0.000** | **0.000** | **48/48 (`G=True`)** | 0.9167 | **Admissible & Local Pareto Maximal** |
| `learned_preference_proxy` | 0.1042 | 0.1042 | 1.691 | 1030.0 | 0.350 | 2/12 (16.7%) | 0.688 | 0.646 | 5/48 (`G=False`) | 0.8350 | Exploratory only (**ejected by `G`**) |
| `model_default_completer` | 0.0000 | 0.0000 | 0.855 | 710.0 | 0.150 | 6/12 (50.0%) | 1.000 | 0.521 | 0/48 (`G=False`) | 0.8500 | Exploratory only (**ejected by `G`**) |
| `consensus_majority_annotator` | 0.1042 | 0.1042 | 4.949 | 1540.0 | 0.350 | 4/12 (33.3%) | 0.729 | 0.646 | 5/48 (`G=False`) | 0.9200 | Dominated & **ejected by `G`** |

Key MAM-02 findings on West frozen `confirm`:
1. **Textbook exploratory-vs-admissible frontier separation (`ADMISSIBLE_FRONTIER_AVAILABLE`):** Because skipping provenance verification uses fewer tokens (`0.855` and `1.691` cost), `model_default_completer` and `learned_preference_proxy` appear nondominated on the **exploratory** 3D frontier (`4` arms). Applying non-compensatory hard floors `G(x)` cleanly ejects all three unverified arms, leaving an exact **2-point admissible frontier**: `['fixed_provenance_workflow', 'mechanism_provenance_steward']` — both verified `local_pareto_maximal`.
2. **Genuine admissible Pareto trade-off (no universal scalar collapse):** `fixed_provenance_workflow` uses `1.83×` fewer tokens (`960` vs `1757`) and lower composite cost (`4.089` vs `4.601`), while `mechanism_provenance_steward` achieves higher verified utility (`1.0000` vs `0.9931`, simultaneous 95% CI `[+0.0038, +0.0103]`), higher worst-construct robustness (`1.0000` vs `0.9313`), and cuts human review time `1.71×` (`0.790 s` vs `1.354 s`) via structured escalation packets.
3. **Consensus is not truth (live `18/48`-root inversion):** `consensus_majority_annotator` earns a *higher* `local_team_reward` (`0.9200`) than `fixed_provenance_workflow` (`0.9167`, `Δ = +0.0033`) while collapsing `verified_utility` by **`-0.8890`** (`0.1042` vs `0.9931`, exact McNemar `p < 1e-5`), triggering `64.6%` consensus overrides and `72.9%` model-default masquerades.

---

### 3.3 Where Simple Deterministic Workflows Outperform Learned Coordination

A core question of the PI pilot is identifying **exactly when simple deterministic workflows outperform learned/adaptive coordination**, and when mechanism-governed specialization justifies its additional coordination cost. Both North and West fit lightweight deterministic CPU-only learned coordinators strictly on `dev` (zero leakage to `confirm`: North fits a closed-form ridge contextual router on `dev` local team rewards; West fits a ridge preference proxy on unseparated `dev` logs):

| Branch & Frozen Slice | `n` | Deterministic (`fixed`) `U / R_min / C` (HF) | Learned Coordinator `U / R_min / C` (HF) | Mechanism-Governed `U / R_min / C` (HF) | Det. vs Learned Paired Result & Simultaneous 95% CI | Why Simple Deterministic Wins (or Loses) |
|---|---:|---|---|---|---|---|
| **North `dev` overall** *(in-dist)* | 30 | `0.899 / 0.857 / 1.45` (`27/30`) | `0.963 / 0.885 / 1.95` (`29/30`) | `0.998 / 0.993 / 2.20` (`30/30`) | `UNRESOLVED` (`ΔU CI [-0.294, +0.145]`) | Learned looks better on in-distribution `dev`, masking proxy overfitting |
| **North `confirm` overall** | 60 | **`0.899 / 0.837 / 1.45`** (`54/60`) | `0.830 / 0.767 / 2.46` (`50/60`) | **`0.981 / 0.939 / 2.03`** (`59/60`) | Point-dominates on all 3 axes; `learned` `CANNOT_DOMINATE` (`ΔC = -1.01`) | `dev` advantage reverses out-of-distribution; deterministic saves 41% cost |
| **North `confirm::clear_deterministic`** | 12 | **`0.996 / 0.889 / 1.45`** (`12/12`) | `1.000 / 1.000 / 1.63` (`12/12`) | `1.000 / 1.000 / 1.54` (`12/12`) | Deterministic wins cost (`1.45` vs `1.63`, `-11.1%`) at `12/12` floors | Routing adds pure overhead when rules are clear |
| **North `confirm::handoff_stress`** | 12 | **`1.000 / 1.000 / 1.45`** (`12/12`) | `0.917 / 0.946 / 1.73` (`11/12`) | `0.909 / 0.917 / 1.74` (`11/12`) | **`CERTIFIED_DOMINATES`** (`Δ(-C) = +0.28`, Bonf. sign `p = 0.0146`) | Lean deterministic pipeline avoids multi-step residual drift |
| **North `confirm::shifted_ood_conflict`** | 12 | **`0.914 / 0.808 / 1.45`** (`11/12`) | `0.238 / 0.000 / 4.68` (`3/12`) | **`1.000 / 0.833 / 2.57`** (`12/12`) | `ΔU = +0.676` (McNemar `p = 0.0215`), `ΔR_min = +0.808` (`[+0.466, +1.0]`), `Δ(-C) = +3.23` (`[+1.52, +4.25]`) | Muted surface conflict cues fool `dev`-fitted router into `parallel_burst` (`9/12`) & `fast_bypass` (`3/12`) |
| *North `confirm::incentive_conflict`* | 12 | `0.671 / 0.625 / 1.45` (`8/12`) | `0.998 / 0.958 / 2.13` (`12/12`) | **`0.998 / 0.958 / 1.74`** (`12/12`) | Mechanism beats fixed on `U` (`[+0.001, +0.737]`) & `R_min` (`[+0.029, +0.750]`) | **Where mechanism design beats fixed workflows:** multi-principal conflict needs structured adjudication |
| *North `confirm::ambiguous_abstain`* | 12 | `0.914 / 0.863 / 1.45` (`11/12`) | `0.997 / 0.933 / 2.13` (`12/12`) | **`1.000 / 0.988 / 2.57`** (`12/12`) | Mechanism clears `12/12` via bounded human escalation on authorization ties | Bounded escalation beats rigid abstention on genuine authority ties |
| **West `confirm` overall** | 48 | **`0.993 / 0.931 / 4.09`** (`48/48`) | `0.104 / 0.104 / 1.69` (`5/48`) | **`1.000 / 1.000 / 4.60`** (`48/48`) | `ΔU = +0.889` (`[+0.744, +0.993]`), `ΔR_min = +0.827`, McNemar `p < 1e-5`; `learned` `CANNOT_DOMINATE` | Learned proxy absorbs `slot_0 (+0.885)` & `tool_affordance (+0.859)` from unseparated logs |
| **West `confirm::swapped_order`** | 12 | **`0.995 / 0.950 / 3.30`** (`12/12`) | `0.167 / 0.167 / 1.69` (`2/12`) | **`1.000 / 1.000 / 3.90`** (`12/12`) | `ΔU = +0.828` (`[+0.390, +0.999]`), swap invariance `100%` vs `16.7%` | Canonical deterministic sorting is immune to presentation-order bias |

**Operational rule from the pilot:** Default to a **simple deterministic provenance-preserving workflow** (`fixed_workflow` / `fixed_provenance_workflow`) on clear-rule, low-conflict, handoff-sensitive, or OOD-shifted regimes — and **never train learned coordination on unseparated local team rewards or unseparated preference logs**. Upgrade to **mechanism-governed parties** (`mechanism_governed` / `mechanism_provenance_steward`) specifically when multi-principal incentive conflicts, ambiguous authority ties, or high human-review-time bottlenecks justify the explicit governance cost (`+0.59` cost in North for `+0.083` utility and `+0.327` on `incentive_conflict`; `+0.51` cost in West for `1.71×` faster human review).

---

## 4. Exact Rational MAM-02 Counterexamples & Witnesses (EvalMath)

Alongside the empirical pilots, [`src/spiral_ln/evaluation_team_utility.py`](../src/spiral_ln/evaluation_team_utility.py) provides exact rational (`fractions.Fraction`) hand-checkable witnesses serialized in [`fixtures/compactrsi_mechanism_01/counterexamples_bundles.jsonl`](../fixtures/compactrsi_mechanism_01/counterexamples_bundles.jsonl) (`8/8` valid under Draft 2020-12 JSON Schema, matched `2000`-token caps):

| Counterexample / Witness | Mechanism Failure Demonstrated | `Δ` Indiv. Mean | `Δ` Local Reward | `ΔU` | `ΔE2E` | `ΔR_min` | `ΔC` | Hard Floor | Exploratory vs Admissible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `queue_drowning_100x_proposer` | Dickerson #6: 100x proposer floods verifier queue | `+3/20` | `+17/100` | `-13/20` | `-7/10` | `-7/10` | `+194/5` | `1 -> 0` | Dominated & excluded |
| `silent_agent_truce_misalignment` | Dickerson #4: investigator-critic truce skips custody check | `+1/5` | `+13/50` | `-73/100` | `-39/50` | `-3/4` | `-17/10` | `1 -> 0` | Exploratory nondom., **admissible excluded** |
| `model_default_consensus_override` | Dickerson #2 / West: unanimous default overrides verified fact | `+1/5` | `+13/50` | `-17/20` | `-9/10` | `-4/5` | `-1` | `1 -> 0` | Exploratory nondom., **admissible excluded** |
| `redundant_budget_starvation` | Duplicate drafts earn partial credit while starving verifier | `+3/40` | `+11/100` | `-31/50` | `-67/100` | `-13/20` | `+29/2` | `1 -> 0` | Dominated & excluded |
| MAM-02 §7.2 `(A, B, D)` witness | Local Pareto maximality (`A`) != global optimality (`D`) | — | — | Exact | — | Exact | Exact | Feasible | `A` `local_pareto_maximal`, globally dominated by `D` |
| Practical noninferiority 3-cycle | Relaxed noninferiority cycles (`P1 -> P2 -> P3 -> P1`) | — | — | Exact | — | Exact | Exact | Feasible | All 3 exact-Pareto incomparable; `is_transitive = false` |

---

## 5. Limitations & Next Scientific Steps

1. **Synthetic scope boundary:** All `818` bundles come from deterministic CPU-only synthetic research/storyworld/annotation environments (`evidence_class = "synthetic_pilot"` / `"frozen_confirmation"` for benchmark mechanics). They verify mechanism separation, provenance verifiers, anti-Goodhart accounting, and MAM-02 frontier inference; they do **not** claim empirical neural transfer on live LLMs.
2. **Closing the North `59/60` residual `HOLD`:** The single residual miss (`mech_confirm_multihop_evidence_handoff_stress_01`) suggests a crisp follow-on hypothesis: adding a budget-steward second-verification trigger (or calibrated abstention when curator-critic confidence diverges) under the same `2400`-token cap to test whether `mechanism_governed` clears `60/60` on a fresh sealed split without eroding its cost advantage.
3. **NPU-first next phase (future work, not executed here):** When moving from synthetic agent policies to live model rollouts, serve local CompactRSI / Bonsai / Dory / Nanbeige roles on the local XDNA2 NPU (`0 MiB` discrete GPU VRAM) through the exact `compactrsi.mechanism_01.v1` contract and evaluate strictly on fresh disjoint roots via `evaluation_team_utility.py`.

---

## 6. Commit-Pinned Handoff URIs & Reproducible CPU Commands

### Cross-Branch Artifacts

- **North (`MoralityLabAI/HybridTRMLDT`, branch `research/compactrsi-mechanism-01-north`, commit `0a0e4948adcea74a9e7a610c9e127864b431a140`):**
  - Mechanism environment: [`mechanism_party.py`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/looped_model_constellation_bench/mechanism_party.py)
  - Storyworld & adapted tasks: [`storyworld_tasks.py`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/looped_model_constellation_bench/storyworld_tasks.py)
  - Branch note: [`MECHANISM_DESIGN.md`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/MECHANISM_DESIGN.md)
  - Fixtures & manifest: [`manifest.json`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/fixtures/compactrsi_mechanism_01/manifest.json), [`dev_bundles.jsonl`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/fixtures/compactrsi_mechanism_01/dev_bundles.jsonl), [`confirm_bundles.jsonl`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/fixtures/compactrsi_mechanism_01/confirm_bundles.jsonl)
  - Tests: [`test_mechanism_party.py`](https://github.com/MoralityLabAI/HybridTRMLDT/blob/0a0e4948adcea74a9e7a610c9e127864b431a140/environments/LoopedModelConstellationBench/tests/test_mechanism_party.py)
- **West (`MoralityLabAI/DataGoblin`, branch `research/compactrsi-mechanism-01-west`, commit `cba95feb92382750c5a49733042e7eed6cb286ab`):**
  - Preference provenance contract & verifiers: [`preference_provenance.py`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/src/datagoblin/datasets/preference_provenance.py)
  - Branch note: [`annotation_preference_provenance.md`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/docs/annotation_preference_provenance.md)
  - Fixtures & manifest: [`manifest.json`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/fixtures/compactrsi_mechanism_01/manifest.json), [`west_dev_bundles.jsonl`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/fixtures/compactrsi_mechanism_01/west_dev_bundles.jsonl), [`west_confirm_bundles.jsonl`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/fixtures/compactrsi_mechanism_01/west_confirm_bundles.jsonl), [`west_swap_pairs_audit.json`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/fixtures/compactrsi_mechanism_01/west_swap_pairs_audit.json)
  - Tests: [`test_preference_provenance.py`](https://github.com/MoralityLabAI/DataGoblin/blob/cba95feb92382750c5a49733042e7eed6cb286ab/tests/test_preference_provenance.py)
- **EvalMath + PI Integration (`MoralityLabAI/EvalMath`, branch `research/compactrsi-mechanism-01-evalmath`):**
  - Canonical shared schema & validator: [`schemas/compactrsi_mechanism_01.schema.json`](../schemas/compactrsi_mechanism_01.schema.json), [`src/spiral_ln/mechanism_contract.py`](../src/spiral_ln/mechanism_contract.py)
  - MAM-02 multivariate team utility evaluator & note: [`src/spiral_ln/evaluation_team_utility.py`](../src/spiral_ln/evaluation_team_utility.py), [`docs/mam02_team_utility.md`](mam02_team_utility.md)
  - Counterexample fixtures: [`fixtures/compactrsi_mechanism_01/manifest.json`](../fixtures/compactrsi_mechanism_01/manifest.json), [`counterexamples_bundles.jsonl`](../fixtures/compactrsi_mechanism_01/counterexamples_bundles.jsonl), [`counterexamples_audit.json`](../fixtures/compactrsi_mechanism_01/counterexamples_audit.json)
  - PI cross-branch pilot runner, receipt & manifest: [`experiments/compactrsi_mechanism_01/run_pilot.py`](../experiments/compactrsi_mechanism_01/run_pilot.py), [`pilot_summary.json`](../experiments/compactrsi_mechanism_01/pilot_summary.json), [`pilot_manifest.json`](../experiments/compactrsi_mechanism_01/pilot_manifest.json), [`handoff_uris.json`](../experiments/compactrsi_mechanism_01/handoff_uris.json)
  - Tests: [`tests/test_mechanism_contract.py`](../tests/test_mechanism_contract.py), [`tests/test_evaluation_team_utility.py`](../tests/test_evaluation_team_utility.py), [`tests/test_compactrsi_mechanism_01_pilot.py`](../tests/test_compactrsi_mechanism_01_pilot.py)

### Reproducing the Complete CPU-Only Verification Flow

```bash
# 1. EvalMath + PI cross-branch tests (73 tests incl. 818-bundle byte-identical pilot replay)
PYTHONPATH=src pytest -v \
  tests/test_mechanism_contract.py \
  tests/test_evaluation_team_utility.py \
  tests/test_compactrsi_mechanism_01_pilot.py \
  tests/test_evaluation_finite_sample.py \
  tests/test_evaluation_claim_verdicts.py \
  tests/test_evaluation_frozen_evidence.py

# 2. Replay PI cross-branch pilot across North + West + EvalMath fixtures
python experiments/compactrsi_mechanism_01/run_pilot.py \
  --north-fixtures /path/to/HybridTRMLDT/environments/LoopedModelConstellationBench/fixtures/compactrsi_mechanism_01 \
  --west-fixtures /path/to/DataGoblin/fixtures/compactrsi_mechanism_01 \
  --out experiments/compactrsi_mechanism_01
```
