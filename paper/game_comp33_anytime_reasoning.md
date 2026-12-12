# GAME-COMP-33: Anytime finalist scoring and the cost of stopping decisions

Evidence: 227 frozen development roots, 1,986 exact partial-computation
labels, 32 fresh ordinary ambiguous roots and four fresh positive-VOC
diagnostics. CPU only. No LLM, GPU or Lean kernel proof.

## Exact stopping problem

At a nonterminal posterior S, retain the GAME-COMP-32 shared score bundle
and maximum-termination-probability finalists. The terminal-probability
winner is the cheap fallback query. The optional deep procedure evaluates
finalists in cheap Gini/response order. Within a finalist, nonterminal
response children are evaluated by descending mass, then bitmask order.
A child score is the minimum total weighted residual Gini impurity over
its informative second queries. Stop evaluating second queries at zero.
Once the accumulated nonnegative score and cell tie-break cannot improve
the incumbent, prune that finalist. The full procedure returns the exact
minimum over the finalist set. An alternative ordering evaluates children
by ascending mass.

Make the procedure a lazy generator. At prefix zero the fallback is
available; thereafter the best fully scored candidate is available,
or the fallback if none is complete. Yield after each completed response
child, empty candidate, or pruning event. No residual scores are
calculated ahead of the yielded stopping state in the deployable arms.
Charge one unit to open a candidate and one per second-query score.
A prune event may add no new paid scoring if the candidate was opened
earlier. Shared scores cost one unit per informative query. All branches
use full completion support and exact unanimous-label termination.

Write a_j(S) for the available query after prefix j and c_j(S) for the
cumulative incremental work. Let n(S) be shared work, M(S) posterior
mass, and p=1/10000. The exact restricted priced numerator is

    B(S)=0 at unanimous-label leaves,
    B(S)=min_j [M(S)*(1+p*(n(S)+c_j(S)))
                  + sum_y B(S_{a_j,y})] otherwise.

Every available query splits the support strictly, so induction on
support size proves the recurrence. For any partial-computation prefix i,
write L_j for the conditional numerator associated with stopping at j,
including the optimal subsequent experimental continuation. Then

    VOC_net(S,i)=(L_i-min_{j>i} L_j)/M(S).

Earlier computation is sunk and cancels in the difference. This label
compares stopping now with committing to at least one further generator
step followed by optimal stopping. The suffix minimum can be computed
backwards after the offline oracle enumerates the tape. It is signed;
at the final prefix continuation is unavailable. Ties in oracle cost
prefer less total work, then earlier prefix. The prefix-augmented
recurrence is exact for this fixed deterministic scoring order and
available-incumbent rule, not arbitrary order selection or optimal
experimental policies over all informative queries. The oracle observes
the full computation tape offline and pays no meta-selection overhead.
Its VOC is clairvoyant conditional on the full posterior, not a
calibrated Bayesian expectation conditional only on the gate features.

## Development and confirmation

Freeze verified_screen_dev.jsonl from GC32 by SHA256. All 227 eligible
seven-state [5,3]-hole development tasks have 720 compatible tables,
uniform prior. Eight have positive root anytime VOC. Recompute all
1,986 nonfinal prefixes, of which 129 have strictly positive continuation
value. Independently reproduce the original GC32 two-mode labels too.
No earlier evaluation roots enter training. Train at root prefixes only;
the evaluated controller is also used at descendant posterior states.

Each prefix exposes the eleven GC31 shared score features plus cumulative
spent work, finalist progress index, child progress index, nonterminal
child count, normalized accumulated residual, normalized best completed
residual (sentinel -1 before completion), incumbent differs from
fallback flag and number of skipped candidates. No uncomputed residual
or hidden true completion enters the learner's features. Train two
depth-four DecisionTreeRegressors (min leaf 12, seed 33099) on signed
net VOC. Anytime weights every root equally, distributing its weight
over prefixes. Balanced additionally assigns equal total weight to
the positive-root and nonpositive-root classes. This is a deliberate
class-reweighting control, not prevalence-calibrated inference.
Root_gate fits a depth-three tree (min leaf 3, seed 32099) on all 227
original GC32 root VOC labels, before any optional computation.
All learned arms purchase if their predicted value is strictly positive;
repeated gate calls cost one dispatch plus two units per visited split.
Those charges are applied to the entire policy even when it declines
lookahead. The targets omit future gate charges, so this learning
procedure does not solve its own exact overhead-priced stopping problem.

