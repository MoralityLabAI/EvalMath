# GAME-COMP-21: parameterized worlds and residual proof scheduling

Evidence: 24 training worlds, 32 fresh confirmation worlds, 63 paired
training checkpoints, 126 audited training continuations, 192 complete
confirmation episodes, and 6130 exhaustive small-world decisions.
No LLM inference, GPU use or Lean proof.

## Interface and protocol

Generalize the indexed reset/transition oracle to b binary registers and a
permutation actions on N=2^b states, with a free observation table.
Acquire the zero and basis-vector entries for each action to propose an
affine table, then repair the proposal against the partial injections.
Refine this candidate to its minimum observation congruence. Certify
universal closure under the permutation promise, and check forced forward
and inverse distinguishing words whenever closure holds. A successful
certificate ends the episode. Otherwise targeted acquisition follows
GAME-COMP-12. The last permutation entry of each action is inferred free.

Unlike GAME-COMP-20, every arm in this experiment checks inverse witnesses
at every closed candidate, the prior remains affine (no quadratic refit),
and decision checkpoints are the first closed noncertified candidate and
25%, 50%, 75%, 87.5% of the complete acquisition budget a(N-1), when closed.
Thus the new structural control retains the threshold of 32 unresolved
pairs, but this is a new common protocol, not a direct rerun of the earlier
policy. All policies, including exhaustive completion, acquire the affine
fitting entries initially. Proof search cap is 32 nodes per checkpoint.

Generate scrambled binary worlds by conjugating relevant-register cycles,
XOR shears and nuisance updates by a random invertible linear coordinate
map. Quadratic precomposes an action with a two-control XOR shear; sparse
exchanges outputs at two disjoint pairs of unrestricted inputs; opaque
randomly relabels states; cluster exchanges outputs at four pairs in one
three-dimensional face. All actions remain permutations. True quotient
sizes may differ from the base observability rank.

Training: 24 distinct seeds 72300..72323, six registers, four actions,
base ranks 2,3,5 cycled, eight roots each for quadratic, sparse, opaque.
Confirmation: 16 roots each at (6 registers,4 actions) and (7 registers,
5 actions), seeds 72400..72415 and 72500..72515. Four roots per family
and size, base ranks 2,3,5,2. Cluster is excluded from this campaign's
training families (related clustered generators appeared in GAME-COMP-20).
The seven-register and five-action setting is absent from training.
The size and action count change together; their effects cannot be
isolated. These are fresh seeds from synthetic generators, not new domains.

## Resumable proof search

A state of search is the remaining iterator of permissible initial merge
pairs, DFS frontier, visited canonical coarsenings, propagation counters
and any terminal witness. Each popped tentative partition costs one node.
Use GAME-COMP-14 compulsory forward/inverse mergers and equal-size
branching. Reject forbidden merges and skip duplicate propagated partitions.
Each branch strictly reduces the number of blocks. Since traversal is
depth-first, a previously processed duplicate needs no new subtree
exploration. A compatible coarsening yields a refuting permutation
completion. Exhaustion of all seed pairs and frontiers yields a universal
minimality certificate, assuming the earlier closure criterion and
permutation promise. Cap exhaustion returns UNKNOWN. When the cap is
exactly reached, exhaustion of the remaining seed iterator may be detected
only on a later call; this is conservative.

Advancing the same search object to a larger cumulative node cap preserves
the frontier and visited states. A four-node probe followed by advance to
32 nodes therefore charges at most 32 nodes rather than 36. The small-world
census verifies split-budget and uninterrupted outcomes, counters and
refuting completions against explicit enumeration. It does not certify
runtime complexity or validate arbitrary malformed inputs.

## Learned scheduling

Collect 63 optional proof checkpoints from query trajectories in the 24
training worlds (20 have at least one checkpoint). At each checkpoint
compute 14 observable features: bit width, action count, physical states,
candidate classes, unresolved pair count/fraction, max/mean unresolved
degree, unresolved physical pair weight, singleton count, largest block,
unknown cells, observed affine contradictions, forced quotient edges.
Also obtain a four-node probe's five counters: nodes, compulsory mergers,
rejections, generated branches, frontier size. The probe resolves 50
refutations and one certificate; 12 cases in nine roots remain UNKNOWN.

For each checkpoint compare one query-first and one proof-first continuation
using the same random seed and subsequent structural policy. Fit two
32-tree ExtraTrees regressors, depth 4, minimum leaf 4, seed 72399, with
target C(query)-C(prove), C=charged queries+.25*nodes. The static model
uses all 63 cases and 14 features. The probe model uses the 12 UNKNOWN
cases and 19 features. These are sampled continuation differences, not
optimal action values. Related checkpoints are dependent; no formal
uncertainty guarantee or calibrated gate is claimed.

Compare finish, query, structural (proof if unresolved pairs<=32),
always (attempt at each eligible checkpoint), residual (static predicted
advantage positive), and probe. The latter buys up to four nodes at every
eligible checkpoint, uses any immediate terminal proof/refutation, and
otherwise continues if predicted full advantage plus already paid node
cost is positive. This implements a sunk-cost adjustment; it still uses
a noisy learned continuation estimate. All node costs including abandoned
probes are charged. One stream per confirmation root, matched across arms;
adaptive draw consumption can differ. No test fitting or tuning.

## Results

Mean query-equivalent cost, 16 roots per size:

