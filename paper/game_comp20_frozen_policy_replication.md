# GAME-COMP-20: frozen risk-sensitive replication and a structural proof gate

Evidence: 72 fresh finite permutation worlds, two matched random streams
per world, six complete discovery policies, 864 independently audited
terminal certificates. No GPU, LLM inference, or Lean formalization.

## Protocol

Reconstruct the frozen GAME-COMP-19 risk3 policy from its exact archived
training inputs and unchanged source; verify SHA256 before fitting. This
is deterministic refitting of the same 48-tree ExtraTrees multi-output
regressor on 115 cases from 26 base seed groups, not new training data.
The risk penalty remains 3, the proof-node price .25, and the proof-call
cap 32. No policy tuning or fitting on the replication panel.

72 distinct base seeds 72200..72271, nine worlds per family, ranks
2,3,5 balanced within each family. Six previously tested families:
quadratic, opaque, sparse8, cubic, two_cubic, mixed_degree. Two new
generator variants:
- two_quartic: precompose two randomly chosen actions with independent
  reversible four-control XOR shears.
- cluster_sparse: exchange outputs in four disjoint pairs of inputs
  within a randomly chosen three-dimensional face, in one action.
All actions remain permutations on the six-bit physical domain.
These new generators are still closely related to the existing
interface, not an independent domain or larger state size.

Each world uses two streams seed*1000+200+rep. Every arm starts from
scratch and uses the same stream per matched root/rep; draw consumption
can diverge with adaptive decisions. Six arms: finish, query,
conservative, always_prove, frozen risk3, structural.
The untrained structural arm retains the conservative policy, including
its free inverse-witness control, except at an optional proof state:
the current candidate is universally closed and conservative would
otherwise query. If the quotient has m classes and the fraction of
class pairs distinguished by forward/inverse forced words is f,
let U=round((1-f)*m*(m-1)/2). Attempt proof exactly when 0<U<=32.
This threshold is fixed before the replication. It is motivated by
the number of unresolved seed pairs in the propagated solver, but
U is NOT an upper bound on total DFS nodes, since each seed can branch.
Soundness comes from the existing exact solver and final certificate,
not the gate. All other scheduling, structural refitting, and
query choices follow GAME-COMP-17/19.

Primary endpoint is priced cost Q+.25*N, where Q is the number of
new physical transition entries acquired (last permutation entries
are inferred), N is coarsening DFS nodes. Measure CPU process time
separately, including online policy inference and verification.
The simulated oracle is inexpensive; measured CPU time is not
external-query latency. The two streams are averaged within each
root. Report stratified percentile bootstrap intervals from 10,000
resamples of nine roots per family, preserving stream grouping;
these are descriptive conditional-on-generator intervals, not a
distribution-free or preregistered inference guarantee.

## Results

| Arm | Total queries (144 episodes) | Total proof nodes | Mean priced cost | Mean process CPU seconds |
|---|---:|---:|---:|---:|
| finish | 36288 | 0 | 252.0000 | .00250 |
| query | 31464 | 0 | 218.5000 | .36672 |
| conservative | 31511 | 0 | 218.8264 | .36037 |
| always_prove | 30706 | 2530 | 217.6285 | .37380 |
| risk3 | 31057 | 599 | 216.7135 | .36143 |
| structural | 30802 | 212 | 214.2708 | .35417 |

Relative to conservative, risk3 saves 454 physical entries and
spends 599 nodes: 304.25 priced query equivalents, or 2.11285 per
episode (0.966%). The structural gate saves 709 entries and spends
212 nodes: 656 priced query equivalents, or 4.55556 per episode
(2.082%). The structural gate beats risk3 by 351.75 priced
equivalents over the panel (2.44271 per episode), using fewer
physical queries and proof nodes. It wins/ties/loses 22/40/10
roots against risk3 after averaging streams.

| Arm | Root wins/ties/losses vs conservative | Mean downside | Optional proof calls | Stratified bootstrap 95% gain interval |
|---|---|---:|---:|---|
| query | 12/45/15 | .375 | 0 | [-.194,.931] |
| always_prove | 26/2/44 | 5.783 | 322 | [-2.991,5.774] |
| risk3 | 15/45/12 | .953 | 53 | [-.273,5.273] |
| structural | 17/50/5 | .125 | 38 | [1.653,8.182] |

Downside is the mean positive part of root-average excess priced
cost relative to conservative; these are root-level counts, not
episode-level or checkpoint-level counts. The risk3 effect remains
positive on average and its interval spans zero. The structural
gate has the stronger empirical result; no universal superiority
claim follows. Bootstrap intervals condition on the eight chosen
synthetic families and do not correct for comparing multiple arms.

