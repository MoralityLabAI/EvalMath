# GAME-COMP-26: weighted experimental decision theory and bounded lookahead

Evidence: 48 ambiguity-conditioned finite research problems, two positive
completion priors, exact Bellman optima and complete policy-tree evaluations.
The campaign includes 16 reduced quotients of fresh 64/128-state worlds.
No neural training, GPU, paid inference or Lean proof.

## Weighted Bellman theorem

For a nonempty set S of compatible completed transition tables, let each
world h have positive integer weight w_h, fixed before querying, and write
M(S)=sum_{h in S} w_h. Conditioning on a query response restricts the
support and renormalizes these weights. Let S_y be the nonempty child
sets for an informative query q. Stop when all worlds in S have the same
minimal observation congruence.

The exact weighted total query-cost numerator B(S), and the exact
worst-case cost W(S), obey

    B(S)=W(S)=0                                 if all labels agree
    B(S)=M(S)+min_q sum_y B(S_y)                  otherwise
    W(S)=1+min_q max_y W(S_y)                    otherwise.

The expected optimal cost is B(S)/M(S). Proof is induction on the
support cardinality: every informative query has strictly smaller
nonempty children, the first acquisition costs one per world, and
optimal subtrees may be chosen independently. Fixed rational positive
priors can be converted to integer weights by multiplying by a common
denominator. Worst-case cost depends on support rather than weights.
This does not assert that expectation and worst-case optima use the
same policy. Terminal unanimity remains an exact certificate for every
world in the support, regardless of prior concentration.

The two-step heuristic first minimizes the weighted truncated cost

    M(S)+sum_{y: S_y nonterminal} M(S_y),

then minimizes the residual weighted Gini impurity after an additional
greedy Gini query in each nonterminal child. For H a quotient label,
weighted impurity of S is M(S)*(1-sum_h P(H=h|S)^2). The second action
minimizing residual impurity is obtained by ordinary exact Gini
selection. Reapply the two-step rule at each posterior. This is a
limited-horizon heuristic, not a globally optimal Bellman solution.

## Protocol

32 small roots: eight each with (state count, missing entries per action)
(6,[5]), (7,[6]), (7,[4,4]), (8,[5,3]). Generate shuffled permutation
actions and balanced observations using the GAME-COMP-25 generator,
screen for ambiguous labels, and exclude duplicate exact inputs within
this small panel. Completion support sizes are 120,720,576,720.

16 physical roots: eight each at six and seven binary registers, four
actions. Use fresh GAME-COMP-21 generator seeds starting at 920000 and
930000. The offline constructor knows the completed world and its
minimal partition. Choose five singleton source blocks of one random
action, conceal their physical transitions, reveal all other entries,
and keep only cases in which a transposition of two concealed images
changes the label. Supply the resulting universally closed projection
and partial quotient to the decision policy. This is a privileged
ambiguity-conditioned mask, not a claim of end-to-end online discovery.
Screened singleton-eligible cases: 85 at width six and 153 at width
seven. Actual quotient sizes 11..63; 14 sparse roots, one quadratic,
one clustered-sparse root. This distribution is intentionally biased
toward residual ambiguity. Each physical root has 120 compatible tables
and only five unresolved singleton transitions. The physical-lift audit
checks the entire compatible physical and quotient support.

Two priors per root:
- uniform: each compatible completed table has weight one;
- anchor: weight 2^m, where m counts matches with the lexicographically
  first compatible completion at the initially unknown cells.
The anchor is determined by revealed inputs, not hidden truth.
All worlds have positive weight and the initial anchor stays fixed.
Neither prior is claimed to describe natural environments.

Eight policies share the full posterior support and exact terminal
test. Optimal expectation and optimal worst-case policies use the
separate recurrences above. Exact weighted Gini maximizes expected
label Gini reduction, breaking ties by response diversity and cell.
Sample16 and sample64 draw with replacement from the weighted posterior
at each decision using deterministic root/posterior/sample-size seeds,
and use the sampled Gini score only to rank the full set of informative
queries. Uniform Gini deliberately ignores weights when selecting
queries but is scored under the specified prior. Look2 uses the
two-step rule. Lex chooses the first informative cell.
These are controlled query-scoring comparisons: even the sampled
arms receive full support for action applicability and certification,
so the experiment does not demonstrate scalable sampling-only inference
or runtime superiority. One sample stream per posterior and sample size.

