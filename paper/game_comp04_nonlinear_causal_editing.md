# GAME-COMP-04: local continuation Jacobian editing

Evidence: elementary differential calculation and small CPU GRU pilot, 2026-11-29.
No Lean kernel proof, looped-transformer run, or commercial game-engine result.

## Method

For the downstream continuation logit map F(h) and its Jacobian J, the
damped least-squares local edit minimizes ||J d - (y*-F(h))||^2 +
lambda ||d||^2. For lambda>0 the unique solution is
d=J^T(J J^T+lambda I)^(-1)(y*-F(h)).
With zero damping and full row rank the pseudoinverse gives the minimum
Euclidean norm exact linearized solution. A vector in ker J has zero
first-order output effect; finite edits can still affect nonlinear outputs.
For a twice differentiable continuation on a segment with bounded second
derivative M, the nonlinear remainder is at most M ||d||^2 / 2.
This is local output geometry, not a theorem of latent factor identifiability.

Use successive damped steps with lambda=.05, capping cumulative
displacement at 1.5 times the median norm of matched training donor
differences for the given loop and target. Two target choices:
- donor-informed: replace one source logit with the matched donor logit.
- donor-free: reflect one source logit about zero.
Both retain the other source logits as optimization targets. The second
requires a selected output index and access to the differentiable
continuation, but no confirmation donor activation, target label or logit.
The evaluator still uses matched pairs to score counterfactual correctness.

Compare no edit, whole donor, prior linear probe, probe-norm random,
selected nonlinear edits, each nonlinear arm's norm-matched random edit
and initial-Jacobian null-space edit. Null-space projection uses the
pseudoinverse before norm matching. The random and null directions are
single draws per case. The raw linear probe can have a different norm
from the nonlinear edit. Optimization costs differ; no FLOP-matched
advantage over probes has been established.

## Reproduce

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp04.py --out /tmp/gamecomp04.json

PyTorch 2.10.0+cpu, NumPy 2.3.5. Use the unchanged GAME-COMP-03 Model class:
8 input bits, 24 GRU units, shared scalar head and zero input after initial
encoding. Each of three seeds (70411,70412,70413) fits 700 AdamW updates
on 128 of 256 states. Split the remaining states into disjoint dev and
confirmation sets of 64 each, and require both source and donor to belong
to the same split. For each model choose iteration count from {1,3,6}
by maximizing dev joint conditional success, breaking ties toward fewer
iterations. Each seed selected six for both nonlinear variants. Fixed
rules in source precede confirmation collector invocation. The small
world and task family are public and the split is state-disjoint rather
than root- or topology-disjoint.

Clean confirmation correct: 500/512, 507/512, 503/512 (1510/1536).
1,560 directed confirmation pair/loop cases, of which 1,535 have a
correct unpatched target. The primary joint endpoint requires the
counterfactual target to be correct and every remaining prediction to
equal the clean source prediction, conditional on clean target success.
Preservation can retain incorrect collateral predictions; separate
conditional collateral correctness is measured in the receipt.

| Arm | Target correct given clean /1535 | Joint /1535 | Other predictions invariant /7346 | Mean patch norm |
|---|---:|---:|---:|---:|
| no patch | 0 | 0 | 7346 | 0 |
| whole donor | 1510 | 1396 | 7194 | 2.200 |
| probe | 615 | 472 | 6874 | 0.985 |
| probe random | 38 | 18 | 6665 | 0.985 |
| donor nonlinear | 1190 | 1097 | 7040 | 2.616 |
| donor random | 206 | 82 | 6009 | 2.616 |
| donor null | 4 | 2 | 7066 | 2.616 |
| free nonlinear | 1199 | 1116 | 7032 | 2.550 |
| free random | 162 | 59 | 6051 | 2.550 |
| free null | 1 | 1 | 7052 | 2.550 |

Joint donor-free success is 72.70%, versus 30.75% for the probe, 3.84%
for its matched nonlinear random control, and 0.065% for its null
control. Improvement over probe holds in all three seeds. The donor-free
conditional target-correct count is 1199/1535 and collateral invariance
is 7032/7346. Mean distance to the nearest of all 256 clean finite-world
latents at the same loop is 2835.274/1560=1.8175 for the donor-free edit,
versus 1418.106/1560=0.9090 for the probe, zero for whole donor. This
diagnostic uses held-out latents post hoc, never for fitting or selecting.
Nonlinear interventions are generally off the finite clean-state set.

| Seed | Eligible | Whole donor joint | Probe joint | Donor nonlinear joint | Free nonlinear joint |
|---|---:|---:|---:|---:|---:|
| 70411 | 495 | 426 | 157 | 323 | 347 |
| 70412 | 522 | 476 | 176 | 410 | 404 |
| 70413 | 518 | 494 | 139 | 364 | 365 |

| Readout loop (1-based) | Eligible | Whole donor joint | Probe joint | Free nonlinear joint |
|---|---:|---:|---:|---:|
| 1 | 344 | 314 | 180 | 151 |
| 2 | 296 | 270 | 120 | 149 |
| 3 | 266 | 242 | 111 | 209 |
| 4 | 218 | 194 | 52 | 202 |
| 5 | 171 | 154 | 8 | 168 |
| 6 | 131 | 118 | 1 | 128 |
| 7 | 79 | 74 | 0 | 79 |
| 8 | 30 | 30 | 0 | 30 |

Depth is confounded with number of remaining outputs, smaller pair
counts and output difficulty. Whole donor can change other predictions
when source/donor clean errors differ; it is an on-manifold control,
not a mathematical upper bound on the joint endpoint. Pairs, target
queries and loop measurements are dependent. Three trained models
do not justify independent-case inference.

Hashes from the local run:
- game_comp04.py SHA256 cfa2032873373fde5f9b827ff17ed3fd527afee7cb8a6044b33a15cffec53c64
- game_comp03_recurrent.py SHA256 3c0d5f274fd1c0e1371ca9fcaed9d0b2150998c149e14a83362c4e56759d6d4b
- full local JSON receipt SHA256 37f914797880537adf3d3664667aca42796bbf2f2d4b778784af9ff9351bb3e2
- split order seed 70411 SHA256 06cfcce78237c795ca82a75c71a8bdf07f2c567fcfeed6d20682605240685521
- split order seed 70412 SHA256 09ddf8f31b61d477aa97dc9e26e5e971a5e2191b47a2a49f06e167b072ddba73
- split order seed 70413 SHA256 38a47e907d6018bc2b94eeebd7b11a69f3ffc33e5e0cc4626fceab43163d17c6

## GAME-COMP-05: distinguish output editing from causal abstraction

The local edit directly optimizes the measured future logits, so the
success establishes output controllability for this interface. It does
not independently establish the location of a semantic memory variable.
Predeclare separate optimization and evaluation query sets, using
GAME-COMP-02 action-conditioned linear worlds with exact GF(2)
observability rank. Train models on diverse worlds and freeze fresh
topologies and coordinate permutations. Given a semantic intervention
delta, optimize on a small basis of future queries, and evaluate unseen
action words, nuisance probes, and multi-step state transitions without
using their outputs in the edit objective. Compare trained surrogate
Jacobians, direct Jacobians, norm-matched and rank-matched probes, whole
donor swaps, and low-rank Jacobian approximations under explicit
gradient-call budgets. Hold future query count and depth separately
constant. Report singular values, condition numbers, local null-space
leakage, perturbation norm, and independent clean/edited accuracy.
Test whether edits transport under recurrent action composition before
claiming semantic causal sufficiency or applying to BPD/LoopedTransformers.
