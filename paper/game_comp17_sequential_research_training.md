# GAME-COMP-17: sequential research decisions with a frozen replication

Evidence: 18 development worlds, 444 matched first-decision rollouts,
18 initial confirmation worlds and 36 additional replication worlds,
768 independently checked terminal quotient certificates. No LLM,
transformer, GPU or Lean experiment.

## Protocol

The interface remains the indexed finite permutation oracle with free
observations, six public binary registers and four actions. Candidate
partitions use repaired degree-one or degree-two ANF priors. All
terminal certificates must be universally closed and minimal given
the partial table and permutation promise. Last missing entries of
an action are inferred without charge.

Development uses base ranks 2,3,5, seed 71700+10*rank, and six variants:
linear, quadratic, opaque, sparse8, cubic, random_sparse. Cubic and
random_sparse are the GAME-COMP-16 generators. At fixed budgets
64,128,192 and the first closed but not forward-certified candidate
for each degree, allow query, quadratic refit (only from degree one),
prove (only when closed), or finish. Checkpoint deduplication uses
charged count and degree, and the first-closed marker is per degree.
After refitting, the policy may continue to make decisions.
Proof calls have a fixed cap of 32 DFS nodes. A proof refutation
prompts a query where the refuting completion and current proposal
differ; UNKNOWN prompts further targeted acquisition. Always try
the sound forward-only certificate before choosing another action.

Collect checkpoints from three behavior policies: targeted query,
early quadratic, and proof whenever closed. Deduplicate exact
(prefix, degree, seen checkpoints, first-closed markers). From each
checkpoint roll out every applicable first action, using the same
root/checkpoint continuation seed and fixed subsequent conservative
policy. The conservative rule chooses prove when forced inverse
distinctions already separate every pair, otherwise switches to
quadratic only when a low-weight contradiction exists and at most 24
quadratic fitting entries are missing; otherwise query.

The menu labels are sampled costs of a specified multi-decision
continuation, with one stream per action. They are not optimal
action values or noise-free conditional expectations. The policies
can consume random draws differently. There are 134 checkpoints
(89 affine, 45 quadratic); 65 from query behavior, 45 early
quadratic and 24 proof-if-closed. There are 444 branches (134
query, 134 finish, 89 quadratic, 87 prove), 834 recorded decision
events, and 213 branches with multiple decisions.

Fit three ExtraTrees regressors, one per non-finish action, using
16 transcript-derived features (the GAME-COMP-15 features plus
degree). No hidden state, family, rank or root ID enters the model.
Targets are 252 minus final charged query count and remaining DFS
nodes. Each forest has 24 trees, depth 5, minimum leaf 4, fixed seed
71799. At inference choose the action minimizing predicted cost
with price 0.25 query equivalents per proof node, clipping savings
to [0,252-prefix] and predicted nodes to [0,160]. For the gated
variant, fall back to the conservative rule unless the predicted
improvement exceeds both 0.5 query equivalents and the selected
action's tree-level cost standard deviation. The ensemble spread
is a heuristic, not a calibrated confidence interval. The predictor
does not include checkpoint-history metadata, even though that
metadata affects which later checkpoints are active. We fit value
estimates under a conservative continuation, then repeat their use;
there is no on-policy update or optimal sequential-control claim.

Initial confirmation: base seeds 71722,71732,71752 and six families
quadratic, opaque, sparse8, cubic, quartic, mixed_sparse. Quartic
precomposes one action with a reversible four-control XOR shear;
mixed_sparse transposes two pairs of outputs in each of two actions,
without excluding fitting points. Both are held-out generator types.
After observing the initial pilot, run a larger fixed replication
with the same architecture, data, fit seed, thresholds and policy
definitions, no confirmation fitting or tuning, on base seeds
71723,71724,71733,71734,71753,71754. This replication was chosen
after the pilot, not an externally preregistered study. It includes
36 worlds, of which 12 use new generator types. Variants of one
base seed are dependent. Three development seed groups, three
pilot groups and six replication groups; all disjoint.

Compare exhaustive finish, query, conservative, proof-if-closed,
learned and gated policies, running complete episodes from scratch.
All arms fit the affine prior at initialization, including finish
(which then fills the table); its total remains 252. Proof-if-closed
uses the conservative rule if proof is not applicable. All arms
receive the same per-root pseudorandom seed, but differ in adaptive
draw consumption. CPU time is process time per run including policy
inference and online verification, excluding offline training,
generator construction and independent audit.

## Results

Mean cost = queries + .25 DFS nodes. 18 pilot and 36 replication
worlds, six policies per world, 324 terminal confirmation episodes.

| Policy | Pilot mean cost | Replication mean queries | Replication mean nodes | Replication mean cost | Replication mean CPU seconds |
|---|---:|---:|---:|---:|---:|
| finish | 252.000 | 252.000 | 0 | 252.000 | .0022 |
| query | 213.222 | 224.167 | 0 | 224.167 | .3501 |
| conservative | 212.389 | 224.917 | 0 | 224.917 | .3428 |
| proof_if_closed | 211.306 | 221.722 | 18.833 | 226.431 | .3305 |
| learned | 212.472 | 219.722 | 9.556 | 222.111 | .2980 |
| gated | 211.958 | 224.028 | 1.222 | 224.333 | .3325 |

