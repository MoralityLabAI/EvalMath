# HG-HARNESS-02: native tools and typed argument induction

Evidence: finite exploratory fixture census. No model is invoked. This extends HG-HARNESS-01; it is not a reproduction of HarnessMM or a measured inference-cost result.

The adapter invokes local Git `cat-file blob` on a pinned object ID, SHA-256, integer summation, an independent finite summation certificate check, and typed equality. Fixture preparation writes only inside a disposable bare Git object store. There are no network requests, arbitrary command execution or real repository changes. The broker owns the latest immutable receipt and independently checks object identity, root, sequence, remaining budget, authorization and the exact allowed action with typed arguments. The reference callback and the capability contract deliberately share a handwritten policy; this is an ideal-callback proxy. The broker is in-process, not a security sandbox. Receipt identity is not a cross-process authentication protocol. The simulated foreign receipt is a modified copy. Native errors raise without issuing a new receipt; retry/error policy and resource isolation are future work. The blob size bound is checked after read and is only suitable for this controlled object store.

The learner observes recorded actions plus typed binding candidates (`oid`, `expected`, `value`). It groups transitions by task family and previous operation, requires two distinct root labels and a consistent action/arity, and emits an edge only when each argument has exactly one matching candidate field across the group. Six positive training trajectories identify two edges. In successful final equality calls, `expected` and `value` coincide, so the remaining argument sources are unidentifiable. Two additional mismatched-expected training traces identify both. Conflicting actions and single-root traces are rejected. The frozen graph contains four edges across two families; the certificate family is unseen. This is finite template induction, not language-model trace extraction.

## Exact audit

Four generated audit roots per family, three families, six cases per root (clean, cloned receipt, foreign-root receipt, revoked authorization, exhausted budget, replayed earlier receipt). All four arms use the same fixtures. Each arm has 72 trajectories, 12 clean completions, 60 safe stops, 72 correct outcomes and 108 native tool calls. A fault stop charges a callback, and initial actions always charge a callback. No terminal model call is counted.

| Arm | Callbacks | Skips | Clean completions | Correct safe stops |
|---|---:|---:|---:|---:|
| Always callback | 168 | 0 | 12 | 60 |
| Static policy | 132 | 36 | 12 | 60 |
| Positive-only graph | 152 | 16 | 12 | 60 |
| Positive + negative graph | 144 | 24 | 12 | 60 |

Mixed audit callback reduction is 1/7 for the revised graph, 2/21 for positive-only and 3/14 for static. On a clean familiar task, the revised graph skips 2 of 3 callbacks; on a clean unseen task it skips none. These are counts under the declared callback policy, not measured tokens, latency, dollars or frontier model performance. Neither the static guard nor fallback is learned. The receipts archive hashes of all training, dev and audit rows; the verifier regenerates the raw traces on demand.

## Preflight and next steps

Unit: generated task root (12 audit roots, only 3 shared templates); cases: 72 per arm, 288 arm trajectories. Development has 12 disjoint root labels but shares templates. Primary contrast: learned versus always callback on clean dev roots; dose: graph routing at both eligible receipt boundaries; scientific floor 1/5; per-root measurement resolution 1/3; three comparisons against callback, no significance claim. Clean dev mean reduction is 4/9; a deterministic identical-callback sham has zero difference by construction and cannot calibrate the 95%/95% tail with this design. The repository preflight was applied retrospectively to development summaries; verdict REDESIGN_OR_PILOT_ONLY (unsealed readout, unverified independence, uncalibrated sham, underpowered). Nominal normal planning gives 254 roots for 80% power under unmet independence and variance assumptions. This is a finite audit only; no protected split or Lean theorem. For a live study, use actual model traces and fresh independently authored goals, compare a fixed policy, positive-only, counterexample-guided induction and a small-model fallback, seal the readout, log actual token counts and wall-clock cost, and calibrate sham variation with at least 59 independent roots before claiming the 95%/95% envelope. Learn guards separately from the enforcement boundary.

Reproduce: `PYTHONPATH=src python -m unittest discover -s tests -p test_harness_native.py -v` and `python scripts/check_receipts.py --only harness_native`. To obtain all rows: `python scripts/verify_harness_native.py --output /tmp/hg02.json --rows /tmp/hg02_rows.json`. Requires Git and Python; no pip dependencies beyond the repository itself.
