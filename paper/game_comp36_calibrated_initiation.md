# GAME-COMP-36: calibrated initiation and targeted halting

## Evidence and result

CPU-only finite permutation experiment: 227 frozen development roots, 24 fresh ordinary and four fresh positive-value diagnostic roots, 720 compatible completions per root, two priors and prices .0001 and .001. No GPU, LLM inference or Lean proof.

The expanded descendant collection traverses the fixed terminal and full-lazy trees and every informative first-query branch followed by the cheap policy. It retains all encountered descendant/prior records with a positive incumbent-halting label and up to four negative ones per root/prior. Independent exact replay verifies 378 additional records, 856 labels, 75 positive. After the new test-orbit exclusion and deduplication, the complete development export has 1,959 records and 7,338 labels, including 950 incumbent-halting labels (80 positive), up from 130 (nine positive) in GC35.

Train separate two-output depth-two trees on positive and negative exact net continuation value, holding out whole development root groups. Select a penalty r from 0,.5,1,2,4,8 or never-buy by root-weighted loss, penalizing false purchases twice. Purchase if predicted upside exceeds (1+r) times predicted downside. Fit groups 171; calibration groups 56. Entry calibration selects r=.5 and buys nothing; halt calibration selects r=0. This is a held-out decision threshold, not probability calibration or a conditional coverage theorem.

## Exact finalist compression

If queries a and b induce the same unordered collection of nonempty posterior child sets, all posterior-only continuation values have the same expectation under either query for any fixed positive completion weights. The queries have equal acquisition cost and identical complete residual lookahead scores. Keep the lexicographically smallest cell per equivalence class to preserve the full finalist score/tie-break. If all finalists induce equivalent child sets, the cheap action is continuation-value-equivalent; if every child is terminal, the cheap action already has optimal query cost one. These conclusions assume the posterior-only interface and equal acquisition cost.

Charge one all-terminal test and, when needed, one signature operation per finalist. The compressed procedure preserves lazy query counts in all 112 root/prior/price cases but its signature overhead exceeds the saved scoring work. A signature unit is a stipulated proxy, not a measurement of bit complexity.

## Results

Expected query plus price times logical scoring/check work. Uniform prior, price .0001:

| Arm | Ordinary (24) | Selected diagnostics (4) |
|---|---:|---:|
| terminal | 1.546062 | 2.387801 |
| lazy | 1.552894 | 2.349986 |
| compressed | 1.553147 | 2.350877 |
| balanced | 1.551410 | 2.363167 |
| calibrated | 1.546695 | 2.389743 |
| calibrated_halt | 1.546695 | 2.389743 |
| free_incumbent oracle | 1.545723 | 2.344524 |

The calibrated initiation gate buys no optional reasoning on the panel. Balanced purchases help on selected low-price diagnostics but lose on the ordinary panel. All four diagnostics were selected using GC32 uniform-prior positive VOC, not learned results.

A post-hoc forced-entry control exercises halting independently of initiation. Both arms apply the same charged bypass, then initiate without a model fee. The full arm completes the tape; the halt arm uses the frozen calibrated incumbent-change controller.

| Condition | Forced full | Forced halt | Wins/ties/losses |
|---|---:|---:|---:|
| ordinary uniform .0001 | 1.553161 | 1.553141 | 1/22/1 |
| ordinary uniform .001 | 1.587861 | 1.587225 | 2/22/0 |
| ordinary anchor .0001 | 1.536620 | 1.536454 | 1/22/1 |
| ordinary anchor .001 | 1.568414 | 1.566580 | 1/22/1 |
| diagnostic uniform .0001 | 2.350885 | 2.348014 | 2/0/2 |
| diagnostic uniform .001 | 2.533854 | 2.470850 | 4/0/0 |
| diagnostic anchor .0001 | 2.353412 | 2.353363 | 1/2/1 |
| diagnostic anchor .001 | 2.483942 | 2.482077 | 2/2/0 |

