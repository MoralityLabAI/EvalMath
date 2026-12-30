# GAME-COMP-13: sparse-exception repair and exact universal minimality

Evidence: elementary finite proofs, 36 fresh finite worlds, 108 discovery
episodes, independent final-certificate audit, exhaustive four-state census.
No model training, Lean kernel proof or transformer inference.

## A complete compatibility criterion

Let S be a finite indexed state set; each action is promised to be a
permutation, and the transcript for each action a partial injection.
For any partition C of S, there exists a compatible permutation completion
preserving C iff each observed edge x -> y induces a partial block map
C(x) -> C(y) satisfying three conditions: equal source/target block sizes,
functional consistency, and injectivity. Check this independently for each
action.

Necessity: a finite permutation preserving a partition induces a surjective
and hence bijective map of blocks. Each source block maps onto its target,
so their sizes agree. Sufficiency: for every size, the partial block
bijection can be completed arbitrarily between the unused source and target
blocks of that size; their numbers are equal. Within each matched pair of
blocks the observed state edges are a partial injection between sets of
equal cardinality, hence extend to a bijection. The independent action
completions give the required full world. The algorithm constructs this
witness explicitly.

Suppose p is observation-respecting and universally closed as in
GAME-COMP-12. It is universally minimal iff no proper observation-respecting
coarsening of p admits a compatible permutation completion. If such a
completion exists, the coarsening is an observation congruence and p is
not minimal there. Conversely, any completion whose minimal observation
congruence differs from p gives just such a proper coarsening.

Known forced inverse quotient edges provide sound additional distinctions.
For a permutation of m quotient classes its inverse equals its positive
power with exponent m!-1 (identity at exponent zero is the empty word).
Consequently a word using inverses can be translated into a common finite
forward word valid for every compatible completion. Distinct observations
along the inverse-augmented forced table exclude a merge in any compatible
coarsening. Search all set partitions of the quotient classes avoiding
these forbidden pairs, then test the block-size compatibility criterion on
each proper coarsening. Exhaustion proves universal minimality; a feasible
coarsening refutes it, with an explicit completion. This search is
complete without a node cap and can have Bell-number complexity. The
implementation returns UNKNOWN at a finite cap, never a certificate.
The input contract assumes dense partition labels, nonempty state sets,
valid partial injections and known observations; it is not an untrusted
input parser.

Example: four singleton states, one action with partial row [0,-1,3,-1],
and observations [0,1,0,1]. There are exactly two compatible permutations,
[0,1,3,2] and [0,2,3,1]. Both have four distinguishable states. Yet
the forced-word criterion is incomplete, even with forced inverse edges.
The coarsening search certifies minimality. This is a strict improvement
over a single forced-table word criterion.

## Sparse repair policy

Fit one affine candidate using 28 charged queries, as in GAME-COMP-11.
As new physical observations arrive, replace contradicted predictions and
complete each partial permutation by retaining all still-available
candidate target values wherever possible. If multiple unqueried inputs
predict the same available target, keep the first; match remaining inputs
to unused targets in sorted order. This maximizes the number of retained
prior cells: at most one predicted edge per free target can be retained,
and choices for distinct target values involve distinct sources. It is
not a guarantee of minimum error against hidden truth.

Refine this compatible candidate to its observation partition after each
query. The partition may split or merge as repair changes the prediction;
the algorithm is not monotone partition refinement. Apply GAME-COMP-12
universal closure and its targeted query rule. Compare two certificate
variants: original forward-only forced distinction, or forward/inverse
distinction plus complete coarsening search with a 1500-node per-call cap.
When coarsening search refutes minimality, query an unresolved cell
where the refuting completion and repaired candidate disagree. An UNKNOWN
result requests an additional unresolved transition using the original
target rule. Every query reveals a new physical entry and the last
entry of an action is inferred for free. When the table is fully known,
ordinary refinement and forward witnesses give a certificate, so the
bounded-search policy terminates.

## Matched finite experiment

Use the GAME-COMP-11 six-register, four-permutation world family:
linear, affine, quadratic, opaque relabeling, two-cell sparse exceptions,
eight-cell sparse exceptions. Fresh seeds 71320, 71321, 71330, 71331,
71350, 71351; 36 worlds (six per family). The rank is the base rank;
altered worlds can have different minimal quotient sizes. Compare
the GAME-COMP-12 target policy (affine then quadratic then exhaustive
fallback), repair with forward-only certificate, and repair with stronger
certificate. Each uses the same root and deterministic stream seed+123,
but its adaptive decisions can consume random draws differently.
The policies receive only the indexed transition/observation oracle and
the permutation promise; full truth is used for scoring. All 108 episodes
terminate with the correct partition. No learned policy or independent
world-generalization experiment. Query count is the primary cost; the
exact-search node count is reported separately rather than treated as free
in a computational cost claim. No measured isolated latency comparison.

