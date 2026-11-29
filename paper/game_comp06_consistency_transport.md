# GAME-COMP-06: consistency training and exact transport-error census

Evidence: elementary GF(2) arguments, six fitted CPU GRUs, independent trace
replay. No Lean proof, large-model inference or commercial engine result.

## Protocol

Reuse GAME-COMP-05 Model, exact physical dynamics, and query generator.
Fresh manifest seed 70600, eight training, three dev and four confirmation
topologies, disjoint by graph isomorphism within the manifest. Exclude all
four previous GAME-COMP-05 confirmation topology classes. Other previous
training/development classes may recur. All primitive actions occur in training.
Manifest SHA256 bc7846e6b93c47943314bf063bd25ba0859c7ca072cd9476ea510e520ebdf966.

For each seed 70611, 70612, 70613 train two models with identical initialization,
batches, actions, perturbation RNG, architecture, 1800 AdamW steps, batch 128,
LR .003. Plain loss is the mean supervised BCE over five clean readouts.
Consistent loss adds .35 times mean BCE to stop-gradient pseudo-targets obtained
by applying exact physical actions to the preceding thresholded neural readout.
Four clean transitions plus two additional transitions from a randomly
selected clean latent perturbed by a random direction of norm 2. Both arms
execute the same branches and autograd graph; the plain auxiliary coefficient
is zero. This matches training steps and nominal graph computation, not
measured FLOPs or wall time. The combined auxiliary loss does not identify
separate contributions from clean and perturbed branches. Pseudo-targets can
reinforce incorrect predecessor predictions.

Use six fixed Gauss-Newton iterations (chosen from prior campaign candidates,
without selection on the new confirmation data), damping .05 and training-only
radius calibration as in GAME-COMP-05. Evaluate both the first three rows and
all six independent rows of the objective basis, and 48 separate evaluation
queries at each prefix depth 0,2,4. Donor-free edit, whole donor, no edit,
norm-matched Gaussian and initial-Jacobian null-space controls.
Training condition uses the same confirmation sources, donors and queries
within each matched seed; evaluation words are withheld from the objective,
not necessarily unseen in training. Dev is reported, not used to change the
fixed iteration count. 864 directed cases per model per rank and arm.
The confirmation trace stores full packed thresholded basis/evaluation
predictions, physical truth and requested flips for each arm. No latent
checkpoint is included.

## Exact partial-rank limit

Given rank-r Q over GF(2), a requested delta is communicated only as Q delta.
For v outside rowspan Q there exists k in ker Q with vk=1. Pair delta with
delta+k: identical messages require opposite evaluation flips. Thus no
deterministic or randomized predictor can exceed 1/2 average success for
a uniformly distributed unrestricted delta conditional on any message,
assuming other side information is independent of delta given the message.
For in-span v, the unique coefficient representation gives exact flip
alpha^T Q delta. The same indistinguishability implies an adversarial
worst-case obstruction to perfect decoding. This is about requested flips,
not absolute correctness of the model's predictions. The single-coordinate
delta distribution in this pilot does not satisfy the uniform unrestricted
hypothesis; empirical out-of-span accuracy is not a test of the 1/2 bound.

