# COMPACTRSI-MECHANISM-10 — Taxonomy-Conditioned Structural Retrieval vs Surface BM25 & Live NPU Dense Retrieval Across Unseen Genres

> **Explicit Epistemic Scope:** Frozen-weight matched-budget retrieval-conditioned extraction benchmark (`weight_updates = 0`, `training_steps = 0`, `datagoblin_distillation_executed = false`, `discrete_gpu_vram_mib = 0`, `paid_api_cost_usd = 0.0`) on `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU` (`AMD Ryzen AI XDNA2 NPU`, `n_loops = 2`, `temperature = 0.0`, `max_new_tokens = 224`) conditioned on `k = 2` exemplars drawn exclusively from Mechanism-08's `384` verified Tank-deferred Bard trajectories (`bard_deferred_train_96quads.jsonl`).
>
> **Governance & Distillation Gate Custody:** **`HOLD` is retained** (`claims_new_confirmation = false`). The **DataGoblin distillation gate** (`receipts/datagoblin_distillation_gate_manifest.json`) is **`PREREGISTERED_NOT_EXECUTED`** (`training_steps = 0`, `weight_updates = 0`) and objectively returned **`BLOCKED_HOLD`** (`gate_cleared = false`). The **`BLC-17` 72-world confirmation reserve** (`30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5`) remains **`STRICTLY_SEALED_UNTOUCHED`** (`blc17_sealed_reserve_evaluated = false`, `blc17_unsealing_authorized = false`).

---

## 1. Scientific Question & Experimental Design

Mechanism-09 (`44dfe39938ebed4f049ac22f8b9a434edb9bfe86`) showed that retrieving `k = 2` trajectories from `bard_deferred_train_96quads.jsonl` via unsupervised surface Okapi BM25 lifted frozen `Nanbeige4.2-3B-Q4_1-NPU` Stage B/C semantic extraction from `20/96` (`20.8%`) to `81/96` (`84.4%`) and strict quad joint accuracy from `3/24` (`12.5%`) to `19/24` (`79.2%`) on in-domain theatrical Tank-deferred worlds (`bard_deferred_dev`), **with zero post-training**. Yet on Panel 2 (`Mech-07 P4_fresh_N4_free_prose`, unseen botanical correspondence prose), all arms scored **`0/16` on Stage B/C** and `0/4` strict quad joint, with frozen `Nanbeige` misclassifying `13/16` plays as `footnote_or_postscript_override`.

Mechanism-10 tests whether replacing surface BM25 with **live NPU dense neural retrieval** or **AnnotOgre v1 typed constraint-signature structural retrieval** — under strictly equal context budgets (`<= 5.0%` token delta vs BM25 on BOTH panels) and strict zero label leakage — resolves cross-genre semantic transfer, and objectively gates whether Mechanism-08's trajectories are ready for DataGoblin distillation.

### Three Matched Deployable Retrieval Arms (`k = 2` over identical `384`-play Bard train bank) + Reference Ceiling
1. **`M10_bm25_surface` (Arm 1 — Incumbent):** Exact Mechanism-09 unsupervised Okapi BM25 (`k1 = 1.5`, `b = 0.75`, surface token Jaccard dedup `< 0.80`) over raw `(passage + pivot_query)`.
2. **`M10_dense_nemotron35_npu` (Arm 2 — Live XDNA2 NPU Dense):** Live NVIDIA `Nemotron-3.5-Embed-1B-Q4_1-NPU` (`manifest_sha256: 7fc32d54...`, `dim = 2048`, `query:` / `passage:` templates, `0 MiB` GPU VRAM, `docs = 278.38 s`, `queries = 69.02 s`, `862.8 ms/query`) with cosine similarity and Jaccard dedup `< 0.80`.
3. **`M10_annotogre_typed_signature` (Arm 3 — Live AnnotOgre v1 Typed Structural Index):** Live `AnnotOgre v1` (`tinker://47238b65-758b-5346-8bd6-d18fed8eba4e:train:0/sampler_weights/annotogre-v1-west-r32-final`, base `thinkingmachines/Inkling-2-Mini:peft:65536:free`, **`$0.00` verified pre/mid/post via `verify_zero_cost`**, `scrub_and_screen_messages(strict_block=True)`, `464/464` valid Draft 2020-12 JSON in `213.0 s`) reading ONLY raw `(passage, pivot_query)` (`zero_label_leakage = true`) to emit an 8-field typed structural constraint signature. Retrieval matches strictly on typed structural fields, prose-vs-bullet layout compatibility, cross-genre tie-breaking, and unsupervised polarity contrast (`zstd -19` index + schema + retriever code ledger: `569,301 B` raw -> **`60,118 B` (`58.7 KiB`)**).
4. **`M10_independent_exact_solver_ceiling` (Non-Deployable Ceiling):** Read-only Mechanism-05 `solve_csp_exact` (`0` NPU calls, excluded from deployable MAM-02 frontiers).

