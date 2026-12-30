# GAME-COMP-31: Incremental value of computation after shared scores

Evidence: 16 development roots, 20 evaluation roots (12 ordinary, four new
deep-mode diagnostics, four previous GAME-COMP-30 diagnostics), two positive
priors, four prices, independently replayed exact finite policy trees.
CPU only; no LLM inference, GPU, or Lean kernel proof.

## Staged decision contract and exact bounds

At a nonterminal compatible-world posterior S with fixed positive weights
and total mass M, compute immediate termination probability, residual
label Gini impurity and response diversity for every informative query.
Charge n logical units, one shared score bundle per informative query.
Three cheap modes choose by response diversity, Gini or terminal probability,
with the same secondary/tertiary tie breaks as GAME-COMP-29. Two optional
deep modes apply truncated two-step lookahead to the top two Gini queries
or to all maximum-termination-probability queries. Both reuse the shared
first-stage scores.

Within ANY fixed shortlist, minimize 2-p_stop first. Candidates with a
strictly smaller p_stop than the shortlist maximum cannot win the original
lexicographic objective. If the maximizer is unique, choose it without
computing the secondary criterion. Otherwise buy secondary scores only
for the tied candidates, minimizing residual weighted Gini after a second
greedy Gini query, then cell order. This extends GAME-COMP-28's exact
pruning to the Gini shortlist. Additional work e_d is zero for a singleton
finalist set, otherwise its size plus the count of informative second
actions in its nonterminal response children. This preserves the selected
query, not the total cost of the former implementation.

Given the already-paid shared scores and a fixed nonnegative price lambda,
the oracle's restricted staged continuation recurrence is

    B(S) = 0 at a unanimous-label posterior
    B(S) = M*(1+lambda*n) +
           min_d [lambda*M*e_d + sum_y B(S_y(d))] otherwise.

The selected informative query for mode d determines the strict child
subsets. Induction on support cardinality proves optimality in this
fixed five-mode interface. Let L_d be the conditional value including
the incremental and future charges. The net value of purchasing an
optional deep mode is

    VOC_net = (min_{cheap d} L_d - min_{deep d} L_d)/M.

This already deducts the purchase cost; a positive value means the best
deep mode beats every cheap mode given exact costed continuation. Any
mode returning an already available cheap query at greater work is
dominated for positive lambda, since its child sets coincide. If all
possible winning deep candidates belong to the cheap menu, the best
cheap conditional value is no larger than the deep conditional value.
That is an oracle dominance bound, not a guarantee about a particular
cheap heuristic.

These labels use the full posterior and offline Bellman computation.
The cheap stage exposes only its stipulated summaries to the learner.
All scores are deterministic given S; the experiment is a computationally
limited choice of procedure rather than Bayesian information acquisition
from a stochastic internal computation. At most one optional deep
procedure is purchased per decision. Arbitrary sequences of additional
scores, learning from partial results, and stopping within a deep
procedure remain untested. An augmented cache/history state would be
needed for those extensions. The exact oracle's selection computation
is not itself charged.

## Protocol

Fresh roots in (states, holes per action) (5,[4,3]), (6,[4,3]), (7,[5,3]),
four ambiguous roots per stratum for ordinary development and main
confirmation. Seed ranges start at 64000000 and 65000000, with 100000
spacing per stratum. Accept 12 of 25 and 12 of 21 proposals respectively,
requiring distinct task orbits from archived GC27 main, GC28, GC29 and
GC30 manifests. Independent positive-benefit screening uses seven-state
[5,3] tasks in new seed ranges starting 66000000 and 67000000. Keep the
first four in each range where a deep query differs from all cheap
queries and its exact conditional priced advantage is strictly positive
under uniform weight at price 1/10000. Screened 529 and 421 proposals,
respectively. These diagnostic roots are intentionally conditioned on
the oracle's outcome, never on learned performance. Additionally reuse
the four earlier GC30 diagnostic roots as a separate previous challenge
set; these four are not fresh confirmation evidence.

All 36 root orbits are mutually distinct; the 32 new roots have distinct
seeds and are novel against the specified prior manifests. Use uniform
and fixed lexicographic-anchor weights (inherited on conditioning).
Prices 0, 1/10000, 1/1000, 1/100. On each development root/prior collect
nonterminal states along five fixed-mode trees; retain at most 20 in
fixed hash order, always including the root. Compute exact conditional
mode regret and net VOC at every price with optimal staged continuation.
Remove any training task isomorphic to a reachable nonterminal test
posterior (state/action relabeling, binary observation complement).
Independent verification traverses 29631 reachable posterior incidences
in shared dimensions, makes 5252 canonical comparisons, and removes
two of 363 candidates. Eight-state previous diagnostics are dimension
disjoint from all training roots. This is campaign-local separation,
not comprehensive cross-campaign descendant decontamination.

