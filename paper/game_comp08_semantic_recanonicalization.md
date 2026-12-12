# GAME-COMP-08: semantic recanonicalization and learned binary dynamics

Evidence: three trained CPU GRU backbones, three canonical re-encoders, three
learned binary transitions, exhaustive primitive-transition census and
finite trajectory checks. No Lean kernel check or transformer experiment.

## Exact recanonicalization contract

Let D be a discrete semantic decoder, R a canonical re-encoder, T_a a
latent transition, and A_a the exact physical transition. Suppose
D(R(x))=x on the semantic domain. The canonical latent update
R(D(T_a(R(x)))) preserves semantics for every action and every semantic
state iff D(T_a(R(x)))=A_a(x). Sufficiency and necessity for one step
follow from D R = identity; induction gives arbitrary finite words.
For a semantic edit delta in a binary world, use R(D(h) XOR delta).
If D(h) is initially correct, the same induction applies to the edited
trajectory. This is an exact simulation theorem conditional on the two
identities, not a guarantee about trained parameters.

For invertible physical actions, an erroneous decoded state evolved by
exact dynamics cannot become entirely correct: the error vector evolves
as A_w e, which is nonzero iff e is nonzero. Individual bit errors may
change. Learned transitions can introduce errors or accidentally recover
from them; the decoded-exact control is a useful reference, not a universal
upper bound for a learned system.

For a fixed finite word, let B_a be the set of semantic states on which
the learned discrete transition differs from A_a. On uniformly random
correct initial states and invertible physical transitions, the chance
of any first learned transition error is at most sum_t |B_(a_t)|/|S|,
capped at one: before the first error the learner follows the exact
trajectory, whose marginal at each step is uniform. This does not
justify applying an average-action census directly to arbitrary words
or to a nonuniform decoded state. It illustrates why finite exhaustive
transition checks are valuable when the compact state is small.

## Protocol

Reproduce from repo root:

    for seed in 70811 70812 70813; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp08.py --seed "$seed" --out "/tmp/gamecomp08/$seed.json"
    done

PyTorch 2.10.0+cpu, NumPy 2.3.5. Six-register XOR/swap world, 45 possible
primitive actions. Manifest seed 70800, fifteen connected seven-edge
graph classes disjoint within the manifest under all 720 permutations:
8 train, 3 dev, 4 confirm. Seven-edge classes differ from the earlier
eight- and nine-edge campaigns. All primitive actions occur in training,
and the full 64-state input space is sampled during training. This is
graph-combination and long-trajectory generalization, not unseen action
or semantic-state generalization.

For each seed train the 48-unit GAME-COMP-05 GRU for 1800 steps, freeze it,
then train a six-bit to 96 to 48 tanh bridge for 700 AdamW steps with
decoder BCE at initialization and after up to four actions, plus .1 MSE
anchor to original initial codes. Separately train a generic MLP from six
bits and one-hot action (51 -> 128 -> 128 -> 6, ReLU) for 1800 steps,
using supervised one-step BCE. Batch 128, LR .003 for the auxiliary
networks. 12900 completed AdamW steps across all three final seeds.
Two runs were restarted after a container timeout interrupted evaluation;
their incomplete attempts are excluded from the completed-step count.
The binary network is larger in parameter count than the GRU, and all
architectures receive known semantic coordinates. This is not a matched
parameter, training-compute or FLOP experiment.

At each confirmation graph and prefix depth 0,4,8, draw four independent
prefix/continuation settings, each with all 64 initial states, one
single- or adjacent-double-bit edit per state, and a paired clean run.
Prefix and 32-action continuation words drawn from the graph menu.
Evaluate at steps 0,1,2,4,8,16,32; 3072 trajectories per seed per mode,
9216 per mode aggregate. The original GRU executes the prefix for every
arm. The privileged continuous donor control receives the hidden state
obtained by replaying the prefix from a counterfactual initial state.
No-edit ignores the requested delta. Reset arms decode the prefix once,
XOR the requested delta (zero for clean), then re-encode; after that,
apply the original GRU dynamics and repeat decode/re-encode every
1,2,4,8 steps or never again (k0). Compare original encoder and trained
bridge. Binary learned and binary exact both start from the same decoded
and edited bits; the exact-state oracle starts from physical truth.
Decode after a scheduled reset before scoring. All arms consume identical
actions. No confirmation data used in training. Select the interval for
each encoder per seed on development root-macro mean whole-state
accuracy across clean/edit and steps 8,16,32, tie-breaking toward fewer
resets. All six selections chose k1. All fixed intervals remain reported.

Verify prefix-conjugated donor truth and final physical trajectory with
independent integer word replay against batched transitions. Assert
per-case full-state correctness invariant in exact-dynamics arms after
each action. Exhaustively evaluate every 64 x 45 primitive input/action
pair in each learned binary network. Record per-root, prefix, arm, mode,
horizon counters and scoring-inclusive wall time. Counts of loss and
recovery at sampled horizons refer to the immediately preceding action,
not the preceding reported horizon.

## Confirmation findings

Whole edited state counts, each denominator 9216:

