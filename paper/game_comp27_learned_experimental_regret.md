# GAME-COMP-27: Learned experimental regret and two-candidate lookahead

Evidence: exact weighted finite decision trees, a fitted CPU tree ensemble,
isomorphism-aware splits, independent action-cost and tree replay, fresh
physical quotient lifts, and a frozen seed-disjoint replication.

## Protocol

Use 32 development and 32 main confirmation roots, eight per split in each
stratum (state count, missing entries per action): (5,[4,3]), (6,[5,2]),
(6,[4,4]), (7,[5,3]). Both uniform and anchor-weighted completion priors
follow GAME-COMP-26. The anchor is lexicographically first at the root;
weights are inherited when conditioning, not reset at descendants.

Normalize known entries by the complete compatible support, then
canonicalize by permutations within observation classes, both binary
observation complements, and sorting transformed action rows. All 64 root
orbits are distinct. Collect nonterminal states on optimal, Gini and look2
trees, at most 24 per development root/prior using a fixed hash order.
Traverse all reachable nonterminal posteriors of confirmation roots.
Remove every development record whose unweighted task orbit appears in
that support. Of 512 candidates, remove 56 in 38 forbidden orbits; retain
456 records in 339 task orbits, with 2556 exact action labels. Independent
audit checks 25652 reachable main confirmation posterior incidences and
zero retained training-orbit matches.

The main seed ranges reuse seven numeric seed IDs across different strata
(57 distinct IDs for 64 distinct root orbits). Seed is not a model input,
and the exact task-orbit split remains valid, but the main panel is not
fully seed-disjoint. The frozen replication below addresses this issue.
A proposed one-action stratum was replaced before fitting because it had
only three nonterminal root orbits. An initial collection attempt failed
on a nonexistent solver observation attribute and was corrected.

Fit 32 ExtraTrees (max depth 6, min leaf 4, random_state 27099) to exact
expected first-action regret, weighting each action inversely by the
action count and retained records of its development root. Features are
17 observable support statistics: state/action/label/completion counts,
prior Gini and max label probability, informative cell counts, response
count, immediate terminal probability, label Gini gain, response
diversity, response probability extrema, max and expected child label
count and expected child support fraction. No hidden truth, Bellman value,
seed or downstream action label enters features. Feature invariance
assumes weights are transported under relabeling; the lexicographic
anchor prior is not invariant if recomputed in a different labeling.

The terminal rule maximizes the probability of a unanimous-label child,
then Gini gain and response diversity. Look2 minimizes truncated cost
1+P(child nonterminal), then expected residual Gini impurity after a
second greedy Gini query in nonterminal children. Four shortlist policies
rank first candidates by random order, Gini, terminal probability or
learned regret, then evaluate look2 for the best two candidates. All
policies receive the full support and exact unanimity stopping test.
The two-candidate limit matches maximum first-stage lookahead breadth,
not total operations, FLOPs, or measured CPU time. Independent solver
caches start empty per policy. Timing includes decision tree traversal
and scoring, excluding enumeration, quotient label construction and fit.

## Main confirmation: 32 roots

| Policy | Uniform expected queries | Anchor expected queries | Uniform / anchor optimal roots |
|---|---:|---:|---:|
| Exact optimum | 1.537717 | 1.568581 | 32 / 32 |
| Gini | 1.549826 | 1.588441 | 26 / 27 |
| Terminal | 1.543576 | 1.573097 | 30 / 28 |
| Learned | 1.544553 | 1.572252 | 29 / 26 |
| Random2 | 1.835634 | 1.979259 | 1 / 1 |
| Gini2 | 1.543576 | 1.568743 | 30 / 30 |
| Terminal2 | 1.543576 | 1.568950 | 30 / 30 |
| Learned2 | 1.544010 | 1.568950 | 30 / 30 |
| Full look2 | 1.537717 | 1.568950 | 32 / 30 |

Learned ranking improves average cost over greedy Gini, but learned2
loses to Gini2 under both priors. First-stage candidate counts for
learned2 are 464/488 versus full look2 1243/1378. Second-stage scores:
2715/2946 versus 10898/11886. Summed CPU seconds: learned2 .6488/.7052,
look2 .3493/.3842, Gini2 .1720/.1955. Reduced expansion counts have
not translated into faster execution.

## Transfer and diagnostic strata

Refit only from the unchanged development file. Four fresh 64-state
and four fresh 128-state worlds, four actions, GAME-COMP-21 generator.
As in GAME-COMP-26, a privileged offline constructor knows the true
partition, withholds five singleton transitions in one action and
screens for residual ambiguity. Quotient size 11..95, 120 completions
per instance. Verify all 960 physical quotient lifts independently.
Gini, Gini2, terminal2, learned2 and look2 all attain the exact optimum
on all eight roots under both priors. This is a late-stage decision
test, not end-to-end discovery or large-support scaling.