Replication query totals 8070 query, 7910 learned, 8065 gated,
7982 proof-if-closed; proof-node totals 0,344,44,678 respectively.
The learner saves 160 queries and spends 344 nodes relative to
query: net saving 74 query equivalents (2.056 per root, 0.917%).
At this price it wins/ties/loses 13/5/18 against query and 16/3/17
against conservative; the result is concentrated in larger wins.
Paired learned minus query savings (query minus learner cost)
summed by six independent base seeds: 21.75,82.5,-7.75,-41.25,42,
-23.25. Three groups improve and three degrade. No independent-case
significance claim. The gated policy wins the initial pilot but
loses most of the gain in replication. Across both panels, mean
costs: query 220.519, conservative 220.741, proof-if-closed 221.389,
learned 218.898, gated 220.208.

| Replication family | Query | Conservative | Proof if closed | Learned | Gated |
|---|---:|---:|---:|---:|---:|
| cubic | 232.000 | 232.000 | 236.542 | 230.083 | 232.042 |
| mixed_sparse | 219.333 | 224.667 | 210.625 | 209.917 | 219.667 |
| opaque | 251.833 | 252.000 | 259.750 | 253.667 | 252.000 |
| quadratic | 228.167 | 227.667 | 227.125 | 225.958 | 227.708 |
| quartic | 216.667 | 216.667 | 218.083 | 218.583 | 216.875 |
| sparse8 | 197.000 | 196.500 | 206.458 | 194.458 | 197.708 |

Familiar family subset (24): learned 226.042 vs query 227.250.
Novel-family subset (12): learned 214.250 vs query 218.000,
proof-if-closed 214.354. The novel improvement is driven by
mixed_sparse, not quartic. Replication learned policy makes 134
decisions (69 query,18 quadratic,47 prove); gated 144 decisions
(123 query,12 quadratic,9 prove). CPU times are descriptive
local measurements, not isolated latency measurements. Complete
enumeration is much cheaper in CPU time in this inexpensive
simulated environment; the query/node objective does not charge
all computation. These results motivate controlled external-query
costs, not a general speedup.

## Independent audit and export

768/768 terminal certificates passed: 444 development branch
rollouts plus 324 confirmation runs. 586 unique terminal
transcript/partition combinations. The independent certificate
checker reconstructs partial injections, checks exact truth using
reverse-product reachability, tests feasible successor pairs for
universal closure, and checks forward/inverse distinctions or
independent block-set coarsening search. Counts across all episodes:
705 forward,35 inverse,28 coarsening; 3772 independent search
invocations. 118748 charged extension cells (development branches
exclude common prefixes, confirmation includes full episodes).
1870 decision records reconstructed; the verifier refits the same
forest and reuses the feature/policy implementation to check choices
and applicability. It does not independently rerun each query
selection or proof-search node. Training behavior collection
episodes are not counted among terminal audited branch rollouts.

Export 134 development-only JSONL records with observations,
known transitions, degree, features, applicable actions and
checkpoint metadata in task; sampled remaining query/node counts
and terminal method in target. No gold table, family or confirmation
data in task. Root identifiers are grouping metadata. Verify
terminal certificates before emitting records; no optimal-action
label. Neither confirmation panel enters fit or export.

Reproduce from repository root (Python 3.13, NumPy 2.3.5,
scikit-learn 1.8.0; Linux fork multiprocessing):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp17.py --out /tmp/gamecomp17 --workers 4 --seeds 1
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/replicate_game_comp17.py --directory /tmp/gamecomp17 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/verify_game_comp17.py /tmp/gamecomp17

Source SHA256:
- game_comp17.py 5a493d1f6f95053c0685074838b3c1e304710800fd8c5f48b8af253cd570ed9b
- replicate_game_comp17.py cac3ed822b98543fc5d4cec57162db41c8d48f97c8c931ba9c2c99b1f879f5c6
- verify_game_comp17.py 7956551cff94cb07b49976e0b1f5e470543f6f32a3f77a8a7cdc5b507d7db620

Archived evidence SHA256:
- dev.json 07f3961d213889002504b040c89aa205e6fcd04a49d344aaa1fd8949a60e172e
- confirm.json cacc144cc1dafa6dda629a03a126a520a769fb45a04b5b5a919055bfc25294ca
- replication.json 7e6f7b78ab7065c1936a30a3cdff8d23a8e1741bb10548a98b75fdf4fac7ce68
- verified_dev.jsonl e4c6903a30f280531dbb8d685fa4f100d5cce72d326122ba375731277aed1103
- audit.json 0f18eef744ad44128a47349b31a1571ece62dc5f5500b33ce289db10f03c2450

The streaming launcher failed before execution; ordinary CPU batch
runs completed. No saved model checkpoint; deterministic refitting
reconstructs the policy, and timing fields vary across reruns.
Zero paid inference and GPU.

## GAME-COMP-18

The next step is to estimate uncertainty in paired action advantages,
rather than the selected action's standalone tree variance. Collect
several matched continuation seeds per action, group all training and
calibration by base world seed, and estimate conservative improvement
bounds using a separate calibration split. Include the option to buy
additional rollout evidence at a charged cost. Compare the gate
against ungated learned and fixed policies on fresh family and size
splits, with explicit experimental-query price and measured process
CPU cost. Require uncertainty calibration diagnostics and full
certificate audits. This is a prospective experiment, not a result.
