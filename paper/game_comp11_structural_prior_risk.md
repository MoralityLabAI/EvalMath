# GAME-COMP-11: risk-gated structural priors and sparse semantic failures

Evidence: elementary finite algebra, exact finite-population risk calculations,
72 deterministic worlds, 3456 query-policy episodes, independent trace audit.
No model inference, Lean kernel proof, or commercial game-engine experiment.

## Structural promise

Every function on b binary inputs has a unique multilinear algebraic normal
form over GF(2), coordinatewise for a vector-valued output. For a function of
degree <=d, the coefficient of monomial indexed by S is the XOR of values at
all masks contained in S. Querying all masks of Hamming weight <=d determines
every coefficient, then the entire function. The cost is sum_{i=0}^d binom(b,i)
state/action entries per action; the output vector is returned in one query.
For b=6 and four actions this is 28 (affine), 88 (quadratic), 168 (cubic),
256 (unrestricted). These are sufficient interpolation counts, not universal
lower bounds under additional invertibility or other structure.

A nonzero scalar multilinear polynomial of degree <=d on b bits has weight
at least 2^(b-d), for 0<=d<=b. Induct on b, writing f(x,t)=g(x)+t h(x).
If h=0, the weight doubles the lower-dimensional weight (or is trivially
at least one when d=b). If h!=0, its degree is <=d-1 and for each x with
h(x)=1 exactly one of f(x,0),f(x,1) is one. The induction bound on h
gives the result. A nonzero vector-valued difference has a nonzero scalar
coordinate, hence the same lower bound on differing inputs.

Under a trusted degree<=2 promise, a wrong affine candidate for at least
one six-bit action disagrees on at least 16 transition entries across the
table. A quadratic candidate fitted under the same promise is exact.
Without a degree promise, sparse exceptions invalidate this argument.

## Risk gate

Fix a candidate table conditional on all previously observed data.
Reject immediately on any known contradiction. There are U unseen cells.
If the candidate has >=m disagreements, all are in the unseen set.
Draw a uniform sample of k distinct unseen cells without replacement,
independently of the hidden table conditional on the available history.
The probability of missing every discrepancy is at most

    C(U-m,k) / C(U,k),

with value zero if m>U (the bad event is impossible) or k>U-m.
Choose the smallest k with this ratio <=alpha; use exact rational
arithmetic. Stopping on the first detected disagreement does not change
the no-disagreement acceptance event. Subsequent fitting may use revealed
validation cells, but each candidate is fixed before its own fresh sample.
At most two candidates are tested, each at alpha=1/40; by conditional
probability and a union bound, the probability of accepting a table with
>=m errors is <=1/20, under the stipulated randomized sampling protocol
for a fixed true table. This is a repeated-procedure guarantee, not a
posterior probability that the accepted table is correct. The fixed
pseudorandom streams in the experiment illustrate the protocol; they are
not adversarially secret samples or a proof of its sampling assumption.

For U=228 the m=16 gate requires 46 validation cells; the m=1 gate
requires 223. The latter cannot guarantee exact correctness with
probability one. An unrestricted transition table can differ only on an
unseen entry. Even with a trusted permutation promise, two unseen inputs
in the same action allow an undetected output transposition, so exact
table identification may still require nearly complete inspection.

## Experiment

Use GAME-COMP-10 indexed reset/transition oracle, free observation table,
one charged query per newly revealed state/action pair. Six public binary
coordinates, 64 states, four actions. For each base rank 2,3,5 and four
seeds (71120..71123, 71130..71133, 71150..71153), construct six variants:
- linear: fresh GAME-COMP-10 linear conjugated permutation;
- affine: nonzero constant XOR in each action's output;
- quadratic: one action precomposed with reversible two-input AND shear;
- opaque: nonlinear random relabeling of a linear world;
- sparse2/sparse8: one action's outputs exchanged at disjoint pairs
  of input masks of weight >2, altering exactly 2/8 entries and preserving
  all affine and quadratic fitting points.

The base rank describes the unmodified world; modified worlds can have
different true quotient sizes. All 72 full tables are permutation actions.
For each root and each of 16 deterministic validation-stream seeds,
compare three policies. Fit affine by 28 queries; if not accepted,
fit quadratic by the 88-point total fitting set (reuse revealed cells).
Reject known contradictions before sampling. If both candidates fail,
inspect remaining cells. The fixed-16 policy samples 16 fresh cells
per candidate (or all remaining if fewer); risk16 uses the m=16 gate;
risk1 uses m=1. All share candidate fitting and fallback. No oracle
labels, hidden family or gold partition are passed to the policy.
The oracle table is accessible to the evaluator in-process; this is
a simulated interface rather than a security isolation test.