Six additional seven-state roots with holes [5,3] are deliberately
selected for strictly positive exact first-action uniform Gini regret
(7/60,1/30,1/20,1/20,13/90,1/20), with root novelty and reachable
training-orbit separation. No learned outcome is used for selection.
Uniform mean policy regret: Gini .074074, learned .018519, Gini2
.018519, learned2 .018519, terminal2 and look2 .005556. Under anchor,
Gini .026329, learned .033678, learned2 .033103, Gini2 .026329,
terminal2 and look2 zero. These are diagnostic counterexamples rather
than a representative test distribution.

## Seed-disjoint frozen replication

Four more roots per stratum, separate seed ranges starting at 31000000.
Screen for nonterminal ambiguity, root-orbit novelty relative to prior
small tasks and no reachable training-orbit overlap. Accept 16 of 33
attempts (11 terminal, six posterior-overlap rejections). No seed reuse
with any previous GAME-COMP-27 panel. Retain the exact training data and
model hyperparameters; no replication outcomes enter fit. Independent
audit checks 11861 reachable posterior incidences and zero orbit overlap.
This replication was designed after identifying the seed-range issue,
not externally preregistered.

| Policy | Uniform mean | Anchor mean | Uniform / anchor optimal roots |
|---|---:|---:|---:|
| Exact optimum | 1.423264 | 1.345043 | 16 / 16 |
| Gini | 1.429340 | 1.350797 | 15 / 14 |
| Terminal | 1.429340 | 1.350797 | 15 / 14 |
| Learned | 1.429340 | 1.347991 | 15 / 14 |
| Gini2 | 1.429340 | 1.359052 | 15 / 14 |
| Terminal2 | 1.429340 | 1.359052 | 15 / 14 |
| Learned2 | 1.423264 | 1.345043 | 16 / 16 |
| Full look2 | 1.423264 | 1.345043 | 16 / 16 |

Learned2 evaluates 146/142 first-action candidates vs look2 443/428;
second-action scores 934/967 vs 4448/4342. CPU seconds .2646/.2583
vs .1834/.1694. A positive replication on a small panel coexists
with the negative main/diagnostic comparisons. No claim of statistical
superiority or runtime speedup.

## Verification and export

Independent tuple-posterior Bellman recursion, product-graph labels,
posterior-variance Gini and direct second-step impurity minimization
verify the exact labels, actions, shortlists and full trees. Refit the
same deterministic forest for replay. Combined 62 evaluation roots,
124 root/prior cases, 1116 trees, 446138 Bellman states, 9188 internal
decisions, 20689 terminal leaves, 457920 compatible completion-policy
paths and 960 physical lifts. These are audited incidences, not
independent observations. The forest replay is not a separately
implemented training algorithm.

The development-only export contains 456 decision states and 2556
exact action labels, explicit completion weights in lexicographic
support order and grouped root identifiers. An independent label audit
and support/weight order check pass. Initial export lookup keyed
both splits by seed and failed; restricting it to development corrected
the lookup. No retained task orbit appears in reachable main,
diagnostic or replication posteriors. Physical quotient sizes exceed
the training domain. No evaluation labels enter the export.

## Reproduction

From scripts directory, Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0,
Linux fork multiprocessing:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp27.py --out /tmp/gc27 --per 8
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp27.py /tmp/gc27 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python transfer_game_comp27.py /tmp/gc27 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python replicate_game_comp27.py /tmp/gc27 --per 4 --workers 4

Source SHA256:
- game_comp27.py 91ab377bd4dc5d9bb840a4d37eeab8d6e2d05b35a7870567e18122046ec009a5
- verify_game_comp27.py f0177737f78f5f0230fa0bf84c58e4c4311f58f00a71cf9b3fdaa5892692c228
- transfer_game_comp27.py c497300821b803c037da3636df0314f18a6a522a46671a3bca71bb7ca0d1cc39
- replicate_game_comp27.py 4b165ce6bca36927be3af42a97194cd8e603be12c0d63ee87e55a77e97711a79

Evidence SHA256:
- manifest.json f2b2432407fdfa6a7c4fce9acfadfbb60d550ca618e1cec537d1de382d6daef1
- train.json 495a42d36202be627f8c2fe8512f878b0cd99f123f84454baa2a2ee170b15604
- receipt.json 70ccb6af3e731ca1042f68a925683610f4f4287f607c31bb24af5b32408e3045
- audit.json ae09e22f180e261cd0329bf521f518a28fd528a48ac3ccbcaef79df477d950fb
- transfer.json 46207297ef0925a443c9dfcd5b2f6ea2a300b558f8b86a6b1253b404e3d4576f
- transfer_audit.json 3c0a766d90b30e1c3fa6ddb11f3fb30fdee017fbb1ac2454975173af626772c0
- replication.json c2287e379a8baa815b6d93e4a1e6b66d02c795390994364de05cddd7b02f93ed
- replication_audit.json 5b307bae6de524be36667c0cd44ab8877101be67db0ecebda1511755cfc95829
- verified_dev.jsonl 41706d8b1e034579c390a94c2d9b75c9ec5bbe837c446d802dd734343e307d47

CPU only. No paid inference, GPU or Lean kernel verification. The next
campaign should compile the learned scorer to reduce inference overhead
and test adaptive shortlist expansion against the terminal-probability
rule at larger ambiguity supports, charging support generation and
certification separately.