| Arm | t0 | t1 | t2 | t4 | t8 | t16 | t32 |
|---|---:|---:|---:|---:|---:|---:|---:|
| continuous donor | 6097 | 5625 | 4894 | 3687 | 1808 | 573 | 195 |
| no edit | 207 | 211 | 257 | 318 | 307 | 232 | 155 |
| original k0 | 6105 | 6058 | 5621 | 4453 | 2279 | 657 | 203 |
| original k1 | 6105 | 6058 | 5987 | 5816 | 5422 | 4914 | 4222 |
| original k2 | 6105 | 6058 | 5621 | 5101 | 4361 | 3286 | 2004 |
| original k4 | 6105 | 6058 | 5621 | 4453 | 3379 | 2012 | 824 |
| original k8 | 6105 | 6058 | 5621 | 4453 | 2279 | 1044 | 368 |
| bridge k0 | 6105 | 6068 | 5669 | 4502 | 2274 | 650 | 214 |
| bridge k1 | 6105 | 6068 | 5992 | 5830 | 5493 | 5012 | 4390 |
| bridge k2 | 6105 | 6068 | 5669 | 5185 | 4456 | 3419 | 2078 |
| bridge k4 | 6105 | 6068 | 5669 | 4502 | 3397 | 2063 | 846 |
| bridge k8 | 6105 | 6068 | 5669 | 4502 | 2274 | 1072 | 381 |
| binary learned | 6105 | 6105 | 6102 | 6101 | 6087 | 6071 | 6042 |
| binary exact | 6105 | 6105 | 6105 | 6105 | 6105 | 6105 | 6105 |
| oracle | 9216 | 9216 | 9216 | 9216 | 9216 | 9216 | 9216 |

| Arm | t32 clean whole /9216 | t32 edited bits /55296 | Confirm seconds incl scoring |
|---|---:|---:|---:|
| continuous donor | 197 | 29058 | 1.247 |
| original k1 | 4230 | 42348 | 1.795 |
| bridge k1 | 4371 | 42449 | 2.142 |
| binary learned | 6059 | 46369 | 1.333 |
| binary exact | 6105 | 46489 | .548 |
| oracle | 9216 | 55296 | .536 |

Timing sums across seeds, includes scoring and cycle diagnostics for reset
arms, excludes initial arm setup and training, is from a shared CPU with
concurrent runs, and is not an isolated inference latency benchmark.

| Seed | Continuous donor t32 | Original k1 t32 | Bridge k1 t32 | Learned binary t32 | Exact binary t32 |
|---|---:|---:|---:|---:|---:|
| 70811 | 69 | 1269 | 1298 | 2008 | 2031 |
| 70812 | 56 | 1491 | 1556 | 1977 | 2006 |
| 70813 | 70 | 1462 | 1536 | 2057 | 2068 |

Bridge k1 beats continuous donor in all three seeds, 47.63% vs 2.12%
aggregate at t32. Original k1 reaches 45.81%; most gain comes from
resetting, not fitting the extra bridge. Learned binary reaches
65.56% vs decoded exact 66.24%. Clean and edited trajectories show
similar trends. The primitive transition census has 2879/2880,
2877/2880, 2879/2880 exactly correct state/action pairs, total
8635/8640 and 51835/51840 correct output bits. None of the three
learned binary transition tables is exact. The near-exact census does
not certify arbitrarily long learned trajectories.

At t32, whole edited state counts stratified by pre-edit depth (each
denominator 3072):

| Prefix | Continuous donor | Original k1 | Bridge k1 | Binary learned | Binary exact |
|---|---:|---:|---:|---:|---:|
| 0 | 64 | 2126 | 2191 | 3040 | 3072 |
| 4 | 66 | 1389 | 1434 | 2016 | 2037 |
| 8 | 65 | 707 | 765 | 986 | 996 |

The prefix decoder is now a substantial bottleneck. At prefix zero it
is exact on these finite states, and the learned binary continuation
achieves 3040/3072 (98.96%) after 32 actions. At depth eight only
996/3072 prefix states are exactly decoded. This experiment has known
semantics, and no test of learning an unknown quotient. The GRU trained
on four-action words and is being evaluated far beyond that horizon;
the one-step binary model's training target is closer to its test
interface. Four confirmation roots and three seeds, repeated states
and words; no independent-case significance claim.

## Evidence

Source SHA256 game_comp08.py:
c28ee5486a470f895ae05c00312a990e86d4c47374e0cac554eb71c79e8e0bd8
Manifest SHA256:
5c48f88163ac8059ba577a83e02c3e951881cb452aa3496c1a2062da06e20782
Combined local receipt SHA256:
01c657baaa2b1123eaac8dcd1eeac84378539b516a5aa71473097ecbb1e7f0d9
Local aggregation audited 13230 root/prefix/arm/mode/horizon cells,
recomputed all split totals, checked source/manifest hashes, checked
counter bounds and exact/oracle full-state correctness invariants.
Receipt stores aggregate and stratified counts, not trained weights or
per-trajectory readouts. It is not an independent neural inference replay.
No paid model calls or GPU.

## GAME-COMP-09

Use GAME-COMP-02 partial observability and introduce an unknown quotient
instead of supplying all six state bits. Compare supervised basis codes,
learned binary codes with straight-through discretization, recurrent
continuous codes, and oracle quotients at matched latent bit budgets.
Test action closure at saturation and horizon-dependent contraction before
saturation. Include parity, delayed revelation and nuisance dimensions;
freeze graph-disjoint roots and choose code width on development only.
Train one-step transition prediction and query readout, and measure
exhaustive transition errors when the discrete domain permits. Test a
hybrid with periodic recanonicalization during the prefix as well as the
continuation. The present results justify this smaller test, not a general
claim about transformer inference or learned state abstraction.