Fresh ordinary root seeds start at 71000000: 71 proposals, 39 unanimous
roots rejected, 27 unique-finalist and five tied-finalist ambiguous
roots accepted (one positive under the old two-mode screen). Four
diagnostics are screened separately from 390 proposals starting at
72000000: 212 unanimous, 124 unique, 47 eligible nonpositive, four
positive and three prior-orbit overlaps. The diagnostic criterion is
positive GC32 two-mode VOC, independent of learned results. Exclude
root orbits under state/action relabeling and binary observation
complement from the archived GC27 main, GC28, GC29, GC30 and GC31
manifests, and all stored GC32 screened ambiguous roots. All 263 current
train/test root orbits and seeds are distinct. Because every training
root has 720 completions, strict descendants with smaller support
cannot be isomorphic to a training root. This is campaign-local
separation and root novelty relative to these listed archives, not
comprehensive cross-campaign descendant decontamination.

## Results

Root-average expected queries Q, logical score work C, and controller
overhead H, total cost Q+.0001*(C+H). Exhaustive completion-policy
evaluation, not sampling one true world per task.

| Ordinary arm | Q | C | H | Cost |
|---|---:|---:|---:|---:|
| terminal | 1.507465 | 11.353993 | 0 | 1.508601 |
| lazy | 1.505556 | 25.590278 | 0 | 1.508115 |
| reverse | 1.505556 | 25.590278 | 0 | 1.508115 |
| root_gate | 1.507465 | 11.353993 | 2.910590 | 1.508892 |
| anytime | 1.505556 | 14.079861 | 7.676563 | 1.507731 |
| balanced | 1.505556 | 15.299653 | 9.420313 | 1.508028 |
| oracle | 1.505556 | 12.804167 | 0 | 1.506836 |

| Diagnostic arm | Q | C | H | Cost |
|---|---:|---:|---:|---:|
| terminal | 2.829167 | 19.675000 | 0 | 2.831134 |
| lazy | 2.712500 | 291.508333 | 0 | 2.741651 |
| reverse | 2.712500 | 291.508333 | 0 | 2.741651 |
| root_gate | 2.716667 | 261.529167 | 12.016667 | 2.744021 |
| anytime | 2.775000 | 161.445833 | 189.412500 | 2.810086 |
| balanced | 2.712500 | 268.779167 | 319.200000 | 2.771298 |
| oracle | 2.712500 | 166.137500 | 0 | 2.729114 |

On the ordinary panel, anytime wins/ties/loses 16/7/9 against lazy and
2/6/24 against terminal. Mean gains are only .00038339 and .00086948
query equivalents respectively. Removing the largest root gain relative
to lazy reverses its mean advantage. The anytime controller reduces
ordinary logical work inclusive of gate overhead by about 14.98%
relative to lazy at the same mean Q. Both anytime variants purchase at
two ordinary roots; one purchase stops before full evaluation. Root_gate
purchases at no ordinary roots. The exact oracle purchases at one root.
The oracle improves upon lazy in 26 roots, ties six.

All four diagnostic roots trigger purchases in the three learned arms.
Anytime stops early at all four and loses to lazy on all four, partly
from increased Q and partly from gate overhead. Balanced matches lazy
query count but also loses on all four after overhead. Oracle stops
early on all four, reducing diagnostic mode work by about 43.0% while
matching lazy Q. Its mean gain vs lazy is .01253708. The diagnostic
sample was deliberately selected for deep benefit. Neither panel
establishes robust learned superiority. The alternative child-mass
ordering gives identical query/label trees and identical aggregate
logical work on both panels; no advantage of that ordering established.

## Fresh-cache timing control

Whole-tree process CPU includes online computations but excludes
support construction, fitting and audit. A separate benchmark uses
the nine test roots with tied first-stage finalists (five ordinary,
four diagnostic), seven repetitions, randomized arm order within
each repetition, a fresh solver/cache for every measurement, and
asserts the reproduced root decision and cost. Report the mean of
root-wise median process CPU times in milliseconds:

| Arm | Ordinary root decision | Diagnostic root decision |
|---|---:|---:|
| terminal | 2.416 | 3.041 |
| lazy | 6.223 | 14.737 |
| reverse | 6.430 | 14.467 |
| root_gate | 2.651 | 14.796 |
| anytime | 3.600 | 12.069 |
| balanced | 3.834 | 15.306 |

