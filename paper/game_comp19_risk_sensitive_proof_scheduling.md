# GAME-COMP-19: Risk-sensitive proof scheduling

Evidence: 41 new paired decision records, 246 training continuations,
36 fresh confirmation worlds and 252 complete test episodes. All 498
terminal certificates independently audited. CPU only; no LLM, GPU,
or Lean experiment.

## Decision problem

Restrict the learned decision to proof versus targeted querying when
the candidate is universally closed and the GAME-COMP-17 conservative
policy would otherwise query. Preserve the conservative policy at all
other states, including its zero-search-node inverse-witness control.
Reuse the existing checkpoint schedule and 32-node proof cap.

For paired continuation samples, define G = C(query)-C(prove), with
C=Q+0.25 N, where Q is charged physical transition queries and N is
proof-search nodes. Learn the two conditional targets E[max(G,0)]
and E[max(-G,0)]. Attempt proof when predicted upside exceeds
(1+r) times predicted downside. This is a heuristic point estimate,
not a calibrated confidence or optimality guarantee.

Fit a 48-tree multi-output ExtraTrees regressor, maximum depth 5,
minimum leaf 4, seed 72099, using the 16 transcript-derived features.
Weight each training case inversely by the number of eligible cases
in its base seed group. Use 74 previously audited GAME-COMP-18 train
cases with two paired continuations and 41 fresh cases with three.
Fresh train seeds 72000..72023, 24 worlds, of which 23 supply eligible
checkpoints. Families quadratic, opaque, sparse8, cubic, random_sparse,
cross_sparse. Select at most one eligible checkpoint per degree from
query and early-quadratic trajectories (nearest 128 charged queries).
Each branch uses the specified first action then conservative
continuation. Matched seeds need not consume draws identically after
branch divergence. Total 115 cases and 26 base seed groups.

Test seeds 72100..72135: 36 distinct seeds, six worlds per family,
ranks 2,3,5 balanced within each family. Four familiar families
quadratic, opaque, sparse8, cubic; two novel families two_cubic
(two actions precomposed with reversible cubic shears) and mixed_degree
(quadratic shear and output transposition on different actions).
All action tables are permutations. Seven fixed policies evaluated
from scratch on every world, including repeated learned decisions.
No test outcomes enter training. Fixed risk penalties r=0,1,3.
Picking the strongest arm after evaluation is post-hoc and requires
fresh replication.

## Confirmation

| Arm | Total queries | Total nodes | Mean priced cost | Mean process CPU s | Wins/ties/losses vs conservative |
|---|---:|---:|---:|---:|---|
| finish | 9072 | 0 | 252.0000 | .00240 | 0/5/31 |
| query | 8193 | 0 | 227.5833 | .40772 | 5/24/7 |
| conservative | 8189 | 0 | 227.4722 | .37608 | 0/36/0 |
| always_prove | 8009 | 697 | 227.3125 | .38317 | 9/3/24 |
| risk0 | 8112 | 424 | 228.2778 | .39166 | 8/9/19 |
| risk1 | 8196 | 368 | 230.2222 | .41697 | 9/12/15 |
| risk3 | 8091 | 207 | 226.1875 | .37480 | 5/26/5 |

Risk3 saves 98 queries at a cost of 207 nodes: 46.25 priced query
equivalents, 0.565% versus conservative. Optional proof calls decrease
from 82 for always_prove to 14 for risk3. Mean realized downside
relative to conservative is 5.6458, 4.0069, 5.6736, .5972 for
always_prove, risk0, risk1, risk3 respectively. Risk3 upside is
1.88194 per world. Lighter penalties lose to conservative.
The gain is small and concentrated in a few worlds, not evidence
of consistent superiority.

| Family | Conservative | Always prove | Risk0 | Risk1 | Risk3 |
|---|---:|---:|---:|---:|---:|
| quadratic | 248.167 | 250.417 | 250.333 | 242.750 | 248.167 |
| opaque | 251.667 | 262.750 | 251.708 | 251.667 | 251.667 |
| sparse8 | 202.667 | 206.208 | 206.208 | 206.500 | 195.250 |
| cubic | 228.667 | 226.625 | 226.583 | 230.083 | 230.042 |
| two_cubic | 223.500 | 220.500 | 220.458 | 238.583 | 224.167 |
| mixed_degree | 210.167 | 197.375 | 214.375 | 211.750 | 207.833 |

For the observed fixed trajectories, risk3's break-even node price
against conservative is 98/207, about .47343; always_prove's is
180/697, about .25825. This is an accounting sensitivity calculation,
not a rerun at different prices. Exhaustive acquisition is far cheaper
in measured CPU time in this inexpensive simulator. Query/node prices
are an explicit proxy for costly external experiments, not a CPU
speedup claim.

## Audit and reproduction

498 terminal certificates, 347 unique terminal records, 461 forward,
27 inverse, 10 coarsening; 81,817 charged extension cells and 1,395
decision events checked. Independent coarsening audit used 652 nodes.
Reconstruct event features, refit the policy, verify actions, terminal
quotients, and query responses. Check recorded proof-node totals and
caps; do not rerun every intermediate proof node. The 74 old cases
come from the independently audited GAME-COMP-18 training receipt.
Fresh training-only export contains 41 records with paired sampled
outcomes, upside/downside and grouping metadata. No test data is exported.

The initial confirmation run timed out before writing a result file.
Rerun using saved training data and atomically checkpoint the result
after each world. The final panel is complete. Streaming mode was
unavailable; no paid inference or GPU was used.

From scripts directory (Python 3.13, NumPy 2.3.5, scikit-learn 1.8.0):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp19.py /path/to/game_comp18/train.json --out /tmp/gamecomp19 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp19.py /tmp/gamecomp19 /path/to/game_comp18/train.json

Use --reuse-train to reuse the saved fresh train.json. The standalone
evidence bundle includes the dependencies and base_train18.json.
Timing fields vary on rerun.

SHA256:
- game_comp19.py: 1c16915033aafd92198ccb362c22cd7ec6a38f22977da52b5ff3dc075e65a157
- verify_game_comp19.py: 7a1a2b1e7d57b3e06707473c4fcde00b9a9b372b0e08466c988610911fb7b84b
- base training: 3453ce499f147fc76fdf06e7e8ba93c7ae06502860618a60a35bb1fd13ff82cf
- fresh train.json: c8ebf1ba05e16ec86f3306d0b20c8159e2b1d9bf10426db3df995731d33d60c6
- test.json: 2e530885472dedd67dff92f3907cc5077cdd180678af6acf27d836bb005105b9
- audit.json: 0334cf03db3e05a6da7fff5fbe5093d9323204d392b6e022bc8f56f9f3347745
- verified_dev.jsonl: 2dea918d77e70969bd573a8532549b4b4168a0f8e20b9990c912167393f0e2af

The audit hash dictionary keys use basenames, so fresh train.json
overwrites the prior training basename; the prior hash is separately
recorded and verified in test.json.

## GAME-COMP-20

Freeze risk3 before a larger replication, with conservative, always_prove
and an untrained structural proof-difficulty gate as baselines. Use new
seed groups and multiple policy randomness streams. Report paired cost,
downside and family strata; charge measured CPU separately from external
query cost. Do not treat the best observed penalty as a validated optimum.
