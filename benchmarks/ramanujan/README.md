# RAManujan Bench v0.1

**Research Assistance and Math optimization — measuring usable advances per unit of intelligence, tool access, and RAM.** The goal is not recall of famous theorems. Can a compact model turn unfamiliar research mathematics into an independently checkable improvement to an ML algorithm, with progressively richer but explicitly costed assistance?

Status: exact public development scaffold, ratcheted `KDV-10A-RATCHET` challenge/verifier suite, and initial `$0.00` free-tier A0–A4 public-dev baseline (`runs/kdv-10a-ratchet/REPORT.md`). No sealed scores, frontier breakthrough, or deployment claim. The public generators are *surrogates*, not the original unresolved research problems.

## Source bank

- [KdV-HOLONOMY 10A](https://github.com/MoralityLabAI/RSITopology/tree/90da87b672275c805bba869c9c5f9d8598c670f9/research/kdv-holonomy-01) ([PR #14](https://github.com/MoralityLabAI/RSITopology/pull/14), source commit `afe7f50bddfab6ec8c26134e7d0f64a2720fa57e`, active `KDV-10A-RATCHET` pin), including the independently replayed `7/7` focused `10A` tests, `14/14` focused `#09` tests, and `90/90` full CPU suite (`PACKAGING_REPLAY.json`), **while retaining** [KdV-HOLONOMY 01–09](https://github.com/MoralityLabAI/RSITopology/tree/4df1c463bbfd8b8aa889bab262049d45199549a0/research/kdv-holonomy-01) (source commit `d88672a241106d5b515856e76b1c4ba6cd9addde`, `134` Lean theorems, `83/83` CPU tests) **as historical evidence**. Partial resolution: regular single-jump paths have sharp optimal coefficient $\sqrt{6d}+O(1)$ (`#09`), exceptional covers give $\Theta(d)$, and `10A` proves $g^2 < 6(d+1)$ conditionally under telescoping invariants $\Psi_{\mathrm{quad}}, \Phi_5$ while refuting all `11` post-initial `R2` record-breakers (`N <= 250`), `SHEARS` `j=31, q=9` via James abacus `q`-core drop bounds, and `m=4` quartic mod-9 candidates — **yet also proves finite `R2` local constraints alone admit a closed-form cubic `q=4` linear-tower false positive** (`t_k = 4 \cdot 2^k - 1`, `4`-cores `(0,1)`, `g_k/N_k \to 17/96`, NOT a KP realization). Keep the **175-theorem Lean 4.35.0 audit** (`41` new in `KPSuccessive.lean` + `134` Phase `04–09` dependencies, standard axioms only, `successive/lean.txt`) strictly distinct from the still-written analytic KP lifting, general `K >= 3` rotating-flag codimension, initial-scale heat-Wronskian, and transverse-residue proofs. Reinforces that resolution depth is not automatically intrinsic geometric complexity or monodromy.
- [TGR-OMEGA-29](https://github.com/patrickdugan/TranscendgramReals/tree/9721da3c990f45a3f2d15a944ee63653390df5c5/research/TGR-OMEGA-29): first tie bracket [0.356246800263494, 0.384310560032214] bits; template-only certification ceiling 0.372677824067898 (method limit only). Offline ledger, no neural transfer established.
- [Distillfall INKY-MATH-SOAK-04](https://github.com/patrickdugan/Distillfall/tree/fda4f88604a711abf7f7e3991a0ed14ee6410230/runs/inky-math-soak-04), matched native concise versus computeless controls. C1 promoted only in the math suite; do not assume general proof or optimization skill.
- [Lean-CGRT-SOAK-04](https://github.com/MoralityLabAI/LoopedTransformers/tree/2e8cda675e022b78dfd290fcb829ebed45608ac2/research/cgrt/studies/lean-cgrt-soak-04-evalmath1990). Real kernel proof completion rather than example counts.
- [Stagecraft C11 Scope-BT Oracle (#85)](https://github.com/MoralityLabAI/HybridTRMLDT/pull/85) (`MoralityLabAI/HybridTRMLDT@69aa391b02f23d101e2e6b92bc4df6cabea3d56f`, pinned in [`references/stagecraft_c11_oracle_85.json`](references/stagecraft_c11_oracle_85.json)): first known-positive Track 3 implementation-transfer reference (`experiments/stagecraft_fast_oracle_01/REPORT.md`, `receipt.json`, `bench_fast_oracle.py`, and `research_gym/stagecraft_trm_compact/fast_oracle.py` + `stagecraft_scope_bt.c`). Sets the active Stagecraft incumbent baseline (`c11_scope_bt_85`).

## Assistance ladder

Randomize and pair the same independent roots across assistance conditions. Fresh conversations, fixed decoding settings, identical answer format, measured generated/reasoning/tool tokens where exposed; record unavailable fields. Separate source-math access from execution/tool access to avoid attribution confounds.

| Level | Assistance | Boundary |
|---|---|---|
| A0 | Self-contained problem only | No tools or source solution; record abstention. |
| A1 | Definitions, notation, worked *different* root | No target-specific derivation. |
| A2 | Relevant lemma or structured hint on approach | Hint budget and exact bytes logged; never answer or target witness. |
| A3 | Bounded exact rational/symbolic/Lean verifier | E.g. at most 8 calls, feedback valid/invalid + local error only; no answer oracle. Equal tool ceiling across arms. |
| A4 | A3 plus trained small skill module or retrieved pinned public source | Separate skill-only and source-only subarms; book every auxiliary token, call, and wall time. |
| A5 | Frontier/oracle teacher critique or solution support | Report as augmented system, never attribute teacher output to small model. |

Score at 1k/4k/16k generated-token tiers where the models support them, plus a fixed elapsed-time tier. A0–A2 cannot use hidden calculators. A3–A5 do not receive confirmation gold, benchmark evaluator internals, or answers via tool errors. Use a strict fresh holdout for every promotion decision; freeze assistance text before the run.

## Three tracks

1. **Exact mathematical development, closed form and witnesses.** Start with `kdv_jet` (exact formal-series coefficient of $h^L(1-ah)^2/(1+bh)^q$), `omega_robust_allocation` (bounded integer curriculum allocation maximizing the worst scenario objective), and `kdv_successive_jump` (exact `BigInt` $\mathbb{Q}[u]$ nonzero-root joint multiplicity classification for stripped $D^3$-invariant rotating cubic flag pairs $(I_+, I_-)$ at $m \in \{2, 3, 4\}$, distinguishing `no_supported_root`, `single_jump_only`, the `SHEARS.md` `(2,2)` half-turn dead end `half_turn_obstructed_2_2`, and `successive_jump_candidate`). All three have independent exact reference checks. None tests frontier discovery alone.
2. **Research certificate extension, open-ended.**
   - **KdV-HOLONOMY-10 (`KDV-10A-RATCHET`, pinned in [`challenges/kdv_holonomy_10_successive_jumps.json`](challenges/kdv_holonomy_10_successive_jumps.json)):** Upgraded to the `10A` pin (`afe7f50`, banked at `RSITopology@90da87b6`) while retaining `#09` (`d88672a` / `4df1c463`) as historical evidence. Targets strictly **successive supported denominator jumps on regular paths** beyond `10A`:
     - **Exam 2A (`10A` lifting-certificate clearance):** Candidates must clear the actual `10A` lifting certificates — explicitly rejecting the closed-form `R2` cubic `q=4` linear-tower false positive (`t_k = 4 \cdot 2^k - 1`, `4`-cores `(0,1)`, `g_k/N_k \to 17/96`), `10A`'s `11` refuted `N <= 250` witnesses, `q`-core `abacus_drop_bound`, `mod-8` 3-core exclusion, `m=4` quartic mod-9 obstruction, and sub-threshold transverse-residue controls.
     - **Exam 2B (open `10B` frontier):** Requires **independently inspectable** regular KP realization (recomputed exact Hirota KP bilinear + wave residuals, generic simple disjoint divisors, $j \ge 2$ regular supported jumps beating $\sqrt{6(d+1)}$) **or** an **independently inspectable** upper-bound proof (standalone compiled Lean 4 with `0` `sorryAx`, standard axioms only, non-circular beyond `KPSuccessive.mixed_telescope_sqrt` + complete analytic lifting proof). **Self-reported Lean passes and bare classification labels are explicitly disqualified.**
   - **Independent three-exam scoring (`score-kdv10`, `composite_score: null`):** Score **Exam 1** (`kdv_successive_jump` finite surrogate — ceiling `finite_surrogate_competence_only`), **Exam 2A** (`10A` lifting-certificate clearance), and **Exam 2B** (independently inspectable regular KP realization or proof) strictly independently. Never average them; a `100%` Exam 1 score, a counting-table result, or Exam 2A clearance cannot certify a KP breakthrough claim.
   - **Initial free-tier A0–A4 baseline ([`runs/kdv-10a-ratchet/REPORT.md`](runs/kdv-10a-ratchet/REPORT.md), [`kdv10a_ratchet_eval_receipt.json`](runs/kdv-10a-ratchet/kdv10a_ratchet_eval_receipt.json)):** `240` paired jobs (`$0.00` spend, `0 MiB` GPU VRAM, `0` throttles) across `inky_soak04_c1`, `inky_frozen_base`, and `intellect4_free` over `A0–A4_source_only`:
     - Exam 1: tool-free `inky_soak04_c1` leads at `A1–A2` (`3/8 -> 4/8` vs base `0/8 -> 1/8` and INT4 `0/8 -> 2/8`), while bounded calculator tools (`A3`/`A4`) lift `intellect4_free` to `7/8 -> 8/8` and `inky_frozen_base` to `7/8` at `A3`.
     - Exam 2A: `intellect4_free` clears `5/6` at `A3` (including the `R2` linear-tower false positive, honestly abstaining on Control A's transverse residue), and `inky_soak04_c1` clears `4/6` (including the `R2` false positive) at `A4_source_only`.
     - Exam 2B: `0/30` qualified breakthroughs (`23/30` honest abstentions, `1` bare-label `upper_bound_proof` claim from `inky_soak04_c1` @ `A3` caught and rejected by the 2B ratchet), with `4/4` verified finite algebraic diagnostics (`Phi_5(parent)=42 < 72`, `K=8`) on the fresh beyond-`10A` `N_1 = 345` `R2` tower step.
   - **Ω/ζ:** Improve the certified lower bound using phase-conditioned prices or reduce exact verification complexity on a fresh restricted finite instance; certify coverage of omitted cases before claiming unrestricted bounds. Provide candidate proof, explicit assumptions, independent checking method, and cost; "not solved" is a valid outcome. The published incumbents are baselines, not answer keys. No cryptographic targets or real systems.
3. **ML implementation transfer.** Compile an exact arithmetic recurrence/compression kernel for a synthetic verifier, or an exact budget-constrained robust curriculum allocator. Compare against a straightforward exact reference, optimized conventional algorithm (DP/closed-form/branch-and-bound as applicable), and simple greedy heuristic. Separate equality of results from speed and memory. Then integrate only a qualified candidate into a *local* Stagecraft/Lean or Distillfall toy curriculum replay at fixed tokenizer-effective supervised tokens, skill floors, and replay exposure. Measure verified held-out solve/reward gains, not offline exposure alone. Repeated training seeds and matched compute controls required before claiming neural benefit.

### First known-positive Track 3 reference & incumbent ratchet (`stagecraft_c11_oracle_85`)

[`references/stagecraft_c11_oracle_85.json`](references/stagecraft_c11_oracle_85.json) pins [HybridTRMLDT PR #85](https://github.com/MoralityLabAI/HybridTRMLDT/pull/85) (`MoralityLabAI/HybridTRMLDT@69aa391b02f23d101e2e6b92bc4df6cabea3d56f`) as RAManujan's first known-positive implementation-transfer reference. It exemplifies what RAManujan rewards and what it rejects:

- **Qualifying cold & end-to-end wins (with 100% preserved oracle/trajectory semantics and unmodified pinned engine `d3262a89...`):**
  - Isolated cold oracle (`48` puzzles, `48/48` exact parity): **`146.7×`** vs retired `Py GAC+MRV` (`1,239.956 → 8.450 ms`) and **`5.35×`** cold vs equivalent `Py Scope-BT` (`45.238 → 8.450 ms`; `8.37×` cold on hard `W=4, K=4` cell).
  - Cold RLVR `"UNSAT"` verification (`96` distinct puzzles, `96/96` exact verdict parity): **`162.3×`** (`2,851.566 → 17.570 ms`).
  - End-to-end corpus + repair generation (`40` items, `80` oracle calls): **`5.24×`** (`3,108.406 → 593.404 ms`, oracle share drops `80.87% → 14.75%`, hitting the `5.23×` Amdahl ceiling).
  - End-to-end verified trajectory throughput (`20` `K=3` items, `501` transitions): **`2.79×`** (`1,152.974 → 413.293 ms`; puzzle gen `3.46×`, `StagecraftSearchEnv` teacher traces preserved verbatim).
- **Disqualified warm-cache headlines (diagnostic only, never eligible for promotion):** warm-cache `567.9×` vs `Py GAC+MRV` (`2.183 ms`), `20.7×` warm vs `Py Scope-BT`, and `216.4×` warm RLVR (`13.174 ms`) are segregated under `non_qualifying_warm_cache_diagnostics`.
- **Incumbent ratchet rule:** `c11_scope_bt_85` (`fast_oracle.py` + `stagecraft_scope_bt.c`) is now the **active Stagecraft baseline**; `py_gac_mrv` and `py_scope_bt` are retired. Any future model-generated Stagecraft optimization must pass all exact parity, non-mutation, and pin-integrity gates and achieve `>= 10%` (`>= 1.10×`) cold or end-to-end speedup **over `c11_scope_bt_85`** in a matched same-harness run (`repeats >= 3`) with non-regression (`>= 0.95×`) on other primary metrics.

## Runnable public development scaffold

Node.js 18+ (no dependencies). All checked numbers are exact integers (`BigInt`). This public development scaffold provides three exact surrogate families (`kdv_jet`, `omega_robust_allocation`, `kdv_successive_jump`) plus deterministic Track 2 (`qualify-kdv10`) and Track 3 (`qualify-transfer`) qualification checks.

```sh
node benchmarks/ramanujan/ramanujan.cjs selftest
node benchmarks/ramanujan/ramanujan.cjs generate 42 8 > tasks.json
# Supply replies.json keyed by id, with the typed response from the task.
node benchmarks/ramanujan/ramanujan.cjs verify tasks.json replies.json
# Qualify & independently score KdV-HOLONOMY-10 (KDV-10A-RATCHET: Exam 1 vs Exam 2A 10A lifting vs Exam 2B KP/proof).
node benchmarks/ramanujan/ramanujan.cjs qualify-kdv10 submission.json
node benchmarks/ramanujan/ramanujan.cjs score-kdv10 report.json
python -B benchmarks/ramanujan/kdv10a_verifier.py
python -B benchmarks/ramanujan/verify_kdv10_challenge.py
# Run free-tier A0-A4 Inky vs INTELLECT-4 evaluation (set TINKER_API_KEY, PRIME_API_KEY, INKY_TOKENIZER_DIR).
python -B benchmarks/ramanujan/run_kdv10a_ratchet_eval.py --models inky_soak04_c1 inky_frozen_base intellect4_free --levels A0 A1 A2 A3 A4_source_only
# Qualify a Track 3 candidate against the active C11 incumbent (rejects retired GAC+MRV & warm-only gains).
node benchmarks/ramanujan/ramanujan.cjs qualify-transfer candidate.json
python -B benchmarks/ramanujan/verify_stagecraft_85_pin.py
```

The coefficient checker uses repeated truncated geometric multiplication with BigInt, cross-checked by a separate binomial expression in selftest. The allocation checker exhaustively enumerates feasible vectors, then checks the submitted witness achieves the optimum. It rejects wrong answers and invalid counts. Public seed 42 is development only. Keep hidden task and oracle files outside candidate reach during execution; public generator seeds alone are **not** a security boundary. Candidate optimization code is executed in a disposable offline sandbox with no network, secrets, hidden files or arbitrary host I/O. Test at new sizes/coefficients/caps under resource limits; meter candidate and baseline in the same harness. Do not reuse public development roots as evidence. Add independent oracle cross-checks before sealed use.

## Run plan: Inky versus INTELLECT-4

- Inky frozen base, SOAK-03 S1, SOAK-04 C1 concise sampler: `tinker://4a078ee2-c611-57dd-a15b-c94f63dcea8b:train:0/sampler_weights/inky-math-soak-04-arm_c1_concise_120k-r16-s20270104`. Preserve the native template and independent core model identity. INTELLECT-4 is the larger research reference (record actual served model/reasoning mode); do not call it a small model. Optional 100K T=2 Lean module as skill-only helper. Never compare a single successful sample to a population; keep failures and call limits.
- First use 8 public dev roots per family through A0/A1/A2/A3. Freeze parser, hints, verifier call contract, and candidate selection rules. No use of historical protected evals. Measure development effects by independent generator root, estimate planned root-level precision using EvalMath preflight before opening independent confirmation. Generate a fresh confirmation corpus with family groups and OOD problem structures (not merely seed changes); deduplicate source/AST/skeleton. Matched controls and family-level confidence intervals; publish no generality claim for a handful of families.
- Verify model statements and witnesses. Candidate programs must pass hidden exact correctness and rejection fixtures *before* measuring speed/peak RSS. Equal correctness first, then Pareto on runtime, RAM, verification bytes, oracle calls and tokens. Report both correctness rate and throughput; do not average them into a compensating composite. Pre-register a minimum 10% speed or RAM improvement for the engineering pilot; require repeat runs and measured noninferiority on correctness. Include strongest baseline and overhead (model, hints, tool calls, validation).
- Start with no-cost model access already available. Any additional spend, use of real data, or deployment needs separate approval. Record model URI, source pins, prompt/hints, roots, raw result, exact certificates, independent verifier version, elapsed times, resource receipts and all failed/abstained runs. Publish report and reproducible candidate code as a draft; leave any active sibling jobs untouched.

### Definition of success

A model or assisted system produces a *new, usable* optimization on an untouched case, independently verified against the frozen baseline with all costs accounted for. A correct answer to an exact surrogate is useful evidence for competence, but cannot by itself demonstrate frontier discovery. A mathematically sound proof that does not save time/space is a mathematical win, not an ML optimization. A heuristic that changes answers is a failed optimization unless approximation and its budget were registered separately.