The separate tape-only timing precomputes shared scores outside the
timer and runs to the previously verified policy's stopping prefix,
excluding controller inference. Mean root median times, lazy/anytime/
balanced: ordinary 3.434/1.018/1.279 ms; diagnostic
11.600/8.607/11.556 ms. It measures the marginal scoring component,
not a deployable policy with a free stopping oracle. The measured
root decision timing includes controller inference. These are small,
machine-specific paired benchmarks on tied-finalist roots only.
The logical price is not calibrated to CPU seconds; the benchmark
does not measure support generation, external query latency or
end-to-end discovery.

## Audit and export

Independent tuple-posterior solver enumerates the support, uses
product-graph labels, computes complete second-stage scores before
checking every lazy prune, and reconstructs the partial score
prefixes. A scalar recurrence uses integer objective 10000*Q+C.
Independently verify every development stop/continue cost and
signed label, both evaluation-arm ordering variants, all recorded
controller choices and charges, and every unanimous terminal label.
Counts: 2,827 tied-finalist tape checks, 16,057 prefix incidences,
14,048 scalar states, 1,986 training labels, 227 development roots,
956 gate-call checks, 2,402 query decisions, 5,816 terminal leaves,
181,440 completion-policy paths, 252 policy trees, 36 identical
complete-lazy/reverse tree comparisons. The fit itself is reproduced
with the same scikit-learn implementation; the audit does not train
a separate independent learner. Screening rejection arithmetic is
recorded but not every rejected proposal is replayed independently.

The final export verified_anytime_dev.jsonl has 227 root records with
all 1,986 exact nonfinal prefix labels. Stop and continue pairs are
weighted numerator query/work totals, net is normalized signed
advantage in query equivalents. Each prefix includes observable
features, incumbent query and cumulative work. The roots overlap
intentionally with GC32's full eligible-screen export; group by
root seed, avoid counting them as independent new worlds. No test
labels exported.

An initial test implementation computed the shared bundle twice.
The final test reuses the prepared bundle. All decision and cost
results are unchanged; the corrected run supplies all final timings
and audit receipts. Training tapes do not use the changed call site.
Primary checkpoint resumes check root order but do not hash-lock
all source/dependencies; use fresh output files when changing code.

## Reproduction

Use included scripts and archived manifests with Python 3.13.5,
NumPy and scikit-learn. From the extracted evidence directory,
keep archived GC32 inputs but remove generated train33.json,
manifest33.json and receipt33.json for a clean run:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp33.py . train --batch 227
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp33.py . screen
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp33.py . test --batch 36
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp33.py .
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python bench_game_comp33.py . --reps 7

Timing fields vary. Three new scripts match their executed Git blobs.
SHA256:
- game_comp33.py 55ffffd3559701beb7cadfe8e9e18e132581461a797eedb122286a3e1b35b796
- verify_game_comp33.py 72598567bd25b7940754a7cc4e6dd1887a54bc2a5f98c9a54f4690cb6ec956f1
- bench_game_comp33.py de67b4fe219ef083b84ba55e57fde4e27335422ac24a17300e7a3e0b44d8c88d
- verified_screen_dev.jsonl eec799a6a3f0a1d4a3fdc6e537def1fbbffeab5c498513bbb85de84cb70cba20
- train33.json 6c9955ecda9401fbd9cd9a6142124c51312dda29c94b4b3bab7abd2eab827fee
- manifest33.json a9a8b2f1f0d476fd5e4d0a099908301fc38463fb239ce77f3297e58a0b58fc2f
- receipt33.json a0d9bab6cd74209873eccec917cdf854f780b3ca790f67fab6451d801153f854
- audit33.json ebca0a0ad913c95d09dcb31ff839957f0cb7923facb791d2052f254d2fd2557f
- bench33.json 689c85f67a9bb7d6bd050a2cca506b8156b47835c951dab6623048dd19dcca2b
- verified_anytime_dev.jsonl 175a03b3fea895c15dd12a82c2bd8f19953df46527a8192324e94a65352bcac5

## GAME-COMP-34

Reduce the cost of metareasoning by restricting stopping checks to
candidate boundaries or changes in the incumbent. Skipping checks
between unchanged incumbent actions removes dominated offline stops
at positive work prices, but a deployable controller can still use
intermediate observations to decide whether to abandon an expensive
candidate; preserve that tradeoff explicitly. Train an overhead-aware
gate on new development continuations or add a fixed cost per gate
invocation to the exact prefix oracle; compare fixed blocks of work,
boundary-only gating, and fully incremental stopping on fresh tests.
Evaluate more than one price and prior. No GAME-COMP-34 run claimed.
