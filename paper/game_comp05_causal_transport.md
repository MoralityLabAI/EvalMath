# GAME-COMP-05: causal transport on unseen continuation words

Evidence: elementary binary algebra and three trained CPU GRU pilots.
No Lean kernel proof, large model run, or commercial game-engine result.

## Semantic transport identity

Write Q for the invertible matrix of b independent binary query rows;
every evaluation row v has a unique coefficient vector alpha satisfying
v = alpha^T Q. Let f_Q(h) denote the neural model's thresholded predictions
for those basis queries, and f_v(h) its independently executed prediction
for the continuation associated with v (different words can share v).
All operations below are in GF(2). Define the continuation inconsistency

    c_v(h) = f_v(h) + alpha^T f_Q(h).

Given a requested world-state delta and a latent edit h -> h', define

    e = f_Q(h') + f_Q(h) + Q delta,
    t_v = f_v(h') + f_v(h) + v delta.

Then exactly

    t_v = c_v(h') + c_v(h) + alpha^T e.

Proof: substitute the definitions, cancel the two appearances of both
basis vectors, and use alpha^T Q delta = v delta. When e=0, failure to
transport a requested flip is precisely a change in the continuation
inconsistency. A perfect basis edit transports to all queries if the
continuation inconsistencies are invariant under the edit; in particular
this holds when both latent states obey the same exact GF(2) readout
algebra. Neither assumption follows from accurate decoding on the
clean-state distribution. This identity concerns changes relative to the
source predictions; absolute correctness additionally requires correct
source predictions. If e is nonzero, the transport error also includes
its coefficient-weighted parity. With a rank-deficient Q the same
identity holds for rows in its span, using any valid coefficients, but
makes no guarantee outside that span.

This provides a more precise diagnostic than comparing probe accuracy
or optimization loss to counterfactual accuracy. The present aggregate
receipt does not preserve individual thresholded readout vectors and
therefore cannot decompose observed errors into these terms.

## Experiment

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp05.py --out /tmp/gamecomp05/receipt.json

Python + PyTorch 2.10.0+cpu and NumPy 2.3.5. Six binary registers;
45 primitive actions (30 directed XOR shears, 15 swaps). Each world
is a connected six-vertex graph with eight edges; each edge permits
both XOR directions and a swap. Generate 15 roots with seed 70500,
rejecting any graph whose canonical form over all 720 vertex
permutations equals a previously generated graph. Eight training,
three development, four confirmation roots. All 45 individual actions
occur in training. The split is therefore topology-disjoint, not
primitive-action-disjoint or input-state-disjoint.

For each of three model seeds 70511, 70512, 70513, train a 48-unit
shared-weight GRUCell with one-hot action input and six binary
readout logits; an initial linear-tanh encoder receives the physical
state once. Use 1,800 AdamW updates per seed, batch size 128, LR .003,
training words of four actions sampled from the training graph menus,
and supervised state readout after zero through four actions. No
external state is available to the recurrent cell after initialization.
Train on uniformly sampled bit states. Confirm roots are never used
for training or choosing the edit iterations.

For each held-out root, greedily select six linearly independent
observation rows from one-action words. Select four distinct
two-action and four distinct four-action words independently of the
optimization menu, testing all six readouts after each. Hold the
number of objective and evaluation queries fixed across prefix
depths 0,2,4. The eight evaluation words are excluded by length from
the edit objective, but may have appeared as words during model
training. Mark evaluation rows that differ from every objective row;
these are novel algebraic rows, all within the full-rank basis span.

At each root and depth sample 12 source states without replacement
and pair each with all six requested single-coordinate flips at the
current physical state, 72 directed interventions. Use the inverse
prefix (all primitive actions are involutions) to produce a matched
on-manifold donor. Verify the inverse calculation and directly replay
every evaluation word for source and donor, independently cross-checking
the bitmask oracle. Exhaustively check all 64 states x 45 actions
against the batched training transition function. Edit only the
source hidden state. The donor-free objective reflects the signs
of logits for basis queries whose exact rows intersect the chosen
delta and preserves the other logits. It has access to the known
world rules and chosen semantic delta, not the donor activation,
evaluation readouts or their labels. Damped Gauss-Newton (.05),
radius 1.5 times median matched training donor distance per prefix
depth. Choose iterations in {1,3,6} per model by maximizing mean
root-level development joint success, tie-break toward fewer steps.
Choices: 3,6,3 respectively.

Arms: no edit, whole donor swap, donor-free selected nonlinear edit,
norm-matched Gaussian random direction, norm-matched projection into
the initial objective Jacobian's numerical null space, and wrong
semantic target (next coordinate; same iteration count, final patch
rescaled to the correct edit's norm). Wrong-target rescaling can
change its own objective success; it is a matched perturbation
control, not an independently optimal wrong-target intervention.
Whole donor is on-manifold and uses privileged donor data.

## Confirmation results

Each arm: 2,592 intervention cases (864 per model), 124,416
independently scored output positions (48 per case), of which 112,302
have correct unpatched predictions. Of these correct positions,
23,557 should flip, 88,745 should remain invariant; 11,311 are affected
and have a novel algebraic row. There are 2,584 joint-eligible cases,
meaning at least one clean-correct affected output. Joint success
means all clean-correct evaluation outputs match their counterfactual
truth; outputs already wrong before intervention are excluded.
Objective sign accuracy means agreement with the desired reflected
source logits, not necessarily agreement with physical ground truth.

| Arm | Objective signs /15552 | Affected /23557 | Unaffected /88745 | Novel affected /11311 | Joint /2584 |
|---|---:|---:|---:|---:|---:|
| no patch | 12420 | 0 | 88745 | 0 | 0 |
| whole donor | 14593 | 20497 | 84728 | 8825 | 386 |
| free | 15536 | 15765 | 83417 | 4666 | 93 |
| random | 11491 | 2050 | 81158 | 1505 | 0 |
| null | 12232 | 1140 | 85062 | 938 | 0 |
| wrong target | 10234 | 2842 | 73107 | 2430 | 0 |

The free edit hits 99.90% of its objective signs, yet its novel affected
transport accuracy is only 41.25%, versus 78.02% for whole donor and
21.48% for the strongest negative control. It corrects 66.92% of all
clean-correct affected observations while preserving 94.00% of clean-
correct unaffected observations. Joint success is 3.60%, versus 14.94%
for whole donor. Mean edit norm 2.7284, whole donor norm 3.4663.
Random, null and wrong-target mean norms agree with the free arm to
floating point tolerance. The free arm succeeds jointly on 31/862,
37/861 and 25/861 cases by seed, and at least two cases in each of
the twelve seed/root cells.

| Prefix depth | Clean correct /41472 | Joint eligible | Free joint | Whole donor joint | Free novel affected |
|---|---:|---:|---:|---:|---:|
| 0 | 39648 | 864 | 47 | 257 | 1807/4174 |
| 2 | 37014 | 864 | 28 | 79 | 1439/3619 |
| 4 | 35640 | 856 | 18 | 50 | 1420/3518 |

The clean model itself loses accuracy on deeper composed paths
(95.60%,89.25%,85.94%), with total trajectory lengths up to eight.
Whole donor also fails joint transport frequently: it reflects the
learned dynamics' imperfect counterfactual execution rather than an
exact semantic oracle. Conditional evaluation reduces but cannot
remove this confound. Each output is an observation count, not an
independent sample; root words, source states, and seeds are reused.
Only four confirm topologies and three fitted models support this
pilot; no independent-observation significance claim. Evaluation
queries were withheld from the objective, not necessarily unseen by
training. No FLOP-matched probe, surrogate Jacobian, partial-rank,
or transformer experiment was performed. No paid model calls or GPU
were used.

Source and local receipt hashes:
- game_comp05.py SHA256 f35cccb9cf4aa43b946915b5d5af6e1f56b166906ab275e6964c728f56739dc1
- graph manifest SHA256 d94090121e4f6901ab53d95c6af7695c3afea32f7b74069b6da68588630a6941
- combined local JSON receipt SHA256 36f6afd6271195afee0c28d0c2ed48207bea8ccd306bd3f9c9ec1808f980a277

The per-seed runs were executed separately and aggregated by summing
all counters, preserving the complete per-root, depth, and arm records.
The combined receipt is not a committed dataset; regenerate using the
command above. Floating-point results depend on the declared environment.

## GAME-COMP-06: consistency before transport

Freeze a new graph manifest, training and confirmation splits, and
capture the full per-case basis and evaluation readout vectors. Verify
the transport identity on every case and report the fraction of errors
from changed continuation inconsistency and from basis mismatch,
including cancellations. Compare plain task BCE against training-only
algebraic consistency regularization: enforce that independent
continuations agree with XOR combinations of basis predictions (e.g.
a stable signed-logit parity surrogate). Include action composition
and inverse consistency. Use a matched training compute budget and
the same frozen edit objective and confirmation query sets. Compare
rank-deficient versus full-rank objective menus using the in-span /
out-of-span distinction. Measure clean performance and donor-free
transport jointly and by root, then add a manifold-aligned learned
edit trained on training-only donors. A more stringent transport test
patches before a known action and compares with the corresponding
semantic edit after that action, using the conjugated world delta
A_a delta. For infinitesimal latent edits the natural local condition
is D T_a(h) d_h(delta) approximately d_{T_a(h)}(A_a delta);
finite edits require explicit composition tests rather than a
linearization claim. Keep direct optimization queries separate from
confirmation continuations. If consistency improves without semantic
transport, do not promote the edit as a causal abstraction.
