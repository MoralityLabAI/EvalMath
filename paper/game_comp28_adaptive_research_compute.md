# GAME-COMP-28: adaptive research compute and exact lookahead pruning

Evidence: 16 fresh finite permutation-world tasks, 32 root/prior cases,
288 policy trees, compiled CPU inference and an independent exact audit.
No neural model training, GPU use, paid inference or Lean proof.

## Exact two-step pruning

Let S be the compatible-world posterior, M its positive total weight,
and S_y the response children of an informative query a. The primary
criterion of GAME-COMP-26's two-step heuristic is the truncated weighted
cost M+sum_{y: nonterminal S_y} M(S_y). Dividing by M gives 2 minus
p_stop(a), the probability of immediate unanimous-label certification.
The secondary criterion is the weighted residual Gini impurity after
one exact Gini query at each nonterminal child; the tertiary criterion
is lexicographic action order.

Consequently all actions with submaximal p_stop can be discarded before
computing the secondary criterion. If exactly one action maximizes
p_stop, choose it without second-step evaluation. Otherwise evaluate
only the tied maximizers, retaining the original secondary and tertiary
criteria. The chosen action is identical for every nonterminal posterior.
Induction over the informative-query tree proves identical decision
and terminal-label trees under the same prior and full-support oracle.
This is exact equivalence to that particular heuristic, whose primary
criterion is lexicographically prior to residual impurity; it is not
an optimality guarantee for the full Bellman value or an arbitrary
scalarized objective.

## Frozen ranker and adaptive gate

Refit GAME-COMP-27's unchanged 32-tree ExtraTrees regressor on its 456
retained development states and 2556 exact regret labels. Compile its
2898 tree nodes into a C array of features, child indices, hexadecimal
binary64 thresholds and leaf values. Use float32 input comparisons,
float64 sums and averaging, matching scikit-learn's regression semantics
for the finite tested features. Compile with gcc -O3 -shared -fPIC and
call via ctypes. Round predictions to 12 decimal places when ranking,
then break ties by cell order. Training-vector max absolute prediction
error is zero; independent replay checks 6594 additional test action
vectors against scikit-learn to absolute tolerance 1e-12. No claim of
exhaustive equivalence for arbitrary floating-point inputs or NaNs.

Choose among four deliberation modes: top one predicted action without
lookahead, top two, top four, or the exact terminal-tie-pruned heuristic.
For each development state, use the exact query-only Bellman regret of
the selected first action plus 0.001 times the local logical lookahead
work as the training objective. Work is the number of first candidates
scored by lookahead plus the number of informative second actions scored
across their nonterminal children. A one-candidate selection skips all
lookahead. Labels minimize this local menu, breaking ties by work then
mode order. Fit a depth-three DecisionTreeClassifier (min leaf 12, seed
28099), weighted inversely by each root's record count. Inputs are
support statistics, terminal-probability maximum and gap, count of
tied terminal maximizers, forest prediction extrema/gaps and maximum
information gain. All inputs are observable under full-support access.
The frozen scorer and gate use the same development records, without
cross-fitting. The gate is still a scikit-learn classifier; only the
forest scorer is compiled. The label uses future query-only Bellman
regret, not a full dynamic program for priced future compute.

Training labels: one 452, two 1, pruned 3, four 0. The adaptive gate
chooses one at every one of its 397 test decision nodes (177 uniform,
220 anchor). Thus no positive held-out adaptive-deliberation effect is
established; the resulting tree is the static learned ranker's tree.

## Protocol

