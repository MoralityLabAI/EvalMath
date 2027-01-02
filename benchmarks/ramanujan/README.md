# RAManujan Bench v0.1

**Research Assistance and Math optimization — measuring usable advances per unit of intelligence, tool access, and RAM.** The goal is not recall of famous theorems. Can a compact model turn unfamiliar research mathematics into an independently checkable improvement to an ML algorithm, with progressively richer but explicitly costed assistance?

Status: exact public development scaffold and prospective experiment specification. No model runs, sealed scores, frontier solution, or deployment claim. The two public generators are *surrogates*, not the original unresolved research problems.

## Source bank

- [KdV-HOLONOMY 01–07](https://github.com/MoralityLabAI/RSITopology/tree/637dde0f70b63aed1d76b7a91e52cc39b047f267/research/kdv-holonomy-01), including the independently replayed 46-test receipt. Fixed rational KP field: H=2L, B_min=L+3, flux remains four turns. Resolution depth is not intrinsic information or monodromy. Analytic lifting is not fully Lean-checked.
- [TGR-OMEGA-29](https://github.com/patrickdugan/TranscendgramReals/tree/9721da3c990f45a3f2d15a944ee63653390df5c5/research/TGR-OMEGA-29): first tie bracket [0.356246800263494, 0.384310560032214] bits; template-only certification ceiling 0.372677824067898 (method limit only). Offline ledger, no neural transfer established.
- [Distillfall INKY-MATH-SOAK-04](https://github.com/patrickdugan/Distillfall/tree/fda4f88604a711abf7f7e3991a0ed14ee6410230/runs/inky-math-soak-04), matched native concise versus computeless controls. C1 promoted only in the math suite; do not assume general proof or optimization skill.
- [Lean-CGRT-SOAK-04](https://github.com/MoralityLabAI/LoopedTransformers/tree/2e8cda675e022b78dfd290fcb829ebed45608ac2/research/cgrt/studies/lean-cgrt-soak-04-evalmath1990). Real kernel proof completion rather than example counts.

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

1. **Exact mathematical development, closed form and witnesses.** Start with `kdv_jet`: exact formal-series coefficient of h^L(1-ah)^2/(1+bh)^q (a parametric analogue of fixed-field rational collision arcs; not a KP solution). `omega_robust_allocation`: bounded integer curriculum allocation, maximize the worst scenario objective. Both have independent exact reference checks. Neither tests actual frontier progress alone.
2. **Research certificate extension, open-ended.** KdV: compress chart/jet recurrence checks, preserve exact valuation/contact and flux conclusions on fresh admitted arcs, check malformed witnesses. Ω/ζ: improve the certified lower bound using phase-conditioned prices or reduce exact verification complexity on a fresh restricted finite instance; certify coverage of omitted cases before claiming unrestricted bounds. Provide candidate proof, explicit assumptions, independent checking method, and cost; "not solved" is a valid outcome. The published incumbents are baselines, not answer keys. No cryptographic targets or real systems.
3. **ML implementation transfer.** Compile an exact arithmetic recurrence/compression kernel for a synthetic verifier, or an exact budget-constrained robust curriculum allocator. Compare against a straightforward exact reference, optimized conventional algorithm (DP/closed-form/branch-and-bound as applicable), and simple greedy heuristic. Separate equality of results from speed and memory. Then integrate only a qualified candidate into a *local* Stagecraft/Lean or Distillfall toy curriculum replay at fixed tokenizer-effective supervised tokens, skill floors, and replay exposure. Measure verified held-out solve/reward gains, not offline exposure alone. Repeated training seeds and matched compute controls required before claiming neural benefit.

## Runnable public development scaffold

Node.js 18+ (no dependencies). All checked numbers are exact integers. This first pilot provides two families, deliberately small enough for independent exhaustive or schoolbook evaluation.

```sh
node benchmarks/ramanujan/ramanujan.cjs selftest
node benchmarks/ramanujan/ramanujan.cjs generate 42 8 > tasks.json
# Supply replies.json keyed by id, with the typed response from the task.
node benchmarks/ramanujan/ramanujan.cjs verify tasks.json replies.json
```

The coefficient checker uses repeated truncated geometric multiplication with BigInt, cross-checked by a separate binomial expression in selftest. The allocation checker exhaustively enumerates feasible vectors, then checks the submitted witness achieves the optimum. It rejects wrong answers and invalid counts. Public seed 42 is development only. Keep hidden task and oracle files outside candidate reach during execution; public generator seeds alone are **not** a security boundary. Candidate optimization code is executed in a disposable offline sandbox with no network, secrets, hidden files or arbitrary host I/O. Test at new sizes/coefficients/caps under resource limits; meter candidate and baseline in the same harness. Do not reuse public development roots as evidence. Add independent oracle cross-checks before sealed use.

## Run plan: Inky versus INTELLECT-4

- Inky frozen base, SOAK-03 S1, SOAK-04 C1 concise sampler: `tinker://4a078ee2-c611-57dd-a15b-c94f63dcea8b:train:0/sampler_weights/inky-math-soak-04-arm_c1_concise_120k-r16-s20270104`. Preserve the native template and independent core model identity. INTELLECT-4 is the larger research reference (record actual served model/reasoning mode); do not call it a small model. Optional 100K T=2 Lean module as skill-only helper. Never compare a single successful sample to a population; keep failures and call limits.
- First use 8 public dev roots per family through A0/A1/A2/A3. Freeze parser, hints, verifier call contract, and candidate selection rules. No use of historical protected evals. Measure development effects by independent generator root, estimate planned root-level precision using EvalMath preflight before opening independent confirmation. Generate a fresh confirmation corpus with family groups and OOD problem structures (not merely seed changes); deduplicate source/AST/skeleton. Matched controls and family-level confidence intervals; publish no generality claim for a handful of families.
- Verify model statements and witnesses. Candidate programs must pass hidden exact correctness and rejection fixtures *before* measuring speed/peak RSS. Equal correctness first, then Pareto on runtime, RAM, verification bytes, oracle calls and tokens. Report both correctness rate and throughput; do not average them into a compensating composite. Pre-register a minimum 10% speed or RAM improvement for the engineering pilot; require repeat runs and measured noninferiority on correctness. Include strongest baseline and overhead (model, hints, tool calls, validation).
- Start with no-cost model access already available. Any additional spend, use of real data, or deployment needs separate approval. Record model URI, source pins, prompt/hints, roots, raw result, exact certificates, independent verifier version, elapsed times, resource receipts and all failed/abstained runs. Publish report and reproducible candidate code as a draft; leave any active sibling jobs untouched.

### Definition of success

A model or assisted system produces a *new, usable* optimization on an untouched case, independently verified against the frozen baseline with all costs accounted for. A correct answer to an exact surrogate is useful evidence for competence, but cannot by itself demonstrate frontier discovery. A mathematically sound proof that does not save time/space is a mathematical win, not an ML optimization. A heuristic that changes answers is a failed optimization unless approximation and its budget were registered separately.
