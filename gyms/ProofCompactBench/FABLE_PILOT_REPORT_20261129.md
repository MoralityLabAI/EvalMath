# ProofCompactBench Fable 5.2 Research Distillation Pilot (2026-11-29)

Status: **completed capped 24-task initial batch + 6-task sanitized-feedback repair round** on `claude-fable-5-2` (`effort=high`, `max_tokens=12000`, `api_version=2026-10-21`, CPU-only verification). Raw API transcripts and staged collator shards remain outside public Git; `training_ready=false`, `admitted_tokens=0`.

## 1. Executive Metrics

| Stage | Tasks | Valid JSON | Cert Valid | Exact Optimal | Accepted (Full Trace) | Input Tokens | Output Tokens (Thinking / Visible) | Est. API Cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Initial batch (`pcb-0`..`pcb-3`) | 24 | 24/24 (100%) | 24/24 (100%) | 24/24 (100%) | 18/24 (75.0%) | 27,301 | 69,040 (32,364 / 36,676; 46.9% thinking) | \$2.9800 |
| Repair batch (sanitized verifier feedback) | 6 | 4/6 (66.7%) | 4/6 (66.7%) | 4/6 (66.7%) | 4/6 (66.7%) | 16,371 | 9,938 (3,441 / 6,497; 34.6% thinking) | \$0.5285 |
| **Combined** | **24 unique** | **24/24** | **24/24** | **24/24** | **22/24 (91.7%)** | **43,672** | **78,978 (35,805 / 43,173)** | **\$3.5085** |

Pricing verified against Anthropic documentation (`claude-fable-5-2`: \$8/M input, \$40/M output; zero cache reads/writes). Total spend (\$3.51) remained well below the \$15.00 initial ceiling (initial worst-case reservation \$11.83; repair reservation \$3.05 under separate \$5.00 guard).

### Per-Family Initial Breakdown (4 Tasks per Family)

| Family | Cert Valid | Optimal | Initial Accepted | Post-Repair Accepted | Mean Words (Min–Max) | Output Tokens (Thinking %) | Initial Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| `factoring` | 4/4 | 4/4 | 4/4 (100%) | 4/4 (100%) | 596.0 (557–635) | 10,899 (43.6%) | \$0.4803 |
| `scheduling` | 4/4 | 4/4 | 2/4 (50%) | 4/4 (100%) | 644.8 (547–713) | 12,425 (51.4%) | \$0.5315 |
| `repair` | 4/4 | 4/4 | 0/4 (0%) | 2/4 (50%) | 570.2 (535–597) | 15,696 (63.6%) | \$0.6631 |
| `retention` | 4/4 | 4/4 | 4/4 (100%) | 4/4 (100%) | 615.5 (550–693) | 8,984 (31.1%) | \$0.3933 |
| `uniform` | 4/4 | 4/4 | 4/4 (100%) | 4/4 (100%) | 693.8 (627–786) | 9,479 (29.8%) | \$0.4134 |
| `continuation` | 4/4 | 4/4 | 4/4 (100%) | 4/4 (100%) | 586.8 (564–608) | 11,557 (48.6%) | \$0.4985 |

All 24/24 initial responses satisfied the 6-section completeness check (535–786 words, mean 617.8; all inside the 450–850 target window), exact alternative validation (24/24), and `claimed_optimal` calibration (24/24).

## 2. Independent Prose Quality Review

All 24 initial explanations and 4 completed repair explanations were reviewed directly for correctness, specificity, originality, and epistemic discipline:

- **Epistemic discipline (24/24 pass):** Zero fabricated Lean replays, zero false claims of real verifier RAM/time savings, explicit acknowledgement of finite synthetic proxy boundaries, and explicit hand-arithmetic disclosures.
- **Confidence calibration before grading:** Mean self-reported confidence was **0.929** on the 18 initially accepted tasks versus **0.788** (minimum **0.62** on `pcb-1-repair` and `pcb-3-repair`) on the 6 initially rejected tasks — a `-0.141` drop aligned with specification ambiguity before seeing any verifier output.
- **Mathematical specificity:** Every trace derived exact instance calculations, explicit lower/upper bounds, and non-trivial alternatives (including tied optima vs. strictly worse feasible schedules, root-only greedy traps in factoring, rank-deficient multi-twist collisions in uniform witness selection, and depth-2 distinguishing words in continuation quotients).

## 3. Failure Modes & Unsuccessful Approaches