For each in-span query, verify the GAME-COMP-05 identity t=c(h') XOR c(h)
XOR alpha^T e. Count continuation-only errors (first term 1, second 0),
basis-only errors (0,1), cancellations (1,1), and zero/zero. The two
single-source counts sum exactly to the transport-error count. Cancellations
are not errors, and counts do not identify the cause of model training failure.

## Confirmation results

| Full-rank donor-free metric | Plain | Consistent |
|---|---:|---:|
| clean correct /124416 | 113010 | 113910 |
| affected corrected | 17059/23977 | 17452/24212 |
| novel affected corrected | 5233/10862 | 5461/11033 |
| unaffected preserved | 84433/89033 | 85000/89698 |
| joint /2587 | 125 | 134 |
| basis edit errors /15552 | 0 | 2 |
| source inconsistent /124416 | 11772 | 10458 |
| edited inconsistent /124416 | 17417 | 16365 |
| continuation-only errors | 16579 | 16270 |
| basis-only errors | 0 | 8 |
| cancellations | 0 | 9 |
| total transport errors | 16579 | 16278 |
| mean edit norm | 2.9267 | 3.1282 |

Clean improves in all three seeds. Joint counts plain vs consistent:
43/864 vs 54/864, 40/863 vs 37/861, 42/860 vs 43/862. The primary
joint endpoint includes cases with at least one clean-correct affected
output and requires correctness on every originally correct output.
The regularizer modestly improves transport on aggregate, with mixed
seed-level joint results. Larger mean patch norm may contribute.
Whole donor joint 434/2587 vs 494/2587. Full-rank matched random and
null joint are 0 and 0 under plain, 1 and 1 under consistency.

On the common clean-correct support of paired models, 22392 affected and
85542 unaffected positions, full-rank donor-free affected correction is
16303 vs 16462 (72.81% vs 73.52%); unaffected preserved 81757 vs 81701.
Joint success 217 vs 235 of 2571 on this reduced common support. This
joint denominator and condition differ from the individual-model metric.
No independent-case significance claim: seeds, roots, queries and
states are reused.

| Three-row donor-free metric | Plain | Consistent |
|---|---:|---:|
| in-span affected | 6893/9395 | 7122/9490 |
| out-of-span affected | 1845/14582 | 1915/14722 |
| joint /2587 | 52 | 49 |
| basis errors /7776 | 0 | 2 |
| identity checks | 52488 | 52488 |

1296/2592 requested deltas have zero objective mask at rank three in
each condition; the donor-free edit norm is exactly zero for these.
Aggregate in/out results include them; they are not matched conditional
on edit visibility. Differences therefore quantify this whole policy,
not an intrinsic out-of-span ability on visible requests.

## Reproduce and independently audit

From repository root:

    mkdir -p /tmp/gamecomp06
    for seed in 70611 70612 70613; do
      for arm in plain consistent; do
        OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp06.py --seed "$seed" --arm "$arm" --out "/tmp/gamecomp06/${seed}_${arm}.json"
      done
    done
    python scripts/verify_game_comp06.py /tmp/gamecomp06

PyTorch 2.10.0+cpu, NumPy 2.3.5. The independent stdlib verifier replays
physical words using a list-based state simulator, checks query rows,
span membership and coefficients, reconstructs the requested basis flips,
checks source and donor truth, audits all decomposition counters, and pairs
the two training conditions on their common clean-correct support.
Six trace files, 720 batched trace records, 1769040 in-span identity checks
passed. The verifier does not replay neural inference from checkpoints.

SHA256:
- game_comp06.py 769a85e41325f534fd50e9a8e4cada5dd796e04a01ac0464a1fe446400f43b1d
- verify_game_comp06.py 133e6547dec05c82169721e840c39e92da45d5a28159b9584d9114dc506ecf64
- game_comp05.py f35cccb9cf4aa43b946915b5d5af6e1f56b166906ab275e6964c728f56739dc1
- combined local receipt 20ad0d6158f08a2d68c9b258d96451f715486796997a830261aafbbe005be4bb

## GAME-COMP-07: train transport directly

The current results show almost perfect objective editing, yet significant
changes in continuation consistency. Train a donor-aligned editor on
training-only paired states, conditioned on requested semantic delta.
Compare supervised latent donor alignment, decoder-consistent editing and
a composition-equivariant edit loss. With physical action A require
T_A(E(h,delta)) approximately E(T_A(h),A delta), and measure both sides
on held-out words. Use a fixed radius and matched optimization-call
budgets; report clean, edited and no-edit controls on matched support.
Test an explicit six-bit semantic bottleneck and exact finite transition
oracle as architectural positive controls. Separate the cost and effect
of the clean regularizer, perturbed regularizer and donor alignment.
Do not promote the current nonlinear method as an identified semantic
causal abstraction. No action-conjugation experiment, learned editor
or transformer port was run in GAME-COMP-06.