Fit two greedy cost-sensitive decision trees, depth cap 4, minimum 16
price-state examples per child. Inputs: price, physical state count,
support size, informative query count, label count, best terminal
probability, Gini winner's terminal probability, top-two Gini gap,
Gini-shortlist finalist count, terminal finalist count, number of
distinct cheap selections, and current impurity. Weight training
examples inversely by root record count and number of prices.
Optimize regret at leaves; charged tree penalizes every split by two
price-weighted work units. Both pay one dispatch and two work units
per visited split at test time. These greedy training rules do not
optimize their own exact costed continuations. A hand-selected control
buys pruned lookahead when more than one terminal finalist exists and
price <= .001, otherwise uses terminal; pays five controller units.
Fixed modes pay no separate controller overhead. Lex bypass acquires
the first informative query at work one, without buying shared scores;
this comparator is outside the restricted staged oracle's menu.
All policies use exact complete support and exact unanimity stopping.

Logical work counts shared bundles and incremental candidate scores,
not FLOPs. Controller reads and tests have stipulated unit costs;
construction of summaries, full support, labels and terminal checks
is not priced. Both trees receive eagerly constructed features.
The primary test reuses solver caches across arms and prices; recorded
CPU totals are descriptive, not matched isolated timings or a
single-episode benchmark. No claim of CPU speedup.

## Results

Uniform main panel (12 roots), mean priced cost:

| Arm | 0 | .0001 | .001 | .01 |
|---|---:|---:|---:|---:|
| response | 1.599537 | 1.600634 | 1.610503 | 1.709199 |
| gini | 1.516204 | 1.517249 | 1.526659 | 1.620755 |
| terminal | 1.498148 | 1.499182 | 1.508489 | 1.601560 |
| gini2 | 1.498148 | 1.499994 | 1.516605 | 1.682718 |
| pruned | 1.498148 | 1.500298 | 1.519650 | 1.713162 |
| lex bypass | 2.193981 | 2.194201 | 2.196175 | 2.215921 |
| heuristic | 1.498148 | 1.501047 | 1.527140 | 1.676468 |
| tree | 1.498148 | 1.499931 | 1.515980 | 1.676468 |
| charged | 1.498148 | 1.499332 | 1.509988 | 1.616542 |
| oracle | 1.498148 | 1.499182 | 1.508489 | 1.601560 |

The charged tree reduces to the terminal rule; its dispatch cost makes
it strictly more expensive at positive price. The unpenalized tree
chooses response when there are more than six terminal finalists;
otherwise it chooses pruned at zero price and terminal at positive
prices. Neither fitted tree purchases deeper reasoning at positive
price. Main uniform oracle equals fixed terminal at every price.
Main anchor oracle improves slightly: 1.689329 versus 1.695338 terminal
at .0001; 1.699650 versus 1.705676 at .001. Charged tree costs 1.695508
and 1.707370; unpenalized 1.696185 and 1.714147. No learned win on
ordinary confirmation against the strongest fixed cheap mode.
Only six of 361 retained training states have strictly positive net VOC
at .0001 (two at .001, none at .01); diagnostic enrichment did not
solve the severe imbalance.

Uniform diagnostics at .0001:

| Arm | New four | Previous four |
|---|---:|---:|
| terminal | 2.301638 | 2.592905 |
| gini2 | 2.264155 | 2.561698 |
| pruned | 2.252813 | 2.538792 |
| heuristic | 2.253930 | 2.540048 |
| tree | 2.297087 | 2.582859 |
| charged | 2.301868 | 2.593164 |
| oracle | 2.246242 | 2.527940 |

Oracle and fixed pruned use the same mean physical query count on
each diagnostic panel (2.234722 and 2.510417). Oracle reduces average
mode work from 180.904167 to 115.193056 on the new roots, and from
283.756250 to 175.231250 on the previous roots. At .001 the new and
previous oracle costs are 2.298576 and 2.588203, compared with fixed
terminal 2.316379 and 2.610299. Under anchor, the diagnostic effect
weakens: the new panel's oracle equals terminal at positive prices.
The diagnostic screen was conditioned on uniform, not anchor, benefit.

Uniform diagnostic root net VOC at .0001, with winning mode's extra
first-stage work (above the shared bundle):