Fresh distinct seeds starting at 38000000, 100000 spacing per stratum.
Three roots each in GAME-COMP-27's four strata (state count, holes):
(5,[4,3]), (6,[5,2]), (6,[4,4]), (7,[5,3]); four out-of-training-size
roots at (8,[5,4]) with 2880 possible completions each. Of 42 candidates,
19 terminal and seven posterior-overlap cases rejected. All 16 accepted
root orbits differ from each other and prior GAME-COMP-27 root orbits
with at most eight states, allowing state/action relabeling and binary
observation complementation. Seeds are disjoint from prior panels.
Independent split audit traverses 9470 nonterminal reachable posterior
incidences for the 12 in-domain roots, with 751 exact canonical orbit
comparisons and zero matches to retained training tasks. Eight-state
roots cannot match training posteriors by state count alone. No test
results enter fit; no new training export. These are small, ambiguity-
conditioned synthetic tasks, not representative large physical worlds.

Use both uniform and lexicographic-anchor positive priors from
GAME-COMP-26. Compare exact expectation optimum, greedy Gini,
terminal-probability greedy, terminal2 (two candidates), full look2,
exactly pruned look2, compiled forest1/forest2 and adaptive gate.
All policies use complete support and exact unanimous-label stopping.
Each policy initializes a fresh solver. Report expected query cost and
expected logical lookahead work, mass-weighted along each path.
The priced proxy is E[queries]+0.001 E[lookahead work]. It excludes
first-stage feature/scoring work, forest/gate computation, support
construction and certificate checking. In particular the zero work
reported for the Bellman optimum does NOT represent its computational
cost; it is a query-only reference excluded from compute-priced policy
selection. Work counts logical scores, including repeated cache hits,
not FLOPs, CPU time or all reasoning operations. CPU seconds separately
sum actual policy-tree traversal/scoring, excluding support enumeration,
model fitting, compilation and independent audit. The complete tree
traversal timing is not a measured single realized-episode latency.

## Results

| Policy | Uniform queries | Uniform work | Uniform priced | Anchor queries | Anchor work | Anchor priced |
|---|---:|---:|---:|---:|---:|---:|
| optimal (query only) | 1.643924 | n/a | n/a | 1.580573 | n/a | n/a |
| gini | 1.658594 | 0 | 1.658594 | 1.668733 | 0 | 1.668733 |
| terminal | 1.657378 | 0 | 1.657378 | 1.594112 | 0 | 1.594112 |
| terminal2 | 1.643924 | 41.433854 | 1.685357 | 1.585699 | 41.627307 | 1.627326 |
| look2 | 1.643924 | 209.765799 | 1.853689 | 1.583645 | 206.042215 | 1.789687 |
| pruned | 1.643924 | 55.272917 | 1.699197 | 1.583645 | 37.386959 | 1.621032 |
| forest1 | 1.656250 | 0 | 1.656250 | 1.601258 | 0 | 1.601258 |
| forest2 | 1.652604 | 41.880903 | 1.694485 | 1.585459 | 41.996901 | 1.627456 |
| adaptive | 1.656250 | 0 | 1.656250 | 1.601258 | 0 | 1.601258 |

Exact pruning reduces expected scoring work by 73.65% uniform and
81.85% anchor, with identical decisions, trees and query costs to full
look2. It reaches the Bellman optimum on 16/16 uniform and 13/16 anchor
roots. The compiled ranker with no lookahead is slightly best among
non-oracle policies under the uniform priced proxy; terminal greedy is
best under the anchor priced proxy. The adaptive gate duplicates
forest1 while adding inference overhead. At this work price the local
training target is extremely imbalanced. No claim that the gate learned
meaningful compute allocation or that the proxy is a total CPU cost.

| Policy | Uniform tree CPU seconds (sum) | Anchor tree CPU seconds (sum) |
|---|---:|---:|
| optimal | 6.4260 | 4.8975 |
| gini | .2754 | .2363 |
| terminal | .3940 | .3791 |
| terminal2 | .5536 | .5249 |
| look2 | 1.2354 | 1.2399 |
| pruned | .6162 | .5712 |
| forest1 | .4147 | .3863 |
| forest2 | .5634 | .5355 |
| adaptive | .4804 | .4844 |

