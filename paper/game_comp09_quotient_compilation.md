# GAME-COMP-09: discover and compile finite behavioral quotients

Evidence: 30 trained recurrent models, six staged neural compilers, exhaustive
finite checks on six scrambled binary worlds. No Lean kernel proof, transformer
run or commercial game-engine experiment.

## Mathematical contract

Let S be a finite state set, o:S -> Y a deterministic observation and T_a a
total deterministic transition for each action a. Start partition refinement
at equality of o. Replace each label with the tuple of its old label and
successor labels under every action. By induction the partition after h
refinements identifies exactly those states with equal outputs for all
words of length at most h. Each strict refinement increases the class
count; stability therefore occurs after finitely many strict refinements.
The stable partition is the coarsest observation-preserving action
congruence. It can be computed directly from a complete transition and
observation table, without supplying semantic coordinates.

For an encoder E:S -> Z, observation decoder d and latent transition f_a,
the exhaustive equations

    d(E(x)) = o(x)
    f_a(E(x)) = E(T_a(x))

for every x and a imply by induction that d(f_w(E(x))) = o(T_w(x)) for
every finite word w. Equality of E(x) and E(y) then implies equality of
every future observation, so E refines the stable partition. The minimum
fixed-width binary budget is ceil(log2(number of stable classes)); at an
exact power of two, a sufficient encoder of that width is bijective on
the quotient. More bits permit redundant refinements. These are semantic
conditions; merely counting occupied symbols does not certify a quotient.

A compiler can label discovered classes arbitrarily and train separate
encoder, transition and decoder modules on the finite truth tables. Verify
each module on its whole domain, then use the equations above to certify
all finite trajectories. If some entries fail, a finite exception map can
correct them; its cost must be reported. This verification assumes a known
complete deterministic finite interface, not arbitrary unobserved dynamics.

## Worlds and protocol

Python/PyTorch 2.10.0+cpu, NumPy 2.3.5. Six raw bits, 64 physical states,
three actions, one output bit. Generate two independent invertible
coordinate scramblings for each r in {2,3,5}, seeds 70921,70922,70931,
70932,70951,70952. In hidden coordinates the first r bits are relevant.
Action 0 cycles those bits, action 1 XORs the second into the first,
and action 2 changes a nuisance bit using the first. Other actions can
also evolve nuisance bits without feeding nuisance information back to
the relevant block. All actions are invertible. Output reads the first
hidden bit. The repeated action-0 observation sequence reveals each
relevant coordinate. Consequently the minimal quotient has 2^r classes,
and its horizon class counts are 2,4,...,2^r. Both full partition
refinement and equality of six successive cycle observations verify
this claim independently of coordinate labels.

All methods receive raw six-bit states, actions and observed targets.
The experiment is transductive finite synthesis: all physical states
are used during training, and each scrambled world has a separately
fitted model. The two roots per rank are coordinate scramblings of
the same underlying dynamics, not graph-isomorphism-disjoint worlds.
The nominal rank supplied to width-controlled arms is an oracle
experimental control; the compiled method derives its width from
the observed transition table. No held-out-state or cross-world
generalization is claimed.

Direct models: 30 fits, 400 AdamW updates each, batch contains all 64
raw states; sample four actions per state per step. A raw-state MLP
encoder, action-conditioned MLP transition and observation MLP share
a compact code. Plain objective: mean observation BCE over initial
and four subsequent observations, plus .2 times mean latent alignment
with the freshly encoded physical successor. Use hard sign codes
with tanh straight-through gradients, or continuous tanh codes at
the same coordinate width. Behavior arm adds .75 times a pair loss:
same observed six-cycle signature should have the same code, while
different signatures should be separated by at least one Hamming bit.
The signatures are privileged behavioral supervision, not hidden basis
vectors. They coincide with the minimal partition in this constructed
family. Narrow and wide arms use the same behavior loss at r-1 and r+1
bits, respectively. All settings fixed; no model selection on the
trajectory panel. The continuous code has no finite binary budget;
its thresholded classes are a diagnostic and exact equality of real
latent vectors is not an appropriate accuracy metric.

Staged compiler: using the same six complete transition and observation
tables, refine to a stable partition, assign integer IDs in first-occurrence
order, and choose the smallest bit width. Fit a deeper raw-state encoder,
a quotient-transition MLP and a quotient-observation MLP separately
in one AdamW optimizer for 800 updates per world, with supervised BCE
on the exhaustive tables. The encoder learns partition IDs, not the
hidden physical coordinates. Verify actual thresholded neural outputs
on all 64 inputs, all quotient states and all quotient actions.
Optionally compile sparse correction entries for discrepancies.
Evaluate the resulting neural-output tables on the shared trajectory
panel. This is not a matched-compute or matched-architecture comparison:
the compiler has explicit quotient labels, extra updates and a deeper
encoder. Its table-driven replay is not a live neural latency benchmark.

