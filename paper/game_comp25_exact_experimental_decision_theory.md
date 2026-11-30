# GAME-COMP-25: exact query decision theory for behavioral quotients

Evidence: two finite panels, 192 root records, complete policy trees,
independent exact Bellman recomputation, exhaustive tiny-world census,
and an exact-task-decontaminated development export. CPU only.

## Decision problem and theorem

Fix an observed partial permutation table K, observation vector o, and
independently completable permutation actions. A world is a complete
compatible table. Its label is the minimal observation-preserving
congruence, computed by ordinary partition refinement. In a universally
closed physical quotient, GAME-COMP-24 justifies using the partial quotient
table instead. This experiment generates small partial permutation tables
directly; it does not test the complete 64-state physical discovery loop.

Let S be the nonempty posterior set of compatible worlds. Query a cell q
and partition S into the nonempty subsets S_y having response y.
Stop exactly when all members of S induce the same minimal congruence.
The resulting label is correct for every compatible completion. A query
with a forced response is unnecessary; every informative query has
strictly smaller child sets. Different world labels must disagree on
some cell, so a nonterminal S always admits an informative query.

Under a uniform prior on compatible worlds, maintain the integer total
expected-query numerator B(S)=|S| E[remaining optimal queries].
The exact recurrences are

    B(S) = 0, W(S) = 0                          if all labels agree
    B(S) = |S| + min_q sum_y B(S_y)              otherwise
    W(S) = 1 + min_q max_y W(S_y)                otherwise.

Here W is optimal worst-case query count. Induction on |S| proves both:
every informative first query induces these disjoint subproblems,
and their optimal policies can be chosen independently. A randomized
first decision cannot improve the minimum expected cost or a guaranteed
worst-case bound. The posterior remains uniform within each child.
For a fixed first action, its respective optimal-continuation costs are
the same expressions without the minimum. Subtract the corresponding
optimum to get exact first-action regret. In particular, the two regrets
do not assert a single continuation simultaneously minimizes both criteria.

The implementation represents posterior subsets by integer bitmasks,
memoizes the Bellman values and materializes the selected policy trees.
All costs and Gini scores are exact integers or fractions. Worst-case
optimality is for a guaranteed cost across every completion; the
lexicographic tie-break among worst-optimal first actions need not
minimize expectation. The reference can be factorial/exponential in
the size of the initial unknown table; no efficient general discovery
claim follows. Query cost excludes the computation to enumerate,
classify and solve the possible worlds.

## Protocol

Generate each action as a random permutation, hide the stated number of
entries, and use a randomly shuffled balanced binary observation vector.
Six pilot strata (state count, unknown entries per action):
(4, [4]), (5, [4]), (6, [4]), (5, [4,3]), (6, [4,3]), (7, [3,3,3]).
Use eight nonterminal roots per stratum per split. Screen until the
specified number of ambiguous roots is attained, since terminal tasks
require zero experiments. Distinct seeds; 716 screened for 96 accepted
roots. Completion support ranges from 24 to 216, with at most seven
distinct labels. All compatible worlds have equal weight, not all labels.
This is a specified finite prior, not an inferred distribution of real
research environments.

Compare six policies on every completion:
- optimal_mean: minimize B, lexicographic action tie-break.
- optimal_worst: minimize W, lexicographic tie-break.
- gini: maximize exact expected reduction in label Gini impurity,
  tie-break by response Gini, then cell.
- response: maximize response Gini, then label information, then cell.
- witness: maximize minimum number of forced distinguishing unordered
  pairs over legal responses, then unweighted mean, then cell. Forced
  transitions and inverse transitions are computed from the entire
  posterior. This is greedy proof progress, not optimal minimax cost.
- lex: first informative cell in lexicographic order.

All policies update the full posterior, stop on unanimous labels, and
receive the same support and information. This isolates selection
objectives, not computational cost.

The pilot had repeated raw four-state tasks because the fully unknown
one-action table with balanced binary observations has only six possible
observation vectors. Across 96 accepted root records there are 85
distinct exact task inputs, three shared dev/confirmation inputs.
Keep this pilot as exploratory evidence; do not use its export for training.

Replication: use new seed ranges (offsets 74900 and 75900), change only
the four-state stratum to three unknown cells (one observed transition),
retain the other five strata, and skip exact root tasks previously
accepted in either panel. 856 screened, five duplicate proposals skipped,
96 accepted with distinct raw inputs, no overlap with pilot roots.
Support ranges from 6 to 216, at most seven labels. The replication was
designed after observing the pilot overlap, not independently
preregistered. The root panels are exact-input-disjoint, not necessarily
disjoint under state/action relabeling or generator family.

## Findings

Equal weighting of roots within each panel, exact uniform completion
expectations within each root. No sample uncertainty within an enumerated
root; no inferential population claim for the selected small generators.

| Policy | Pilot confirmation expected / worst | Replication confirmation expected / worst |
|---|---:|---:|
| optimal_mean | 1.680748 / 2.770833 | 1.450231 / 2.354167 |
| optimal_worst | 1.790123 / 2.687500 | 1.530382 / 2.333333 |
| gini | 1.685378 / 2.812500 | 1.450231 / 2.354167 |
| response | 1.706211 / 2.812500 | 1.478009 / 2.354167 |
| witness | 2.004630 / 3.416667 | 1.735340 / 3.000000 |
| lex | 2.346065 / 3.937500 | 2.048322 / 3.604167 |

