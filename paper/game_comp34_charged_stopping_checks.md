# GAME-COMP-34: Charged stopping checks and incumbent-change scheduling

Evidence: 32 reused development roots, 24 fresh ordinary and four fresh
positive-VOC diagnostic roots, two positive priors, two reasoning prices,
five learned stopping schedules and five exact schedule-restricted oracles.
Independent audit of 1,344 complete policy trees. CPU only.

## Charged stopping recurrence

Fix the deterministic lazy finalist-scoring tape from GC33. At prefix j,
the available query a_j is the best completed finalist, or the cheap
terminal-probability fallback before any finalist is complete. Its
cumulative score work c_j is nondecreasing. The query changes only at a
candidate boundary. A schedule specifies allowable checks: initial
(mandatory when more than one finalist), every prefix, candidate-boundary
changes, incumbent changes, every fourth prefix event, or root only,
depending on the arm. Final execution is automatic without another check.
Singleton finalists bypass checks entirely.

Let k_sigma(j) count paid checks through prefix j; H=5 is a fixed padded
logical work budget per check, covering dispatch and at most two
feature-read/comparison pairs. For mass M and shared scoring work n,
with fixed reasoning price p, the exact restricted recurrence is

    B_sigma(S)=0 at unanimous-label leaves
    B_sigma(S)=min_j [M*(1+p*(n+c_j+H*k_sigma(j)))
                     +sum_y B_sigma(S_{a_j,y})] otherwise.

The minimum ranges over allowed stops, including final execution. Every
query strictly splits the posterior, proving the recurrence by induction
on support cardinality. The exact oracle sees the future deterministic
tape offline and does not pay for computing its own selection. It is a
restricted lower bound, not an online controller. At an allowed nonfinal
check i, the signed net continuation label is
(L_i-min_{j>i} L_j)/M, with L_j including the optimal future restricted
continuation and cumulative check and scoring costs. Previously paid work
cancels. Cost triples are integer weighted numerators; tie-break by total
work then prefix index.

## Incumbent-change dominance

For the exact stopping oracle, incumbent-change checking weakly dominates
every-prefix and candidate-boundary checking. Both denser schedules include
every change of the available query. Move any nonfinal dense stop j back
to the start of its constant-incumbent run i<=j. The query and response
children are unchanged; cumulative score work and check count under the
incumbent schedule are no greater than those of the dense stop. A final
stop is available under both schedules with no additional check charge.
Induct on posterior cardinality to obtain no greater priced continuation
cost. This does not guarantee a better learned controller: partial scores
between changes can inform abandonment of an expensive candidate. The
argument does not compare arbitrary sparse schedules that omit some changes.
A fixed cheap bypass paying no check cost is outside this mandatory-check
oracle menu.

## Design

Select all eight positive GC33 root-VOC roots and 24 nonpositive roots by
fixed SHA256 seed ordering from the 227 verified development roots.
Recompute overhead-aware labels at prices .0001 and .001 and uniform and
fixed lexicographic-anchor priors (GC26; weights inherited on conditioning).
One depth-two DecisionTreeRegressor per schedule, min leaf 8, seed 34099;
equal total weight per root across available schedule-specific prior/price
records. Continue when predicted signed net value is positive. Models
observe only shared score summaries, paid tape prefix features, prior type
and price. Charge exactly five logical work units per scheduled invocation;
record actual traversal depth and audit it against the budget. The gate
uses a padded budget even when its tree path is shorter. Full-support and
label generation, feature construction, and certificate checking are
unpriced. No equivalent-FLOP or calibrated CPU-price claim.

Screen seven-state two-action tasks with holes [5,3], 720 compatible
permutations. Ordinary seeds start 73000000, first 24 ambiguous novel
roots (57 proposals: 33 terminal,15 unique finalist,9 tied nonpositive).
Diagnostic seeds start 74000000, first four positive under the earlier
GC32 uniform two-mode criterion (915 proposals: 488 terminal,294 unique,
123 nonpositive,6 overlaps,4 positive). The diagnostic criterion is
independent of learned outcomes and is not conditioned on the weighted
prior or higher price. Require new root orbits against listed GC27 main,
GC28, GC29, GC30, GC31 and GC33 manifests and GC32 stored screening rows.
All 60 train/test seeds and task orbits are distinct; proper informative
descendants have smaller support than any training root and cannot be
isomorphic to one. This is campaign-local separation, not comprehensive
cross-campaign descendant decontamination. The ordinary panel conditions
on ambiguity; diagnostic sampling explicitly conditions on oracle benefit.

## Results

Mean expected Q + p*(score work + check work), equal weighting of roots.
Uniform/anchor columns refer to completion weights.

| Ordinary arm | uniform .0001 | anchor .0001 | uniform .001 | anchor .001 |
|---|---:|---:|---:|---:|
| terminal | 1.535409 | 1.583863 | 1.545757 | 1.594448 |
| lazy | 1.537023 | 1.583190 | 1.561900 | 1.606923 |
| every | 1.537316 | 1.584750 | 1.549012 | 1.596717 |
| boundary | 1.537008 | 1.584538 | 1.549012 | 1.596717 |
| incumbent | 1.536914 | 1.584653 | 1.549012 | 1.596717 |
| block4 | 1.536965 | 1.584474 | 1.549012 | 1.596717 |
| root | 1.535735 | 1.584089 | 1.549012 | 1.596717 |
| opt_every | 1.535735 | 1.582361 | 1.549012 | 1.596145 |
| opt_boundary | 1.535735 | 1.582208 | 1.549012 | 1.596037 |
| opt_incumbent | 1.535735 | 1.582183 | 1.549012 | 1.596009 |
| opt_block4 | 1.535735 | 1.582259 | 1.549012 | 1.596075 |
| opt_root | 1.535735 | 1.582303 | 1.549012 | 1.596065 |

