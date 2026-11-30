# GAME-COMP-14: compute-aware repair and propagated minimality search

Evidence: finite mathematical argument, 180 CPU discovery episodes,
independent final-certificate checks, brute-force small-world decisions,
and an identical-input bounded-solver comparison. No Lean formalization
or learned policy.

## Propagating search theorem

Assume the trusted permutation promise, valid partial injections,
and an observation-respecting universally closed partition p. Let Q
be its forced partial quotient transition table, and assign each quotient
class its physical cardinality. Use known forward/inverse observations
to mark forbidden merges, as in GAME-COMP-13.

Every proper coarsening contains a pair of different p-classes that
are identified. Branch over all non-forbidden initial pairs.
For a tentative coarsening c, if two forced edges for the same
action have merged sources, their targets must merge. If they have
merged targets, their sources must merge, by the injectivity of the
induced block permutation. Repeat these compulsory mergers until
stable, rejecting any forbidden identification. Each compulsory
merger is necessary in every compatible extension of c.

If the resulting observed block map is consistent and injective but
an edge maps a block to a different-sized block, a compatible
coarsening extending c must enlarge the smaller block by merging it
with at least one other current block. Branch over all such mergers
that do not immediately contradict a forbidden pair. This covers
every possible compatible extension: the larger block cannot shrink,
so the smaller block cannot remain unchanged. The smaller block may
merge with the larger one if no distinction forbids it. Reapply the
compulsory-merger rules at each branch.

If every induced observed block edge joins equal-sized blocks, the
GAME-COMP-13 compatibility criterion constructs a full permutation
completion preserving the resulting coarsening. This is a witness
against universal minimality. Every observed physical transition
induces a forced quotient edge because p is universally closed.
Thus checking the forced quotient edges suffices for consistency,
injectivity and size compatibility of the known physical block
maps. Memoize failed canonical coarsenings. All branches reduce
the number of blocks, so uncapped search terminates and is complete.
An exhausted node cap returns UNKNOWN and cannot prove minimality.

This improves the search procedure, not the worst-case claim:
coarsening search remains combinatorial. A node is a recursive
search invocation, including calls discarded by propagation or
memoization. Its cost is not constant across the two algorithms.

## Protocol

Run from the repository root with NumPy 2.3.5:

    OPENBLAS_NUM_THREADS=1 python scripts/game_comp14.py --out /tmp/gamecomp14/receipt.json --reps 2 --workers 3
    OPENBLAS_NUM_THREADS=1 python scripts/verify_game_comp14.py /tmp/gamecomp14/receipt.json --out /tmp/gamecomp14/audit.json --export /tmp/gamecomp14/verified_dev.jsonl

Fresh GAME-COMP-11 family seeds 71420, 71421, 71430, 71431,
71450, 71451. Each base rank has a development seed (j=0) and a
confirmation seed (j=1), each with six related variants. There are
18 worlds per split; variants with a shared seed are dependent.
No policy fitted on development data; splits support a diagnostic
comparison of generalization. Five policies run on every world:

- fallback: unchanged GAME-COMP-12 targeted two-degree fallback.
- affine: degree-one fit and sparse repair, forward certificate.
- quadratic: degree-two fit and sparse repair, forward certificate.
- adaptive: start affine; after any observed affine discrepancy
  on a weight-at-most-two input, acquire the remaining quadratic
  fitting entries, then repair. Forward certificate.
- adaptive_bounded: same structural rule; check forward and inverse
  distinctions and propagated minimality, with 32 nodes per call and
  256 nodes total per episode. If refuted, query a still-unobserved
  difference between the current repaired table and the compatible
  coarsening witness. If unknown, use the existing targeted query.

All policies infer the last entry of each permutation for free.
Each charged query acquires one new input/output cell. All use
the observation table and the trusted permutation assumption.
The structural selection rule is a heuristic that exploits the
synthetic families: sparse exceptions were explicitly generated
outside the quadratic fitting set. Its success would not establish
reliable structural selection on arbitrary worlds. The exact
certificate itself is independent of the structural prior.

## Results

All 180/180 runs return the independently certified true minimal
quotient. Across both splits:

| Policy | Total queries | Mean queries | Search nodes | Sum of run wall seconds |
|---|---:|---:|---:|---:|
| fallback | 8600 | 238.889 | 0 | 3.06 |
| affine | 8067 | 224.083 | 0 | 7.63 |
| quadratic | 8262 | 229.500 | 0 | 5.96 |
| adaptive | 8084 | 224.556 | 0 | 6.87 |
| adaptive_bounded | 8042 | 223.389 | 4519 | 11.30 |

Wall seconds are descriptive local measurements from concurrent
processes and include repair and verification. No isolated latency
or total resource speedup is claimed. A zero node count means no
coarsening DFS; all other verification computation still occurs.

| Policy | Dev queries (total / mean) | Confirm queries (total / mean) |
|---|---:|---:|
| fallback | 4304 / 239.111 | 4296 / 238.667 |
| affine | 3988 / 221.556 | 4079 / 226.611 |
| quadratic | 4076 / 226.444 | 4186 / 232.556 |
| adaptive | 3988 / 221.556 | 4096 / 227.556 |
| adaptive_bounded | 3894 / 216.333 | 4148 / 230.444 |

