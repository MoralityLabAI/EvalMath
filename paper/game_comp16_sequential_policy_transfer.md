# GAME-COMP-16: sequential transfer of the frozen research-decision policy

Evidence: 48 new permutation worlds, 288 complete discovery episodes and an
independent final-certificate audit. CPU only. No LLM, transformer, Lean proof
or new gradient-based training.

## Protocol

Refit the same deterministic ExtraTrees regressors from the 125 GAME-COMP-15
development checkpoints using its unchanged feature map, hyperparameters and
two-stream continuation-cost labels. Do this before generating or evaluating
new worlds. Never use GAME-COMP-15 confirmation cases or GAME-COMP-16 results
for fitting. This reconstructs the prior policy rather than loading a saved
model checkpoint. The node price is fixed at 0.25 query equivalents throughout.

Use base ranks 2, 3, 5 and two new seeds per rank (71620, 71621, 71630, 71631,
71650, 71651). Each seed generates six familiar family variants from
GAME-COMP-11, plus two new family generators:
- random_sparse: exchange the outputs of two disjoint pairs of uniformly
  sampled inputs of one action, without excluding fitting points.
- cubic: precompose one linear action with a reversible three-control XOR
  shear on four distinct raw-coordinate bits.

All actions remain permutations. There are 36 familiar-family worlds and
12 new-family worlds, with related variants sharing a base seed. Six seed
groups are too few for strong statistical generalization claims.

Compare six policies. The exhaustive arm directly acquires the complete
permutation tables (252 charged cells). All other arms begin with the affine
fit and use forward-only sparse repair between decisions. Candidate
certificates are tested after each query. At 64, 128 and 192 charged cells
and the first universally closed but not forward-certified candidate,
the applicable decision menu is the GAME-COMP-15 menu. The first-closed
checkpoint is used at most once and coincident checkpoints are deduplicated.
All policies except exhaustive use the same root-level random seed, although
different actions can consume random draws differently.

- query: continue targeted acquisition throughout.
- adaptive: choose quadratic when a low-weight affine contradiction exists.
- proof_if_closed: attempt proof when applicable, otherwise use adaptive.
- learned_once: use the frozen learner only at the first decision checkpoint.
- learned_seq: use the frozen learner at each decision checkpoint.

For the two heuristics and two learned arms, choosing quadratic switches
permanently to quadratic repair. This prevents use of the affine-trained
feature/cost predictor after leaving its training interface. A proof attempt
has a 64-node cap, and a failed attempt makes a targeted or refutation-based
query, just as in GAME-COMP-15. There are at most four decision checkpoints,
so a maximum of 256 charged DFS nodes per episode. The learned policy sees
only transcript features, not the hidden world family or full transition table.
The regressors predict one-shot continuation costs; repeated use tests whether
this heuristic transfers to complete sequential episodes. It is not an
optimal sequential planner or a newly trained multistep policy.

## Results

All 288 terminal partitions match full-table truth, and the independent
auditor certifies universal closure and minimality from their final transcripts.
Cost C = charged queries + 0.25 times DFS nodes. The CPU time column is
process CPU time per episode including model prediction and online
certification, but excluding model fitting, world generation and final
independent audit.

| Policy | Mean queries | Mean nodes | Mean C | Mean CPU seconds |
|---|---:|---:|---:|---:|
| finish | 252.000 | 0 | 252.000 | .0020 |
| query | 223.083 | 0 | 223.083 | .2670 |
| adaptive | 224.396 | 0 | 224.396 | .2544 |
| proof_if_closed | 221.958 | 14.354 | 225.547 | .2863 |
| learned_once | 223.104 | .042 | 223.115 | .2748 |
| learned_seq | 222.208 | .375 | 222.302 | .2818 |

Repeated learned decisions save 42 queries at the expense of 18 DFS nodes
over all 48 worlds, reducing the priced cost by 37.5 query equivalents.
Against targeted querying, the paired cost wins/ties/losses are 9/35/4.
The mean saving is .78125 query equivalents (0.35%). The one-decision
policy has no aggregate improvement. The exhaustive policy remains much
cheaper in local measured CPU time; a real deployment would require a
separate cost model for external experiments, CPU work, model inference
and verification. The priced proxy does not charge all measured CPU work.