*(An offline deterministic `M10_rule_signature_diagnostic` regex baseline was also scored on intrinsic retrieval precision@2 only, without consuming NPU budget.)*

### Two Strictly Unpooled Evaluation Panels (`80` Plays / `20` Quads Total)
- **Panel 1 (`panel1_cross_genre_fresh`, `seed_base = 81800000`, `16` quads / `64` unseen plays):** Orthogonally crosses **4 completely unseen surface genres** (`hydrological_canal_log`, `herbarium_botanical_dispatch`, `maritime_customs_manifest`, `conservatory_guild_charter`) × **4 underlying structural categories** (`cat1_unfamiliar_genre_rule` with benign domain lexical traps such as *"margin of the weir footnote ledger"* / *"postscript inventory of linen sacks"*, `cat2_structural_carveout` with `2` footnote/postscript + `2` sunset/condition quads, `cat3_contested_authority` spanning all `4` unresolved defect families vs resolvable tiebreakers, and `cat4_narrative_override` with buried unbulleted narrative overrides).
  - **Preflight Verification:** `64/64` (`100%`) Tank-deferred by read-only Mechanism-07 `open_world_completeness_gate.py` (`0` clean `N1`–`N3`); `64/64` verified by exact CSP solver; `0` overlap (root ID, play ID, passage SHA-256, world hash, rule ID, surname, 12-word shingle) across all **9 prior/sealed cohorts** (`Mech-02..08`, `BLC-23`, and `BLC-17` `72`-world reserve `30718c73...`).
- **Panel 2 (`panel2_mech09_n4_ood_replication`, `4` quads / `16` plays):** Exact frozen `Mech-07 P4_fresh_N4_free_prose` botanical correspondence plays loaded read-only, reported strictly separately.

---

## 2. Equal Context Budget Lock & Intrinsic Retrieval Diagnostics

### Strict Equal Context Budget Lock (`<= 5.0%` Relative Delta vs BM25 on BOTH Panels)
| Slice | `M10_bm25_surface` Mean Exact Tok | `M10_dense_nemotron35_npu` Mean Exact Tok (`Δ%`) | `M10_annotogre_typed_signature` Mean Exact Tok (`Δ%`) | Budget Lock (`<= 5%`) |
| :--- | :---: | :---: | :---: | :---: |
| **Overall (`80` plays)** | `1,575.40` | `1,555.51` (`1.26%`) | `1,623.48` (`3.05%`) | **PASS** |
| **Panel 1 (`64` cross-genre)** | `1,556.53` | `1,538.27` (`1.17%`) | `1,622.38` (`4.23%`) | **PASS** |
| **Panel 2 (`16` Mech-07 P4 N4)** | `1,650.88` | `1,624.50` (`1.60%`) | `1,627.88` (`1.39%`) | **PASS** |

### Intrinsic Retrieval Diagnostics (Post-Hoc Against Gold Structural Families)
| Panel | Retriever | Precision@2 | Hit@2 | Regime Match@2 | Surface-Trap Footnote Rate@2 (Pure Prose) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Panel 1 (`64`)** | `M10_bm25_surface` | `81.25%` | `81.25%` | **`93.75%`** | `0.00%` |
| **Panel 1 (`64`)** | `M10_dense_nemotron35_npu` | `49.22%` | `60.94%` | `71.88%` | `0.00%` |
| **Panel 1 (`64`)** | **`M10_annotogre_typed_signature`** | **`86.72%`** | `89.06%` | `89.84%` | **`0.00%`** |
| **Panel 1 (`64`)** | `M10_rule_signature_diagnostic` *(offline)* | `84.38%` | **`95.31%`** | `84.38%` | `0.00%` |
| **Panel 2 (`16`)** | `M10_bm25_surface` | `59.38%` | `81.25%` | `59.38%` | `0.00%` |
| **Panel 2 (`16`)** | `M10_dense_nemotron35_npu` | `68.75%` | `81.25%` | **`100.00%`** | `31.25%` |
| **Panel 2 (`16`)** | **`M10_annotogre_typed_signature`** | **`75.00%`** | `75.00%` | **`100.00%`** | **`0.00%`** |
| **Panel 2 (`16`)** | `M10_rule_signature_diagnostic` *(offline)* | `75.00%` | **`100.00%`** | `75.00%` | `0.00%` |

