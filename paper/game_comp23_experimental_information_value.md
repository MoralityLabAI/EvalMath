# GAME-COMP-23: experimental information value after a certified refutation

Evidence: 72 fresh finite permutation worlds, 56 eligible refutation roots,
112 matched continuation streams, 448 completed continuations, and 16
terminal screening certificates. No learned-policy fit, GPU, LLM inference,
or Lean kernel proof.

## Model-relative experimental information

Let H be the minimal behavioral quotient of a compatible completed world,
identified by its equivalence relation on physical states, rather than by
arbitrary class labels. Let Y be the output of a proposed unknown transition.
Under a finite weighted hypothesis ensemble, let p be the distribution of
H and p_y its conditional distribution given Y=y. Define Gini uncertainty
J(p)=1-sum_h p(h)^2. The expected information gain about the quotient is

    I_Q = J(p) - sum_y P(Y=y) J(p_y)
        = sum_y P(Y=y) ||p_y-p||_2^2.

The second equality follows from p=sum_y P(Y=y)p_y, expansion of the
squared norm, and cancellation. Thus I_Q is nonnegative and is zero
exactly when H and Y are independent on the ensemble support. It equals
the expected improvement in quadratic (Brier) prediction risk for H.
It is not a guarantee of fewer experiments to certify the quotient.

A response-diversity score J(P(Y)) can prefer a nuisance experiment.
For eight equally weighted worlds with four instances of each of two
hypotheses, a binary response revealing the hypothesis has I_Q=1/2 and
response diversity 1/2. An independent four-valued response, each value
occurring once in each hypothesis, has I_Q=0 and response diversity 3/4.
Both scores are exact rational quantities. Conversely, a response that
uniquely identifies every sampled completion achieves maximal empirical
I_Q, even if its apparent association with H does not transfer to other
compatible completions. High empirical score can therefore reflect the
finite sample rather than robust experimental utility.

## Protocol

Use the six-register, four-permutation-action GAME-COMP-21 oracle with
known observation table, affine proposal repair, exact universal closure,
forward/inverse distinctions, and bounded coarsening verification.
Fresh distinct seeds 72700..72771, 18 roots each for quadratic, sparse,
opaque and clustered-sparse generators. Base ranks 2,3,5 balanced within
each family. These are new roots of existing generators, not new domains.

Screen each root on the same fixed checkpoint schedule: first closed but
not certified candidate and 25%, 50%, 75%, 87.5% of full permutation
acquisition cost, when closed. At each such checkpoint spend up to 32
search nodes. Stop at the first compatible coarsening refutation.
If the candidate is certified before a refutation, exclude that root
from the matched continuation comparison and audit its terminal certificate.
The selection is conditional on this screening policy.

For each eligible root freeze its partial injection, compatible repaired
candidate, one refuting completion and checkpoint metadata. Use two
deterministic pseudorandom streams per root. Construct 16 compatible
completions per stream:
- repaired candidate and refutation anchors;
- four randomized completions preserving the candidate's quotient;
- four randomized completions preserving the refutation's quotient;
- six unrestricted compatible completions.

Conditional completion construction matches unused quotient blocks of
equal size, then assigns remaining physical images by randomized
bijections. For unrestricted completion use the singleton partition.
Compute the actual minimal quotient of every sampled completion:
preserving a supplied congruence need not make it minimal. All samples
satisfy the partial injection and permutation promise. Equal sample
weights define an intentionally constructed empirical mixture, not a
posterior or uniform sample of distinct quotient hypotheses.

For each still-unknown transition compute I_Q and response diversity
exactly using fractions. Compare four first decisions:
- target: the ordinary targeted acquisition rule;
- witness: choose a random unknown cell where the repaired candidate and
  refuting completion differ;
- response: maximize response diversity, then I_Q, then lexicographic cell;
- quotient: maximize I_Q, then response diversity, then lexicographic cell.

The response and quotient arms share the exact same ensemble and scoring
budget. The cheaper controls need no ensemble. Each arm acquires one
selected transition and continues with the same GAME-COMP-21 structural
scheduler, absolute unresolved-pair threshold 32, and 32-node proof cap.
Use a separate common continuation random seed per matched stream.
Adaptive draw consumption can diverge after different first actions.
The outcome is sampled downstream policy cost, not an optimal policy value.

Charge remaining transition acquisitions plus 0.25 times remaining proof
nodes. The common screening prefix and already-paid proof are excluded
from branch comparisons. Separately measure process CPU time for query
selection and the continuation. Ensemble scoring incurs no extra physical
queries or proof DFS nodes. CPU time includes prefix reconstruction and
online work but excludes the common screen, world generation and final
independent audit. These are descriptive measurements in a cheap simulator,
not external-experiment latency measurements.

## Results

72 screened roots: 56 refuted, 11 resolved by forced distinctions and 5
certified by bounded search. Eligible counts: quadratic 14, sparse 11,
opaque 18, cluster 13. Each has two streams and four complete branches.