| Subset (mean C) | Query | Adaptive | Proof if closed | Learned once | Learned sequential |
|---|---:|---:|---:|---:|---:|
| Familiar families (36) | 226.139 | 226.917 | 230.549 | 226.181 | 225.417 |
| New families (12) | 213.917 | 216.833 | 210.542 | 213.917 | 212.958 |

| Family | Query | Proof if closed | Learned sequential |
|---|---:|---:|---:|
| linear | 222.667 | 222.667 | 222.667 |
| affine | 222.667 | 222.667 | 222.667 |
| quadratic | 222.833 | 220.417 | 223.333 |
| opaque | 251.500 | 272.667 | 251.500 |
| sparse2 | 223.667 | 226.458 | 221.375 |
| sparse8 | 213.500 | 218.417 | 210.958 |
| random_sparse | 212.833 | 212.042 | 211.792 |
| cubic | 215.000 | 209.042 | 214.125 |

The learned sequential arm makes 169 checkpoint decisions: 150 query,
13 prove and 6 quadratic. It finishes 41 episodes by forward witnesses,
one by inverse witnesses and six by propagated search. The always-prove-
when-applicable heuristic makes 75 proof attempts and spends 689 nodes.
The learner avoids many expensive proof attempts, yet leaves worthwhile
opportunities on the novel cubic family. This is a small transfer pilot,
not evidence of a consistently superior research policy. No new policy
was trained on sequential rollouts, and no GAME-COMP-16 record is exported
to training. The two new families are held out by generator but share
the underlying finite-world construction and interface with prior work.

## Verification and reproduction

Run with the archived GAME-COMP-15 receipt and the repository scripts:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp16.py /tmp/gamecomp15/receipt.json --out /tmp/gamecomp16/receipt.json --workers 3
    OPENBLAS_NUM_THREADS=1 python scripts/verify_game_comp16.py /tmp/gamecomp16/receipt.json --out /tmp/gamecomp16/audit.json

Create the output directory first. The executed campaign script writes
the full receipt before invoking the legacy audit. That audit was too
slow for the local execution timeout, so both its initial invocation and
a separate attempt were stopped. The intact pre-audit receipt was then
verified with the faster, separate verifier above. The executed source is
retained byte-for-byte. The separate verifier uses reverse-product
reachability, explicit feasible successor pairs, and an independent
block-set implementation of compulsory merger and size propagation,
rather than the original label-array solver. It checks all trace cells,
partition equivalence, final universal closure, final minimality and
all recorded checkpoint features. It does not independently rerun the
learned prediction or every intermediate policy decision. The proof-node
audit checks recorded totals and caps, not every visited node.

Audit: 288 certificates, 160 unique final transcript/partition certificates,
65604 charged cells, 550 reconstructed feature records, 271 forward,
4 inverse and 13 coarsening-certified episodes, 1265 independent
coarsening search invocations. The new audit finished successfully.

SHA256 of executed files and archived evidence:
- game_comp16.py: 297dfe43d91bd012eb3c99e6917c7daaa235023532c960b0775d863e6b6eca0f
- verify_game_comp16.py: 4d90eecece52538c682f635a9d846b0e87920879c6b5e7d0eab0f5418864cde2
- GAME-COMP-15 training receipt: dcda9f183c7d126306d1477fb5c41cb9e76cef532ba0036b008423ba27debc69
- receipt.json (pre-legacy-audit): 40eac126add9a98002e1de179e5dfec2e7df9e0cd18290cd4483d62f2035a1ef
- audit.json: d6d22ae64a60ca8841f9bd904ce04dc6fcab8dfadcf9ab940a375d48be2c972c

The streaming execution launcher was unavailable; ordinary batch execution
produced the full rollout receipt. Timing fields vary across reruns.
No paid model inference or GPU usage.

## Follow-up

Collect actual sequential decision rollouts on new development generators,
with both affine and quadratic states in the training interface. Learn
remaining cost under an explicit continuation policy rather than reusing
one-shot predictions indefinitely. Compare a risk-aware policy against
a simple conservative proof gate and a receding-horizon alternative.
Freeze a larger set of seed groups and novel families before testing.
Use the observed external query price and measured CPU cost separately.
Retain certified outcomes and do not export confirmation records for training.