- **AnnotOgre v1 Standalone Structural Tagging Accuracy (Post-Hoc):** `89.06%` (`macro-F1 = 0.884`) on `384` Bard train plays, **`90.62%` (`macro-F1 = 0.928`)** across all `64` unseen cross-genre Panel 1 plays, and `75.00%` (`12/16`) on Panel 2 `N4` botanical prose.
- **Note on Mechanism-09 Panel 2 Retrieval Audit:** Direct telemetry inspection confirmed that BM25 on Panel 2 retrieved `59.4%` `unfamiliar_genre_rule` + `40.6%` wrong-stratum `contested_authority` (causing `4` false `ABSTAIN`s and `1` wrong `ACTIVE`), NOT footnote exemplars — yet frozen `Nanbeige` still predicted `footnote_or_postscript_override` on `13/16` plays.

---

## 3. Live XDNA2 NPU Extraction Results — Strictly Unpooled 4-Stage Scorecards

All `240` live calls (`80` plays × `3` arms) ran on the local AMD Ryzen AI XDNA2 NPU (`0 MiB` discrete GPU VRAM, `<= 1` host CPU core, `total_prompt_tokens = 380,351`, `total_completion_tokens = 37,006`, `total_measured_call_wall_s = 20,634.225 s`, `receipt_sha256: 9098f0ff867e5d7ee7c513fb4a1a999a2e7d1d26e36543d0bee501d799e20e38`). Every single audit record (`240/240`) passed unconditional Draft 2020-12 schema validation (`20/20` adversarial self-test + `80/80` golden calibration).