At uniform .0001 diagnostic mean query count remains 2.330556 and charged work decreases 203.298611 to 174.586111 (14.12%). At .001 queries increase to 2.358333 with work 112.516667. Fixed terminal still costs less at the higher price. This exploratory control is not a fresh replication.

## Audit and limitations

All 255 retained train/test root orbits distinct. Test seeds 77000000 and 78000000 ranges. The independent tuple-posterior audit traverses 43,988 reachable test posterior incidences and 16,114 canonical comparisons, excludes 36 training records in 28 orbits and checks 32 duplicate labels. It verifies the new exact descendant labels, all 1,008 policy trees (including post-hoc controls), 12,294 decisions, 27,481 leaves, 725,760 completion-policy paths, 1,133 gate checks, 112 query-equivalence comparisons, 6,350 scalar states and 519 exact tapes. Inherited GC35 labels are frozen by hash rather than recomputed. The model fitting replay uses the same sklearn algorithm. Screening rejection classifications and extra-record selection paths are not independently replayed. The first audit failed on a module reference and was corrected before final verification.

The oracle selection computation and support construction are unpriced. Gate targets use exact optimal paid-incumbent continuation, not the learned controller's actual future costs. Signature overhead is also absent from the training target. The enriched descendant sample is not a natural deployment distribution. CPU timings are descriptive, fresh-cache tree traversal, not isolated marginal CPU or end-to-end speedup. No learned finalist ordering tested. The ordinary-panel evidence remains negative for initiation. Keep the four diagnostic results separate.

## Evidence and reproduction

The full evidence archive contains executed scripts, prior manifests and data, the full report, independent audit and the 1,959-record verified_dev36.jsonl with fit/calibration group tags. Preserve root grouping across GC32-36. No evaluation labels in export.

From extracted evidence directory, Python 3.13.5, NumPy, scikit-learn and Linux multiprocessing:

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python game_comp36.py . screen
    python game_comp36.py . extra --batch 64
    python game_comp36.py . extra --batch 163
    python game_comp36.py . run --batch 28
    python force36.py .
    python verify_game_comp36.py .

Use fresh generated files for clean reproduction; resume checks root order, not every dependency. Timing fields vary.

SHA256:
- game_comp36.py 2a46869f39a855c0b4c4dfcf2b22f4e9b0a15325175d25c333d968096c51d2df
- verify_game_comp36.py d743d6b2b3316d08f55854857fa445eeedd7c59784da71827ad1924aab995ee4
- force36.py b0fc87a951dc9cd9a7a294f6e7dc63adad8721cc432152e7f4d316d7508683be
- retained35.json 61700c1783f2e880f3a70e89da4341b920ec9ed537ec1a893c096896f7179be5
- extra36.json 300147ebf19317dcc1b2182441b2e403575d236858e64b3789336333683707de
- fit36.json 76d7490880e56d79fc0b4245fe3b1b04feb2383a3941c73b00f71e4c9bf6a5a5
- manifest36.json 447ffa2a8687b1f6c85a46e26a693f9a046f921cc44c040b48eca3a83b42521c
- receipt36.json cd2c37210007eec2501106c7a67d9b2dbfdb46fb4d7ea8d56ee87d598463eedb
- forced36.json 7d3c3e3d0a5591a098b78760981e512180166ba1275833cffc945feb19af4a7a
- audit36.json 09bdcb034c33b34890f76b30b6fbf25001dcd8662935816ae55b7ecd55c8d91e
- verified_dev36.jsonl b1f76ad278ebdbd1c1d13c67612b12f9f5e5ca6bf6cfa546fb4c0af8edd1e7d3
- evidence archive e542382dc5413b2bb3e950ed8c558bcbc9ebfbad1b4702060860558618d2477e

## GC37

Use cheaper entry filters, generate positive and matched nonpositive descendant initiation cases, and train on policy-conditional continuation utility including both gate fees. Retain a representative test with natural ambiguity prevalence and separate diagnostics. The forced-entry results motivate a separable halting component. No GC37 run claimed.
