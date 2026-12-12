# GAME-COMP-29: Exact price-dependent metareasoning

Evidence: 24 new finite permutation tasks, 12 development and 12
confirmation roots; two positive priors per root; exact price-dependent
meta-policy frontiers and independent scalar Bellman and tree replay.
CPU only. No new learned model, LLM inference, GPU, or Lean proof.

## Mathematical contract

Let S be a nonempty compatible-world posterior, with fixed positive
integer weights w_h and mass M(S). A terminal posterior has a single
minimal observation-congruence label. At a nonterminal S, a deliberation
mode d deterministically selects an informative query a_d(S) and costs
c_d(S) >= 0 logical reasoning units. The response partitions S into
strictly smaller nonempty children S_y(d). Fix lambda >= 0 for the entire
episode. For a policy let Q and C be weighted sums of physical query count
and logical work over worlds. The exact minimum priced numerator obeys

    B_lambda(S) = 0                                      at a terminal S
    B_lambda(S) = min_d [M(S)*(1+lambda*c_d(S))
                         + sum_y B_lambda(S_y(d))]       otherwise.

Divide by M(S) for the expected cost. Induction on support cardinality
proves this recurrence; the query contributes one unit per world and the
child policies can be optimized independently. The mode cost and chosen
query must depend only on the posterior; a budget, cache, or other history
that changes them would have to be included in the state. Positive weights
preserve all compatible worlds for the terminal certificate.

The finite set of deterministic policy trees has integer cost pairs (Q,C).
Its value function is the pointwise minimum of affine lines Q+lambda*C.
It is continuous, nondecreasing, concave and piecewise affine. At a
breakpoint choose the lower-work policy (right-continuous slope), then
lexicographic mode index for tied pairs. Supported optimal work is
nonincreasing and query count nondecreasing as price rises. We compute
all supported segments for nonnegative prices; unsupported nondominated
pairs, which never win a linear scalarization, need not be represented.

An exact dynamic program constructs the envelope bottom up. For each mode,
merge the child breakpoint lists. On each resulting price interval, sum
the child lines and add (M, M*c_d). Every resulting line describes a
feasible full policy, even outside the interval used to generate it.
At every price one such line is optimal conditional on the mode. Taking
the lower envelope over all modes therefore recovers the exact value.
Discard repeated modes with the same chosen query and greater local work,
and dominated equal-slope lines. Sort by descending slope and use rational
line intersections to discard segments that cannot be optimal.

The independent verifier does not use the envelope algorithm. It solves
the scalar Bellman recurrence on tuple posterior sets at lambda=0 and at
the work-only limit (ties by queries), and recursively queries the
intersection of endpoint lines. If the optimum at the intersection
matches their common value, those endpoints are adjacent supported
segments; otherwise it discovers a strictly better feasible line and
recurses. This recovers the complete root envelope. It also verifies
mode costs, policy trees, and price-conditioned continuation-regret labels.

## Protocol

Generate random partial permutation tables and balanced binary observations
as in GAME-COMP-25. Strata (states, unknown entries per action) are
(5,[4,3]), (6,[4,3]), (7,[5,3]), four ambiguous roots per stratum per split.
The support sizes are 144, 144 and 720. Seeds start at 49000000 and
50000000 with 100000 spacing between strata. Of 39 proposals, reject 14
terminal cases and one duplicate orbit. All 24 root orbits are distinct
from one another and the archived GAME-COMP-27 main and GAME-COMP-28
manifests, under state/action relabeling and binary observation complement.
No full cross-campaign descendant decontamination is claimed.

Use the uniform and fixed lexicographic-anchor priors of GAME-COMP-26;
weights are inherited at posterior descendants. Six deterministic modes:
lex (first informative cell); response (response Gini, then label Gini);
gini (label Gini, then response Gini); terminal (maximum immediate
unanimity probability, then label and response Gini); gini2 (two-step
lookahead over the two highest Gini cells); pruned (exact terminal-tie
pruned two-step lookahead from GAME-COMP-28). Final tie-break is cell order.
Lookahead minimizes truncated query count then residual weighted label
impurity after a second greedy Gini query.