| Family | Fallback total / mean | Repair forward total / mean | Repair exact total / mean |
|---|---:|---:|---:|
| linear | 1328 / 221.333 | 1328 / 221.333 | 1328 / 221.333 |
| affine | 1328 / 221.333 | 1328 / 221.333 | 1328 / 221.333 |
| quadratic | 1364 / 227.333 | 1435 / 239.167 | 1431 / 238.500 |
| opaque | 1512 / 252.000 | 1510 / 251.667 | 1502 / 250.333 |
| sparse2 | 1452 / 242.000 | 1185 / 197.500 | 1173 / 195.500 |
| sparse8 | 1512 / 252.000 | 1158 / 193.000 | 1164 / 194.000 |
| all | 8496 / 236.000 | 7944 / 220.667 | 7926 / 220.167 |

Repair-forward saves 552 queries versus fallback; repair-exact saves 570.
Repair-forward wins/ties/loses 14/18/4 matched roots versus fallback;
repair-exact 17/15/4. Repair-exact wins/ties/loses 14/18/4 versus
repair-forward. The repair-exact policy's mean saving relative to fallback
is 15.833 queries (6.71%); sparse8 savings are 58 queries (23.02%).
Repair degrades on quadratic worlds; the original policy explicitly
escalates to a degree-two hypothesis, whereas repair retains an affine
prior. The comparison is between policy packages, not a matched
ablation of repair alone. A hybrid that preserves repairs while selecting
the appropriate structural class is a next target.

Repair-forward ends all 36 roots with forward certificates. Repair-exact
ends with 25 forward, 3 inverse, 8 coarsening certificates. It makes
1487 capped UNKNOWN calls and 830 refuted coarsening calls; total
2,310,859 search nodes. Relative to repair-forward it saves just 18
queries on aggregate. The exact search can be a poor compute trade
even when its certificate is stronger. Do not claim faster total
execution from fewer environment calls.

## Independent audit and tiny census

The independent verifier reconstructs each final partial injection from its
charged trace, checks the true partition via a product-graph fixed point,
derives forced quotient transitions by feasible distinct output pairs,
and audits forward and inverse distinctions. If neither suffices it
independently enumerates permissible coarsenings and checks partial block
maps via sets of edges and block-size counts. Final totals: 36 roots,
108 certificates, 24,366 charged queries, 97 forward, 3 inverse,
8 coarsening, 1846 independent final coarsening-search nodes.
It checks final certificate validity, not every intermediate search
result or adaptive query-policy decision.

For the four-state one-action census, enumerate all 24 permutations,
209 distinct partial permutations, and 15 partitions. Test the
compatibility criterion against explicit compatible completion lists
(3135 cases). For universally closed partitions, enumerate every binary
observation assignment constant on the partition and compare universal
minimality to brute-force complete permutation truth. All 6130 decisions
agree: 2250 forward certified, 336 additional coarsening certified,
3544 refuted with compatible coarsening witnesses. Every refuting
witness is checked against the explicit finite completion list.
The tiny census does not cover arbitrary multi-action sizes; the
mathematical proof handles independent permutation actions generally.

An initial large-world auditor attempted to materialize every remaining
permutation completion. It consumed excessive memory and was stopped.
The final independent auditor uses coarsening search for larger worlds
and retains brute-force enumeration on tiny worlds. All final audits passed.

## Reproduction

From repo root (NumPy required):

    mkdir -p /tmp/gamecomp13
    OPENBLAS_NUM_THREADS=1 python scripts/game_comp13.py --reps 2 --out /tmp/gamecomp13/receipt.json
    python scripts/verify_game_comp13.py /tmp/gamecomp13/receipt.json

SHA256:
- game_comp13.py 4f4e980df1bd1c1847120d5366ae5845d7e4c3d19b713afcb99f29bda44b0d47
- verify_game_comp13.py ecd0a5ec5ef390680fbe4d06e93ee00af959fae4491220b7f2a8418c5688cf25
- receipt.json 6466351f00bb143e1d66d4b97d178a6553b39ba759c9a526b6d3ac7e47fc0817
- audit.json f138fa95eefe36c04f292733dfa43b3c4d11adfc3f2eb8190769ce28e6778451

CPU only. No paid inference.

## GAME-COMP-14: compute-aware structural repair

Compare an affine-repair expert, a quadratic-repair expert and the original
fallback under a unified query/verification budget. Use cheap inverse
witnesses first, run bounded coarsening search only when its expected
query savings justify its compute, and treat UNKNOWN as a request for
more evidence. Derive a sound branch-and-bound search propagating required
block mergers and equal-size constraints before reaching complete
coarsenings. Freeze fresh seeds and evaluate charged queries, verification
nodes and wall time separately. Export explicit compatible refutations,
partial injections, proposed partitions and final checked certificates
for DataGoblin's research-decision training. Avoid exporting unverified
proposals as proven abstractions.
