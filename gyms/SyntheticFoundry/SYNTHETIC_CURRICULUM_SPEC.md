# ESF-01 Synthetic Curriculum Specification

**Custody & Provenance Rule:** Every executable task pack in `gyms/SyntheticFoundry/corpus/` is generated strictly by operator-authored exact-rational Python generators (`teacher_data_included: false`, `fable_outputs_excluded: true`). Fable's paid research reviews remain strictly isolated in `runs/esf01/` (`custody: research_only`, `training_eligible: false`) and are never exported into training or evaluation packs.

---

## 1. Corpus Overview (20 Implemented Exact Families)

All 20 families use canonical JSON hashing (`sha256`) for deterministic, seed-independent `discovery` (80%) vs `development` (20%) assignment (`int(task_id[:8], 16) % 5 == 0`), guaranteeing **0 overlap** across splits and profiles. Every answer is exact rational (`fractions.Fraction` serialized as lowest-terms strings), integer, boolean, or structured list/null—zero floating-point tolerances.

### A. Baseline Suite — 16 Implemented Families (`src/spiral_ln/evaluation_synthetic_foundry.py`)

Generated across all 3 difficulty profiles (`baseline`, `boundary`, `structural_shift`) and 2 splits (`discovery` target 64/family, `development` target 32/family) under `gyms/SyntheticFoundry/corpus/baseline_packs/`:

| Pack | Profile | Split | Target / Fam | Actual Tasks | Unique IDs | Exact Recheck | `tiktoken:cl100k_base` Prompt+Input | `tiktoken:cl100k_base` Gold | Combined Tokens | Exhausted Families |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `baseline_discovery` | `baseline` | `discovery` | 64 | 1,021 | 1,021 | 100% | 110,705 | 29,005 | 139,710 | `capacity: 61/64` (exact 72-instance 2×2 domain) |
| `baseline_development` | `baseline` | `development` | 32 | 491 | 491 | 100% | 53,246 | 13,415 | 66,661 | `capacity: 11/32` (exact 72-instance 2×2 domain) |
| `boundary_discovery` | `boundary` | `discovery` | 64 | 1,021 | 1,021 | 100% | 110,384 | 28,181 | 138,565 | `capacity: 61/64` |
| `boundary_development` | `boundary` | `development` | 32 | 491 | 491 | 100% | 52,902 | 13,198 | 66,100 | `capacity: 11/32` |
| `structural_shift_discovery` | `structural_shift` | `discovery` | 64 | 1,024 | 1,024 | 100% | 119,501 | 35,238 | 154,739 | None (3×2 grid, sizes 1..3) |
| `structural_shift_development` | `structural_shift` | `development` | 32 | 512 | 512 | 100% | 59,435 | 17,122 | 76,557 | None |
| **Baseline Total** | **3 profiles** | **2 splits** | — | **4,560** | **2,936 disc / 1,429 dev (0 overlap)** | **4,560 / 4,560** | **506,173** | **136,159** | **642,332** | Only `capacity` on 2×2 |

*Cross-profile uniqueness note:* Because `baseline` and `boundary` share the finite 72-instance `capacity` domain (plus a small number of discrete edge draws in `private_stopping` / `disclosure`), global unique IDs across all 3 profiles are `2,936` discovery + `1,429` development (`4,365` globally unique across profiles, `0` cross-split overlap).

### B. Newly Implemented & Dual-Verified Suite — 4 ESF-01 v2 Families (`src/spiral_ln/evaluation_synthetic_foundry_v2.py`)

Derived directly from convergent referee mathematics and implemented independently from scratch with **dual algorithmically independent exact solvers** (generated under `gyms/SyntheticFoundry/corpus/v2_packs/`, targets 32 discovery / 16 development per family):

