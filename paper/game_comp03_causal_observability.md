# GAME-COMP-03: causal observability and recurrent interventions

Evidence: elementary GF(2) theorem, exhaustive synthetic controls, and a small
trained GRU pilot. No Lean kernel proof, transformer intervention, or
commercial game-engine experiment.

## Exact causal oracle

Let z=Ex for a binary world state x and linear latent encoding E. A linear
query vx is deterministically recoverable iff v is in rowspan E. Sufficiency
follows from expressing v as a linear combination of E's rows. Otherwise
there exists delta in ker E with v delta=1; the involution x -> x+delta pairs
identical codes with opposite answers. Under a uniform state distribution
this gives exactly 50% optimal accuracy, including for nonlinear decoders.

For independent query rows q_1,...,q_r, extend to a full basis Q of the
physical register space. Let delta_j=Q^{-1}e_j. A donor x+delta_j changes
only basis coordinate j. The latent patch z+E delta_j is exactly the donor
encoding, hence realizable. An exact decoder changes the j-th target answer
when j<=r and preserves other target answers; nuisance directions j>r leave
all target answers invariant. This is a theorem about an explicitly chosen
causal interface. It does not identify causal variables in an arbitrary
neural network.

For an actual head, probe recoverability, clean correctness, intervention
response and nuisance invariance are distinct quantities. A bypass head
can read unpatched x even when z is perfectly sufficient; a spurious head
can XOR its correct answer with nuisance coordinate q_(r+1)x. Both are
essential negative controls.

### Exhaustive controls

    python scripts/game_comp03.py --out /tmp/gamecomp03/exact.json

27 cells: b in {5,7,9}, three seeds, r in {1,floor(b/2),b-1}. Dense basis
mixing uses invertible binary row operations. These are generic linear
target spaces, not a direct replay of all GAME-COMP-02 worlds.
All 254,880 latent patches equal the corresponding donor encoding.
Each of the five arms has 24,480 clean and target-direction comparisons,
65,856 nuisance-output comparisons, 119,616 other-target comparisons,
and 209,952 total counterfactual output comparisons.

| Arm | Probe correct | Clean correct | Target flips | Nuisance flips | Counterfactual correct |
|---|---:|---:|---:|---:|---:|
| minimal | 24480 | 24480 | 24480 | 0 | 209952 |
| full | 24480 | 24480 | 24480 | 0 | 209952 |
| truncated | 21456 | 21456 | 18432 | 0 | 184464 |
| spurious | 24480 | 12240 | 24480 | 24480 | 104976 |
| bypass | 24480 | 24480 | 0 | 0 | 185472 |

All off-target flip counts were zero. The spurious arm is perfect on the
nuisance-zero half of states, and flips every target when its selected
nuisance variable is changed. Its aggregated nuisance-flip rate is 37.17%,
because other nuisance directions do nothing. The truncated arm has
one absent query in every cell; the unrecoverable-query floor is exact.
The bypass arm intentionally freezes its external residual during patching.

Source SHA256: da2354564943527c9e0b411ec0740b571f0bb3be55fda1ab3bff8471e61ac084

## Learned CPU pilot

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp03_recurrent.py --out /tmp/gamecomp03/recurrent.json

PyTorch 2.10.0+cpu, NumPy 2.3.5. Three seeds (70311..70313); one 24-unit
GRUCell, shared scalar head, initial eight-bit input encoder, zero input
after encoding. Predict the eight input bits in sequence at the initial
state and seven recurrent transitions. Each seed trains on 192 of the 256
states for 700 AdamW minibatch updates (size 64); test on remaining 64.
Fit linear ridge probes separately at each recurrent state on training
latents to predict all remaining bits. Use only held-out pairs differing
in exactly one future target bit.

For the probe-directed intervention, with fitted decoder matrix W and
source/donor latent vectors h_s,h_d, use

    h' = h_s + pinv(W) e_j [ W_j (h_d-h_s) ].

When W has full row rank this changes the selected linear probe output
by its natural donor difference and holds all other linear probe outputs
fixed, with minimum Euclidean patch norm. It need not hold nonlinear
continuation outputs fixed. With rank deficiency the pseudoinverse gives
a least-squares solution. This experiment does not certify full row rank
or on-manifold status of the projected patch. Whole donor swap is an
on-manifold upper-control; the random-direction control matches the
projected patch norm for each paired case. No patch provides the baseline.

Clean held-out accuracy: 511/512, 511/512, 508/512; aggregate 1530/1536.
Initial state and seven recurrent-state linear probe accuracies:
1536/1536, 1342/1344, 1140/1152, 955/960, 761/768, 571/576,
382/384, 192/192. Probes are fitted once per state and seed.

| Arm | Counterfactual target correct /1692 | Other output bits correct /7828 | Target flips /1692 |
|---|---:|---:|---:|
| no patch | 13 | 7777 | 0 |
| whole donor | 1679 | 7777 | 1666 |
| probe patch | 838 | 7495 | 825 |
| norm-matched random | 73 | 7214 | 60 |

The probe patch exceeds the random control by 765/1692 = 45.21 percentage
points and reaches 49.53% target accuracy with 95.75% collateral accuracy.
The other-output measure compares predictions to donor truth; it is
not a pure invariance rate conditional on clean correctness. The clean
paired target count is 1679/1692 in each arm. The random control is one
direction per case, rather than a fully characterized null distribution.
Pairs and loop observations are dependent and only three model seeds
were fitted; no independent-case p-value or broad model claim is warranted.

Source SHA256: 3c0d5f274fd1c0e1371ca9fcaed9d0b2150998c149e14a83362c4e56759d6d4b

## Next experiment: GAME-COMP-04

Predeclare matched root-disjoint world families and loop budgets. Separate
the actual model's available future observation rank from probe rank and
causal effect. Test full donor, probe-directed, shuffled label, null-space,
norm-matched random and nonlinear donor-aligned patches. Record per-loop
clean accuracy, target changes conditional on clean success, other-output
invariance, patch norm, activation-distribution distance and probe matrix
rank/condition number. Use full donors to test the entire state interface,
and check for alternate paths or unpatched KV memory before attributing
causal effect to a specific recurrent state. Run root- and seed-level
statistics; freeze patch selection on development roots. Bring the test
to actual looped transformers only when the loop adapter and state
capture/replay are instrumented. Keep CPU-only until that gate passes.