In a batch microbenchmark of 100 predictions over the same 2556 training
feature vectors (including each prediction call's input/output handling),
scikit-learn uses .505796 process CPU seconds and the compiled scorer
.172448 seconds: about 2.93x scorer speedup. This does not imply a 2.93x
whole-policy speedup. The CPU results favor pruned vs full lookahead,
but greedy Gini and terminal remain cheaper in this simulator. Timings
are descriptive, on a shared CPU, and exclude setup and training.

On the four larger 2880-completion roots, exact pruned lookahead costs
1.891667 uniform and 1.862966 anchor, vs exact optima 1.891667 and
1.856005. Adaptive/forest1 costs 1.940972 and 1.896260. Expected scoring
work drops from 370.678/371.586 to 139.621/96.786 with exact pruning.
The four-root transfer panel is too small for a scaling claim.

## Independent verification

The tuple-posterior auditor independently enumerates completions,
labels them by product-graph distinguishability, recomputes weighted
Bellman values and scores via posterior variance and explicit residual
impurity minimization, and replays every policy tree including modes
and logical work. Refit the unchanged forest and independently rebuild
the local training labels and gate; all 456 labels and 2556 action
regrets match. Audit compiled predictions on encountered action vectors.
The independent audit checks the task-orbit split and exact tree identity
for pruning. Counts: 16560 compatible-table incidences, 492522 Bellman
states (summed across 32 root/prior cases), 288 trees, 3442 policy
decisions, 7929 terminal leaves, 298080 completion-policy paths,
32 exact pruning tree comparisons, and 6594 test compiled prediction
checks. These are finite audited incidences, not independent samples.

Reproduce using the archive's input files and scripts in one directory,
Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0, Linux fork and gcc:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp28.py --out . --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp28.py . --workers 4

This overwrites the generated receipt and audit. Preserve an original
copy for hash comparison; measured timing fields vary. The generated C
source is included in the evidence archive; the platform-specific shared
library is regenerated rather than shipped. The original GAME-COMP-27
training file and prior manifest/transfer/replication receipts are
included to reproduce the split. No paid inference or GPU use.

SHA256:
- game_comp28.py: 1f8861e4a2af4423db4585b4d6b76f14b9ad7c0eceeb5183b1ecb1a86ac936d3
- verify_game_comp28.py: a1d44f6767df41f1881b5d74ab61d0dbdda8986f50b50ae912cc0de065a06d15
- forest.c: 7707aed6c65e3774e42278392b7308780e28ec48c7a5aa039690d6e6e62d6022
- receipt.json: c32cc7fe2bcac2b58cbcf6238f17eb1a76ea1ce546d7ddbb2d964228962328f5
- audit.json: a3c1961c40f2b3ec40e231294746f8eae9a30e4184ebdbac725baea12ee666bd
- test_manifest.json: a1119e0e66ad617c3cdb324fd60d1d5a7d27a76f3b4716fc63d94c89e12c4fdd
- train.json: 495a42d36202be627f8c2fe8512f878b0cd99f123f84454baa2a2ee170b15604

## GAME-COMP-29

The adaptive gate's collapse suggests a stronger exact metareasoning
reference. Let a deliberation mode d deterministically choose query
a_d(S) and incur measured or explicitly counted cost c_d(S). The exact
costed Bellman recurrence over the finite mode menu is

    B_lambda(S)=min_d [M(S)*(1+lambda*c_d(S))+sum_y B_lambda(S_y(d))].

Use zero cost at unanimous-label leaves. This solves the restricted
meta-policy problem by induction when costs and chosen queries depend
only on the posterior, are fixed and nonnegative, and are additive
across decisions. Include cheap mathematical modes, exact pruning,
and alternative lookahead budgets; distinguish their computation from
the expensive oracle used to label them. Build an exact price-conditioned
Pareto frontier and train on costed continuation regret, using fresh
roots and grouped development-only labels. No GAME-COMP-29 run is claimed.