| Family | Source Grounding | Independent Solver 1 | Independent Solver 2 | Difficulty Shift Axis | Tasks (6 packs) |
|---|---|---|---|---|---|
| `cpf_moment` | `paper/correlated_proof_fidelity.md` + `fidelity`/`frontier` E1 | Closed-form Hausdorff bounds $[m_2^2/m_1,\; m_2 - (m_1-m_2)^2/(1-m_1)]$ & blindspot $\beta(1-\beta)(1-e)^2$ | Explicit construction & direct moment check of both extremal 2-atom rational laws on $[0,1]$ | Boundary extremal moments ($m_2 \in \{m_1^2, m_1\}$); larger denominators in `structural_shift` | 144 |
| `triad_confound` | `paper/gold_calibration_second_grader.md` + `feedback` E1 | Closed-form mixture moments, Jensen triad bias, and 4-body Walsh residual $W_4$ | Brute-force 64-cell exact $(Y, D, R_1, R_2, R_3, R_4)$ marginalization to 16-cell table | `boundary`: exact $e_{\text{easy}}=0, e_{\text{hard}}=1/2$; `structural_shift`: asymmetric $\pi \neq 1/2$ + nonzero rater copying $\rho_{12} > 0$ | 144 |
| `faw_parity` | `paper/agency_worlds.md` + `fidelity` E2 | Exact binomial tail sum with fair ties + exact parity check $A_{2k}=A_{2k-1}$ | Exact 1D Pascal-triangle dynamic programming over vote counts $0 \dots \text{cap}$ | `boundary`: critical cost thresholds triggering myopic traps; `structural_shift`: larger stakes $n \le 200$ and cap $11 \dots 19$ | 144 |
| `f2_cover_gap` | `paper/quotient_fractional_cover.md` + `mechanisms` E2 | Exact rational Bland-rule simplex LP + strong duality check (`primal == dual` in $\mathbb{Q}$) | Exact bitmask branch-and-bound minimum integer cover + analytic $2 - 2^{1-k}$ vs $k$ check on full $\mathbb{F}_2^k \setminus \{0\}$ | `boundary`: full $\mathbb{F}_2^3 \setminus \{0\}$; `structural_shift`: $\mathbb{F}_2^4 \setminus \{0\}$ (up to 15×15 hyperplane incidence) | 141 |
| **v2 Total** | **4 new families** | **100% dual-verified** | **0 cross-split overlap** | **105,444 prompt+input + 30,369 gold = 135,813 tokens** | **573** |

**Combined Independent ESF-01 Corpus Total (v1 + v2 + v3):** **24 families**, **18 packs + 32 coupled protocol-flip twin pairs**, **5,533 exact tasks**, **861,179 `tiktoken:cl100k_base` tokens** (`676,109` prompt+input + `185,070` gold), **0 discovery/development overlap**, **0 teacher tokens**.

### C. ESF-01 v3 — Storyworld/MAS Gyms, Protocol-Flip Twins & Agonist Exact CPU Referee (`src/spiral_ln/evaluation_synthetic_foundry_v3.py`)

Built to plug directly into DataGoblin's `Agonist` loop (`corpus/v3_packs/`, CLI `scripts/run_esf01_v3_agonist.py`):

| Family / Harness | Mechanism | Independent Cross-Check | Exact Output |
|---|---|---|---|
| `online_revocation` | Storyworld plot-twist revocation (`none`, `anonymous_drop_one`, `named_index`) | Terminal partition Bell enumeration vs depth-by-depth online $k$-state automaton DP & Myhill-Nerode widths | Separates terminal regret (`0`) from online 2-state regret (`1/8` on majority-of-3) |
| `operator_commutation` | 2-round MAS `Hide` × `Feedback` pipeline | Cell-wise Bayes argmax vs exhaustive deterministic policy enumeration | Exact commutation defect (`0` when `Feedback` off; `> 0` when `Hide` precedes `Feedback`) + state/action witness |
| `bpd_loop` | $T$-pass tied-weight storyworld circuits (`max`, `or`, `add`, `xor`) | Direct pass-by-pass rollout vs closed-form operator algebra | Refill trap (`final_only=0, all_pass>0`) vs XOR parity sign reversal (`refill_gap < 0`) |
| `self_audit_gate` | Eval-hygiene self-audit (`brier_floor`, `verify_vs_identify`, `triad_refusal`) | Direct expectation vs per-bucket Bayes Brier; set-cover vs minimax tree DP; 64-cell Walsh-4 check | Emits `CLEAN`, `LEAK_DETECTED`, `NOT_IDENTIFIED`, or `BUDGET_UNDERSTATED` + exact repair |
| **Protocol-Flip Twins** | 32 coupled pairs flipping 1 protocol bit (`max↔xor`, `feedback False↔True`, `none↔named_index`, `verify↔identify`) | Strict paired scoring (`score_paired_twins`) | Cue-invariant shallow baseline scores `1/2` single / **`0` paired**; exact oracle scores `1` |
| **Agonist CPU Referee** | Architect-vs-Saboteur exact adjudicator (`adjudicate_match`) | Deterministic verification in $\mathbb{Q}$ (`llm_judge_used: false`) | 8-match demo receipt: `6` verified `SABOTEUR_BREAK`s + `2` verified `ARCHITECT_HOLDS` defenses |