| Seed | Winning mode | Incremental work | Exact net VOC |
|---:|---|---:|---:|
| 67000169 | gini2 | 30 | 4553/150000 |
| 67000298 | pruned | 246 | 1373/45000 |
| 67000343 | pruned | 44 | 4343/150000 |
| 67000420 | gini2 | 72 | 32861/300000 |
| 63000077 | gini2 | 74 | 40401/400000 |
| 63000300 | pruned | 246 | 1373/45000 |
| 63000358 | pruned | 246 | 1373/45000 |
| 63000397 | pruned | 50 | 4003/75000 |

All winning diagnostic modes incur genuinely positive extra work.
Their gaps are conditional on exact staged future policies. These
selected diagnostic averages are not population estimates. No neural
adaptive loop-depth experiment is performed.

## Independent audit and export

Independent tuple-posterior enumeration, pair-product labels, posterior
variance scores, explicit residual impurity minimization and scalar
Bellman recursion. All 36 roots/72 root-prior cases pass; 42048
completion incidences counting both priors, 39528 scalar posterior-price
states, 3176 menu states, 1467 Gini-shortlist pruning comparisons to
unpruned scoring, 1689 menu states with at least one positive-cost
deep mode returning a cheap query. Verify all 880 stored evaluation
trees, 15497 internal decisions, 33251 terminal leaves and 620928
completion-policy paths (incidences rather than independent samples).
All 363 candidate training states and 7260 mode labels verified, as
are all eight newly screened diagnostic root gaps. Previous diagnostic
root values are independently checked along with all other test values.
Refit the same deterministic tree algorithm to check model serialization.

Export only 361 retained development records, 1444 price decisions and
7220 exact mode-regret values plus net VOC labels. No evaluation
labels enter fit. Each record includes the partial permutation,
observations, inherited weights in lexicographic completion order,
root seed/prior grouping, shared score features and exact targets.
Mode pairs are weighted numerator costs; regret, cost and VOC
are normalized expectations. Audit independently reproduces the
orbit exclusions before writing verified_dev.jsonl.

Reproduce with Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0,
using the included inherited scripts and manifest inputs:

    # From the extracted campaign directory, remove generated manifests,
    # train/candidates/models/receipts and audit checkpoints for a clean rerun.
    for i in 1 2 3 4 5; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp31.py . --workers 4 --batch 4
    done
    for i in 1 2 3; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp31.py . --workers 4 --batch 12
    done

The run and audit completed with explicit batches; no GPU or paid
inference. Timing fields vary. Do not resume a receipt with different
source/training files; the primary receipt resume asserts root order
but does not hash-lock the source or model. The auditor binds its
checkpoint to source and evidence hashes.

SHA256:
- game_comp31.py 43b09f31b1fa0ba2545c7343bd55659f536c72ba481f18ab57f504454a1cb8a6
- verify_game_comp31.py b6f7fee7fe0a84253ef22f037e161f3ab399d76cf423a8482b5900a9973c6879
- manifest31.json d9f3da8de52fa500dbbd30d4947edb1ed7b9dc56eb75fed484726a2940e0604f
- receipt31.json c1eabfdb90a263c5ced53d5ff21ae5b661e31d242f633efb9ec8902b1d11f6bc
- candidates31.json 4eee44b41aed0c480bbcd862b23fb8c5505a19e615e85b8f8d7c021ccc615d16
- train31.json b67bea88d7337561304e08ec0a5e31f4fb1df6b79b672475c8ab1ddaebf4c9fc
- models31.json 512356475e8db512c0ba896f8b8b94cd1bcc965760a54649b8dd1a45ed6c7fcf
- audit31.json b4e441aeda2a4bdbf2f5c1a843163cf3fabe5af778fcd3826e4ceeaf5bb3dabd
- verified_dev.jsonl f8a035703e53a8e32a9c0fdf6a8e26fa2c2e52dde6e742ed5ecca6f3c2a4f1ff

## GAME-COMP-32

The bottleneck is rarity of useful deep decisions, rather than a lack of
exact labels. Build a balanced development-only decision-state generator
conditioned on positive and negative net VOC, with importance weights for
the deployment distribution and a separate fresh representative test.
Avoid training only on all descendants of ordinary fixed-mode trees.
Exploit the cheap candidate-set dominance bound first, then score
individual finalists sequentially, exposing each newly paid score.
Distinguish a clairvoyant offline mode oracle from a genuine value-of-
information policy conditional on incomplete computation. Measure
actual marginal CPU under isolated cache conditions. No GAME-COMP-32
experiment is claimed.