Logical work: lex costs one unit; each one-step score-all mode costs n,
the number of informative first queries. Two-step modes cost n plus the
number of first candidates evaluated in lookahead plus the number of
informative second actions scored in nonterminal children. If their
shortlist has one member, skip lookahead. These units intentionally count
candidate-scoring operations; they do not equate different score types
in FLOPs or CPU time. Availability, full support, label generation,
choice of mode, feature overhead, cache state and terminal checking are
provided or unpriced. The exact oracle computes all menus offline; its
selection overhead is not included in its own priced objective. The
result is optimal within the given mode menu and work contract, not
an implementable zero-cost meta-controller or a wall-time speedup.

Report six prices 0, 1/10000, 1/1000, 1/100, 1/10, 1. All prices share
the same complete-support posterior interface and exact termination.
Each fixed-mode baseline always uses the same deliberation mode, with
its action adapting to the posterior. Also compare an oracle selecting
the best fixed mode separately per root. The unrestricted query-only
Bellman reference allows every informative first action without pricing
its computation. Exact finite expectations are averaged equally across
roots. No population significance claim.

## Confirmation results (12 roots)

| Price | Uniform queries | Uniform work | Uniform priced cost | Anchor queries | Anchor work | Anchor priced cost |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.478704 | 8.345370 | 1.478704 | 1.419141 | 7.599240 | 1.419141 |
| .0001 | 1.478704 | 8.345370 | 1.479538 | 1.419141 | 7.599240 | 1.419901 |
| .001 | 1.478704 | 8.345370 | 1.487049 | 1.419141 | 7.599240 | 1.426740 |
| .01 | 1.484259 | 7.267593 | 1.556935 | 1.419141 | 7.599240 | 1.495133 |
| .1 | 1.737037 | 3.152315 | 2.052269 | 1.578414 | 4.675726 | 2.045987 |
| 1 | 1.950000 | 2.033333 | 3.983333 | 2.115638 | 2.260065 | 4.375703 |

| Price | Best fixed uniform | Per-root fixed oracle uniform | Best fixed anchor | Per-root fixed oracle anchor |
|---:|---:|---:|---:|---:|
| 0 | 1.478704 | 1.478704 | 1.419141 | 1.419141 |
| .001 | 1.488910 | 1.488910 | 1.428983 | 1.428983 |
| .01 | 1.580769 | 1.580769 | 1.517559 | 1.517559 |
| .1 | 2.193889 | 2.172824 | 2.403321 | 2.161063 |
| 1 | 3.988889 | 3.988889 | 4.393756 | 4.393756 |

At .1, adaptive improves over best fixed by 6.46% uniform and 14.87%
anchor, and over the stronger per-root fixed oracle by 5.55% and 5.32%.
These advantages follow from exact menu optimization, not learned transfer.
The unrestricted query optimum is 1.478704 uniform and 1.417619 anchor.
At zero price the restricted menu attains it on 12/12 and 11/12 roots.

| Fixed mode | Uniform queries / work | Anchor queries / work |
|---|---:|---:|
| lex | 1.994444 / 1.994444 | 2.196878 / 2.196878 |
| response | 1.533333 / 10.555556 | 1.684561 / 11.280488 |
| gini | 1.483333 / 10.238889 | 1.419141 / 9.841795 |
| terminal | 1.478704 / 10.206481 | 1.428436 / 9.879615 |
| gini2 | 1.483333 / 39.486111 | 1.428436 / 40.869777 |
| pruned | 1.478704 / 28.016667 | 1.428436 / 21.642436 |

All 48 root/prior frontiers have 2..7 supported segments (188 total,
140 positive breakpoints across cases); confirmation has 91 segments,
positive breakpoint range 1/194 to 9/7. At six evaluated prices across
all roots, the 2355 internal decision nodes choose lex 1557, response 572,
gini 222, terminal four, gini2 zero, pruned zero. These counts are tree
nodes, not probability-weighted executed episode frequencies. Deeper
lookahead modes are not selected on these panels at the tested prices.
The gains arise from switching cheap modes, not learned adaptive depth.