---

## 2. Difficulty Axes & Curriculum Sequencing

For future curriculum experiments (pending independent DataGoblin admission review and model-facing evaluation with depth-matched baselines), tasks are indexed along five orthogonal axes:

1. **Iteration / Horizon Depth:** Number of exact algorithmic passes required (e.g., `reuse` generations $G$, `faw_parity` cap $M$, `patch` category depth, `disclosure` query budget $b$, `adaptive_risk` tree depth).
2. **Carried Sufficient-Statistic Width:** Minimal state needed across passes (e.g., `revocation` partition/automaton states, `adaptive_cpf` surviving mass vector, `faw_parity` binomial state vector).
3. **Identifiability Regime:** `point_identified` vs `interval_bounded` (`cpf`, `cpf_moment`) vs `non_identifiable_confound` (`triad_confound`, `paired`) vs `dual_certificate_required` (`f2_cover_gap`).
4. **Structural Boundary / Trap Flag:** Parity plateaus causing myopic failure (`faw_parity`), extremal Fréchet/Hausdorff boundaries (`cpf`, `cpf_moment`), tight ties (`judge` F3), and unit-capacity vs capacity-2 lattice thresholds (`capacity`).
5. **Orbit / Canonical Split Isolation:** Exact input identity prevents duplicate leakage today; Phase 2 family-disjoint confirmation must additionally split by canonical isomorphism/orbit class (divisor-embedding closure for Collatz, gauge-fixing for `UGCS`, hypergraph isomorphism for `f2_cover_gap`, coordinate/block permutation orbits for `capacity`).

---

## 3. Proposed Next-Wave Candidate Generators (Pending Independent Implementation)

Synthesized from all six referee panels for ESF-01 v3 (not yet implemented; listed as formal engineering specifications):

| Proposed Family | Input Contract | Dual Independent Gold | Canonical Split Strategy | Primary Transfer Target |
|---|---|---|---|---|
| `online_revocation` | Horizon $n \le 6$, alphabet, decision $f$, revocation rule (none/named/anonymous), state budget $k$ | Backward Nerode partition refinement vs brute-force response-vector hashing + online automaton DP | Isomorphism class of $(f, \text{rule})$; hold out horizon $n+1$ and unseen rules | Recurrent memory width (`DG2-002-PLE`, `SRS-052/053`) |
| `gauge_z` | Connected multigraph ($\|V\| \le 10, \|E\| \le 14$), gains in $\mathbb{F}_2^s$ ($s \le 3$) | Brute-force over $q^{\|V\|-1}$ potentials vs $2^{\|E\|}$ balanced-subset expansion with union-find | BFS-tree gauge fixing + canonical graph labeling; hold out $s=3$ and $\beta_1 \ge 4$ | Looped spanning-tree / parity propagation |
| `trigger_access` | Rational prior $p$ ($\le 12$ atoms), budget $q \le 5$, miss arity $b \in \{1,2,3\}$, false-negative rate $\beta$ | Exact backward induction over transcripts vs closed-form concave greedy / $b$-ary node bound | Train on $(b=1, \beta=0)$; structural shift holds out unseen $(b, \beta)$ | Research judgment & protocol-shift sensitivity |
| `horn_ledger` | Definite Horn program ($\le 40$ rules), facts, goal, verifier-call budget $B$ | Linear-time forward-chaining rank vs exact minimum derivation size search + independent replayer | Rule-dependency hypergraph isomorphism; hold out rank depth $7 \dots 12$ | Looped fixed-point depth extrapolation (`SRS-002`) |
| `collatz_divisor_strata` | $d \equiv 1 \pmod 4, \gcd(d,6)=1$, readout menu (residue, divisor signature) | Exact odd-core orbit enumeration cross-checked by $T_d(g m) = g T_{d/g}(m)$ | Union-find closure over divisor embeddings $d \sim d/g$ | Leak-free basin readout & baseline calibration |
| `mutation_cert` | First-order sentence over small signature, typed mutation, domain bound $N \le 4$ | Independent finite-model checker enumerating all structures up to size $N$ (with separating structure) | Mechanism family as split unit ($\ge 12$ sealed test families) | Semantic proof fidelity & self-evaluation (`CPF-04/06`) |