Each world uses 32 seeded length-32 words and all 64 initial states,
2048 trajectories per method per world. Measure current output and
whether every output from t0 through t has been correct. All methods
use the same words within the same world. These long words were not
training objectives, although their local transitions were available.

## Results

30 direct-model fits (12,000 optimizer updates) and six compiler fits
(4,800 optimizer updates). 16,800 total AdamW updates, CPU only.

| Direct arm | Initial observation correct /384 | One-step observations correct /1152 | Full correct 32-step prefix /12288 |
|---|---:|---:|---:|
| plain | 205 | 582 | 524 |
| behavior | 198 | 580 | 64 |
| narrow | 196 | 577 | 128 |
| wide | 221 | 576 | 47 |
| continuous | 384 | 1057 | 1013 |
| compiled quotient | 384 | 1152 | 12288 |

None of the 24 direct discrete fits satisfies the exact certificate.
The six continuous fits are evaluated on prediction rather than a
binary congruence certificate. Even the behavior-supervised pair loss
permits code collapse: class counts on six roots are 2,3,6,5,7,13
instead of 4,4,8,8,32,32. The rank-sized plain counts are 2,4,6,6,7,13.
Wider codes alone did not solve the optimization problem. These negative
results concern the particular optimization schedule, architecture and
loss, not all straight-through learning or representation learning.

| Arm | t0 | t1 | t2 | t4 | t8 | t16 | t32 |
|---|---:|---:|---:|---:|---:|---:|---:|
| plain | 6560 | 3489 | 2222 | 1245 | 646 | 533 | 524 |
| behavior | 6336 | 3524 | 2143 | 929 | 199 | 65 | 64 |
| narrow | 6272 | 4081 | 2671 | 1288 | 355 | 134 | 128 |
| wide | 7072 | 4232 | 2398 | 946 | 223 | 52 | 47 |
| continuous | 12288 | 11392 | 9800 | 6337 | 2547 | 1179 | 1013 |
| compiled | 12288 | 12288 | 12288 | 12288 | 12288 | 12288 | 12288 |

All entries are entire correct prefix counts out of 12288.

Compiled: six exact systems, 384/384 physical encoder entries,
264/264 quotient-transition entries and 88/88 quotient observation
entries. Zero sparse correction entries. Checks also verify the
composed transition equation for all 1152 physical state/action pairs.
Both the raw neural-output tables and corrected tables replay all
12288 trajectories perfectly. The finite certificate implies correctness
for every finite word in these six worlds. No trained checkpoint is
saved, so the certificate applies to the evaluated run and must be
regenerated for a new set of weights.

## Reproduction

    mkdir -p /tmp/gamecomp09
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp09.py --out /tmp/gamecomp09/receipt.json --workers 3
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp09_compile.py --out /tmp/gamecomp09/compile_receipt.json

Source hashes (SHA256):
- game_comp09.py f7faaea288c48c0ba7b8773813f0eef6063350011d10a1f7359b70276d953ef0
- game_comp09_compile.py 6772cdf2b81e63c21408091ba4233c47396fb021ab015a1188c9ee8e51148ea1

Local receipt hashes:
- receipt.json b4bb49870dde1a0c2aa081d717ff749cd95dbe6ac41d637c3d647a369df90507
- compile_receipt.json 5a347ea87b3c557ffb51438934e7672e691e5d0ce40c9069025cebf9cf365d64

The first receipt includes elapsed wall time and will differ on rerun
even if counters agree. Both receipts store counters, not weights or
raw neural-output tables. Source/receipt hashes and aggregate counts
were checked locally. All runs completed, no paid calls or GPU.

## GAME-COMP-10: active quotient discovery under sparse observation

The complete transition-table assumption now dominates the research
question. Hide most transition entries and provide an observation
and reset/step interface with a charged query budget. Compare random
trajectories, adaptive distinguishing suffixes, and counterexample-driven
partition refinement with a learned surrogate proposing the next query.
Freeze fresh world generators with nontrivial action composition and
different observability ranks. Measure oracle calls, false merges,
false splits, uncovered transitions, shortest distinguishing witnesses,
and certified versus merely empirical continuation agreement. Keep
unobserved transitions explicitly unknown; never certify an incomplete
table by treating missing transitions as self-loops. Add a held-out-world
transfer test only after the active discovery baseline is established.
For DataGoblin distillation, export the accepted partitions, transition
checks, counterexample words and repairs rather than training on
uncertified compressions.
