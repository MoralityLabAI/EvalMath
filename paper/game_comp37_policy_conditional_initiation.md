# GAME-COMP-37: Policy-conditional initiation with a frozen halting gate

CPU-only finite permutation research gym. 227 reused seven-state development roots and 36 new eight-state evaluation roots. No neural-network or LLM training, GPU or Lean proof.

## Cost contract

Freeze the GC36 halting tree and its threshold by refitting the archived development records and checking the archived calibration result. Let the shared first-stage score bundle cost n(S) logical units at a nonterminal posterior S. The cheap action t(S) maximizes immediate terminal probability, then Gini gain, response diversity and cell order. Optional computation runs the original GC33 deterministic lazy tape, using the frozen GC36 halting decision at nonfinal incumbent changes. Let h(S) denote its chosen cell, incremental score work and halt-check charges. Each invoked halt check costs five units. A singleton finalist or all-terminal response set makes extra reasoning unnecessary. The new entry check first tests the latter property (one unit when the finalist set has more than one element), then pays five units for the depth-two entry gate when eligible. There is no signature hashing in this contract. Forced halting pays the one-unit bypass test but not an entry fee. Fixed complete lazy evaluation retains the unmodified full tape. Fixed terminal pays no optional overhead.

Use two positive priors, uniform and fixed lexicographic-anchor weights, inherited by conditioning. Prices are 1/10000 and 1/1000 query equivalents per logical work unit. Full compatible support, exact quotient labels and unanimous-label termination are given. Computing those, constructing feature summaries and computing an exact oracle decision are not priced. Logical units are stipulated, not FLOPs or measured latency.

## Policy-conditional targets and oracle

For fixed terminal continuation T, recursively calculate its exact weighted numerator cost B_T(S) with zero at unanimous leaves. For an eligible posterior, calculate the conditional numerator of a single purchase of frozen halting, including its actual chosen query, scored work and all its halt fees, followed by T at every child. The signed initiation target is (B_T(S)-B_purchase,T(S))/M(S). M is total positive posterior weight. The shared entry fee cancels when comparing the two choices after paying it; the label does not include the fee for deciding whether to invoke the gate at all. Calibration subsequently prices that fee and all other charges on complete learned policy trees. The learned entry gate may purchase again at descendants, so these are one-step deviations from the fixed baseline, not exact cost-to-go labels for the learned policy.

An exact separate oracle chooses between the cheap action with no entry fee and the frozen halt action with its actual scoring and halt fees plus six units (one test and five entry units). Both choices use optimal restricted continuation. Since every informative query strictly splits the support, this Bellman recurrence is exact for the two-action procedural menu and dominates fixed terminal under the specified cost contract. Selection overhead is unpriced; the oracle is a clairvoyant lower bound for this menu, not a deployable controller.

## Development and calibration

Reuse all 227 verified GC32 eligible root tasks; each has seven states, two permutation actions with [5,3] holes and 720 completions. For each prior traverse terminal continuations starting at the root and after every informative first query. Select root if eligible and up to eight additional eligible states, by a fixed seed/mask hash order independent of target sign. Recompute labels for both prices. 8,004 labels, 122 positive, 792 root labels, 37 roots with at least one positive label. Freeze the GC36 root-held-out groups (171 fitting, 56 calibration); 6,030 fitting labels with 97 positive, 1,974 calibration labels with 25 positive. Fit two depth-two signed-value DecisionTreeRegressors, min leaf 8, seed 37099. Raw weights distribute equal total weight per root; balanced weights additionally equalize positive and nonpositive fitting weight. Test-time prediction uses float32 tree comparisons, and pads controller charge to five units.

Select between a free disabled gate and eight learned gate variants (raw/balanced with thresholds 0, .001, .005, .02) by exact complete-policy evaluation on all 56 held-out root groups, both priors and both prices. Cost is root-average expected queries plus priced score and controller work. Calibration selected off: 1.69642245185 versus raw 0 at 1.70129152367, raw .001/.005/.02 at 1.70014279433 and each balanced threshold at 1.71731010359. This is development policy selection, not probabilistic calibration or a confidence bound. Unlike earlier campaigns, disabling the gate entails no fee. All models and thresholds are frozen before evaluating tests.

## Evaluation

Ordinary: the first 32 raw proposals of the eight-state [5,3]-hole generator, seeds 79000000..79000031, including 21 unanimous roots. No conditioning on ambiguity or learned outcome. Diagnostic: the first four novel roots in seed stream 80000000 onward whose one-shot frozen-halt advantage under uniform prior at price .0001 exceeds the full six-unit initiation fee. Of 1276 proposals, 826 unanimous, 304 ineligible, 142 nonpositive/insufficient gain and four positive. Diagnostic selection is explicitly oracle-conditioned, not representative. All test root orbits distinct, and novel against the listed prior manifests according to the primary generator. Every training task (including frozen GC36 halting data) has seven states; every evaluation descendant retains eight states. Thus no state/action relabeling or observation complementation can match a training orbit. Width transfer and changed ordinary prevalence are confounded; there is no same-width representative replication in this campaign. Synthetic generators are not evidence of a natural deployment distribution.

All policies run full trees across 720 completions per root, independently measured with fresh solver instances for test arms. Calibration reuses cached deterministic posterior computations; no cost estimate uses cache-hit timings. The table reports Q + price*(mode work + overhead). Equal root weighting.

### Ordinary results