Example weighted root seed 50000005 (mass 1040), exact numerator lines:

| Price interval start | Q | C | Root mode |
|---:|---:|---:|---|
| 0 | 1364 | 8120 | gini |
| 493/2307 | 1857 | 5813 | lex |
| 2/9 | 1881 | 5705 | lex |
| 13/51 | 1959 | 5399 | lex |
| 151/569 | 2110 | 4830 | lex |
| 281/679 | 2672 | 3472 | lex |
| 13/19 | 2997 | 2997 | lex |

The root mode can stay fixed while the optimal continuation changes.
Thus a first-decision-only label is insufficient for metareasoning.

## Verification and development export

24 roots, 48 root/prior cases, 8064 compatible-table incidences (16128
counting both priors), 8716 primary envelope posterior states, 188
root frontier segments, 108454 independent scalar posterior/price
states and 232 chord intersections. Replay 288 complete adaptive policy
trees, 2355 internal decisions, 4734 unanimous terminal leaves and
96768 completion-policy paths. These are audited incidences, not
independent samples. Independently recompute fixed-mode and unrestricted
query optima and all retained label values. Check 10368 mode-label
values across 1728 price labels in 288 development candidate records.

Collect up to 12 nonterminal posterior states per development root/prior
from the six price-optimal trees using a fixed hash order. Filter against
every nonterminal posterior reachable under any informative query from
confirmation roots. Independent orbit audit traverses 7977 posterior
incidences and makes 660 exact canonical comparisons; remove 14 records
in seven forbidden orbits. Final export: 274 development records with
1644 price-conditioned decisions and 9864 exact mode-regret values.
Records can be related within roots and across prices; group by seed.
The supplied inherited integer weights follow lexicographic completion
order, and mass gives the normalization. The raw per-mode query/work/value
fields are weighted numerators, regret and optimal_value are expectations.
All labels include optimal costed continuations, not just local work and
query-only continuation regret. There is no fit or learned policy in
this campaign. No confirmation labels enter the export.

## Reproduction

Use the archive with Python 3.13.5, NumPy 2.3.5 and scikit-learn 1.8.0.
The earlier manifests are supplied as root-exclusion inputs. From the
extracted directory:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp29.py . --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp29.py . --workers 4

The generation command resumes existing receipts; for a clean rerun
retain the earlier manifest.json and test_manifest.json but remove
manifest29.json, receipt29.json and candidates29.json first. The receipts
and candidate file are separately atomically replaced per root; if an
interruption occurs between these writes, start a clean run rather than
trusting a mismatched checkpoint. No interruption occurred in this run.
Both scripts are committed with exact matching Git blob hashes.

SHA256:
- game_comp29.py b07ffff3810b068bd5ac47cc3c96e45bbfd807d3076dfded191339ecb4a2931f
- verify_game_comp29.py 8841d5da06cccb59124ec1e40b8c4c9fd24f605f6bbb1a47f3a81a730c500de8
- manifest29.json e50fb4bd4c01a098352adbda33e38020cba89a2c74de3859d7b8bdf9599b2b17
- receipt29.json 8dcd8276c986f269d797cf8c2d7112f5f071f042be1d3f6a49978a9bb1ab2e48
- candidates29.json 47596f17ddf15c2c7243ad0b11ef9609d3ecc204617a1289709e9d94d638aa6a
- verified_dev.jsonl d82c49c6f5c2fea8c66aa25595a458350dd67d28854e7e9d6b8bd42f256b2b4a
- audit29.json 7bbd44e70c23a501cd1d69b84c199dc9c9307b101a03dcf1cf913977f3594c48

## GAME-COMP-30

Fit a price-conditioned mode scorer to the exact costed regret labels.
Compare it with fixed modes, simple support/price thresholds and the
exact restricted oracle on fresh orbit-disjoint roots. Charge the
controller's own features and inference, ideally with a reproducible
measured or operation-count contract. Keep root-group weights and
transported priors intact. Include a diagnostic stratum in which
lookahead is uniquely valuable, otherwise the learned depth control
cannot be meaningfully tested. No GAME-COMP-30 result is claimed.