Independent exact-degree controls fit both candidates without
validation and score against full tables; all 24 linear/affine roots
reconstruct at 28 queries and all 12 quadratic roots reconstruct at
88 queries. On each quadratic root the affine table has exactly
16 disagreements. Sparse variants disagree on 2 or 8 cells with
both fitted candidates, by construction.

No trained policy or cross-world learning; the 16 streams per root
and related variants reuse seeds and are not independent world samples.
No statistical significance claim is made from treating episodes as IID.

## Results

Each family/policy cell comprises 192 episodes, aggregate 1152 episodes
per policy. The empirical counts below are accepted erroneous tables
(any error), accepted tables with >=16 errors, and wrong behavioral
quotients (equivalence relations, not labels).

| Family | Fixed16 mean q / wrong quotient | Risk16 mean q / wrong quotient | Risk1 mean q / wrong quotient |
|---|---:|---:|---:|
| linear | 44.00 / 0 | 74.00 / 0 | 251.00 / 0 |
| affine | 44.00 / 0 | 74.00 / 0 | 251.00 / 0 |
| quadratic | 88.49 / 47 | 126.80 / 5 | 252.48 / 0 |
| opaque | 256.00 / 0 | 256.00 / 0 | 256.00 / 0 |
| sparse2 | 71.60 / 167 | 137.51 / 125 | 256.00 / 0 |
| sparse8 | 131.23 / 113 | 227.56 / 30 | 256.00 / 0 |

| Policy | Mean queries | Any table error | >=16 table errors | Wrong quotient |
|---|---:|---:|---:|---:|
| fixed16 | 105.89 | 342 | 62 | 327 |
| risk16 | 149.31 | 162 | 7 | 160 |
| risk1 | 253.75 | 0 | 0 | 0 |
| exhaustive reference | 256 | 0 | 0 | 0 |

Risk16's seven large-error acceptances occur on quadratic roots.
The gate targets large disagreements and therefore does not bound the
160 wrong-quotient count. Risk1 had zero observed errors in this panel;
the procedure still has nonzero theoretical false-acceptance risk.

Sparse violations are the critical semantic failure mode. On root
71120 (base rank 2), changing 2/256 entries increases the true quotient
from 4 classes to 28, while both degree candidates retain 4 classes and
merge 276 inequivalent unordered state pairs. Across all 12 sparse2
roots, the affine candidate has 31..276 false-merge pairs and no false
splits. The candidate quotient is wrong on every sparse2 root despite
99.21875% transition accuracy. Exact continuation equivalence is sensitive
to rare reachable exceptions; one-step table accuracy cannot substitute
for a semantic certificate.

## Reproduction and audit

    mkdir -p /tmp/gamecomp11
    OPENBLAS_NUM_THREADS=1 python scripts/game_comp11.py --out /tmp/gamecomp11/receipt.json
    python scripts/verify_game_comp11.py /tmp/gamecomp11/receipt.json

Independent standard-library verifier reconstructs polynomial coefficients
via the subcube XOR formula, checks transition truth, query uniqueness,
candidate hashes, stage fit sets, observed contradictions, exact minimal
risk-gate sizes, validation traces and fallback. It computes inequivalence
via pair-product fixed point rather than partition refinement. Passed 72
roots, 144 promise fits, 3456 episodes, 5256 stages, 586306 charged query
cells, 3678 risk-gate checks. It audits the finite records, not the
statistical randomness of the deterministic pseudorandom streams.

SHA256:
- game_comp11.py 13b00ba1acab64e8b7db202f4409b22a02847f3c21370a49a3a61949e8c417b9
- verify_game_comp11.py a09ab9ebae1fd635473965544fc43e7dc885d4e2b72630e0189fa16e59818653
- game_comp10.py d1a9869d907a3efda949269624a8420d1c67fcd9b9415d40ce3d85ba5c78299e
- receipt.json 34a49467d9ee71e600cf961874b29dae3a614bc782ac941d8276171fd6cdc50a

## GAME-COMP-12: semantic certificates over partial permutation tables

Target the desired quotient directly, instead of certifying every physical
transition. Under the explicit promise that each action is a permutation,
the unseen inputs of an action must map bijectively onto its unused outputs.
For a proposed partition, enumerate the possible successor classes of
unqueried inputs using that constraint. Check closure for every compatible
completion, including observations and already known transitions. Combine
that universal closure certificate with witnessed distinctions between
proposed classes to certify minimality. Discover counterexamples by
constructing a compatible completion that violates closure. Compare query
cost against full-table discovery, risk-gated structural priors and
promise-aware active queries, including sparse counterexamples. This
follow-up is specified, not yet implemented.
