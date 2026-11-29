# Family 380: certificate-first research gyms

Development-only, exact finite fixtures. Run from repository root with Node 18+:

```sh
node gyms/Family380/run.mjs
node gyms/Family380/static_baseline.mjs
```

No GPU, model calls, weights, hidden split, or dependencies. Source functions were executed in a V8 JS isolate before committing. Repository-wide Python/Lean CI and standalone Node CLI replay are still pending. Arithmetic in the certificate paths is integer/BigInt (the illustrative coupled-sign check uses exactly ordered small floating values; its mathematical version is rational). The standalone gym location avoids modifying existing modules/receipts.

## Sources and scope

- [Kalai, 2026-11-28](https://gilkalai.wordpress.com/2026/11/28/the-polynomial-hirsch-conjecture-is-false-and-other-big-news-on-linear-programming/)
- [OpenAI LP manuscript and source](https://github.com/openai/math/tree/main/preprints/Strongly-polynomial-linear-programming-November-24-2026)
- [Extremal prices theorem and proof overview](https://github.com/openai/math/blob/main/preprints/Strongly-polynomial-linear-programming-November-24-2026/build/overview.tex)
- [OpenAI Hirsch manuscript and source](https://github.com/openai/math/tree/main/preprints/Superpolynomial-graph-diameter-of-simple-polytopes-November-24-2026)
- [Lean formalization scope/comparators](https://github.com/openai/math/blob/main/lean/docs/380.md)

The upstream rational RAM formalization covers feasibility and optimization certificates, polynomial instruction count and polynomial intermediate bit lengths. The paper also claims real-coefficient LP and convex QP, deterministic mean-payoff games in strongly polynomial time, and rational stochastic games in polynomial bit time. The latter extensions are not listed as formalized in the scope document. Hirsch is formalized for bounded simple rational polytopes, including low-dimensional face moves and objective-gap-separated vertices. A long path under one pivot rule does not establish a large graph diameter. A strongly polynomial algorithm need not be a practically fast solver. We reviewed statements/scope and selected proof primitives, not the entire upstream proof or a Lean replay.

## Results and boundaries

| Gym | Finite check | Boundary |
|---|---|---|
| HIRSCH-01 | d=2..12, least-index improving pivot walks 2^d−1 edges, endpoint distance 1, cube diameter d; exact objective enumeration | Klee–Minty control, not the new high-diameter construction |
| COMP-LP-01 | five positive row scales, primitive row keeps optimum 17; largest coefficient 4101 bits becomes 5; pairwise magnitude ordering checked, addition counterexample | does not implement the general LP algorithm or prove bit-independent read cost |
| EXTREMAL-01 | 64 hypotheses, 125 prices, 8 possible answers; minimax version-space 64/64, 234 total queries under one-step adversary; exhaustive all-legal-answer tree worst 7 | restricted positive one-slot-per-coordinate finite family; exponential version space; not upstream price algorithm |
| EXTREMAL static | 1,792 incompatible pairs, 19 fixed queries suffice and some transcript needs 19 | greedy set cover baseline, not optimal nonadaptive complexity |
| FIXPOINT-01 | scalar affine contractions b=4,8,16,32,64, k=12; 12 exact bisection steps, ordinary iteration lower bound from Bernoulli | scalar; naive independent bisection fails for coupled contractions |
| STOCH-GAME-01 | 64 seeded 18-node acyclic dyadic games; 64 verified policy/value certificates, 64 mutations rejected | DAG only; no cyclic mean-payoff or general stochastic-game solver |

## Mathematical interfaces

For polytope P, traversal cost measures edges or legal face jumps; certificate cost measures independent exact verification of a primal/dual pair, improving ray, or Farkas witness. Compare both against the shortest path and a general-purpose LP baseline. Future HIRSCH work must extract the actual rational high-diameter family from the paper and certify adjacency and distance on small parameters, recording construction costs and any infeasible enumeration.

A decision quotient Q may merge x,y only if each registered decision predicate agrees. Rank compression preserves pairwise order among the supplied scalars; it does not preserve arbitrary sums. Positive row scaling preserves Ax<=b and transports a dual multiplier by its inverse. Measure input, quotient, provenance and reconstruction bits plus all arithmetic/control work separately. Add ill-conditioned nonscaling controls and sign-dependent compression failure cases.

EXTREMAL protocol: hidden sign h_i and positive integer demand a_i∈{1,2} per coordinate. At price p, every maximizer of a_i−h_i p_i with nonnegative surplus must receive label h_i; other labels are arbitrary. Retain exactly the hypotheses consistent with every reply. A terminal x must satisfy all surviving demands, not just the hidden one. For fixed-query comparison, pair separation is sufficient: incompatible signs cannot both survive when some queried price admits no common label. Report query count, query bits, answer bits, version-space work and final verification. Future generalization: both slots, missing support, ties, mixed demands, nuisance labels, larger R and dimension, all legal adversaries; retain failures, compare nonadaptive, minimax, random, coordinate heuristics and learned policy under matched information.

FIXPOINT: contraction factor 1−2^−b. For a coordinate of maximal error, the residual moves toward the fixed point; local coordinate signs away from maximal error may mislead. Scalar bracket is safe; coupled vector case requires sound global cuts or the actual upstream price theorem. Count oracle bits and calls, not only iterations. Add coupled affine maps and adversarial ties; prove a posteriori certificate with a known contraction factor and exact residual.

STOCH: DAG Bellman equalities and action inequalities are independent exact certificates by backward induction. Extend to cyclic discounted rational games by enumerating tiny policy pairs and solving rational policy systems; certify optimal actions and residual exactly, test ties and nearly absorbing transitions. Then evaluate general mean-payoff with the upstream method, rather than infer it from DAGs. No claim about real Backgammon state space.

## Prospective model experiment contract (not run)

Independent unit: fresh generator world (and distinct model training seed where trained-model causality is claimed). Repeated queries, loop depths, alternative doses and tokens are clustered. Primary: certificate-valid success under fixed oracle-call and token/compute budgets. Separate secondary endpoints: number of calls, bit cost, verifier work, wall time. BPD physical intervention: same actual activation displacement and source-safe first-pass information; compare analytical selector, ordinary recurrent policy, shuffled matched-dose sham, equal-time fixed-depth, and version-space structural ceiling. Meaningful minimum: proposed +8 percentage points root-level success at equal budget, subject to calibration and prospective freeze. Planned comparisons: primary adaptive-vs-strongest matched baseline plus predefined controls; familywise Holm. Require 59 independent sham roots for 95/95 sample-max floor, then run EvalMath strict preflight on independent development effects; compute required confirmation n only after calibration. Current n_units=0 neural roots, n_cases=0 neural cases; dose/sham/power unavailable; no confirmation roots generated or opened; all finite fixtures selection-exposed. Verdict EXACT_FINITE_DOMAIN / MODEL_CONFIRMATION_BLOCKED. No neural mechanism claim; no paid rollouts authorized by this protocol.


## Exact rational extension and public-only export

```sh
node gyms/Family380/extended.mjs
node gyms/Family380/extremal_public.mjs
node gyms/Family380/extended.mjs --jsonl > family380-public.jsonl
node gyms/Family380/extremal_public.mjs --jsonl >> family380-public.jsonl
```

The extension evaluates 1,024 exact policy systems over 32 public five-vertex cyclic discounted stochastic games. All 32 have verified Bellman value/action certificates and reject the forged value. This is exponential policy enumeration, not the general polynomial-time solver. It also checks 32 coupled rational three-dimensional affine contractions: 864 posterior residual bounds, 946 correct maximal-error-coordinate signs, and 364 misleading non-maximal-error-coordinate signs. Some coordinates are tied for maximum error, explaining the count. All exact computations use reduced BigInt fractions. The public export contains 82 packets after removing six duplicate single-coordinate prompts; the two-coordinate R=3 generator contributes 19 distinct transcript-prefix packets (11 minimax queries, eight terminal certificates) across 36 hidden worlds, maximum four queries against the specified one-step adversary. Total: 101 public packets. The two-coordinate maximum is not a complete all-adversaries proof. No confirmation partition is generated. The final deduplication is a source-level edit after the initial V8 run; replay both CLI commands before ingestion. Treat the synthetic exact teachers as environment verifiers, not independent model results.