| Arm | Remaining queries (112 episodes) | Proof nodes | Mean priced cost | Mean CPU seconds |
|---|---:|---:|---:|---:|
| target | 15460 | 250 | 138.59375 | .43844 |
| witness | 15439 | 184 | 138.25893 | .44860 |
| response | 15528 | 228 | 139.15179 | .46811 |
| quotient | 15528 | 228 | 139.15179 | .46942 |

| Arm | Root wins/ties/losses vs target | Mean gain | Stratified bootstrap 95% gain interval |
|---|---|---:|---|
| witness | 23/16/17 | .33482 | [-1.62723,2.35056] |
| response | 8/33/15 | -.55804 | [-1.14068,-.01563] |
| quotient | 8/33/15 | -.55804 | [-1.14068,-.01563] |

Average the two streams within each root and resample roots within
generator family, 5000 bootstrap samples. These are descriptive intervals
conditional on the chosen generators and screening policy, without
multiple-comparison correction. Removing the single largest witness gain
leaves a mean gain of -.19545 across the remaining 55 roots. The sampled
witness advantage is small and uncertain.

| Family | Target | Witness | Response | Quotient |
|---|---:|---:|---:|---:|
| quadratic | 98.61607 | 98.05357 | 99.86607 | 99.86607 |
| sparse | 143.73864 | 146.79545 | 143.87500 | 143.87500 |
| opaque | 223.97917 | 223.81250 | 223.97917 | 223.97917 |
| cluster | 59.06731 | 55.87500 | 60.00962 | 60.00962 |

All 112 ensembles contain 16 distinct physical transition tables.
109 contain only two distinct minimal quotient hypotheses; three contain
three. The two ensemble policies select the same cell on 110/112 streams
and have identical terminal cost totals. Mean ensemble generation and
scoring CPU time is .02938 seconds per stream, charged to either ensemble
policy in the CPU comparison. The witness arm has the lowest priced cost;
target has the lowest mean measured CPU time.

| Arm | Mean empirical quotient information | Mean response diversity |
|---|---:|---:|
| target | .269515 | .792271 |
| witness | .367885 | .917411 |
| response | .430664 | .936593 |
| quotient | .431780 | .936314 |

The ensemble successfully maximizes its stipulated information objective
but fails to improve the downstream cost of obtaining a certificate.
Physical completion diversity did not produce much quotient diversity.
The anchor-conditioned construction and response-based tie breaks are
possible causes of the near-equivalence of the two ensemble arms.
The result does not rule out more diverse hypothesis generation,
out-of-sample information scores, or direct certification-cost objectives.
No new training export is made from these evaluation roots.

## Audit and reproduction

Independently verify 1792 compatible completions using reverse-product
distinguishability to reconstruct their quotient equivalence relations.
Recompute 19344 candidate-query scores by the posterior squared-distance
identity rather than the original Gini calculation. Check chosen cells,
anchor compatibility, the strict refutation coarsening, trace responses,
and terminal universal closure and minimality. Replay recorded bounded
proof attempts and structural policy decisions using the existing solver.

464/464 terminal certificates passed: 448 branch continuations and
16 terminal screening outcomes. 346 distinct terminal certificates,
331 forward, 81 inverse, 52 coarsening. Independent coarsening audit
used 4521 search invocations. 7803 common screening cells and 61955
extension cells checked; 64 screen proof attempts and 926 continuation
decision events reconstructed. The verifier does not independently replay
every ordinary targeted query or the ensemble sampling randomization.

Run from the scripts directory, Python 3.13.5, NumPy 2.3.5 and
scikit-learn 1.8.0:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp23.py --out /tmp/gamecomp23 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp23.py /tmp/gamecomp23 --workers 4

The campaign writes atomic per-root checkpoints and accepts --batch.
Use a new output directory for an independent rerun. Timings and
receipt hashes can vary. The streaming execution interface rejected
the first launch; ordinary local subprocess execution completed.
No paid inference and no GPU use.

SHA256:
- game_comp23.py 909d287faab9a3a49daa1b00d1adef22b8b45ad5ac259e59e72f524f38c0046e
- verify_game_comp23.py 9fdd7c9da3afbb6a10d05dbe28f6ff489f92c8b3a4f9f036852feaa6aae4d16b
- receipt.json 761722e2cc2536a4491455e8d486390ab54f41afb1392e785d06bb41615a8ec7
- audit.json 79774ede6b0416d162d759385f6bf7f5150c4d9043d075690431b574ea43820f

## GAME-COMP-24

Move from physical completion sampling toward direct quotient hypothesis
generation and robust certificate utility. Search for multiple distinct
feasible coarsenings under a fixed node budget, construct several
compatible completions per coarsening, and compare query scores on
disjoint completion samples. Include an exact small-world reference and
an observation-only minimax split control. Separately evaluate whether a
query reduces unresolved closure obligations or expected downstream
verification cost. Predeclare new root groups and retain the ordinary
target and single-witness controls; require audited certificates.
Do not equate empirical information gain with guaranteed acquisition
savings.