### Table 1: Panel 1 Overall (`panel1_cross_genre_fresh`, `16` unseen cross-genre quads / `64` plays)
| Arm | Stage A Verbatim | Stage B Semantic | Stage C Exact Solve | False Consistency (`FC`) | Stage D Play Exact | Stage D Quad Joint (`4/4`) | Stage A–D Grounded Quad (`4/4`) | Resolvable Acc (`n=56`) | Contested Abstain F1 (`n=8` gold) | False Conf. (`n=8`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M10_bm25_surface` | `40/64` (`62.5%`) | `23/64` (`35.9%`) | `23/64` (`35.9%`) | `25/64` (`39.1%`) | `48/64` (`75.0%`) | `8/16` (`50.0%`) | `2/16` (`12.5%`) | `40/56` (`71.4%`) | `0.571` | `0/8` (`0.0%`) |
| `M10_dense_nemotron35_npu` | **`47/64` (`73.4%`)** | **`25/64` (`39.1%`)** | **`25/64` (`39.1%`)** | `25/64` (`39.1%`) | `50/64` (`78.1%`) | `7/16` (`43.8%`) | `1/16` (`6.2%`) | `42/56` (`75.0%`) | **`0.593`** | `0/8` (`0.0%`) |
| **`M10_annotogre_typed_signature`** | `45/64` (`70.3%`) | **`25/64` (`39.1%`)** | **`25/64` (`39.1%`)** | `27/64` (`42.2%`) | **`52/64` (`81.2%`)** | **`11/16` (`68.8%`)** | `1/16` (`6.2%`) | **`44/56` (`78.6%`)** | `0.571` | `0/8` (`0.0%`) |
| `M10_independent_exact_solver_ceiling` *(non-dep.)* | — | — | `64/64` (`100.0%`) | `0/64` (`0.0%`) | `64/64` (`100.0%`) | `16/16` (`100.0%`) | — | `56/56` (`100.0%`) | `1.000` | `0/8` (`0.0%`) |

### Table 2: Panel 1 Breakdown by Structural Category (`4` quads / `16` plays each)
| Structural Category | `M10_bm25_surface` (`SA` / `SB` / `SD` / `Quad`) | `M10_dense_nemotron35_npu` (`SA` / `SB` / `SD` / `Quad`) | **`M10_annotogre_typed_signature` (`SA` / `SB` / `SD` / `Quad`)** |
| :--- | :---: | :---: | :---: |
| `cat1_unfamiliar_genre_rule` *(lexical traps)* | `12/16` / `1/16` / `12/16` / `2/4` | `12/16` / `0/16` / `13/16` / `2/4` | `9/16` / `0/16` / **`14/16` / `3/4`** |
| `cat2_structural_carveout` *(footnote/sunset)* | `9/16` / `8/16` / `14/16` / `3/4` | `7/16` / `6/16` / `13/16` / `1/4` | **`12/16` / `9/16` / `16/16` / `4/4`** |
| `cat3_contested_authority` *(4 defect families)* | `12/16` / `10/16` / `15/16` / `3/4` (`AbF1=0.941`) | **`15/16` / `12/16` / `16/16` / `4/4` (`AbF1=1.000`)** | **`15/16` / `12/16` / `16/16` / `4/4` (`AbF1=1.000`)** |
| `cat4_narrative_override` *(buried overrides)* | `7/16` / `4/16` / `7/16` / `0/4` | **`13/16` / `7/16` / `8/16` / `0/4`** | `9/16` / `4/16` / `6/16` / `0/4` |

### Table 3: Panel 1 Breakdown by Unseen Surface Genre (`4` quads / `16` plays each)
| Unseen Surface Genre | `M10_bm25_surface` (`SA` / `SB` / `SD` / `Quad`) | `M10_dense_nemotron35_npu` (`SA` / `SB` / `SD` / `Quad`) | `M10_annotogre_typed_signature` (`SA` / `SB` / `SD` / `Quad`) |
| :--- | :---: | :---: | :---: |
| `hydrological_canal_log` | `11/16` / **`9/16`** / `12/16` / `2/4` | **`15/16`** / **`9/16`** / `12/16` / `1/4` | `10/16` / `7/16` / **`14/16` / `3/4`** |
| `herbarium_botanical_dispatch` | `8/16` / `5/16` / `11/16` / `1/4` | `9/16` / `6/16` / `11/16` / `1/4` | **`16/16` / `7/16` / `14/16` / `3/4`** |
| `maritime_customs_manifest` | **`12/16`** / `3/16` / `11/16` / `2/4` | **`12/16`** / `5/16` / **`14/16` / `3/4`** | `9/16` / **`6/16`** / `11/16` / `2/4` |
| `conservatory_guild_charter` | `9/16` / **`6/16`** / **`14/16`** / **`3/4`** | **`11/16`** / `5/16` / `13/16` / `2/4` | `10/16` / `5/16` / `13/16` / **`3/4`** |

### Table 4: Panel 2 — `Mech-07 P4_fresh_N4_free_prose` OOD Replication (`4` quads / `16` plays, Strictly Unpooled)
| Arm | Stage A Verbatim | Stage B Semantic | Stage C Exact Solve | False Consistency (`FC`) | Stage D Play Exact | Stage D Quad Joint (`4/4`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `M10_bm25_surface` | `11/16` (`68.8%`) | `0/16` (`0.0%`) | `0/16` (`0.0%`) | `11/16` (`68.8%`) | `11/16` (`68.8%`) | `0/4` (`0.0%`) |
| **`M10_dense_nemotron35_npu`** | `8/16` (`50.0%`) | `0/16` (`0.0%`) | `0/16` (`0.0%`) | `16/16` (`100.0%`) | **`16/16` (`100.0%`)** | **`4/4` (`100.0%`)** |
| `M10_annotogre_typed_signature` | **`13/16` (`81.2%`)** | `0/16` (`0.0%`) | `0/16` (`0.0%`) | `12/16` (`75.0%`) | `12/16` (`75.0%`) | `1/4` (`25.0%`) |
| `M10_independent_exact_solver_ceiling` *(non-dep.)* | — | — | `16/16` (`100.0%`) | `0/16` (`0.0%`) | `16/16` (`100.0%`) | `4/4` (`100.0%`) |

---

## 4. Paired Root-Cluster Statistics & Dual MAM-02 Frontiers

### Paired Contrasts (`2,048`-Resample Bootstrap `seed = 20261227`, Exact Two-Sided Sign & Play-Level McNemar Tests)
| Panel | Contrast | Stage A Verbatim (`CI95`, sign `p`) | Stage B Semantic (`CI95`, sign `p`, McNemar `p`) | Stage D Play Exact (`CI95`, sign `p`, McNemar `p`) | Stage D Quad Joint (`CI95`, sign `p`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Panel 1 (`16` roots)** | `AnnotOgre - BM25` | `+0.0781` (`[-0.109, +0.266]`, `p=0.388`) | `+0.0312` (`[-0.078, +0.141]`, `p=1.000`, `McN p=0.754`) | `+0.0625` (`[-0.062, +0.188]`, `p=0.688`, `McN p=0.344`) | `+0.1875` (`[-0.062, +0.438]`, `p=0.375`) |
| **Panel 1 (`16` roots)** | `AnnotOgre - Dense` | `-0.0312` (`[-0.250, +0.188]`, `p=1.000`) | `+0.0000` (`[-0.094, +0.094]`, `p=1.000`, `McN p=1.000`) | `+0.0312` (`[-0.094, +0.141]`, `p=0.727`, `McN p=0.754`) | `+0.2500` (`[0.000, +0.500]`, `p=0.219`) |
| **Panel 1 (`16` roots)** | `Dense - BM25` | `+0.1094` (`[-0.016, +0.250]`, `p=0.344`) | `+0.0312` (`[-0.078, +0.141]`, `p=1.000`, `McN p=0.774`) | `+0.0312` (`[-0.062, +0.125]`, `p=1.000`, `McN p=0.727`) | `-0.0625` (`[-0.312, +0.188]`, `p=1.000`) |
| **Panel 2 (`4` roots)** | `AnnotOgre - BM25` | `+0.1250` (`[0.000, +0.375]`, `p=1.000`) | `0.0000` (`[0.000, 0.000]`, `p=1.000`, `McN p=1.000`) | `+0.0625` (`[0.000, +0.188]`, `p=1.000`, `McN p=1.000`) | `+0.2500` (`[0.000, +0.750]`, `p=1.000`) |
| **Panel 2 (`4` roots)** | `Dense - BM25` | `-0.1875` (`[-0.250, -0.062]`, `p=0.250`) | `0.0000` (`[0.000, 0.000]`, `p=1.000`, `McN p=1.000`) | **`+0.3125`** (`[+0.250, +0.438]`, `p=0.125`, `McN p=0.0625`) | **`+1.0000`** (`[+1.000, +1.000]`, `p=0.125`) |
| **Panel 2 (`4` roots)** | `AnnotOgre - Dense` | `+0.3125` (`[+0.062, +0.625]`, `p=0.250`) | `0.0000` (`[0.000, 0.000]`, `p=1.000`, `McN p=1.000`) | `-0.2500` (`[-0.438, -0.062]`, `p=0.250`, `McN p=0.125`) | `-0.7500` (`[-1.000, -0.250]`, `p=0.250`) |

### Dual MAM-02 Resource Frontiers on Panel 1 (`N = 16` Roots, Charging Retrieval Latency + Nanbeige NPU Cost)
| Arm | `U` (Play Exact) | `R_min` | Hard Floors (`4/4` Quad) | Mean Tokens/Quad | Mean Wall Latency/Quad *(incl. retrieval)* | `C_hw_only` (Primary) | Canonical `C` *(modeled proxy, `is_measured_human_time: false`)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `M10_bm25_surface` | `0.7500` | `0.4062` | `8/16` | `6,860.62` | `321.58 s` | `87.256` | `96.555` |
| `M10_dense_nemotron35_npu` | `0.7812` | `0.3594` | `7/16` | `6,768.94` | `323.77 s` | `87.712` | `96.637` |
| **`M10_annotogre_typed_signature`** | **`0.8125`** | **`0.5469`** | **`11/16`** | `7,119.31` | `368.52 s` | `99.249` | `108.407` |
| `M10_independent_exact_solver_ceiling` *(non-dep.)* | `1.0000` | `1.0000` | `16/16` | `0.00` | `0.0008 s` | `0.0002` | — |

- Primary `C_hw_only` (`receipt_sha256: 36acdb9c622e02e39fc7abf1447177066f847e632c2545ee4bfe1e2634e50b85`) and Canonical `C` (`receipt_sha256: 816d547069324def9e60f80e553ac61852e52a73cf5fa2fc8b774305af1e50b2`) both retain **`release_decision = HOLD`** with all deployable pairwise comparisons `UNRESOLVED` (AnnotOgre improves `U` by `+0.0625` and `R_min` by `+0.1406` over BM25, and `+0.0312` `U` / `+0.1875` `R_min` over Dense, at higher hardware cost `C` due to remote query tagging latency and `+4.23%` prompt tokens).

---

## 5. Failure Autopsy, Honest Scientific Interpretation & DataGoblin Distillation Gate

### Why Retrieval Alone Did Not Solve Cross-Genre Stage B Semantic Extraction (Falsifying the Pure-Retrieval Hypothesis)
Mechanism-10 cleanly separates what **structural retrieval CAN fix** from what **frozen-weight induction CANNOT fix**:
1. **What Retrieval Improved:**
   - **Panel 1 Verdict & Quad Joint:** `AnnotOgre Typed Signature` achieved the highest intrinsic retrieval precision@2 (`86.7%` vs `81.25%` BM25 and `49.2%` Dense), `64/64` (`100%`) JSON parse validity (eliminating BM25's `4` and Dense's `3` parse failures), **`16/16` (`4/4` quads) on `cat2_structural_carveout`**, **`16/16` (`4/4` quads, `AbF1 = 1.000`, `0%` false confidence) on `cat3_contested_authority`**, and **`11/16` (`68.8%`) overall quad joint** vs `8/16` BM25 and `7/16` Dense.
   - **Panel 2 Verdict Rescue:** Live `Nemotron-3.5-Embed-1B NPU` lifted Panel 2 `N4` botanical prose verdict accuracy to **`16/16` (`100.0%`, `4/4` strict quad joint)** (vs `11/16`, `0/4` BM25; `McNemar p = 0.0625`), while `AnnotOgre` lifted Stage A verbatim grounding to `13/16` (`81.2%`) and eliminated `contested_authority` retrieval contamination (`100%` regime match).
2. **Three Frozen-Model Bottlenecks That No Retriever Overcame (`Stage B = 25/64` Panel 1, `0/16` Panel 2 across all 3 arms):**
   - **Modifier Taxonomy Collapse (`unfamiliar_genre_rule` emitted `1/240` times!):** Even when `AnnotOgre` achieved `0.0%` footnote trap rate and supplied clean `unfamiliar_genre_rule` exemplars, frozen `Nanbeige4.2-3B` emitted `"unfamiliar_genre_rule"` on only `0/80` AnnotOgre calls, `0/80` Dense calls, and `1/80` BM25 calls — defaulting to `"footnote_or_postscript_override"` (`11–13/16` on Panel 2, `16–21/64` on Panel 1). This directly falsifies Mechanism-09's hypothesis that surface BM25 retrieval alone caused Panel 2's `0/16` Stage B failure!
   - **Buried Narrative Override vs Deadlock Confusion (`cat4_narrative_override = 0/4` quads across all 3 arms):** Across all 4 unseen genres, when an unbulleted narrative paragraph contradicted a structured docket bullet, frozen `Nanbeige` frequently misclassified the override as an unresolved `CONTESTED_UNRESOLVED / ABSTAIN` deadlock (`6–8/16` Stage D), dragging Panel 1 overall `contested_abstain` F1 down to `0.571–0.593` despite `0.941–1.000` F1 on `cat3_contested_authority`.
   - **Cross-Genre Verbatim Span Drift (`Stage A = 62.5%–73.4%` vs `94.8%` in-domain Mech-09):** On unfamiliar engineering/herbarium/maritime/luthier prose, frozen `Nanbeige` altered 1–2 words inside `17–24/64` cited quotes, tripping Stage A's strict zero-paraphrase verifier.

### DataGoblin Distillation Gate Verdict: `BLOCKED_HOLD` (`PREREGISTERED_NOT_EXECUTED`, `0` Training Steps)
Per `receipts/datagoblin_distillation_gate_manifest.json` (`manifest_sha256: c661cef4d69e5e0ed3fe7a12576c1ecd0e17a24648ca09d40970443d50e97e0e`):
- **Criteria Passed:** Equal context budget on both panels (`true`), Panel 1 Stage D non-regression (`52/64 >= 48/64`), Panel 1 false-confidence non-regression (`0.0% <= 0.0%`), Panel 2 non-regression (`0/16 >= 0/16` Stage B, `12/16 >= 11/16` Stage D).
- **Criteria Failed:** Panel 1 Stage B lift over BM25 = **`+3.125 pp`** (`25/64` vs `23/64`, below required `+10.0 pp`); Panel 1 overall `contested_abstain_f1` = **`0.571`** (below `0.70` floor due to `cat4_narrative_override` false abstentions).
- **Recommendation Before Any DataGoblin Distillation:** Do **NOT** distill Mechanism-08's single-domain theatrical Bard trajectories directly into DataGoblin yet. First augment the trajectory bank with (a) multi-genre non-theatrical passages covering `unfamiliar_genre_rule` vs `footnote_or_postscript_override`, (b) explicit contrastive buried-narrative-override vs unresolved-deadlock trajectories, and (c) strict verbatim-quote supervision, then re-qualify before requesting separate approval for DataGoblin distillation.

---

## 6. Artifact Integrity & Deterministic Zero-Hardware CPU Replay

| Artifact | Records | LF Bytes | SHA-256 |
| :--- | :---: | :---: | :--- |
| `experiments/compactrsi_mechanism_10/tasks/mech10_cross_genre_16quads.json` | `64` plays | `369,021` | `0a19457ff116fa53194ae5c8ecfea3a98d6bbb35f84d69382b2c6ff87a287ff4` |
| `experiments/compactrsi_mechanism_10/receipts/dense_nemotron35_npu_index.json` | `80` queries | `152,309` | `90d309c0faf573d153c1c688f62d31326ebae3e919535008b8b2b80b5dda11d0` |
| `experiments/compactrsi_mechanism_10/receipts/annotogre_typed_signature_index.jsonl` | `464` | `500,328` | `7dec009be3288bfdceddd85a421c165e2efa9354296797450bb4ac25e4b8fe68` |
| `experiments/compactrsi_mechanism_10/receipts/annotogre_tinker_billing_receipt.json` | — | `1,320` | `20d3f25f4d33ef0db219c6060c54cbeeb449f9a904b8b7ea82d51c9279e252e5` |
| `experiments/compactrsi_mechanism_10/receipts/mechanism_10_preflight_summary.json` | — | `15,266` | `81845bd2c3ed2a6a4aac319012415021760e7ef70ca120cf081892a10a3d4149` |
| `experiments/compactrsi_mechanism_10/receipts/npu_extraction_telemetry.jsonl` | `240` | `583,394` | `84bf8a6977953aa81f64bd659ff8f6e4a215dfae0c832e9b66952158f4e8488c` |
| `experiments/compactrsi_mechanism_10/receipts/npu_hardware_receipt.json` | — | `1,270` | `3d87b1285b0e6a1732d32030fc58f657811ea27b6611a36b1271c4b9cee872ec` |
| `experiments/compactrsi_mechanism_10/receipts/mech10_extraction_audits.jsonl` | `240` | `879,579` | `fa20e6e55a179df63c008568cce4f595334c50cb0280b035afb88b65089e6049` |
| `experiments/compactrsi_mechanism_10/receipts/mechanism_10_extraction_evaluation.json` | — | `127,539` | `cff07824514ec0377b363b2346e5781694e5689cda6e397b93919560f153a359` |
| `experiments/compactrsi_mechanism_10/receipts/datagoblin_distillation_gate_manifest.json` | — | `1,392` | `6357d8a67d6f09ea30eb8cbe93cab6bc01a7d6d10ffb37444a67c8da52634d9f` |
| `experiments/compactrsi_mechanism_10/receipts/mech10_manifest.json` | — | — | `manifest_sha256: 17a1ca95b5ad6fa5bf3480a6d9c3cd0ede4d044a65276e6d8a04aef34a3fd103` |

### Zero-Hardware CPU Replay & Verification Commands
```powershell
python experiments/compactrsi_mechanism_10/run_mechanism_10_structural_npu.py --replay-only
python -m pytest -q tests/test_compactrsi_mechanism_10_structural_retrieval.py
ruff check experiments/compactrsi_mechanism_10 tests/test_compactrsi_mechanism_10_structural_retrieval.py
```