Bounded uses 2732 nodes on dev and 1787 on confirmation. Its mean
query count improves on dev but loses to affine and adaptive on
confirmation, even with free proof nodes. At price lambda per DFS
node, the dev crossover versus affine is 94/2732, about 0.0344
query equivalents/node; confirmation has no positive crossover.
This cost proxy charges only DFS nodes and environmental queries,
not all CPU work. No optimal metareasoning policy is established.

| Family | Fallback | Affine | Quadratic | Adaptive | Bounded |
|---|---:|---:|---:|---:|---:|
| linear | 222.00 | 222.00 | 228.00 | 222.00 | 222.00 |
| affine | 222.00 | 222.00 | 228.00 | 222.00 | 222.00 |
| quadratic | 234.00 | 234.17 | 233.67 | 236.67 | 229.67 |
| opaque | 252.00 | 251.50 | 251.83 | 251.83 | 251.83 |
| sparse2 | 251.33 | 215.50 | 224.17 | 215.50 | 215.67 |
| sparse8 | 252.00 | 199.33 | 211.33 | 199.33 | 199.17 |

The bounded policy makes 2165 certificate calls and returns UNKNOWN
1207 times; 15/36 episodes exhaust the total DFS budget. Nine final
certificates use inverse distinctions and two use propagated search.
Adaptive degree escalation occurs in 11/36 episodes for both adaptive
variants. These combined-policy comparisons do not isolate the effect
of inverse witnesses, search, and query-selection changes.

## Identical-input solver comparison

For every bounded episode, examine fixed transcript prefixes at
64,96,128,160,192,224 and final charged queries (deduplicated).
Use the repaired affine prior for the partition, regardless of the
policy's current degree. Keep only universally closed partitions.
Compare old and new solvers with the same 256-node cap. This is a
fixed-checkpoint diagnostic on those particular trajectories, not an
independent sample of all possible partial tables.

112 matched inputs: 56 per split. The old solver visits 15788
nodes; the new one visits 4882 (69.08% fewer). On confirmation
the counts are 8382 versus 2100 (74.95% fewer). Results agree
whenever both decide. 29 old UNKNOWN become REFUTED, 10 become
CERTIFIED, 15 remain UNKNOWN; one old REFUTED becomes UNKNOWN.
37 inputs are certified by both and 20 refuted by both. Equal caps
do not equate per-node cost, so report search invocations rather
than a wall-clock speedup.

## Independent audit and export

The previous independent final-certificate verifier checks all
180 final certificates (169 forward, 9 inverse, 2 coarsening),
41055 charged cells, and 6809 independent final coarsening
nodes. The complete single-action four-state brute-force census
agrees on all 6130 universal minimality decisions and 3135
compatibility checks. A separate deterministic sample of 300
two-action four-state partial tables enumerates all compatible
permutations and observation-respecting universally closed
partitions: 5860 decisions, 4014 certified and 1846 refuted, all
agreeing with the new solver. The sampled two-action test is
not an exhaustive enumeration of all two-action transcripts.

The decision audit checks 139 explicit compatible closure
counterexamples and recorded query responses, and 11 structural
escalations. The dev-only export contains 94 records: 71
closure-query records, 5 escalation records and 18 final
quotient certificates. Each has a root grouping identifier,
partial table, observations, task and checked target. No
confirmation-root records enter this file. Closure witnesses
refute universal closure at the time of the transcript, not
necessarily closure in the hidden actual world. The selected
queries and structural escalations are heuristic demonstrations,
not certified optimal choices. Responses are post-query outcomes;
a learner deciding a query must receive only the task, not the
target. Final certificate records have independently checked
minimality but do not encode a complete proof transcript.

The original streaming launcher was unsupported; ordinary CPU
batch execution succeeded. An export formatting error
(list versus ndarray) was corrected before the final audit.

SHA256:
- game_comp14.py ec3cc41aeed484887c869cb003ca8f7f35fabd79b1564226ac9e55fa38c7df3d
- verify_game_comp14.py 406e0b0b49761891b39b2e3307239b99afa82d22b3ebb000ae536db75566cfcb
- receipt.json a0c080d17c1782a28dcd64ffff9c969e1fa4f2f0bce834e7a55771e1087827f0
- audit.json feb0c659dd18cf81001fdf89322b2416f7e7850964bfdd8252046d3ce0b1e2a3
- verified_dev.jsonl b6463103bf52469656bd985f889642ce8de033e6ad9fbb5c989461071d005b7c

The receipt contains non-deterministic elapsed times. Compare replay
counts and decisions rather than expecting the same receipt hash
on a fresh run. CPU only, no paid inference.

## GAME-COMP-15

The held-out negative result motivates an explicit metareasoning
benchmark. Freeze new families, sample intermediate transcripts,
and branch from identical states into one-step query acquisition,
affine/quadratic fitting, and bounded certification. Measure
realized downstream certificate cost with matched random streams.
Use full continuation rollouts to supply retrospective action regret
and compare against simple cost-aware rules, without labeling the
lowest observed single rollout an optimal decision. Include proof
nodes and measured CPU time as separate resources. Train a small
decision policy on development roots only and evaluate prospective
query/compute tradeoffs on fresh roots. This remains proposed work.
