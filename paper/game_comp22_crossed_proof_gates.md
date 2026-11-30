# GAME-COMP-22: crossed size/action gates and post-refutation acquisition

Evidence: 24 fresh worlds, 120 full discovery episodes, 36 matched
post-refutation continuation episodes, independent certificate audit.
CPU only; no learned-model fit, LLM inference, GPU, or Lean experiment.

## Protocol

Use the parameterized GAME-COMP-21 permutation oracle, affine proposal
repair, forward/inverse witnesses and 32-node bounded coarsening search.
Cross b in {6,7} with a in {4,5}, using six worlds per configuration:
quadratic, sparse, opaque, each at base ranks 2 and 5. Distinct seeds
72600..72623 are assigned in deterministic nested order. This design
varies width and action count separately, although worlds across cells
are independently generated rather than matched physical dynamics.
All actions are permutations. The observation table is given.
Keep the first closed but not certified checkpoint and the 25%, 50%,
75%, 87.5% acquisition-budget checkpoints when closed.

Let m be the candidate class count, U the unresolved unordered class
pairs after forward/inverse witnesses, and s_i the physical cardinality
of class i. Compare five policies:
- query: no positive-node proof attempts.
- absolute: attempt proof when 0<U<=32.
- density: attempt when U/binom(m,2)<=32/496 (and U>0).
- weighted: attempt when unresolved physical cross-block mass divided
  by total cross-block mass is <=32/496 (and U>0). Each pair i,j
  receives weight s_i*s_j.
- absolute_target: identical absolute gate, but use ordinary targeted
  acquisition after a proof refutation instead of selecting a random
  unknown cell that differs between the candidate and witness.

The density threshold is anchored to 32 unresolved pairs at 32 classes.
No tuning against test data. No gate gives a guaranteed bound on search
nodes or a certificate; the exact verifier supplies soundness. All arms
use the same initial seed, although adaptive random draw consumption
can diverge. Charge Q+.25*N, with Q physical transition acquisitions
and N popped proof-search nodes. CPU process time is separate.

For each root with a refutation, take the first available recorded
refutation in priority order absolute, density, weighted. Condition on
the identical transcript, checkpoint metadata and compatible completion.
Compare one witness-guided unknown transition versus one ordinary
targeted query, then continue with the same absolute scheduler.
Two matched continuation seeds per selected root. Replay the same
already-paid proof to reproduce the completion, but exclude its nodes
and common acquisition prefix from remaining-cost differences. Replay
CPU time includes this reconstruction. The refutation selection is
conditional on these policies encountering one, not a random sample
of all possible research states. These are two sampled continuation
advantages, not optimal action values.

## Results

| Arm | Total queries | Total proof nodes | Mean priced cost | Mean CPU seconds | Wins/ties/losses vs query |
|---|---:|---:|---:|---:|---|
| query | 8713 | 0 | 363.0417 | 1.908 | 0/24/0 |
| absolute | 8540 | 40 | 356.2500 | 1.642 | 2/20/2 |
| density | 8660 | 65 | 361.5104 | 2.555 | 2/15/7 |
| weighted | 8660 | 67 | 361.5313 | 2.708 | 2/14/8 |
| absolute_target | 8540 | 40 | 356.2500 | 2.463 | 2/20/2 |

| Physical states/actions | Query | Absolute | Density | Weighted |
|---|---:|---:|---:|---:|
| 64/4 | 201.1667 | 201.2917 | 201.3333 | 201.4167 |
| 64/5 | 269.1667 | 269.2917 | 269.5833 | 269.5833 |
| 128/4 | 433.3333 | 405.9167 | 406.1250 | 406.1250 |
| 128/5 | 548.5000 | 548.5000 | 569.0000 | 569.0000 |

The absolute gate saves 173 queries at the cost of 40 nodes: net 163
query equivalents (1.87% of query-only cost). Two beneficial roots
72613 and 72615 contribute 14.25 and 150.25 equivalents respectively;
two roots lose .75 each. Thus nearly the entire gain comes from one
root. Both normalized gates acquire 120 extra cells relative to the
absolute gate on seed 72621. Absolute and absolute_target have identical
per-root query and node totals, though trajectories may differ. The
CPU times are descriptive measurements from interrupted/resumed batches
under varying load; no controlled wall-time speedup is claimed.

Nine roots yield a matched refutation checkpoint. Across 18 matched
stream pairs, witness-first gains relative to target-first are:
72600 [0,1], 72603 [-2,2], 72605 [0,0], 72607 [0,0], 72611 [0,0],
72613 [12,-19], 72617 [0,0], 72621 [234.25,0], 72623 [0,0].
Sum +228.25, mean +12.6806 per pair, wins/ties/losses 4/12/2.
Excluding the largest stream gain, the remaining sum is -6.
The witness is a valid compatible refutation; selecting a cell that
distinguishes it from the proposed model has no general guaranteed
positive utility. These results do not establish a reliable advantage
from witness-guided acquisition or normalized scheduling.

## Audit and reproduction

156 terminal certificates passed (120 full episodes and 36 continuation
episodes); 68 unique terminal transcript/partition records. Independent
method counts 121 forward, 27 inverse, 8 coarsening; 874 independent
search invocations. 49,697 charged full/extension cells, 370 decision
events, 78 actual proof attempts, 36 matched first-query choices.
Independent reverse-product equivalence, feasible successor pairs,
and block-set coarsening verify terminal universal closure/minimality.
Reconstruct decision features, gates and bounded proof outcomes.
For paired continuations, verify the completion agrees with the known
partial permutation and admits a strictly coarser observation quotient,
and reconstruct the first query from its seed. Ordinary later query
choices are not all independently rerun. No training records exported.

Run from scripts directory, Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp22.py --out /tmp/gamecomp22 --batch 24 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp22.py /tmp/gamecomp22 --workers 4

The full batch can be split using --batch; the receipt is checkpointed
per completed root. For a partially completed receipt, repeatedly run
resume_game_comp22.py --out /tmp/gamecomp22 --batch 4, which checkpoints
individual arms and paired continuations. Do not mix stale branch
caches from different code versions. The streaming launcher was
unavailable, and large-root batches exceeded execution limits. The
resume helper completed the remaining roots. Timings vary on rerun.

SHA256:
- game_comp22.py 1b21e65d10d93e45b8432cc8f00a3763116ff285987fa5a3f275ec15e17877b8
- resume_game_comp22.py c4cada8fbb656eb3c018a25abc7d74e1dfd908f8e900803b63f4ab7d1a9c578e
- verify_game_comp22.py 42d9ff5545245722480e1a230e9aaa443b993775e3a7563c9925a5b992f403ce
- receipt.json 2635f9310fb4c3f3edbc7ec60e95f4880199ffd77e19b1739da359186e999fce
- audit.json 3f05a73d027127f0199edca589e43421b23ba1df2a03d1bf7f2d2ee192e6b802

## GAME-COMP-23

Concentrate on certificates of prospective experimental utility rather
than learned proof scheduling. At a refutation checkpoint, construct
multiple compatible completions and score each unobserved transition
by how many distinct quotient hypotheses it separates. Compare a
single witness, a completion ensemble, and ordinary targeted queries
at matched computational budgets. Use repeated continuation streams
and enough independent refutation roots to avoid domination by a
single exceptional trajectory. A finite ensemble supplies only
model-relative evidence; all terminal certificates remain exact.