## Results

Root-average expected queries:

| Arm | Uniform | Anchor |
|---|---:|---:|
| optimal | 1.928472 | 1.920679 |
| worst | 2.042636 | 2.084633 |
| gini | 1.977459 | 1.953830 |
| sample16 | 2.173438 | 2.179903 |
| sample64 | 2.046615 | 1.984065 |
| look2 | 1.931337 | 1.926197 |
| uniform_gini | 1.977459 | 2.035436 |
| lex | 2.657624 | 2.731756 |

The look2 rule closes 94.15% of greedy Gini regret under the uniform
prior and 83.36% under the anchor prior. It attains the mean optimum on
42/48 and 43/48 roots respectively. Exact Gini attains it on 37/48
and 36/48, sample64 on 28/48 in both. Ignoring weights incurs .114757
mean regret under anchor versus .033151 for matched Gini. Increasing
sample count from 16 to 64 improves average cost in both conditions,
without a per-instance monotonicity guarantee. Worst-case-optimal
mean maximum path length is 3.020833 under both priors; mean-optimal
policies have mean maximum lengths 3.041667 and 3.083333.

| Stratum | Uniform optimal / Gini / look2 | Anchor optimal / Gini / look2 |
|---|---:|---:|
| 32 small roots | 2.299479 / 2.372960 / 2.303776 | 2.248541 / 2.298268 / 2.256818 |
| 8 physical 64 | 1.118750 / 1.118750 / 1.118750 | 1.182899 / 1.182899 / 1.182899 |
| 8 physical 128 | 1.254167 / 1.254167 / 1.254167 | 1.347009 / 1.347009 / 1.347009 |

Both exact Gini and look2 attain the optimum on every physical root
under both priors. This supports use at small late-stage ambiguity
sets; it does not establish large-support generalization. The new
performance gain comes from the harder small roots. No inference
about populations of roots is made. CPU metrics in the receipt are
descriptive and share caches across arms; they are not matched
independent runtime measurements. Enumeration and label construction
are excluded from the reported Bellman CPU timer.

## Verification and reproduction

Independent tuple-posterior Bellman recursion, product-graph
distinguishability, weighted posterior-variance Gini, direct
two-step impurity minimization and complete tree replay passed:

- 48 roots and 96 root/prior cases
- 19,008 compatible-table label incidences
- 1,920 physical completions with exact quotient lifts
- 445,264 memoized Bellman states summed across root/prior cases
- 592 root-action cost labels
- 27,217 policy decisions and 56,905 terminal leaves
- 304,128 completion-policy paths.

All branches are evaluated exhaustively; a sample never authorizes
a terminal certificate. The exact reference enumerates support and
therefore scales factorially with unresolved permutation entries.
There is no training export from this evaluation panel and no
isomorphism-aware split or separately selected greedy-counterexample
stratum. Those items remain outstanding rather than being asserted
complete.

From scripts directory (Python 3.13.5, NumPy and scikit-learn):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp26.py --out /tmp/gamecomp26
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp26.py /tmp/gamecomp26 --workers 4

Copy game_comp26.py into the output directory before auditing (the
auditor records its source hash). The scripts import GAME-COMP-25 and
GAME-COMP-21, with their repository dependencies. Generation checkpoints
each completed root and accepts --batch. Streaming launch was unavailable;
ordinary batch execution completed. Timing fields vary.

SHA256:
- game_comp26.py 2d5bcd2b8d6994d8f25611cd53296a5cad8d7039a087121eab0537183c5b69cf
- verify_game_comp26.py e00b81821f3e7ec12ccb8b34e97eb7155c1d4a166d92078466c85e712b1fba79
- receipt.json 387bda65a2714c211371081db368161b60126d1c0864a3bbc276e7632646cc78
- audit.json 4f5bbc48542c62f3d1e3860e5aa3fb1ee6914d99e9dbbf4c7c6c02f98b9a0ac7

## GAME-COMP-27

Use an isomorphism-aware task split before fitting an action ranker to
exact Bellman regret. Distinguish decision scoring, support generation
and certificate verification. Compare a learned shortlist against
weighted Gini and look2 under fixed node/CPU budgets, with exact
evaluation on small supports and separate larger-world partial
certification. Include deliberately chosen counterexamples as a
separate diagnostic; do not tune on the present evaluation roots.