1. **Schema-Semantics Ambiguity (`evidence_mismatch`, 6/24 initial failures — 100% of initial rejections):**
   - All 6 rejections (`pcb-2-scheduling`, `pcb-3-scheduling`, `pcb-0..3-repair`) had **100% optimal certificates, exact peaks, exact `first_invalid_step` / `missing_predecessors`, and exact step-by-step live allocation traces in prose**, yet populated `evidence.allocation_weights` with raw per-node weights `[w(v)]` instead of per-step total live weights `[w(v) + live(S)]`.
   - Root cause: `trace_core.mjs` defines `evidenceFields` for `scheduling`/`repair` as `"allocation_weights (array in submitted execution order)"` without stating "cumulative live weight at allocation". On `pcb-0-scheduling` and `pcb-1-scheduling`, Fable explicitly flagged this interpretation in `limitations` and guessed right; on the other 6 tasks it flipped to raw node weights.
   - **Recommended `v2.1` spec fix (do not mutate frozen `v2`):** Clarify `"allocation_weights (array of total live weight w(v) + sum(live predecessors) at each allocation step, in execution order)"` and explicitly state `"sinks with no consumers are released immediately after their own allocation step"`.
2. **Mid-Stream Provider `stop_reason="refusal"` During Repair (2/6 repair tasks: `pcb-2-repair`, `pcb-3-repair`):**
   - On all 4/4 repair tasks that reached `end_turn` (`pcb-0-repair`, `pcb-1-repair`, `pcb-2-scheduling`, `pcb-3-scheduling`), Fable accurately diagnosed the raw-vs-live accounting error and achieved **4/4 (100%)** full trace acceptance without ever seeing gold answers, optimum values, or numeric scores.
   - On `pcb-2-repair` and `pcb-3-repair`, Fable correctly fixed `allocation_weights` (`[3,6,8,4,6]` and `[4,10,2,11,8,5]`) and began writing the diagnosis before the provider terminated the stream mid-JSON with `stop_reason="refusal"` (489 and 589 thinking tokens respectively). Per no-retry discipline, these are logged as incomplete operational failures (`4/6 = 66.7%` repair success rate).
3. **Adaptive Compute Inflation Under Spec Ambiguity:**
   - `repair` consumed **9,987 thinking tokens** (63.6% of output) — **3.58x** more than `retention` (2,791) or `uniform` (2,827) — largely spent analyzing the unstated sink-retention convention (`free after own step` vs `retain to end`) and searching for convention-robust schedules.

## 4. Recurring Mathematical Strategies & Cases Where Local Compression Increases Global Cost