| Family | Conservative | Always prove | Risk3 | Structural |
|---|---:|---:|---:|---:|
| quadratic | 230.556 | 232.194 | 230.556 | 230.222 |
| opaque | 251.778 | 265.111 | 251.778 | 251.778 |
| sparse8 | 219.722 | 213.028 | 219.736 | 210.556 |
| cubic | 201.833 | 195.778 | 191.694 | 191.417 |
| two_cubic | 220.611 | 211.083 | 221.639 | 216.972 |
| mixed_degree | 183.778 | 188.722 | 184.667 | 183.250 |
| two_quartic | 214.167 | 218.889 | 210.500 | 213.361 |
| cluster_sparse | 228.167 | 216.222 | 223.139 | 216.611 |

Across the 18 new-family roots, mean costs are 221.167 for
conservative, 217.556 always_prove, 216.819 risk3 and 214.986
structural. Risk3 wins the two_quartic family; the structural
gate is stronger on clustered sparse exceptions. Across the
54 previously tested family types the structural mean is 214.032
versus 216.678 risk3 and 218.046 conservative.

Accounting sensitivity on the fixed recorded trajectories (not
a policy rerun at a new price):

| Node price | Query | Conservative | Always prove | Risk3 | Structural |
|---:|---:|---:|---:|---:|---:|
| 0 | 218.500 | 218.826 | 213.236 | 215.674 | 213.903 |
| .25 | 218.500 | 218.826 | 217.628 | 216.714 | 214.271 |
| 1 | 218.500 | 218.826 | 230.806 | 219.833 | 215.375 |
| 2 | 218.500 | 218.826 | 248.375 | 223.993 | 216.847 |
| 4 | 218.500 | 218.826 | 283.514 | 232.313 | 219.792 |

The structural gate overtakes always_prove at a price of
96/2318 = .041415 query equivalents/node on these trajectories.
It beats risk3 at any nonnegative node price here because both
its query and node totals are lower. At sufficiently high node
prices the no-DFS query policy wins. Exhaustive acquisition remains
the fastest measured CPU policy. The structural gate's 38.0972
fewer physical queries per episode versus finish would offset its
roughly .3517 extra CPU seconds at about 9.23 ms extra external
latency per query, under a simple additive model. This ignores
resource concurrency, policy fitting, independent audit costs
and any separately priced proof nodes. It is illustrative, not a
measured deployment speedup.

## Audit and reproduction

864/864 terminal certificates independently passed, including
416 distinct root/transcript/partition records. Counts: 764 forward,
46 inverse, 54 coarsening, 5646 independent coarsening invocations,
191828 charged physical cells and 2771 replayed decision events.
Reconstruct the partial injections, exact equivalence relations,
forced successor-class possibilities, and reverse-product witnesses.
Use independent block-set coarsening search for remaining
minimality cases. Refit the frozen policy, reconstruct every
recorded checkpoint feature and verify its selected action and
applicability; check recorded proof-node totals and caps. This
audits final certificate soundness and policy records, not every
intermediate query selection or every actual search node.
The manifest was written before the first root ran and each root
was checkpointed atomically. No confirmation records enter training.

Reproduce from scripts directory, with Python 3.13.5, NumPy 2.3.5,
scikit-learn 1.8.0, Linux fork multiprocessing:

    for i in 1 2 3 4 5 6; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp20.py /path/to/base_train18.json /path/to/fresh_train19.json --out /tmp/gamecomp20 --workers 4 --batch 12
    done
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp20.py /path/to/base_train18.json /path/to/fresh_train19.json /tmp/gamecomp20 --workers 4

Streaming execution was unavailable before the first launch;
ordinary resumable batches completed. Timing fields vary on rerun.
Source and evidence SHA256:
- game_comp20.py: 225220c05583f4224bcb1a1c814ad28a459d2333d7de8ac7ed5bad921837e896
- verify_game_comp20.py: 2575a7bd652dfe929b8393c8f8f7fc1100f1e8f697fadd6b1e0bc383a4307869
- manifest.json: 82795f78a06f5b59277a99a00124b7c24f50b5a1d217fd832e1aaa8a21f872d7
- receipt.json: d4c6f122cc9a02e2a5c360945327a3b773f3ad17d86e83f3274dc49ea1447cb8
- audit.json: f0c6bd120118771dc33698a2d1eb417d0efd8cd3b5b92eaae24405559474cf12

## GAME-COMP-21

Use the structural gate as the baseline, not the old conservative
policy. Train or design residual decisions only where that gate
cannot settle whether search is worthwhile. Include forced-merger
propagation counts, unresolved-pair multiplicities and a fixed
short proof probe as candidate difficulty features. Evaluate
whether residual learning adds value beyond symbolic features.
Increase register width and action count in a parameterized
oracle; freeze independent groups and use matched new-family
and size strata. Charge actual CPU separately and preserve exact
certification. The present result does not establish scaling
to larger state spaces. No new training records are exported
from this replication.