| Arm | 64 states/4 actions | 128 states/5 actions | Overall |
|---|---:|---:|---:|
| finish | 252.0000 | 635.0000 | 443.5000 |
| query | 228.8750 | 561.0000 | 394.9375 |
| structural | 226.8906 | 561.0000 | 393.9453 |
| always | 233.4219 | 560.2813 | 396.8516 |
| residual | 227.9219 | 558.8750 | 393.3984 |
| probe | 233.5469 | 562.2031 | 397.8750 |

| Arm | Total queries | Total nodes | Mean process CPU seconds | Wins/ties/losses vs structural |
|---|---:|---:|---:|---|
| finish | 14192 | 0 | .005 | 2/6/24 |
| query | 12638 | 0 | 1.654 | 4/25/3 |
| structural | 12597 | 37 | 1.552 | 0/32/0 |
| always | 12615 | 337 | 1.573 | 5/6/21 |
| residual | 12563 | 103 | 1.512 | 3/25/4 |
| probe | 12695 | 148 | 1.520 | 3/6/23 |

Residual saves 34 queries and spends 66 additional nodes, net 17.5 query
equivalents (0.547 per root). One seven-bit sparse root, seed 72506,
accounts for 43.25 equivalents of gain, more than the net gain across
all roots. Six-bit transfer is negative; seven-bit gain is 34 priced
equivalents in total. In the seven-bit panel the untrained structural
gate never attempts a positive-node proof and coincides with querying.
The fixed cutoff appears size-sensitive. The learned probe is worse
than structural in both size strata. It has just 12 unresolved training
examples, and the practice of following early refutations can change
future acquisition paths. A cheap exact refutation need not make its
associated query a good research decision.

| Family | Structural | Residual | Probe |
|---|---:|---:|---:|
| quadratic | 413.3125 | 413.3438 | 413.9375 |
| sparse | 380.1250 | 377.9063 | 390.5938 |
| opaque | 443.3438 | 443.3125 | 445.0313 |
| cluster | 339.0000 | 339.0313 | 341.9375 |

Process CPU timing is descriptive, includes online policy and proof work,
excludes offline training, oracle generation and independent audit; runs
were executed in batches on a shared CPU. Exhaustive acquisition remains
far cheaper in CPU time. The combined query/node objective does not
charge all computation; it is a proxy for environments where external
queries are expensive. No significant or robust learned advantage is
established by this small panel.

## Verification and reproduction

318/318 terminal certificates independently passed (126 training branches
and 192 confirmation episodes), 209 unique root/transcript/partition
records, 89862 charged extension or full-episode cells, 679 reconstructed
decision events. Independent method counts: 272 forward, 32 inverse,
14 coarsening; 956 independent coarsening search nodes. Verify partial
injections, true equivalence via reverse product graph, universal closure
by feasible successor pairs, then minimality via independent forward/
inverse distinctions or block-set coarsening search. Refit the learner,
reconstruct each checkpoint feature and replay the actual bounded proof
search and policy choice. This does not independently replay every
targeted acquisition decision. The exhaustive four-state single-action
census passes all 6130 decisions: 2586 certified and 3544 refuted, with
matching resumed/uninterrupted search counters and refuting completions.

Export 63 development-only records with observed transcript, features,
probe counters, and sampled continuation costs. Probe features describe
information purchased by executing a probe; they must not be supplied
for a zero-probe decision. Test records remain excluded from training.

Run from scripts directory (Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0,
Linux fork multiprocessing):

    for i in 1 2 3 4; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp21.py --out /tmp/gamecomp21 --workers 4 --batch 8
    done
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp21.py /tmp/gamecomp21 --workers 4

The inherited oracle originally allocated a fixed 64-state table and
failed on the first seven-bit root. Correct the allocation to use the
actual table shape and rerun training and confirmation. The corrected
run hit execution timeouts; resume the saved training and completed
test records with the final batch/checkpoint CLI. Streaming execution
was unavailable. The final code also accounts for sunk probe cost.
All final receipts pass the final-source audit. Timing fields vary.

SHA256:
- game_comp21.py: 8b44aa888f51641e180b7c061f99a8ce0155dcf4147a4d68caf92edfd0ca34bb
- verify_game_comp21.py: 2c0381b6f26bd11e7196435d7d602d546ffc62c489a1414166dc6cae3a56837e
- train.json: 362729b70ec2e2fe7ed528879fd735c371a63e0e57cc4c2d497de68779d977ae
- test.json: a8582c5850dd983453163d0b2c34ae575b5be3ec6be2fc1f29cd8be864807465
- audit.json: 9264b8b87021866d1ab3f6c3c1e6c3d5fea95dbb2d02ec8202d9e78ad68b70af
- verified_dev.jsonl: 6178e1340bb6b5e7cdc62b5ad99f189387000967701b5155a0729164d2ed91a3

## GAME-COMP-22

Study size-normalized proof difficulty and query utility separately.
Predeclare unresolved-pair density and block-weight-normalized controls
rather than a fixed absolute cutoff; compare on matched widths and
action counts with a crossed design. Collect more than a dozen censored
probe states and retain paired costs for (1) no probe, (2) probe then
query, and (3) probe then resume, with multiple rollout streams. Treat
refutation as a certified fact, but optimize the downstream query chosen
from it independently. Compare proof-witness-guided acquisition with
targeted acquisition after identical refutations. Only a fresh held-out
campaign can establish whether the learned scheduler adds value.