### Recurring Strategies
1. **Primal-Dual Certificate Matching (Avoids Exhaustive Search):**
   - *Scheduling/Repair:* Certifying optimality via the local star bound $B = \max_v (w(v) + \sum_{u \in d(v)} w(u))$ whenever attained (tight on all 8/8 small pilot instances, contrasting with RH-COMP-06's real readable GRH graph where exact peak 520 exceeds $B = 458$ by 62 handles).
   - *Retention:* Zero-capacity elimination followed by time-slice clique bounds (e.g., `pcb-0-retention`: $c_5 = 0$ eliminates $\{3,5\}$, $c_1 = 2$ bounds $\{0,1,2\} \le 2$, plus $\{4\} \le 1 \implies \le 3$, and $c_3 = 1$ forces $\{1,2,4\}$).
   - *Factoring:* Separable marginal-savings decomposition when `root_cap` is slack at the unconstrained top-$k$ set.
2. **Convention-Robust Tie-Breaking:**
   - On 4/8 scheduling/repair instances (`pcb-1-scheduling`, `pcb-2-scheduling`, `pcb-0-repair`, `pcb-3-repair`), Fable explicitly detected tied optima under sink-release semantics and selected schedules that **remain optimal under sink-retention semantics** as well (e.g., `[0,1,2,3,4,5]` over `[0,3,5,1,2,4]` on `pcb-0-repair`, avoiding a 30 -> 35 spike if sinks persist).
3. **Pullback-Functor Duality (`continuation`):**
   - Rather than brute-force explicit-state Moore partitioning, Fable consistently pulled linear observation functionals back through transposed action rows ($f \mapsto \bigoplus_{i: f_i = 1} \mathrm{row}_i(T_a)$) until rank stabilization, certifying $|\text{classes}| = 2^{\mathrm{rank}(W)}$ and constructing minimal distinguishing action words (including depth-2 separation on `pcb-2-continuation`: `action 0` twice splits states `0` and `5` missed by the 8-class depth-1 quotient).

### Local Compression Increasing Global Computational Cost
Observed directly across three families:
- **Single-use factoring trap (`factoring`):** Per-block closure saving is $\Delta_{\mathrm{cl}}(i) = (u_i - 1)b_i - u_i c_i - h_i$, while root-only saving is $\Delta_{\mathrm{root}}(i) = u_i(b_i - c_i)$. Whenever $u_i = 1$, $\Delta_{\mathrm{cl}}(i) = -(c_i + h_i) < 0$ even when $\Delta_{\mathrm{root}}(i) = b_i - c_i > 0$. On `pcb-0-factoring`, the root-only optimum `{0,2,4}` shrinks parent size from 61 to 59 but **increases total closure cost by +13** (118 -> 131: +7 net loss on single-use block 4 plus displacing profitable block 1). The same single-use penalty recurs on `pcb-1` (block 1: parent -11, closure +8), `pcb-2` (block 2: parent -3, closure +8), and `pcb-3` (blocks 2 & 4: parent -16/-8, closure +6/+9).
- **Long-interval greedy trap (`retention`):** On `pcb-0-retention`, retaining long interval `0 = [1,3]` maximizes single-interval span but consumes the sole unit at time 3 needed by `[3,4]`, forcing an extra reload (4 vs 3).
- **Early branch-opening trap (`scheduling`/`repair`):** Starting a secondary chain before resolving a heavy fan-out drags idle frontier weight across the bottleneck (e.g., `pcb-3-scheduling` `[0,2,4,3,1,5]` pays +5 peak weight by opening `2->3` before heavy leaf `4`).

## 5. Connections to RH-COMP-01..07, Compactification-Theory, MathCan & DataGoblin

- **RH-COMP-01 / 02 / 04 / 06 (DAG peak & bounded retention):** Pilot instances confirm the local star bound $B$ certifies optimality quickly on low-width trees/series-parallel graphs, motivating a **star-bound gap detector** ($\Delta_{\mathrm{gap}} = \mathrm{OPT} - B$) for Compactification-Theory to separate easy graphs ($B$-tight) from genuine simultaneous-frontier graphs like RH-COMP-06 readable (`OPT=520` vs `B=458`).
- **RH-COMP-02 / 06 (Continuation closure & spectral coverage):** Pullback-functor stabilization mirrors `grhc_continuation.mjs` (`RH-COMP-02` section 6) and yields minimal distinguishing word depth $k \le d - r_0$; combining this with MathCan `GRH-C03` spectral coverage suggests studying **observation-horizon depth vs. rank-gain rate** on non-normal linear operators.
- **RH-COMP-03 / 05 / 07 (Factoring & uniform witnesses):** The `factoring` single-use closure penalty formalizes why `as_aux_lemma` extraction in `RH-COMP-07` (`Data.seesaw`, `Data.exists_indexDvd_Bmu_divisible`) can reduce parent `NumObjs` while increasing closure `NumObjs`, directly matching `RH-COMP-05`'s observed `-54.51%` main-body shrinkage alongside `+15.65%` whole-export expression growth. `pcb-1-uniform` and `pcb-3-uniform` exhibit strict common-rank exceedance ($\mathrm{rank}(A) > \max_t \mathrm{rank}(A_t)$), matching `353/672` systems in `grhc_uniform_subspace_receipt.json`.
- **New Conjectures / Formalization Targets for MathCan (Lean 4):**
  1. *Convention-Invariant Scheduling Criterion:* Characterize DAGs where an optimal schedule under immediate sink release remains optimal under permanent sink retention (sufficient condition: every heavy non-sink bottleneck occurs before all sinks finish, or sink weights satisfy a terminal dominance inequality).
  2. *Binding-Cap Factoring Phase Transition:* Prove the exact threshold on `root_cap` below which the greedy top-$k$ positive-closure-saving set becomes infeasible and forces a closure-negative (`uses=1`) helper to enter the optimal 2D knapsack solution.
  3. *Pullback-Moore Equivalence in Lean 4:* Formalize the finite linear pullback closure theorem (`|Moore quotient| = 2^{rank(W)}` with distinguishing word length $\le d - \mathrm{rank}(M_0)$) directly in MathCan (already noted as next target in `GRH_C_INTERFACES.md`).
  4. *Interval Capacity Exchange Theorem in Lean 4:* Formalize the earliest-deadline / latest-end eviction exchange proof from `RH-COMP-06` for variable time-indexed capacities $c_t$.
- **Applications for DataGoblin (Aleph-1B Recurrent Architecture):**
  1. *Learned Stopping Signal:* Lower-bound attainment (`peak == B` in scheduling, `retained == cut_bound` in retention, rank saturation in pullback/uniform) provides an **exact, verifier-grounded halting trigger** for looped transformer depth (stop looping once primal == dual certificate).
  2. *Recurrent Memory & Scratchpad Eviction:* The `retention` latest-end eviction rule and `scheduling` live-frontier accounting map directly onto recurrent state-slot eviction policies under fixed memory budgets (compare against `DataGoblin` `molt_retention`).
  3. *Uncertainty-Gated Clarification / Compute Allocation:* The `-0.141` confidence drop and `3.58x` thinking-token surge under schema ambiguity motivate training DataGoblin's halting/routing head to detect **underspecified conventions** rather than burning recurrent visits on unresolvable ambiguity.

## 6. Dataset Export, Tokenization, Provider Rights & Scaling Estimate

- **Provenance-preserving export:** `trace.mjs export-fable` verified packet SHA-256, gold-derived prompt equality, ledger reservations, response IDs, and visible-text SHA-256 for all `18` initially accepted optimal traces; `4` repaired accepted optimal traces are tracked with full initial-plus-repair trajectory provenance (`22` unique optimal accepted train candidates total).
- **Split & holdout custody:** `100%` `train` split (`pcb-0..3`); `0` overlaps verified against `48` holdout roots (`calibration`, `dev_test`, and DataGoblin `grh_c` calibration/test).
- **DataGoblin SmolLM2 tokenization (`sha256: 9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c`, `vocab=49152`, `context=2048`):**
  - *Separated full-trace view* (prompt masked; response structured into `verified_mathematical_output`, `attributed_teacher_commentary`, `speculative_research_direction`): **35,505 unique total tokens** (`9,264` prompt + `26,241` loss-bearing response tokens across `22` records; mean `1,613.9` tokens/record; **`22/22` fit within 2048 context**).
  - *Verified-facts-only view* (certificate + recomputed evidence + checked alternative, zero prose): **12,487 unique total tokens** (`9,264` prompt + `3,223` loss-bearing response tokens; mean `567.6` tokens/record; `22/22` fit within 2048 context).
- **Provider rights gate (BLOCKED):** Anthropic's Commercial Terms of Service (Section D.4) and Usage Policy restrict using Claude API outputs to train competing AI models without explicit prior written authorization. Accordingly, **`training_ready=false` and `admitted_tokens=0`**; no active pretraining run or `aleph_10b_mix.json` lane was modified.
- **Scaling estimate to all 384 training tasks (`claude-fable-5-2`, `effort=high`):**
  - Observed mean initial cost: **\$0.1242 / task** (`2,876.7` mean output tokens / task).
  - Initial pass (384 tasks): **\$47.68** (plus ~\$8.46 if a 25% repair rate persists -> **\$56.14** total; **~\$48–\$50** if `v2.1` clarifies `allocation_weights` first to eliminate the 6/24 schema-ambiguity rejections!).
  - Projected unique SmolLM2 tokens at 384 tasks (~91.7% post-repair acceptance -> ~352 accepted records): **~568,080 total tokens** (~420,000 loss-bearing response tokens).

## 7. Reproducible Commands

```bash
cd gyms/ProofCompactBench
node bench.mjs self-test
node native.mjs self-test
node trace.mjs self-test
node fable.mjs self-test
node fable_repair.mjs self-test

node bench.mjs build-public /path/to/pcb-runs/dataset
node trace.mjs packets /path/to/pcb-runs/dataset/train.gold.jsonl /path/to/pcb-runs/train.trace.public.jsonl
node fable.mjs preview /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/preview-24 --limit 24 --effort high --max-tokens 12000
node fable.mjs plan /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/plan-24 --model claude-fable-5-2 --effort high --limit 24 --max-tokens 12000
node fable.mjs run /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/fable-run-24 --model claude-fable-5-2 --effort high --limit 24 --max-tokens 12000 --max-usd 15 --execute

node trace.mjs grade /path/to/pcb-runs/dataset/train.gold.jsonl /path/to/pcb-runs/fable-run-24/predictions.jsonl /path/to/pcb-runs/trace-score-24-full.json
node trace.mjs export-fable /path/to/pcb-runs/dataset/train.gold.jsonl /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/fable-run-24 /path/to/pcb-runs/teacher-candidates-initial.jsonl

# Separately budgeted repair round (no gold, optimum, or score exposed):
node fable_repair.mjs preview /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/fable-run-24 /path/to/pcb-runs/trace-score-24.json /path/to/pcb-runs/repair-preview-6 --model claude-fable-5-2 --effort high --max-tokens 12000
node fable_repair.mjs run /path/to/pcb-runs/train.trace.public.jsonl /path/to/pcb-runs/fable-run-24 /path/to/pcb-runs/trace-score-24.json /path/to/pcb-runs/fable-repair-6 --model claude-fable-5-2 --effort high --max-tokens 12000 --max-usd 5 --execute
node trace.mjs grade /path/to/pcb-runs/train-slice-24.gold.jsonl /path/to/pcb-runs/fable-repair-6/predictions.jsonl /path/to/pcb-runs/trace-score-repair-6.json
```