| Arm | Uniform .0001 | Anchor .0001 | Uniform .001 | Anchor .001 |
|---|---:|---:|---:|---:|
| terminal | 0.477447 | 0.471901 | 0.480716 | 0.475134 |
| lazy | 0.477717 | 0.472195 | 0.483421 | 0.478072 |
| forced_halt | 0.477730 | 0.472208 | 0.483551 | 0.478206 |
| raw | 0.477797 | 0.472278 | 0.481528 | 0.475972 |
| balanced | 0.477549 | 0.472010 | 0.481737 | 0.476221 |
| calibrated | 0.477447 | 0.471901 | 0.480716 | 0.475134 |
| oracle | 0.477447 | 0.471901 | 0.480716 | 0.475134 |

### Diagnostic results

| Arm | Uniform .0001 | Anchor .0001 | Uniform .001 | Anchor .001 |
|---|---:|---:|---:|---:|
| terminal | 2.248829 | 2.072539 | 2.263289 | 2.086103 |
| lazy | 2.175271 | 2.058613 | 2.333959 | 2.179358 |
| forced_halt | 2.173981 | 2.058963 | 2.260231 | 2.153744 |
| raw | 2.212595 | 2.060999 | 2.273256 | 2.094121 |
| balanced | 2.212464 | 2.056658 | 2.285651 | 2.149246 |
| calibrated | 2.248829 | 2.072539 | 2.263289 | 2.086103 |
| oracle | 2.173076 | 2.050997 | 2.234008 | 2.082925 |

The raw and balanced controllers do buy at some evaluation nodes, but neither improves ordinary cost; the calibrated controller equals terminal exactly. The oracle also chooses terminal throughout the ordinary panel. On four uniform low-price diagnostics, forced halt has the same mean query count as lazy (2.157639) and reduces logical work inclusive of halt/test fees from 176.320139 to 163.425694, about 7.31%; it wins on two and loses on two roots. At the higher price the forced-halt cost beats terminal on aggregate (2.260231 vs 2.263289), but this panel was selected at the lower price. The balanced controller beats fixed terminal and lazy on low-price anchor diagnostics, but this result is on four selected roots. No robust initiation-policy advantage or general hardware speedup is established. CPU timings exclude support construction and fitting; no new isolated timing experiment. The selected diagnostic roots' exact one-shot net gains (before entry fee) are 25459/360000, 292181/3600000, 24239/450000, 56659/600000.

## Independent audit and export

Independent tuple-posterior implementation computes quotient labels via pair-product reachability, reconstructs complete second scores and lazy prefix tape, replays frozen halting choices, verifies every selected development posterior, recomputes all 8,004 signed targets and all nine calibration policy costs. It replays every recorded evaluation decision and leaf, checks all four diagnostic gains and 144 oracle-vs-terminal comparisons. Model fit reproduced using the same sklearn algorithm. Screen rejection classifications not independently checked. The first calibration run timed out; the revised implementation reuses deterministic computations per root and parallelizes roots. First verifier run failed on a module reference, fixed before the final independent audit.

- labels: 8,004
- positive: 122
- exact_tapes: 8,334
- prefix_states: 47,438
- halt_checks: 280
- leaves: 10,142
- paths: 725,760
- trees: 1,008
- oracle_dominance: 144
- decisions: 4,070
- oracle_states: 826
- positive_diagnostics: 4

Export verified_dev37.jsonl contains 8,004 development records with explicit fit/calibration group tags. Each includes observed partial table, inherited ordered weights, prior and price, selected mask and features, stop and purchase weighted numerator triples and normalized net benefit. Group by seed across prior campaigns. No evaluation examples enter fit or export.

## Reproduction

Use archive with Python 3.13.5, NumPy 2.3.5 and scikit-learn 1.8.0. Keep inherited manifests, fit36.json and verified_screen_dev.jsonl. Remove generated GC37 train/fit/manifest/receipt and audit files for a clean rerun.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python game_comp37.py . train --batch 32
python game_comp37.py . train --batch 64
python game_comp37.py . train --batch 131
python game_comp37.py . calibrate
python game_comp37.py . screen
python game_comp37.py . test --batch 36
python verify_game_comp37.py . test --batch 36
python verify_game_comp37.py . train --batch 100
python verify_game_comp37.py . train --batch 127
python verify_game_comp37.py . cal --batch 56
```

Training and test resume assert root order; do not resume across changed source/dependencies. Audit checkpoint hashes bind the new sources and receipts and frozen fit input. Timing fields vary.

### SHA256

- `train37.json` `0c1cf51312a3a18db2c120ab703c7a26d3d63d4651907b3884957944253871cb`
- `fit37.json` `aafafd8d0573fcc08c64cf27d567e5898a46825aa84b3e037477c6d5776de9a5`
- `receipt37.json` `2945dad9a04cddc8b6cd3e622098c7717c8abbb43758ba052764b347cb734dd7`
- `fit36.json` `76d7490880e56d79fc0b4245fe3b1b04feb2383a3941c73b00f71e4c9bf6a5a5`
- `game_comp37.py` `26e654925f7c7265bbca376f98612c157ab55f5439ca6f86743c9ee21f6bd41e`
- `verify_game_comp37.py` `db2a10d038aaccb3acc388a3ccaf6ef8757c6f951cc912d9c2ec5a87688673b2`
- `verified_dev37.jsonl` `0d8b47c4e30e8f880647db4854bf142b53d0df7a982faa9220e90a989506583b`
- `manifest37.json` `8f30db8a11a9a6ad43a4070f86c591ab987fcd0aef0c955abf92fd4e56fff77d`

## GAME-COMP-38

Rather than fit another entry tree to sparse positive labels, learn policy-conditional gains for cheap observable action classes and test a targeted, cheap one-shot initiation trigger with an explicit abstention margin. Generate independent seven- and eight-state development roots, reserve both widths for representative tests, and use policy iteration with fresh root-group calibration to close the one-step-versus-sequential continuation mismatch. Keep the frozen halt component and exact oracle as controls. No GC38 experiment claimed.