| Diagnostic arm | uniform .0001 | anchor .0001 | uniform .001 | anchor .001 |
|---|---:|---:|---:|---:|
| terminal | 3.114607 | 3.268618 | 3.133574 | 3.288219 |
| lazy | 2.948583 | 3.109132 | 3.223332 | 3.360154 |
| every | 2.976070 | 3.119816 | 3.145199 | 3.299811 |
| boundary | 2.964820 | 3.111900 | 3.145199 | 3.299811 |
| incumbent | 3.033006 | 3.226396 | 3.145199 | 3.299811 |
| block4 | 2.965120 | 3.111932 | 3.145199 | 3.299811 |
| root | 3.115770 | 3.269777 | 3.145199 | 3.299811 |
| opt_every | 2.936943 | 3.099555 | 3.097972 | 3.245504 |
| opt_boundary | 2.932193 | 3.094544 | 3.059428 | 3.205389 |
| opt_incumbent | 2.931143 | 3.093738 | 3.048928 | 3.198579 |
| opt_block4 | 2.932858 | 3.095391 | 3.066078 | 3.208860 |
| opt_root | 2.945958 | 3.101805 | 3.131190 | 3.228722 |

Incumbent-change exact oracle has the lowest mean cost among the five
schedule-specific oracles in each reported condition (ties possible).
Uniform diagnostics at .0001: both every and incumbent oracles have
Q=2.918056 and scoring work=113.281944. Check work falls from 75.590278
to 17.590278 (76.73%). At .001 incumbent also reduces query count from
2.988889 to 2.918056, reducing total cost by .049044. Learned boundary
checks reduce diagnostic uniform .0001 check work from 155.333333 to
42.833333 relative to learned every (72.42%), at identical Q=2.9375
and scoring work=230.368056, saving .01125 priced cost. Learned
incumbent has worse Q=3.015278. All fitted schedules abstain at .001
and pay unnecessary checks relative to terminal. No fitted schedule
beats the best fixed baseline on any panel/prior/price condition.
The 32-root development subset and depth-two model constrain the
negative learning result. Four selected diagnostic roots do not justify
population inference.

Fresh solver/cache per deployable arm; fixed arm order, four workers,
process CPU excludes support construction. Exact oracle timing shares
caches and is incomparable. No randomized isolated marginal CPU test
or hardware speedup claimed.

## Verification and export

Independent tuple-posterior solver, pair-product labels, complete second
scores, reconstructed lazy tape and backward stop-or-continue recurrence
verify 60 roots, 1798 exact tapes, 9751 prefix incidences, 99284 scalar
states, 2570 training labels (279 positive), 5634 gate calls, 20929
query decisions, 44013 leaves, 967680 completion-policy paths and
1344 complete trees. All 224 dominance comparisons pass. Refit the same
sklearn learner for replay, not a second independent learning algorithm.
Screen rejection classifications are not all independently replayed.

Export 32 development root records with 2570 overhead-aware signed
prefix labels: every 1442 (170 positive), boundary 476 (42), incumbent
146 (14), block4 396 (43), root 110 (10). Each row identifies prior and
price denominator; stop/cont triples are weighted numerator query,
score and check costs; net is normalized query equivalents. Group
across GC32/33/34 by root seed. No evaluation records enter export.

Reproduction with Python 3.13.5, NumPy 2.3.5, sklearn 1.8.0 and the
evidence archive's inherited inputs:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp34.py . train --batch 32 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp34.py . screen
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp34.py . test --batch 28 --workers 4
    # repeat three times
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp34.py . --workers 4 --batch 20

Remove generated train34.json, manifest34.json, receipt34.json and
audit_partial34.json for a clean rerun; preserve inherited manifests
and GC33 training file. Primary checkpoints check root order, not all
dependency hashes; audit checkpoints bind source and primary receipts.
Timings vary. Zero GPU, paid inference or Lean verification.

SHA256:
- game_comp34.py da4ae5b1bce0745c734159d5654780caa591ad6418c2c44524921dc149baa5f6
- verify_game_comp34.py d1f04996986d2ebd735c03e53879c251f90a1cfb0cb347ec2e21316e70c07a47
- train33.json 6c9955ecda9401fbd9cd9a6142124c51312dda29c94b4b3bab7abd2eab827fee
- train34.json e26ee51e3cf09aaf15bb7cb4ecc272bc46850f949b23abefbeb2fcdb864a0cc3
- manifest34.json c0c891297d341cd886b7c46c28a702652c350265e25cb351771490ae3263005b
- receipt34.json 829e8ae75f86aa4aa6007ca681411f72fecbb33415bf915534dee9baa13971c5
- audit34.json 7295a78eea69525e2aae15d5bc4b43e4960646833c6b18f187d8504ac00416df
- verified_dev34.jsonl a970e86b8cd810e4948572bb4f8f68f9080207af800dc0eacae88061f5c44141

## GAME-COMP-35

Separate initiation of expensive reasoning from stopping it. Include
a fixed cheap bypass in the reference menu, then compare one initial
gate and incumbent-change stopping with independent development
descendants and a fresh representative test. Account for the option
value of future observations and for both gates' costs. Use the full
eligible development set, with root grouping and multi-price labels.
No GC35 result is claimed.