Gini attains exact expected optimum on 46/48 pilot and 48/48 replication
confirmation roots. Response diversity: 40/48 and 40/48; witness:
14/48 and 18/48. Replication dev Gini is optimal on 47/48. Across both
panels there are 153740 memoized Bellman states summed by root.
Full policy evaluation is over 18144 completion incidences, 108864
certified completion-policy paths. These are dependent within roots and
include repeated pilot task supports. Exact Gini works much better in
this small-support setting than the sampled ensembles of GAME-COMP-23/24,
but those campaigns used different worlds and downstream policies.

A concrete greedy-Gini counterexample (zero-based indices; -1 unknown):

    K = [[-1,1,-1,-1,-1], [0,-1,-1,3,-1]]
    o = [1,1,0,0,1]

There are 144 compatible completions and six minimal congruences.
Query (action 1,state 2) maximizes Gini gain 23/432; its expected
cost with optimal continuation is 49/18. Query (0,0) has smaller
Gini gain 95/2592 but optimal expected cost 95/36. Greedy first-choice
regret is 1/12. Both optimal first-action choices (0,0) and (0,4)
have expected cost 95/36. Thus even exact information optimization
does not imply query optimality.

In replication confirmation root confirm-1-75910007, K=[[-1,3,-1,-1,-1]]
and o=[1,0,1,1,0]. The mean-optimal policy has expected cost 11/6 and
worst cost 3; the chosen worst-optimal policy has expectation 2 and
worst cost 2. The first-action objectives need distinct labels.

## Verification and export

Independent verifier enumerates compatible permutations by filtering all
permutations, reconstructs labels using direct pair-product reachability,
recomputes Bellman values with tuple posterior sets, and replays all
six policy trees. Independently reconstruct Gini by the posterior
variance identity and witness scores by direct pair reachability.
All 192 root optima and every root first-action cost agree.
Audit: 4319+3397=7716 internal policy decisions and 8108+6573=14681
terminal leaves, all replayed. Exhaustive one-action four-state census
of 209 partial injections x 16 binary observation assignments:
3344 decisions (758 nonterminal), 6144 completion-label incidences,
all agree with independent Bellman and action-value checks.
This same tiny census was rerun for both panels; do not double count
its coverage.

Audit 249 pilot and 188 replication development candidate records,
1084 and 881 per-action labels respectively. Only use the replication
export. Independently enumerate every reachable nonterminal posterior
of all 48 replication confirmation roots under any informative query:
9572 distinct exact tasks. Remove two matching development tasks,
remove any pilot-root matches and internal duplicates. No additional
records are removed by the latter checks. Final verified_dev.jsonl:
186 unique development tasks, 875 exact per-action regret labels,
zero exact matches to confirmation reachable tasks or pilot root
tasks. Separate export verifier reconstructs this using the independent
tuple-posterior implementation. It does not test isomorphism overlap,
prior relatedness, or generalization of a trained model. No model
training, paid inference or GPU used.

Reproduce from scripts directory, Python 3.13.5, standard library only:

    python game_comp25.py --out /tmp/gc25/pilot
    python verify_game_comp25.py /tmp/gc25/pilot
    python replicate_game_comp25.py /tmp/gc25/pilot --out /tmp/gc25/replication
    python verify_game_comp25_export.py /tmp/gc25/pilot /tmp/gc25/replication

The replication script calls the label auditor before filtering its
verified_dev file. Its audit.json therefore records the pre-filter
hash (same as dev_candidates.jsonl); decontamination.json and
export_audit.json record the final export hash. Do not rerun the raw
label auditor alone and treat its overwritten unfiltered export as clean.
The streaming launcher was unavailable; ordinary local CPU execution
succeeded. Pilot and replication campaign generation took approximately
3.02 and 3.44 seconds respectively, excluding independent audits; timing
fields vary. Evidence receipt hashes:

- game_comp25.py aa0ff4bb0875b7dfd9e5f50aaeee13e5ab4a2188365f3432c61b7d7a730e9010
- verify_game_comp25.py ac305ee816abc06aba8fea7d8b219344b5ca4cbc29f6a51c109553187f3f2207
- replicate_game_comp25.py f4d3ac64be2e8b66da98238d8c7f52283f99a5a7e55403afb03cd0542f79c51a
- verify_game_comp25_export.py 48984bd7b818610a6001831be32bdd811ffcea542a247b29be989836ef9cae4a
- pilot receipt.json fe23e465f2298e5c4ffe6f935e2149c740d8f4ad10b663fb8c199f629267bd4a
- pilot audit.json 4bc8a139b1efd33aaa92d5a23ccd92ba5b7ef0666031f0b2ffb49cf0c5b940d9
- replication receipt.json 9bb236f0cee8b48f35cb855f0c6af1162ae64f8886ce4652ba9f13b98bc5f050
- replication audit.json e3784eefc7ce60d4e66c21e9e2fab0073b82036bbbe9a7eadfceb76b8ad21d74
- replication verified_dev.jsonl 216be6564c6256be5f9adfbd54b4cd95f78811807b24de1966a127fe61d5ad7b
- replication export_audit.json 80ac1a1996058e96a9b1101e91b072a35d458ec46fe8a69a11f630829adbbd3f

## GAME-COMP-26

Extend the exact reference to nonuniform completion distributions and
larger ambiguity sets. Sample realistic reduced quotient states from
fresh 64/128-state worlds after narrowing their remaining singleton
uncertainty to a frozen cap. Compare exact full-support information to
same-size sampled ensembles and limited-lookahead action scores on
identical posterior states, including deliberately selected greedy
counterexamples as a separate diagnostic stratum. Evaluate
computational cost and risk-sensitive regret separately. Freeze
isomorphism-aware groups before training a model from the exported
labels. No GAME-COMP-26 results are claimed.
