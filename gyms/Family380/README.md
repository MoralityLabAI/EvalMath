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


## Second pass: upstream construction primitives and source replay

On 2026-11-29 we executed the committed source blobs directly in an isolated V8 runtime, including both exporters with their CLI argument values. All six source files passed the checked assertions; 101 distinct public inputs and 101 distinct IDs were emitted after deduplication. This is source replay with simulated Node argument/output objects, not a hosted Node job.

```sh
node gyms/Family380/hirsch_tracer.mjs
node gyms/Family380/extremal_market.mjs
```

**HIRSCH-02.** Reproduces the tracer in [recursion.tex](https://github.com/openai/math/blob/main/preprints/Superpolynomial-graph-diameter-of-simple-polytopes-November-24-2026/build/sections/recursion.tex), on the trivial signature: x in [0,s+1], J+1 fresh coordinates z_i >= f(x), f(x)=sum_{k=1}^s max(0,x-k). Each floor is the maximum of k*x-k(k+1)/2 for k=0..s. Every vertex must have every z_i at its floor; away from a mark and endpoints the active rows have rank at most J+1 < J+2. Thus the vertex list is complete. For a pair of distinct vertices, the smallest common face is determined by the intersection of their tight rows; its dimension is ambient dimension minus their exact rank. Consecutive vertices share one independent floor row per coordinate and a one-dimensional face. Nonconsecutive vertices share no tight rows. All 35 tested configurations (J=1,2,3,4,8; s=1,2,4,8,16,32,64) have endpoint graph distance s+1 even with face jumps of dimension <= J. Largest: dimension 10, 587 inequalities, 66 vertices, 65 moves, 2080 nonadjacent pairs with common-face dimension 10. These polyhedra are unbounded and degenerate at internal marks; no superpolynomial diameter claim. The full recursive scheduler, numerical layers and bounded simple transfer are pending.

**EXTREMAL-02.** Replays the one-expert-per-hypothesis market from [prices.tex](https://github.com/openai/math/blob/main/preprints/Strongly-polynomial-linear-programming-November-24-2026/build/prices.tex). Enumerates every nonempty subset of signed slots and integer demand assignment in [-R,R]. Includes tied extrema, absent slots, zero and negative demands, both signs of a coordinate. Minimize the weighted sum of max surplus/outside-option utilities. Clipping each price to [-R,R] cannot increase any expert utility. In dimensions 1 and 2 the arrangement separating active options consists of coordinate lines and lines y_i +/- y_j = integer. The clipped arrangement vertices have half-integral coordinates; enumeration of the doubled integer grid is an exact minimizer search. With eta=1/2, wealth update is integer multiplication by 1,2,3 with an omitted common denominator 2. Assert the wealth inequality simultaneously for every label at each selected price. Run 2m+1 rounds with (3/2)^m > number of hypotheses, then verify coordinate medians against every surviving hypothesis. Results: (N,R)=(1,1): 15 hypotheses, 15 rounds, 19 certified completed trials, 6 incompatible hidden-condition stops, 582 wealth checks; (2,1): 255 hypotheses, 29 rounds, 20 certificates, 6 stops, 2352 checks; (2,2): 1295 hypotheses, 37 rounds, 16 certificates, 10 stops, 2412 checks. All 30 unrestricted label-policy trials had nonempty surviving sets and valid certificates. A stipulated hypothesis can become inconsistent when both signs are required at a tied extremum. Such stops are recorded, not discarded as successful trials. This is a finite, exponential expert implementation and sampled transcript replay. Initial larger enumeration exceeded the execution time limit; final sample uses all 15 hypotheses for N=1 and 16 evenly spaced hypothesis indices per N=2 configuration. The four-slot polynomial algorithm remains unimplemented.

### Exact source replay provenance (Git blob SHA)

| file | blob |
|---|---|
| run.mjs | e424e12baff9327b3d968f2497b851ea951a980b |
| static_baseline.mjs | fc4084303f18f15121e15cb9b08e47db0137bb21 |
| extended.mjs | 21f004264fe3c747f1695bd193c1bb5a0d2b2f9d |
| extremal_public.mjs | dd8a7e466376b0e831258b088b1bd4646e75387d |
| hirsch_tracer.mjs | c3cd141eb93bd088df459886239a9ea7edca1c76 |
| extremal_market.mjs | 8407f032a46f4cad533be1daeb29a837b8a8c6ac |

No native model experiment, protected evaluation access, or paid API calls. Hosted generic CI was green on the previous EvalMath head, but does not alone demonstrate these new standalone scripts were replayed. All current results retain exact finite-domain evidence class.


## Third pass: EXTREMAL-03 compressed four-slot market

Source: [prices.tex, betting on a few slots and running the markets](https://github.com/openai/math/blob/main/preprints/Strongly-polynomial-linear-programming-November-24-2026/build/prices.tex).

```sh
node gyms/Family380/cell_moments.mjs
node gyms/Family380/implicit_market.mjs
node gyms/Family380/market_1d.mjs
```

**Exact cell counting.** A structural group has four demand variables plus an optional pivot guess. Cells are bounded integer difference systems x_i-x_j<=c, with a distinguished constant zero coordinate. Close the difference-bound matrix with Floyd-Warshall; infeasible negative cycles have zero moments. For an eliminated variable, choose the first maximizing lower and first minimizing upper affine bound, partitioning the remaining integer points with strict ties encoded by c-1. Projection uses the closed submatrix. Sum each polynomial over the integer range via its discrete antiderivative S_p(t+1)-S_p(t)=t^p, including negative endpoints. At fixed dimension <=5 and fixed initial degree <=1 the number of branches, polynomial degrees and number of arithmetic operations are bounded independently of R; BigInt bit work still depends on input/output bit lengths. Tests: 120 direct-enumeration cell comparisons (65 nonempty), max 42 recursive calls; unconstrained and weakly ordered five-variable boxes at R=10^30 both checked against closed-form counts, with six recursive calls each. No enumeration in the large range.

**Implicit expert utility and feedback.** Price coordinates are doubled, so comparing option utilities translates to integer difference inequalities even at half-integral thresholds. For utility/subgradient, partition by first maximizing option; its affine coefficients follow from the count and first moments. For the update, partition by maximizing option with least feedback payoff (first tie after payoff), including the outside option. Refining observed gains is sufficient to keep per-expert wealth constant on each live cell. All eight probe-level aggregate value/subgradient/wealth comparisons and all 29,768 individual wealth comparisons match explicit experts across three selected structural groups, R=1,2 and four fixed probes. At R=2, 6,875 experts occupy 91 nonempty cells after four probes. This is a cell count comparison, not a measured speedup or memory ratio. For one four-slot group at R=10^30, (2R+1)^4 experts aggregate exactly and split into five nonempty gain cells. Fixed prices need not satisfy the market nonincrease condition.

**Recursive split and recombination primitive.** A two-internal-node, one-probe-each example uses c=1/16384 and eta=1/16, with fixed proposals and feedback and an unchanged investment at the leaf. Parent-market and child-return cells are intersected exactly. With common denominator 16*16384^2, all 7,442 per-expert combined numerators and total wealth agree with explicit updates. At R=2 this uses 34 nonempty recombined cells. This tests the wealth algebra, not the theorem's probe schedule or oracle success. Full recursion requires a price-history-specific optimizer and feedback adapter.

**Specialized optimizer.** The two one-coordinate groups each repeat one sign four times, with group-uniform wealth. All six small exact minimizers agree with full grid enumeration, including the leftmost optimum and worst-tie wealth inequality for both labels. R=10^30 with relative wealth 3:1 requires 102 binary-search iterations / 201 objective evaluations. Doubled optimum 1614447011914422945963366869540. Search uses convexity of the discretized one-dimensional objective; per-evaluation work uses the exact cell moments. This is not a general implicit LP solver.

**Theorem boundary.** The paper's complete algorithm uses all structural groups, history-based threshold estimates, recursive investments and a separation-oracle bit-polynomial LP optimizer. Its internal branching constant is r=2^19+1; even tiny N makes the literal schedule impractical. The current code supplies exact component tests and a narrow optimizer, not a run of the full theorem algorithm, nor a new complexity improvement over the paper. Future work: affine separation oracle with an exact multidimensional optimization backend, independent certification of chosen optimal vertices, full recursive feedback/median plumbing, practical schedules with explicit empirical status, matched compute comparators, and only then a learned selector. No native-model or neural causal result. All development inputs are public, no held-out roots, no paid rollouts.


## Fourth pass: EXTREMAL-04 fixed-dimensional market minimization and recursive pilot

```sh
node gyms/Family380/market_solver.mjs
node gyms/Family380/recursive_pilot.mjs
```

The reusable market_engine.mjs implements compressed counts, affine epigraph cuts, exact least-payoff directional gains, and fixed-dimensional nested convex search on doubled-integer prices. With a half-integral history, all utility comparison hyperplanes are coordinate pins or signed coordinate differences with integer offsets. Fixing a prefix of half-integral prices and restricting the remaining coordinates to a half-integral box preserves half-integral arrangement vertices: a connected signed-equation component is either pinned or contains an inconsistent-sign cycle that pins twice a coordinate. Thus the continuous partial minimum over each remaining box is attained on the half-integral grid. Partial minimization is convex, and binary search of adjacent samples recursively gives the lexicographically first box optimum. At fixed N this uses O((log(B+1))^N) objective evaluations, not polynomial dependence on variable dimension. All search points have doubled-integer coordinates; no arbitrary rational ellipsoid oracle is implemented.

An independent global optimality check evaluates directional derivatives for every v in {-1,0,1}^N. The directional derivative is minus the weighted least active payoff. Within a cone ordering signed absolute coordinates, all active option slopes (0 and signed coordinate vectors) retain their order. Each direction is a nonnegative combination of nested signed indicator rays of this cone, so the derivative is linear on the cone and nonnegativity on its rays proves global optimality. The exponential 3^N direction check is intended for small fixed-dimensional markets. For these experiments, repeated-sign positive-wealth zero-threshold groups ensure coercivity. A directional certificate establishes global optimality of the returned point, while lexicographic priority is proven within the searched box only.

All four explicit comparator markets match exactly: asymmetric 2D (11 compressed evaluations /25 explicit grid points), pivot and wealth history 2D (16/81), larger R=2 2D (20/81), coupled 3D (36/125). Independent explicit expert calculations agree for all 54 ternary directional gains, each nonpositive. These counts are objective calls versus grid points, not time or memory measurements.

**Reduced recursive pilot.** Seven selected groups at N=2,R=1 (891 explicit experts; four zero-threshold repeated-sign groups, one mixed group, two threshold groups), with all 255 full-slot hypotheses in the external verifier. Compressed cell intersections implement the paper's c=1/16384, eta=1/16 investment and return formula exactly. The child receives wealth proportional to the parent (normalizing its common denominator leaves market choices unchanged). Parent feedback is sign(child return - proposal), or the actual queried label at equality. Leaf return is the coordinatewise median of the three proposals; an internal node returns the median of its odd number of children. Recombination uses a common exact dyadic denominator and checks nonincrease of total wealth at every probe. The deterministic oracle picks a label maximizing the number of consistent hypotheses. Compare schedule [3,1,1] with flat 9 probes, with matched actual query counts and the same group pool. This is one selection-exposed deterministic comparison, not a statistical sample.

| Metric | recursive | flat |
|---|---:|---:|
| queries | 9 | 9 |
| exact market certificates / wealth checks | 9/9 / 9/9 | 9/9 / 9/9 |
| objective evaluations | 150 | 121 |
| peak cells | 35 | 31 |
| returned doubled prices | (0,0) | (-1,-1) |
| surviving hypotheses | 98 | 35 |
| violated survivors | 63 | 0 |
| max doubled surplus | 2 | 0 |
| joint certificate feasible | false | true |
| final nonempty certificate valid | false | true |

All nine recursive queries remain at the origin. The flat market finds informative prices and a valid final median. This is a negative result for this reduced schedule and selected groups. The theorem's prescribed depth/branching/full expert pool are not used, so this result neither contradicts nor reproduces the theorem. No causal model claim, paid rollouts, or protected roots. Next steps: compare predeclared budget allocations with more lower-level probes, measure actual computation and state size, and add certificate-aware fallback/early-stop controls without exposing hidden hypotheses to the policy. New code was run in a V8 isolate; native Node CI not yet confirmed.


## Fifth pass: EXTREMAL-05 budget allocation and novelty fallback

Run `node gyms/Family380/novelty_pilot.mjs --summary`. The exact explicit-expert reference matches the EXTREMAL-04 891-expert roster and 255-hypothesis verifier. It uses doubled integer prices, nested convex search, all nine ternary directional optimality checks, and exact BigInt wealth. Both model and compressed-runtime conclusions remain untested. We preserve the explicit reference as an independent small-world baseline.

Actual caps are 9 and 15 queries. All depth-three schedules have odd branch counts and their total query counts are matched: [3,1,1] and [1,1,7] at nine; [5,1,1], [1,7,1], [1,1,13] at fifteen. Three deterministic public oracle rules choose a nonempty continuation: largest survivor count, positive-label preference, and one seeded legal-label rule (seed 38005). The verifier alone maintains surviving hypotheses. Pure novelty chooses an unqueried grid point nearest the certified flat optimum (L1 distance, lexicographic tie); off-optimum updates have no wealth-nonincreasing guarantee. Fallback observes repeated identical (price,label) pairs, maintains a flat shadow market from actual transcript queries, aborts recursive work after two or three consecutive identical observations, and spends remaining queries on that flat market. Its replay at off-optimum prices is not guaranteed to conserve wealth. All arms account for objective evaluations, directional checks, expert gain/utility terms and recombination. Both the recursive returned median and the pooled median are scored. No wall-time or byte claims. The 39 runs and three oracle rules are selection-exposed, correlated deterministic development fixtures, not independent research roots.

| queries | policy | valid median /3 | feasible transcript /3 | mean objective calls | mean distinct prices |
|---:|---|---:|---:|---:|---:|
|9|flat|2|3|94.33|2.33|
|9|novel flat|2|3|93|9|
|9|recursive root|1|1|150|1|
|9|recursive bottom|1|1|200|1|
|9|repeat2 fallback|2|3|138.67|2.33|
|9|repeat3 fallback|2|3|132.67|2.33|
|15|flat|3|3|162.33|3|
|15|novel flat|2|3|161|15|
|15|recursive root|1|1|252.33|1|
|15|recursive middle|1|1|296|1|
|15|recursive bottom|1|1|350|1|
|15|repeat2 fallback|3|3|228.67|3|
|15|repeat3 fallback|3|3|219.67|2.67|

Query novelty alone does not guarantee a good median. The fallback restores flat behavior at extra objective cost. Native recurrence remains untested.

## Sixth pass: EXTREMAL-06 consistent demand envelope

Run `node gyms/Family380/envelope_campaign.mjs`. This imports the exact novelty reference, replays all 39 traces, and executes the finite envelope tests and adaptive query audit. Source functions executed in V8; the Node import wrapper and hosted workflow still need native replay.

### Algebraic lemma

Represent absent slots by negative infinity. For any nonempty collection of hypotheses consistent with a fixed transcript T, their componentwise maximum is also consistent: at every queried price, a maximizing nonnegative surplus of the maximum comes from a hypothesis attaining that same maximum there, hence carries the required correct sign. The maximum demand vector A(T) over all consistent hypotheses is thus the greatest consistent hypothesis. A certificate for A(T) is exactly a certificate for every consistent hypothesis. The all-absent vector denotes an empty surviving family. A(T) alone preserves terminal certificate feasibility; it does not replace the full transcript for future consistency (the family is generally not downward closed).

For each observed (doubled price y, label z), let t = max(0, max over correctly labeled present slots of (2a_s-h y_i)). Every wrongly labeled present slot must satisfy 2a_s-h y_i < t. Hence cap it by floor((t+h y_i-1)/2) or remove it when the cap is below -R. Starting at the all-R vector, simultaneously apply all these monotone upper caps until unchanged. This terminates on the finite lattice and preserves every genuinely consistent hypothesis below the current cap. The fixed point is itself consistent, establishing that it equals the greatest envelope. A verified previous-prefix envelope may be used as the initial cap for the extended transcript. The implementation never needs the explicit hidden hypothesis list to compute A(T); enumeration is an independent verifier only. Finite descent is pseudopolynomial in R. Replaying opposite labels at zero in one coordinate reduces both upper demands from R to -1, taking R+2 synchronous passes including the final no-change pass. At R=1024 this takes 1026 passes. No bit-polynomial extractor claim.

A nonempty envelope admits a certificate iff each coordinate with both signs present satisfies a_minus+a_plus<=0. Absent bounds impose no condition. Choose any price in each resulting closed interval. Exact construction takes linear work in N given the envelope. Tests: 424 exhaustive two-query transcripts in N=1,R=1,2; 384 additional seeded prefix comparisons in N=2,R=1,2 and N=3,R=1; 808 exact comparisons total, 804 nonempty, 391 feasible. All incremental updates match cold recomputation and explicit enumeration. On the existing novelty traces, 477 extra transcript-prefix checks match exact survivor counts; 5 invalid medians become valid certificates, taking overall 24/39 to 29/39. The ten other transcripts are jointly infeasible. At nine queries the flat, novel-flat, and both fallback arms all reach 3/3 exact terminal extraction; all reduced recursive schedules remain at 1/3. At fifteen queries flat/novel/fallback each reach 3/3, all reduced recursion schedules remain 1/3.

### Midpoint query policy and bound

For both present signs, choose doubled price y_i=a_plus-a_minus. This equalizes doubled surpluses at a_plus+a_minus. For a one-sided slot choose the doubled price at its demand; with no slots choose zero. Let C be the maximum of zero and all two-sided conflict sums. If C>0 then the maximum surplus at the query is C, and every coordinate attaining C has both signs tied. Every possible label assigns one wrong sign at each such coordinate. A consistent updated envelope cannot increase any demand, and at each previous maximum-conflict coordinate it must decrease at least one demand by one integer (or remove a slot), because otherwise that wrong slot remains at the nonnegative global maximum. Thus the new maximum conflict is at most C-1, regardless of response. Initially C<=2R, so the policy reaches a jointly feasible nonempty envelope in at most 2R queries whenever the transcript stays consistent with at least one hypothesis. This bound is exact in the worst case for the policy: if every reply is positive and the hypothesis containing all positive slots at demand R is retained, the negative bounds decrease by precisely one per query from R to -R. The policy is independent of N in query count, but linear in R and therefore not polynomial in the bit length of R. Extractor computation has a separate range-dependent cost.

Exhaustive all-admissible-answer trees: (N,R)=(1,2) worst 4, 7 internal states and 8 terminal leaves; (2,1) worst 2, 5 internal states and 16 leaves; (2,2) worst 4, 45 internal states and 136 terminal visits; (3,1) worst 2, 9 internal states and 64 leaves. No failure. Terminal visit counts can include repeated states. All-positive lower-bound traces reach 2R queries at N=1,4,8,16 with R=16,8,4,2 respectively. One-step envelope minimax over the small half-grid also succeeds in all nine deterministic trials, but matches midpoint query counts with many more candidate envelope solves (e.g. 202 versus two actual updates at N=2,R=1). The midpoint policy uses only public transcript and its computed envelope. Its certificate oracle is a strong exact structural baseline for neural/recurrent query-selection experiments.

### Follow-up

Max-atom / min-max difference constraints are the natural route for accelerating greatest-envelope computation: express each bad-slot cap as a max of constant and shifted good-slot demands. Solve with a range-bit-sensitive algorithm and independently certify feasibility and greatestness; preserve the R+2 pass lower bound for naive descent. Evaluate a log-range query policy against the exact 2R midpoint control and the upstream four-slot market. No claim of a new strongly polynomial algorithm, general LP solution, or trained-model mechanism. The experiments use selected expert groups and a single legal-label RNG seed. No protected data or paid inference.


## Seventh and eighth passes: graph envelope and recursive slice bisection

Run `node gyms/Family380/graph_slice_campaign.mjs` and `node gyms/Family380/hybrid_query.mjs`.

### EXTREMAL-07: exact witness search for rational-price transcripts

Represent a query with integer numerators p and positive common denominator D, so its scaled surplus at slot s=(i,h) is D*a_s-h*p_i. In a consistent hypothesis every present wrongly labeled slot has surplus strictly below max(0, maximum correctly labeled surplus). Select one witness (outside option or one present correctly labeled slot) per query. It is sufficient that it dominates every wrongly labeled present slot; it need not dominate the other correctly labeled slots. This is a disjunction over N+1 choices per query. For outside, the upper bound on a bad slot i is floor((signed_p_i-1)/D); for a selected good slot j it is a_j+floor((signed_p_i-signed_p_j-1)/D). Absent is negative infinity, and an absent witness forces all dependent bad slots absent.

Each fixed choice system is a directed difference-constraint graph with a constant zero source and edges from the source imposing a_i<=R. The shortest-path distances are the greatest finite upper bounds. Any reachable negative cycle forces its vertices and descendants absent. A bound below -R also forces absence, propagated to descendants. The resulting vector satisfies all selected constraints and dominates every assignment satisfying them. Starting from the unrestricted graph, branch only on a query violated by the current greatest solution; try the outside option and every currently present good slot. Every consistent assignment under the node must satisfy one of these choices. A branch with upper envelope dominated by the accumulated consistent join may be pruned. Each leaf solution is consistent with the full transcript; join closure establishes correctness of the accumulated result. All-absent means no nonempty consistent hypothesis. For T observations the worst branch count is exponential in T, bounded by the depth-T witness tree; each graph solve is polynomial in N,T and integer bit lengths. The operation bound has no dependence on the numerical magnitude R. This is not the upstream strongly polynomial algorithm. Node cap is explicit.

Exact audit: 712 half-grid tests against synchronous descent and explicit hypotheses; 640 also against complete witness enumeration. Mean 8.334 search nodes, max 115. An additional 144 arbitrary rational-price prefix checks (denominators 1,2,3,4,8), 108 with complete witness enumeration, plus 60 slice-generated prefix checks all agree with explicit hypotheses. The opposite-label-at-zero slow-descent example at R=1,1024,10^30,10^100 always gives envelope (-1,-1) in 7 graph nodes and 70 relaxations, rather than R+2 synchronous passes. A separate R=10^30 extreme-price fixture exercises absence propagation. These are exact operation counts, not timing claims.

### EXTREMAL-08: recursive slice-bisection lemma

For integer signed demands in [-R,R], define L(R)=ceil(log2(4R+2)). We give an integer certificate in [-R,R]^N for every transcript-consistent hypothesis using rational queries. The empty dimension or R=0 is trivial. This argument is an independent fixed-dimensional derivation for the gym; priority or equivalence to existing literature has not been checked.

Fix the last coordinate at k/2 for integer k in [-2R,2R]. For any consistent original hypothesis h, let t=max(0, max surplus of its last-coordinate slots at k/2), with max of an empty set interpreted as negative infinity. Then 0<=t<=2R. For its remaining slots define integer shifted demands a'_s=2(a_s-t), in [-6R,2R]. If these slots are nonempty, they form a valid smaller hypothesis. Every query p' to the reduced oracle is implemented as the full query (p'/2,k/2), returning only the first N-1 labels. If a shifted surplus maximizes at a nonnegative value, the corresponding original surplus is at least t and dominates every last-coordinate surplus. Thus the reduced hypothesis is consistent with every such reduced answer whenever the original hypothesis is consistent with the full transcript.

Apply the inductive solver in dimension N-1 and range 6R. Its certificate p' implies all other original surpluses <=t at (p'/2,k/2); the statement is vacuous if the other slots are empty. Make one more full query there and read only the final label. Every last-coordinate slot with maximal nonnegative last-coordinate surplus is now a global maximizer and must be correctly labeled. This implements the one-dimensional extremal oracle for the last-coordinate projection of every fully consistent original hypothesis.

Bisection starts with virtual doubled endpoints lo=-2R-1 carrying positive orientation and hi=2R+1 carrying negative orientation. Query the integer midpoint of the doubled endpoints using the slice construction. Replace lo on positive, hi on negative. No monotonicity of the arbitrary full label vector is assumed. When hi-lo=1, no consistent original hypothesis can have both last-coordinate demands with positive sum: for such a hypothesis the maximal last surplus is always positive and its integer switching threshold a_plus-a_minus must be strictly between the two bracket endpoints, which is impossible. For a hypothesis having nonpositive sum (or only one slot), a positive label at actual lo implies a_minus<=-lo/2 if the negative slot exists, since otherwise the positive slot would need even larger positive surplus. Likewise a negative label at actual hi implies a_plus<=hi/2. Virtual endpoints give these bounds from [-R,R] directly. Since the demands are integers, the unique integer x=floor(hi/2) in [lo/2,hi/2] meets every last-coordinate demand of every fully consistent hypothesis. Now fix x and call the inductive solver once more on the remaining original coordinates in range R, unscaled. Their nonnegative maximizers are global since last-coordinate surpluses are nonpositive. Concatenate the reduced certificate with x.

Consequently Q(0,R)=Q(N,0)=0 and, for R>=1,

Q(N,R) <= L(R)*(Q(N-1,6R)+1)+Q(N-1,R).

The code computes the recurrence as an upper bound and checks actual queries against it. For fixed N, this is O_N((1+log R)^N). Query denominators divide 2^N, numerator bit lengths are O(log(R+1)+N), and fixed-dimensional computation outside the oracle is polynomial in log(R+1). Dependence on N is substantial; this does not improve the paper's variable-dimension bound. The implementation has an explicit query cap.

Exact audit: all admissible answer transcripts for N=1,R=1,2,4,8 terminate with verified certificates, worst 3,4,5,6 queries respectively. Twelve further deterministic sampled oracle trials (N,R)=(1,16),(2,1),(2,2),(3,1) all satisfy every explicitly enumerated survivor, with respective worst sampled counts 7,21,32,174. Quarter/eighth-price queries are supported. Large all-positive oracle fixtures have a nonempty fixed positive-slot hypothesis and include the all-R corner query, which independently suffices to certify the returned all-R vector: N=1,R=1024,10^30,10^100 use 13,102,335 queries; N=2,R=1024,10^30 use 221,10914 queries. The graph solver verifies the corner observation; these large trials do not exhaust all answer paths.

Hybrid dispatcher chooses the smaller of 2R (midpoint) and the slice recurrence. Ten small explicit tests pass. Its first tested power-of-two R preferring slice is 4,64,4096,262144,33554432 for N=1..5 respectively. This is a certified-query-bound selection, not measured speed selection. Midpoint uses the original capped synchronous descent and is still subject to its work cap. All algorithms preserve original oracle semantics; no model/paid calls or protected test roots. V8 source tests passed; hosted Node replay pending.


## Ninth pass: EXTREMAL-09 certified slice reuse and coordinate-block elimination

Run `node gyms/Family380/slice_reuse_campaign.mjs all` (or `dominance`, `small`, `warm`, `wide`). Uses the exact graph envelope and slice-bisection components. V8-executed source tests pass; hosted Node replay is pending.

### Dominance certificate

For full rational query q, focus coordinates F, and public transcript T, test whether every T-consistent hypothesis has every nuisance (outside F) surplus <= max(0, focus surpluses). A counterexample exists iff some present nuisance slot j has strictly positive surplus and strictly dominates all present focus slots. With scaled prices p and denominator D this requires a_j >= floor(signed_p_j/D)+1 and, for each focus slot i that is present, a_i <= a_j + floor((signed_p_i-signed_p_j-1)/D). Add these directed difference constraints to the witness-search graph. For each fixed graph its greatest upper solution satisfies the required positive lower bound iff any assignment does; prune otherwise, search until a valid witness or proof of absence. A node cap produces UNKNOWN, never a positive certification. A supplied sound envelope may skip impossible nuisance witnesses. Exhaustive parity: 192 cases (70 certified, 122 genuine counterexamples), max 21 witness-search nodes; with node cap 1, 69 UNKNOWN, all definite answers agree. This supports arbitrary focus subsets, including empty focus for global certification.

### Safe caps and reuse

Four synchronous rational cap sweeps from a sound upper vector either produce a consistent greatest envelope or a still-sound (possibly inconsistent) upper bound. If not exact, attempt graph search with cap; on cap, keep the sound upper vector and count all work. A coordinate whose upper bounds are jointly satisfied by an integer price can be frozen permanently, because future observations only shrink the consistent family. Freeze all such coordinates at once. Their surpluses are nonpositive, so the remaining-coordinate oracle inherits the extremal rule. In a slice, try the previous certified prefix, current upper-envelope midpoint and zero in that order (deduplicate candidates). Recheck dominance against the *current* public transcript and proposed full price; only a definite certificate permits skipping the lower-dimensional subsolver. If all candidates fail or are unknown, use the original inductive shifted-demand solver. Fix a focus coordinate by its reliable bisection bracket or a verified upper bound. Order unresolved coordinates by reverse index, greatest opposing demand conflict or least conflict. Initial virtual brackets are unchanged for fair ablation. Exactness follows from the dominance lemma and prior slice argument, not from any learned heuristic. A graph timeout/cap cannot authorize reuse. The terminal certificate may be valid even if the upper vector is not exact. Worst-case oracle savings are unproved; fixed-dimensional original slice recurrence is a reference bound and graph work can remain exponential in transcript length.

### Public finite ablation

54 runs: 3 dimension/range pairs (2,1),(2,2),(3,1), 3 oracle response rules (max-survivor, positive preference, seeded legal seed 38009), 6 policy arms. Explicit hypotheses are used only by the external response environment and verifier. All 54 outputs satisfy all remaining hypotheses. Default four sweeps, graph cap 5000. Counts across nine fixtures per arm:

| arm | queries | graph nodes | cap row checks |
|---|---:|---:|---:|
| original slice | 587 | 0 | 0 |
| reuse only | 296 | 366 | 4435 |
| block only | 312 | 0 | 2577 |
| joint reverse | 250 | 366 | 2130 |
| joint max conflict | 242 | 362 | 2118 |
| joint min conflict | 242 | 362 | 2118 |

All exact envelopes from bounded sweeps checked against explicit reference: 768 comparisons across sweep counts 0,1,2,4; 595 exact, all sound. No envelope graph caps in the 54-run small campaign. Joint max saves 345/587 oracle calls (58.77%) relative to slice, not to the much cheaper 2R midpoint bound at these small ranges. Graph nodes and row checks are separate computational units, not measured wall time. Ordering from empty history is initially symmetric. To exercise ordering, three *selected* asymmetric one-observation histories are frozen in the campaign; two response rules each, 18 runs, all valid. Subsequent query sums by order: reverse 409, max conflict 326, min conflict 399. Largest-conflict ordering improves these selected aggregates, but seeded legal cases favor min conflict. No universal ordering claim.

### Large-range stress and cap ablation

All-positive 2D oracle retains a fixed hypothesis with two positive slots at R. Independent fresh cap propagation on the entire transcript verifies both returned prices R, with no dependence on a final all-R query. At cap 1000, compare zero sweeps vs four:

| R | original slice queries | zero-sweep adapted queries | zero-sweep graph nodes incl caps | four-sweep adapted queries | four-sweep graph nodes | four-sweep row checks |
|---|---:|---:|---:|---:|---:|---:|
| 1024 | 221 | 28 | 7622 | 27 | 1 | 507 |
| 10^30 | 10914 | 207 | 96622 | 206 | 1 | 31415 |

Zero-sweep graph envelope caps: 6 and 95, fully counted (6000 and 95000 visited nodes). Four sweeps eliminate these caps on this fixture, with one dominance node and no envelope graph solves. Query reduction at 10^30 is ~98.11%, 53x fewer calls. This favorable all-positive trace is not a worst-case complexity result. One-node cap fallback in the small max-survivor case yields a valid certificate at 21 calls, seven unknown dominance checks, six capped envelope searches. No protected roots, model inference, or paid calls. Next: reuse via proof-carrying interval cuts and test cross-focus block dominance on heterogeneous ranges; compare all policies to midpoint/hybrid rather than only slice, record total compute and memory.


## Tenth/eleventh pass: exact interval dominance and amortized slice caching

Run `node gyms/Family380/interval_campaign.mjs all` (modes audit/small/wide/dense). All committed source functions were replayed in V8; the native Node import/CLI and hosted CI are not verified here. Cache policies are opt-in (`intervalCache:true` eager or `intervalCache:"lazy"`); the previous pointwise default is unchanged.

### Interval theorem and witness compression

Fix all nuisance prices and one focus coordinate f. Prices have a positive common denominator D; vary only the integer numerator k of f over an inclusive integer interval [L,U]. For a present nuisance anchor slot j, let M=D*a_j-signed_p_j. It dominates the focus strictly and positively iff M>0, k>=D*a_plus-M+1 whenever the positive focus slot is present, and k<=M-D*a_minus-1 whenever the negative focus slot is present. Thus each consistent hypothesis and nuisance anchor determines one (possibly empty) integer unsafe interval. The union over hypotheses and anchors is exactly the unsafe region. A disconnected safe region is possible; testing endpoints cannot certify the interior.

For one fixed transcript-witness graph let A be its greatest upper solution as in EXTREMAL-07. If A_j is absent or M<=0, this anchor is impossible. Otherwise set a_j=A_j and all other slots initially absent. Propagate backwards along every selected edge u->v of weight w: a present v requires present u and a_u>=max(-R,a_v-w); the root remains zero. A_j is feasible by construction. Every newly required slot is an ancestor of j; shortest-path closure on this set yields the least anchored assignment in at most 2N+1 sweeps. This assignment is below A and satisfies the selected graph. To see that it maximizes the unsafe interval, take any graph-feasible h with h_j present, let delta=A_j-h_j, and on h's support form b_i=min(A_i,h_i+delta). The directed difference inequalities are preserved by common translation and componentwise min (the upper-root bounds are enforced by A). Then b_j=A_j. The least anchored assignment is <=b, and any present focus slot in it has a_i-A_j<=h_i-h_j; absent focus slots impose no restriction. So its nuisance-positive unsafe interval contains every graph-feasible unsafe interval for this j.

At each search node compute this anchor and its interval. Prune empty intervals or intervals already covered by previously verified unsafe witnesses. If the anchored hypothesis satisfies all public observations, add its interval with that witness. Otherwise branch on one violated query, choosing outside or each feasible good slot as the dominating witness. Completeness follows from the same disjunction as the envelope graph. Combine all unsafe intervals, return their complement as the safe region. Range-dependent enumeration of focus prices is unnecessary. Branching can still be exponential in transcript length; the node cap returns UNKNOWN and no authorized safe interval. The stored receipt records the public prefix, nuisance vector, denominator, focus, safe/unsafe intervals, witnesses, and operation counts. It is replayable evidence, not a standalone succinct formal proof.

240 public exact audit cases: 2220 enumerated price points, 1858 unsafe /362 safe, 13 mixed regions, 2020 individual unsafe-witness point checks. Compare against explicit hypotheses and pointwise graph dominance at every point. Common upper envelope computation is outside the two compared verifier counts. Separate pointwise checks use 6101 graph nodes; one interval partition per case uses 619 nodes and 1419 anchor relaxations. Max 38 interval nodes. Under a one-node cap, 83 cases return UNKNOWN with no safe intervals; all completed cases match full results.

Fixed interior-hole fixture: N=2,R=1, focus 0, nuisance price 0. Four observations at (x,y) with x in {-4,4}, y in {-2,2}, label (-sign(x),sign(y)). 115 consistent hypotheses. Safe doubled-price regions [-4,-2] and [2,4], unsafe [-1,1]. The witness (negative focus demand 0, positive focus demand 0, negative nuisance demand 1, positive nuisance absent) shows the interior failure. Boundary ties are safe under the strict nuisance-dominance rule.

### Cache, online overhead, and lazy promotion

A cache is keyed by focus and all fixed nuisance numerators on the doubled grid. A verified safe interval remains safe after additional observations shrink the hypothesis family; unsafe intervals are NOT reused as negative certificates on newer prefixes. On a cache miss, the eager mode first checks the sound upper cap for globally nonpositive nuisance surpluses, otherwise obtains the full interval partition. UNKNOWN falls back to pointwise verification, then the original slice solver if needed. Cheap cap certificates authorize the entire focus domain. Lazy mode instead collects successful singleton point certificates at two distinct focus prices, and permits one interval promotion per key using at most the cumulative graph nodes of these successful checks, also capped by the usual node budget. If promotion is unknown, revert to pointwise. Proof and use records bind the prefix index and exact nuisance vector. Replaying explicit hypotheses at proof creation independently checks all cached safe points and the complement of full interval proofs; each cache use is matched to the next actual query.

Nine small-world paired fixtures (N,R)=(2,1),(2,2),(3,1), each max-survivor, positive preference, seeded legal (38009). All 27 arm runs valid; all three arms have identical query traces, 242 queries per arm.

| policy | graph nodes | graph relaxations | anchor relaxations | interval calls | hits |
|---|---:|---:|---:|---:|---:|
| pointwise | 362 | 18645 | 0 | 0 | 0 |
| eager | 1748 | 104459 | 15268 | 23 | 4 |
| lazy | 362 | 18645 | 0 | 0 | 1 |

All have 2118 cap row checks. Eager: 17 proof records (14 full interval), 113 independently checked price points, 4 audited cache uses. Lazy: 7 proof records, 23 checked points, 1 audited use; no interval promotion on these short traces. Eager construction is a negative result for this online workload. At N=2,R=1024 and 10^30, the selected all-positive fixture retains the previous 27 and 206 oracle calls respectively in every cache arm; both cache arms get 10 and 99 hits, all from one globally safe upper-cap proof, independently verified by fresh cap propagation. These wide cases demonstrate safe reuse, not an additional query improvement.

### Amortization fixture with actual nontrivial interval promotion

At N=2 and each R=16,1024,10^30, put C=R/2 and X=2R+C+1. Observe the four queries (x,y) with x=+-X, y=+-2R and labels (-sign(x),sign(y)). For either positive nuisance demand a_j at nuisance price zero, the two observations labeling that slot incorrectly force both focus demands >=a_j-C (the opposite nuisance surplus is negative). Therefore all |x|>=C are safe. The consistent witness a_j=R, both focus demands R-C, other nuisance absent shows that every |x|<C is unsafe. This proves the exact two safe components on [-R,R] without enumerating demands. The separate fixed-transcript workload checks 40 distinct alternating safe/unsafe prices, only positive facts may enter the cache. This workload exercises the same lazy promotion rule, but is not a live recursive query-policy run.

At each of the three ranges, pointwise needs 320 graph nodes/11000 relaxations; eager 34/600 (24 anchor relaxations, 19 hits); lazy 63/1646 (24 anchor relaxations, 18 hits, one successful promotion). All 360 decisions agree with the analytic partition. Node counts exclude bit arithmetic cost and overhead of storing/comparing receipts, not measured speed. Results support workload-adaptive promotion, with a high-reuse regime distinct from the sparse online regime. The synthetic dense workload and all other fixtures are public and selection-exposed. No independent statistical roots or native-model evidence; no paid inference.

### Committed source replay provenance (Git blob SHA)

| file | blob |
|---|---|
| envelope_graph.mjs | b2351e3c39551a62e706c37c0844d7b26e2de6a8 |
| slice_bisection.mjs | d9ab8c2ce6fb4eadc505610dea5c98169f73d342 |
| slice_reuse.mjs | 2ec99dcc708d2b4b8a314bf0306d155d724379b5 |
| interval_audit.mjs | ac236a648f217579efd808d26591cd26fe8a5d28 |
| interval_amortization.mjs | 961f170fa66a2bbb1451d3b281243111c5fa90c1 |
| interval_campaign.mjs | 2987da686069ffe431c75e6dce63975cd875bd49 |

Next mathematical questions: (1) extend interval certificates to polytopes in several varying focus coordinates, using the anchored witness to describe an unsafe region by linear strict inequalities; (2) certify cache transport under changing nuisance prices and support; (3) bound amortized proof cost using actual bit work and storage, compare lazy promotion against pointwise and midpoint/hybrid. Neural proposal/verification must preserve the exact soundness gate.


## EXTREMAL-12/13: universal polyhedral frontiers and incremental repair

Run `node gyms/Family380/polyhedral_campaign.mjs all` (modes audit/regions/transport/dense/repair). All source functions in this pass were executed in V8; native Node import/CLI, hosted CI and wall-clock measurements remain unverified.

### Exact multidimensional dominance

For a transcript-consistent hypothesis, nuisance slot j, and rational query p/D, write signed_p_i=h_i*p_coord(i). An unsafe point has a present nuisance anchor j with D*a_j>signed_p_j and D*(a_i-a_j)<signed_p_i-signed_p_j for every present focus slot i. Thus each anchored witness gives a polyhedral unsafe region for arbitrary focus and nuisance prices. With fixed nuisance prices, the intersection with an integer numerator grid box is itself an integer axis-aligned box.

For each fixed witness graph, the greatest upper solution and anchored minimum from EXTREMAL-11 produce an anchor demand A_j and relative demands on the focus slots simultaneously dominating every graph-feasible witness for j. The same proof applies with every coordinate other than the anchor coordinate treated as potentially focused. In particular, for a graph-feasible h with h_j present, translate its present demands by A_j-h_j and cap componentwise at the greatest graph solution A. The result satisfies all difference constraints, has anchor A_j, and its relative demands do not exceed those of h. The minimal anchored vector is below that translated vector. A missing slot acts as negative infinity. This proves that one anchored vector dominates the unsafe region of every graph-feasible hypothesis for j, for every rational price vector and applicable focus set.

Search branches on any transcript constraint violated by the anchored candidate. Retain only genuine transcript-consistent witnesses. A record covers another record for the same anchor if its anchor demand is >= and all its relevant relative demands are <=, with absence lowest. Prune dominated candidates, remove dominated records. A complete universal frontier covers every possible focus subset (both signed slots of each focus coordinate); a focus-specific frontier is restricted to its original focus. A complete frontier can classify arbitrary prices by comparing its recorded inequalities, without solving another graph. An incomplete frontier can witness unsafety but cannot certify safety by absence of a witness. Node and record caps are explicit. Worst-case branching and number of records remain unbounded by a polynomial here.

For fixed nuisance prices, subtract each clipped unsafe box from the current disjoint safe boxes by splitting at its coordinate boundaries. At most 2d fragments per intersected box in d focus dimensions. Return disjoint safe boxes and (possibly overlapping) unsafe witness boxes; a box cap reports UNKNOWN without incomplete positive output. If known unsafe boxes already cover the entire domain, emptiness of the safe region is valid even for an incomplete frontier. No grid-point enumeration in construction. Neither the number of safe boxes nor the witness frontier size has a general small bound.

### Exact audit

96 deterministic public histories in (N,R)=(2,1),(2,2),(3,1); 1920 arbitrary rational-price classifications and 1920 focus-specific/universal comparisons, 2240 grid-point classifications in 192 block checks, 1906 unsafe-box witness checks, and 453 stored witness consistency checks all agree with explicit enumeration. Universal builds: 2361 graph nodes, 13 maximum final records (14 peak), versus 8538 pointwise graph nodes for those same 1920 decisions. Focus-specific construction costs are separate. One-node caps produce 1588 UNKNOWN and 332 definite classifications, all definite correct. One-box cap yields one UNKNOWN, 191 complete outputs. Random fixtures had at most one safe box; the structured stress fixture below exercises fragmented complements.

### Constructed polyhedral transport fixture

N=d+1, one nuisance coordinate, d focus coordinates. For each focus i choose C_i=floor(R/(2+i)), X_i=2R+C_i+1. Observe four prices for each i: focus i at ±X_i, nuisance at ±2R, other coordinates zero; labels correctly orient the far focus slot, and label the far nuisance slot incorrectly. For any present nuisance anchor a_j, its wrongly labeled surplus at its far observation is >=R. All other zero-price slots have surplus <=R; the opposite far nuisance/focus slots cannot dominate. Thus each focus sign must be present with demand >=a_j-C_i. The witness with a_j=R and all focus demands R-C_i satisfies all observations. At nuisance price p, select its sign opposite p. The unsafe union is precisely the open central box |x_i|<C_i+|p| for every focus coordinate. This proves the analytic region without enumerating the numerical range. Exact safe volumes and boundary samples pass at N=3,R=2,16,10^30 and N=4,R=16, with nuisance prices 0, ±floor(R/4), R. The N=3,R=16 and 10^30 fixtures have four safe boxes at zero nuisance price; N=4,R=16 has six safe boxes. Fragment counts are representation/order dependent, not connected-component counts. The universal and specific decompositions agree in volume and classification.

Dense workload of 64 decisions changing BOTH focus and nuisance prices at each R=16,1024,10^30: exact analytic classification agrees with both frontier modes and pointwise graph search. Each range has 36 safe/28 unsafe. Pointwise: 1259 graph nodes, 97381 relaxations. Universal: 80 build nodes, 3594 relaxations, 564 anchor relaxations, 8 records, 118 lookup comparisons. Focus-specific: 60 build nodes, 3084 relaxations, 462 anchor relaxations, 2 records, 118 lookup comparisons. These are operation counts, not timing or storage-byte ratios. The analytical workload is favorable and selection-exposed.

### Prefix binding and stale-negative fallback

Store an exact copy of the public transcript in the frontier. Verify that a new history extends it, comparing rational prices by cross multiplication and label vectors exactly. Any certified safe region remains safe under extension. A stored unsafe witness must satisfy every appended observation to support a counterexample. If only stale covering witnesses remain, return UNKNOWN; pointwise graph verification is an exact fallback. This handles both changed nuisance prices and arbitrary focus subsets in a universal frontier. Receipts are trusted products of the exact construction, not succinct proof objects secure against arbitrary forged records. No negative certificate is transported without revalidation.

72 public prefix frontiers, three appended observations each, 1728 classification checks: 447 certified safe, 665 revalidated counterexamples, 616 UNKNOWN (277 ultimately safe, 339 unsafe). All definite decisions agree with explicit enumeration. 54 deliberately altered prefixes rejected; 72 equivalently rescaled prefixes accepted. Pointwise-only 16542 graph nodes; build + exact fallback 1443+11779=13222 nodes, plus 3335 record comparisons and 2982 suffix checks. This demonstrates savings on the specified workload, with substantial unknown/fallback rate.

### Incremental dirty-anchor repair

Given a complete trusted prior frontier from an identical scope and an extended transcript, revalidate all old records against the suffix. If every record for an anchor survives, its old coverage is still exact: the new hypothesis family is contained in the old one, and all covering witnesses remain feasible. An anchor with zero old records is also clean. If at least one record becomes stale, rebuild that anchor from its root graph, seeding the search with surviving valid records for pruning. The completed repaired frontier is exact by the same cover proof as cold construction. Cap returns UNKNOWN, cannot be used as a complete prior. This does not rely on retaining all old hypotheses.

72 public histories, five incremental updates each, alternating universal and scoped frontiers. All 360 repairs mutually cover the corresponding fresh frontiers; 1800 extra explicit point checks and 1332 repaired-witness consistency checks pass. Cold: 10022 graph nodes/371002 relaxations. Repair: 4733/179613, plus 1366 suffix checks. 861 clean anchors, 459 dirty, 868 retained records, 498 stale. 131 zero-node repairs including all 72 deliberately duplicated final observations. Cap-one: 229 UNKNOWN and 131 exact complete; all complete covers match cold. All 72 modified prefixes rejected. No independent statistical roots or native neural performance claim. No protected data or paid inference.

Next: budget-aware promotion/eviction of universal vs scoped frontiers under changing workloads, exact incremental repairs as supervisor, and benchmark total bytes/BigInt bit work and wall clock rather than graph nodes alone. For learned recurrent policies use a separate proposal/verifier interface and compare the strongest exact repair and pointwise baselines.


## EXTREMAL-14: fitted frontier resource management and budget stress

Design frozen in [FRONTIER_CONTROL_REGISTRATION.md](FRONTIER_CONTROL_REGISTRATION.md) before scoring. Commands (Node >=18):

```sh
node gyms/Family380/frontier_control.mjs --summary
node gyms/Family380/frontier_control.mjs --jsonl > frontier-control-public.jsonl
node gyms/Family380/frontier_scope_audit.mjs
node gyms/Family380/frontier_budget_stress.mjs
```

All implemented source functions were executed in V8. Native Node CLI, hosted CI and wall-clock/resident-memory measurements remain outstanding. The logical work proxy charges graph relaxations, propagation checks, anchor relaxations, slot-scaled record comparisons and suffix checks, prefix checks, and ceil(serialized candidate bytes/32). The workload generation and independent explicit baseline are shared; pointwise receipts are computed once, then their logical reference cost is charged to every arm that uses pointwise fallback. This is not a measured runtime or bit-work comparison. Feature extraction, training, and controller prediction cost are separate. Each retained frontier uses a minimal ASCII JSON representation (status, N, R, focus, exact history, records); the cache cap is on serialized retained payload, not transient bytes or process RAM. Candidate construction and serialization work are charged even when rejected. Graph cap 3000 per build, 4096-byte retained limit in the frozen pilot. Pointwise reference classifications are independently verified by exhaustive hypotheses; policy never sees hidden demands or survivor sets.

Training: 24 workload roots, three epochs each, 72 observed training states and 288 exact action-cost labels; four separate ridge regressions on log1p(current-batch work), 17 source-safe features, 72 fitted coefficients including intercepts, 34 normalization values, ridge lambda 2; training log-cost RMSE 0.651916. Training action-label computation costs 384617 work units, 6743 graph nodes, 3168 logical reference decisions. Development: 12 distinct public seeds, three epochs per root, 396 decisions per arm. N=2,R=2 for sparse and N=3,R=1 otherwise (dimension/range confounded; no range generalization). Four workload types: sparse, focused, mixed, shifting scope. The training model is a fitted stateful cost selector, not a native recurrent neural model. Current batch is public; future requests are unavailable. Myopic oracle executes all actions and selects least current cost but reports only the selected action's cost, so its result is a privileged diagnostic, not an achievable runtime or global optimum.

| arm | work proxy | graph nodes | peak retained serialized bytes | correct | roots beating pointwise /12 |
|---|---:|---:|---:|---:|---:|
| point | 43356 | 917 | 0 | 396/396 | 0 |
| transport (build once, then transport) | 25582 | 342 | 1158 | 396/396 | 9 |
| universal repair | 36044 | 527 | 1781 | 396/396 | 6 |
| modal scoped repair | 27484 | 543 | 937 | 396/396 | 5 |
| heuristic | 27642 | 471 | 1628 | 396/396 | 6 |
| fitted | 26133 | 464 | 1224 | 396/396 | 6 |
| myopic diagnostic | 22037 | 409 | 1291 | 396/396 | 9 |

Fitted choices P/T/U/S = 7/7/3/19; 36 predictions, 2592 multiply-adds, plus feature extraction. Fitted reduces the declared work by 39.72% vs pointwise but costs 2.15% more than simple transport, the strongest tested fixed baseline. No scientific mechanism win. Workload-specific costs (sparse/focused/mixed/shift): point 1030/23923/9807/8596; transport 862/10340/7213/7167; scoped 1490/8162/10784/7048; fitted 1038/8162/9885/7048. No rejected builds at 4096. All 72 public training inputs are unique and all four candidate action receipts per packet verify; --jsonl exports training only, with three correlated epochs per workload root. No generated corpus committed.

### Cross-scope projection

The opt-in allowScopeChange flag generalizes exact dirty-anchor repair. For each target nuisance anchor j, old universal coverage includes all relevant relative demands. Old scoped coverage suffices if j was a nuisance there and every target relevant focus coordinate lies in the old focus. A universal target requires all coordinates other than j's. Reproject the full surviving witness onto the new relative coordinates, then Pareto-prune. If the old scope covers the anchor and all its records survive the appended history, its target projection is exact without search (absence of any old record also remains sound). If scope coverage is incomplete or a relevant old record becomes stale, seed target search with the projected still-consistent witnesses and rebuild that anchor. Dropped anchors become irrelevant. Soundness follows from relative-demand cover monotonicity under coordinate restriction; completeness for rebuilt anchors follows from the original graph proof. This never claims that an arbitrary scoped frontier covers a larger focus. Prior history binding is unchanged, and incomplete prior frontiers are rejected.

36 public histories, 180 cross-scope transitions, 1440 explicit point checks and 598 witness checks pass; mutual dominance cover agrees with cold rebuild. Cold 1619 nodes /34669 relaxations; cross-scope 1364/31253, plus 2008 comparisons and 127 suffix checks. 60 zero-node transitions; all 36 pure universal-to-scoped projections use zero nodes and aggregate serialized payload falls from 19092 to 11328 bytes. Cap-one returns 120 UNKNOWN and 60 complete exact covers. All 180 unauthorized scope changes (without opt-in) rejected.

### Post-exposure cache limit stress

Reuses the original public development roots and fitted parameters (trained at 4096 bytes), no new independent confirmation and no refitting. Smaller cap changes normalized cache-size feature distribution. All 30 arm/configuration combinations classify 396/396 and respect the retained serialized cap. The peak candidate payload can exceed the retained cap, so this is not a strict process-memory guarantee.

| retained cap | point | transport | scoped | heuristic | fitted |
|---:|---:|---:|---:|---:|---:|
|512|43356|89263|54783|67331|62834|
|1024|43356|44201|27484|37495|36117|
|4096|43356|25582|27484|27642|26133|

At 512 bytes transport rejects 30 builds; fitted rejects 22. At 1024 scoped fits (peak 937 bytes) and wins among these five arms; fitted rejects four. Cross-scope opt-in at 4096 changes scoped work from 27484 to 27715 and fitted from 26133 to 26256, despite fewer graph nodes; comparison/projection overhead outweighs savings on this workload. At 512, scoped work changes 54783 to 54762. Exact mathematical projection is useful, but always using it is not a guaranteed improvement. All results are descriptive and selection-exposed. No protected cohorts or paid inference. Next target: cap-conditioned admission policy that predicts whether a proposed frontier fits before construction, compare simple size bounds, cheap rejection, transport and fitted policies; then include measured time and memory under a real local Node runtime.


## EXTREMAL-15: cap-aware cache admission

Frozen design: [FRONTIER_ADMISSION_REGISTRATION.md](FRONTIER_ADMISSION_REGISTRATION.md). Run `node gyms/Family380/frontier_admission.mjs --summary`. The source was replayed after correcting the MAC accounting (blob c0d2d872861758fe536fcc5293f4dec463e92aae). The dedicated workflow family380-exact.yml runs the native Node campaigns and checks the public training export. Workflow completion is a separate evidence gate.

### Exact lower bound on admission bytes

For a proposed scope, a known-possible nuisance anchor must have at least one covering witness in every complete frontier. Before building, check the public transcript against each singleton hypothesis with demand -R and each stored prior witness. Every slot present in a still-compatible hypothesis is known possible. This gives a sound subset of the possible nuisance anchors; it need not be the entire set. Count a complete empty receipt's exact JSON metadata and history, and add one minimal-length record for each known possible nuisance anchor. The record retains its true slot index, all required relative slot indices, and 2N witness entries. Replace demand/relative/witness values by serialized "0", whose three characters are no longer than any encoded integer or null. Include brackets and comma overhead exactly. The result is a lower bound on the particular ASCII receipt representation in EXTREMAL-14, not a bound on process RAM or on all possible encodings. A lower bound greater than cap safely rules out complete admission. The learned size head is only an advisory veto, not a proof. Actual cache insertion still requires the exact complete frontier, byte measurement and retained-cap check.

### Public fitted pilot

Fresh train roots 38016000..38016023, public development 38016100..38016111, 4 caps (512/1024/2048/4096), three epochs per root. Train random-behavior trajectories separately by cap: 288 states, 1152 exact action-cost labels, 576 candidate-size labels (437 admitted, 139 rejected). 26 features, six ridge heads (four log1p work and two log1p bytes), 162 fitted coefficients, lambda 2. Fit cost RMSE by head P/T/U/S: 0.5933/0.5761/0.5480/0.5496 in log units; size heads 0.1254/0.1383. Training cost labels: 1639323 work units, 31012 graph nodes, 3956 precheck compatibility calls. These are offline costs. Features use only available public history, request batch, existing receipt and cap. No future batch or exact candidate results used at decision time. All nine arms use identical exact final verification semantics. The diagnostic myopic arm has privileged current counterfactual work and charges only the selected action, so its cost is not achievable by its literal implementation.

| cap bytes | point | transport | universal | scoped | cap-band | cost-only | hard-gate | size+hard gate | myopic |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|512|53933|100675|105021|73746|53933|59158|56245|53941|53023|
|1024|53933|42677|63111|42093|42093|37260|37260|33441|26958|
|2048|53933|35216|41054|42093|35216|38063|38063|38063|25196|
|4096|53933|35216|41054|42093|35216|35328|35328|35328|25196|

Each cell sums the deterministic work proxy over 12 paired workload roots, 396 decisions. All 14256 decisions in 432 arm/root/cap runs are correct and all retained serialized payloads fit their caps. All six heads are computed per fitted prediction, i.e. 5832 multiply-adds per cap (36 predictions), plus normalization and feature extraction; the actual label-compatibility prechecks in the size-gate arm are 368/549/564/555 by cap. These costs are reported separately, not charged to the graph/serialization work proxy. Therefore 20.55% lower proxy at 1024 versus strongest tested fixed scoped, and 3.41% aggregate proxy improvement versus cap-band (160773 vs 166458), are not net measured speedups. At 512 pointwise remains superior including overhead; at 2048/4096 transport wins. Cost-only attempted 4 rejected builds across caps, hard-gate 3, size+hard gate zero (68 attempted builds, all fit). Strong baselines remain important.

Separate gate diagnostic on fixed random-behavior states of the fresh development roots, 72 build candidates per cap: at 512, 53 rejected by actual insertion, exact lower bound rules out 38 with zero false rejects; combined gate rules out 48 failed builds and 2 admissible builds, misses 5 failures. At 1024, 16 fail, combined gate rules out 9 failures and 2 admissible builds, misses 7 failures. At 2048/4096 all 144 candidates fit and no gate rejection. Byte-prediction MAE by cap: 86.45/95.94/90.49/89.51. Overall diagnostic avoids 57 of 69 failed builds, denies four fitting builds, misses twelve failures. The executed policy happens to attempt zero failed builds; the classifier does not guarantee this in general. The hard bound had zero false rejections in all audited states. Development roots are public, correlated across caps/arms, and not sealed scientific confirmation. Workload generation, all-action oracle, feature work and training costs have the limits described above. No native-model causal claim, paid inference, or process-memory guarantee. Next target: optimize cache representation and proof-validated byte bounds, then train a finite-horizon resource policy rather than only current-batch cost heads.


## EXTREMAL-16: finite-horizon cache-control teacher and fitted policy

Frozen design: [FRONTIER_HORIZON_REGISTRATION.md](FRONTIER_HORIZON_REGISTRATION.md). Reproduce with:

```sh
node gyms/Family380/frontier_horizon.mjs --summary
node gyms/Family380/frontier_horizon_audit.mjs
node gyms/Family380/frontier_horizon.mjs --jsonl > frontier-horizon-public.jsonl
```

Three epochs, four actions (P pointwise/evict, T transport, U universal build/repair, S modal-scoped build/repair), four retained ASCII-JSON caps 512/1024/2048/4096, original exact transitions and work proxy, cross-scope off. Cache state key is epoch plus complete ordered receipt payload (including prefix) and last fallback fraction. Future requests are exogenous and cannot be altered by the controller. The offline teacher uses realized future epochs; Q(a)=immediate_work(a)+V(next_state), V=min Q. This is a clairvoyant optimum within the fixed action menu, not a nonclairvoyant policy optimum. Memoization preserves receipt record order since lookup work depends on it. All transitions execute the reference environment and check classification/cap parity. Independently enumerate all 64 action sequences on each executed transition DAG and re-execute the optimal path. The post-exposure audit additionally executes all action sequences without memoization on eight selected root/cap pairs (512 sequences, 672 transitions), matching the teacher. 74 feature computations pass a throwing-accessor future-content test; the horizon length is known.

Training: 24 public roots 38017000..38017023, 96 root/cap configurations, 931 reachable states, 3724 exact action-cost pairs (immediate and clairvoyant continuation), 6144 sequence leaves, 44316/44316 correct transition decisions. Offline label work 6810407 proxy units and 119628 graph nodes; 359 failed candidate constructions charged. 132 states have a strictly more expensive immediate action in the optimal continuation than the myopic choice. Public exporter emits 931 unique input packets, including all four exact immediate and realized-future costs and ties; three epochs and four caps of one root remain clustered. No development data exported. Two matched four-head ridge fits: identical states, features, lambda=2, 25 features, 104 parameters each, log-cost or log-cost-to-go target. Training RMSE 0.803668 immediate, 0.754585 horizon. These RMSEs are on different targets and do not measure policy quality. The student uses current history, batch, retained cache, last fallback, cap, remaining horizon and past-batch summaries only.

Development: 12 fresh public roots 38017100..38017111, 48 paired root/caps, 465 exact teacher states/1860 transitions/3072 sequence leaves, teacher search 4553452 proxy units (before optimal-path replay). Each arm/cap has 396 correct decisions; all 12672 arm decisions correct and retained receipts fit. Fitted arm prediction uses 3744 MACs per cap, feature extraction separate from work proxy. Table reports total selected trajectory work, not wall time, including failed cache construction:

| cap | point | transport | scoped | cap-band | myopic | immediate fit | horizon fit | DP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|512|89520|111224|89310|89520|76937|97483|93570|76937|
|1024|89520|88281|35025|35025|24750|42212|42299|24573|
|2048|89520|66382|35025|66382|19971|26201|22466|18195|
|4096|89520|66382|35025|66382|19971|24753|65603|18195|
|all|358080|332269|194385|257309|141629|190649|223938|137900|

Both myopic and DP are privileged diagnostics; reported costs exclude finding their candidate choices. DP optimal value equals selected cost on each root, and the sum of chosen Bellman action regrets telescopes exactly to policy cost minus initial DP value. Aggregate clairvoyant advantage over exact myopic is 3729 proxy units (~2.63% of myopic), so headroom specific to future reuse is modest on this short horizon. The fitted horizon policy saves 14.26% vs the matched immediate policy at 2048, but loses 17.46% across all caps; negative aggregate result. At 512/1024 the horizon fit incurs 9/4 rejected builds; at larger caps zero. The immediate fit incurs 9/3/0/0. Original preconstruction gates are not applied in this matched horizon-label ablation. All cap comparisons on the same root are paired, not independent.

Post-exposure diagnosis: all 12 teacher costs are identical at 2048 and 4096. Three of 12 roots change fitted horizon action sequence as cap increases. Seed 38017103 (shifting focus) accounts for 41492 of the 43137 aggregate high-cap increase: SSS costs 5285 at 2048, UTT costs 46777 at 4096, exact optimum SSU costs 4935 at either cap. This localizes a cap-sensitive learned decision failure, not proof that cap conditioning itself is the causal mechanism. Both fitted policies have substantial regret; myopic is a strong oracle comparator. Future work: train direct normalized action advantage/regret rather than raw Q magnitude, use the same training states and cap-aware admission, separate construction-cost tails from repeated lookup costs, and prospectively check invariance under nonbinding caps on new roots. No post-exposure fit selection performed here.

V8 source tests and export uniqueness checks completed after fixing an initial JavaScript constant reassignment in regression normalization. Native Node CLI and hosted CI remain to be verified; workflow extended with teacher and training-export assertions. This is public symbolic/fitted-policy engineering evidence; no native neural mechanism, measured runtime, process-memory guarantee or scientific confirmation. No protected roots or paid inference.


## EXTREMAL-17: advantage-centered targets and nonbinding-cap invariance

Frozen design: [FRONTIER_ADVANTAGE_REGISTRATION.md](FRONTIER_ADVANTAGE_REGISTRATION.md). Reproduce:

```sh
node gyms/Family380/frontier_advantage.mjs --summary
node gyms/Family380/frontier_advantage.mjs --jsonl > frontier-advantage-public.jsonl
```

Same exact P/T/U/S transition semantics, three epochs and four retained JSON-byte caps as EXTREMAL-16, cross-scope off. New public training roots 38018000..38018023 and development roots 38018100..38018115. All reachable teacher states used; all fits fixed before scoring. 936 training states from 96 root/cap configurations, 3744 immediate/Q action-cost pairs, 6144 enumerated action sequences on executed DAGs, 44572/44572 exact transition classifications, 346 failed build candidates charged, 87 states with strictly costlier immediate action preferred by the clairvoyant optimal continuation. Offline teacher work 4744808 proxy units/92502 graph nodes; development teacher search costs 6912003 proxy units (excluding separate optimal-path replay). The teacher sees realized future requests, students do not.

Matched 25-feature ridge regressions with lambda 2. Four-head fits have 104 coefficients; six pairwise heads 156. Let V=min_a Q_a. Targets: log1p immediate, log1p Q, centered log1p Q minus log1p V, asinh((Q-V)/(1+V)), sqrt(Q-V), and signed pairwise asinh((Q_i-Q_j)/(1+V)). Pairwise heads sum signed scores by action. Centered log is an algebraic null: since all heads share the same regularized linear fitting operator, subtracting a common target subtracts the same predicted score from all actions. Also log1p((Q-V)/(1+V)) equals centered log1p Q exactly, which is why the nonlinear relative transform uses asinh. Numerical null verification: 4662 score-gap comparisons, maximum error 1.327e-13, zero sequence mismatches over all 64 root/cap development configurations.

Two predeclared heuristic cap-saturation arms use min(cap,2048) in the cache-byte ratio and log2-cap feature both at training and inference. The actual environment always uses the true cap. This is not a general certified nonbinding threshold. Comparing full reachable transition signatures (state receipt including record order, immediate cost, failed flag, retained bytes, successor) at 2048 and 4096 shows equality for all 16 development roots. When the graphs and starting state coincide, identical transformed features imply identical deterministic decisions by induction over the three epochs. Both saturated fits satisfy this exactly. Unsaturated immediate/raw-Q/centered/relative/absolute/pairwise fits change action sequences on 7/4/4/4/12/7 roots respectively. Saturation removes this measured high-cap sensitivity, without assuming equivalence when the cap changes actual admissibility.

Selected-trajectory work proxy, 16 paired roots and 528 classifications per arm/cap:

| arm | 512 | 1024 | 2048 | 4096 | all |
|---|---:|---:|---:|---:|---:|
| point |121391|121391|121391|121391|485564|
| transport |187719|79491|60618|60618|388446|
| scoped |140295|54478|54478|54478|303729|
| cap-band |121391|54478|60618|60618|297105|
| exact myopic |118081|44001|40911|40911|243904|
| clairvoyant DP |117870|43029|37718|37718|236335|
| immediate |129886|54728|54704|53147|292465|
| raw Q |132377|50898|48471|49980|281726|
| centered log |132377|50898|48471|49980|281726|
| relative |132377|51793|48471|49980|282621|
| absolute |127137|52107|60943|59061|299248|
| pairwise |132377|51760|48471|52566|285174|
| relative saturated |131872|51793|48858|48858|281381|
| pairwise saturated |131872|51760|48997|48997|281626|

All 29568 selected decisions correct, retained receipt bytes within cap, telescoping action regret equals total cost minus DP on every root. Raw horizon fit saves 3.67% proxy vs matched immediate on these new roots, unlike EXTREMAL-16. No substantive advantage-target gain relative to raw Q: relative saturated differs by only 345 proxy units (~0.12%), unsaturated relative and pairwise lose, absolute sqrt loses considerably. Saturation is useful for invariance, not evidence of superior net speed. Relative saturated improves 5.29% vs the fixed cap-band policy overall, but incurs 26 failed builds at 512 and one at 1024. At 512 pointwise wins over every learned arm. A four-head policy uses 19968 MACs across all 192 decisions; pairwise uses 29952 MACs and 2304 score additions. Feature extraction and controller work are reported separately, not charged to the reference graph/serialization work proxy; no wall-clock claim. Myopic and DP are privileged diagnostics whose search costs are not included in selected work. No significance, neural efficacy, or causal mechanism claim; all roots public and correlated across arms/caps. No model selection on new development roots. The 936 training-only packets have unique observable inputs and exact action costs, regret, integer relative-regret denominator, pairwise gaps and cap/verification checks. No generated JSONL committed. Native Family380 and general CI passed for EXTREMAL-16 head eea8647; new EXTREMAL-17 code replayed in V8 and native workflow extended. No protected roots or paid inference.

Next: combine the previous sound preconstruction admission bound with the saturated horizon policy, fit size prediction from training states, and test matched gated/ungated arms prospectively. The 512-byte rejection tail remains the main engineering failure. If improving runtime is the goal, measure end-to-end wall clock and process memory rather than only the graph proxy.


## EXTREMAL-18: gated saturated-horizon control and counted overhead

Frozen design: [FRONTIER_GATED_HORIZON_REGISTRATION.md](FRONTIER_GATED_HORIZON_REGISTRATION.md). Run:

```sh
node gyms/Family380/frontier_gated_horizon.mjs --summary
node gyms/Family380/frontier_gated_horizon.mjs --jsonl > frontier-gated-horizon-public.jsonl
```

Fresh public train roots 38019000..38019023 and development roots 38019100..38019115, the same three-epoch exact P/T/U/S reference, four caps and cross-scope off. Train from all reachable states: 934 states, 3736 exact immediate/Q pairs, 1868 candidate byte labels, 6144 action sequences on executed DAGs, 44680/44680 exact training-transition decisions, 354 failed build candidates charged. Teacher work 7334773 and 122529 graph nodes, 16456 compatibility tests for bound features; development teacher search work 3391074 before optimal-path replay. The relative asinh regret fit has 104 coefficients and log-like target RMSE 0.63803. The two size heads use the same saturated 25 observable features plus six bound/anchor features, 64 coefficients, ridge lambda 2, log1p size RMSE 0.16905/0.12734. Both trained on the same states; no future content at online inference. Export 934 unique public input packets with actual candidate sizes/admission, exact relative regret and lower bounds; no development packets.

Lazy gate: rank four actions by matched saturated horizon fit. Only if the next preferred action would construct U/S, compute the known-possible-anchor byte lower bound from public singletons and still-consistent prior witnesses. If it exceeds effective cap, veto. In the size arm, otherwise compute two fitted size estimates and veto when predicted bytes exceed effective cap. Consider the next ranked action; charge a single lower-bound/size calculation per epoch if used. No actual candidate construction on a veto. Effective decision cap min(cap,2048) for both models and gate; true cap enforced by exact admission. A bound > true cap is a mathematical impossibility for this receipt format; veto at the smaller effective cap is conservative and can reject a receipt that would fit the true cap. Actual gate correctness depends on exact reference, not learned estimates. Guarded arm uses P without fitting/gating at 512 and the same size-gated horizon otherwise.

Work proxy includes actual chosen verification/construction/fallback costs (including rejected constructions). Additional counted overhead convention: one unit per multiply-add, two per normalized feature, 4N per transcript-compatibility test (two signed-slot scans proxy), ceil(bound placeholder serialized bytes/32) for each U/S lower bound, and score-order comparison count. This is a deliberately explicit partial accounting, not a calibrated relative runtime model; other feature/control operations and actual bit/serialization costs are not fully counted. Augmented work = reference work + these counted units. Fixed-policy branch overhead omitted. Myopic/DP are privileged diagnostics, selected costs exclude their offline search, so the augmented values are not attainable implementation runtimes for those oracles.

| cap bytes | point | transport | scoped | cap-band | ungated | hard gate | size gate | guarded | myopic | DP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|512|58852|104661|74749|58852|79993|62500|62205|58852|56749|56749|
|1024|58852|38797|39716|39716|37338|37338|29917|29917|25924|22221|
|2048|58852|25254|39716|25254|34359|34359|34359|34359|24698|20473|
|4096|58852|25254|39716|25254|34359|34359|34359|34359|24698|20473|
|all|235408|193966|193897|149076|186049|168556|160840|157487|132069|119916|

Aggregate overhead-inclusive proxy: cap-band 149076, ungated 216193, hard 233374, size 242037, guarded 223834. Counted overhead ungated 30144, hard 64818, size 81197, guarded 66347. Raw savings of size gate vs ungated are 25209 but counted additional overhead is 51053; the break-even additional overhead is approximately 49.4% of that conventional charge. At 1024 raw gated work 29917 vs best fixed transport 38797, but augmented 50474 (ungated augmented 44874). At 512 hard and size reduce augmented work relative to ungated, yet pointwise 58852 remains better than either. At 2048/4096 no veto is made; unnecessary gate checks raise work. Even with zero counted overhead, guarded work 157487 loses to fixed cap-band 149076 on these roots. Negative aggregate result for learned admission/planning versus strong simple policy. No measured wall-time conclusion.

All 21120 selected decisions (10 arms x 4 caps x 528) exact and within retained byte caps, all telescoping regrets checked. Ungated 36 rejected builds, hard 17, size 12, guarded 3 (all three at 1024). Size-gate total 151 lazy lower calls, 132 size calls, 2363 compatibility tests, 28416 MACs, 19 hard and 6 size vetoes. Gate audit on every reachable dev state: 618 states/1236 construction candidates; 204 failed candidates, combined gate avoids 167 and misses 37, rejects 47 actually admitted candidates. Hard bound rejects 96 (all at 512), zero false rejects even at effective cap on these fixtures; true-cap bound checked for every admitted candidate. At 512 combined gate avoids 117 of 141 failures, rejects 19 fitting candidates; at 1024 avoids 50 of 63, rejects 28 fitting candidates. No failures/rejections at larger caps. All 16 reachable transition graphs equal at 2048/4096; all four learned arms preserve action sequence and cost exactly under saturation.

V8 replay succeeded after correcting an initial mutable teacher-work accumulator declaration. The 934 training-only inputs are unique and exact; source exporter and hosted assertions supplied. Previous EXTREMAL-17 native workflows were queued when checked, not asserted passed. Current native Node CI, timing, RAM and neural transfer still unverified. No protected cohorts or paid inference. Next target: replace speculative full-receipt construction and repeated per-epoch gates with a compact canonical witness encoding and incremental size accounting, then re-evaluate fixed policies and only pursue learned control if measured total costs justify it. The literal overhead counts are not interchangeable hardware timing units.


## EXTREMAL-19: compact canonical witness receipts

Frozen design: [FRONTIER_CODEC_REGISTRATION.md](FRONTIER_CODEC_REGISTRATION.md). Reproduce with Node 18+:

```sh
node gyms/Family380/frontier_compact_control.mjs --summary
node gyms/Family380/frontier_compact_stress.mjs
node --expose-gc gyms/Family380/frontier_compact_bench.mjs
```

For an ordered trusted frontier receipt, demand and relative fields are deterministic functions of the anchor slot and complete witness vector. Store them only once. F3/version-1 format: magic/version/status, unsigned canonical LEB128 dimension and R, universal/scoped tag and fixed scope bitmask, history count and full exact public history (positive denominator, zigzag signed numerators, label bitmask), record count, then each ordered record's anchor varint, fixed support bitmask and present demands encoded as unsigned a+R. Focus must be sorted and unique; witness record order retained, including when it affects lookup cost. No shared dictionary, compressed external history or hidden metadata excluded from retained payload. This is canonical for the ordered receipt, not necessarily for mathematically equivalent frontier representations. Decode reconstructs all relative demands exactly and checks structure, varint minimality, masks, slots, demand range, denominator, truncation and trailing bytes; it does not certify completeness of arbitrary forged frontiers. Only trusted solver products are admitted. Scope tag distinguishes universal and empty scope; unknown remains unknown.

Exact length plan counts varints/masks/header/record count. Reuse decoded byte spans for identical history rows and unchanged record objects retained by the trusted solver; copy bytes into the new buffer. Prior decoded records and payload are treated as immutable by the caller. Row validation and metadata scans still occur; this is incremental row-size/encoding reuse, not an O(1) total-update algorithm. If planned length exceeds cap or construction is incomplete, skip allocating the new binary buffer. The reference proxy still conservatively charges ceil(candidate length/32) on attempted builds, including rejected ones. The binary lower bound for a complete receipt uses exact header/history bytes, minimum record-count varint, and one record per known possible nuisance anchor with at least its support mask and one present demand varint. Extra present slots and records only increase length. Use public singleton hypotheses and still-consistent prior witnesses to identify known possible anchors. A veto at lower bound > true cap is sound for this encoding.

### Exact main campaign

16 fresh public roots 38020100..38020115, three epochs, N=2/3 and R=2/1, paired format/cap arms. 98 distinct candidate receipts across all reachable constructions: 73424 JSON ASCII bytes versus 3749 binary bytes, 94.894% reduction (19.585x compression), maximum 1844 vs 83 bytes. All 98 lossless canonical round trips, 98 all-hit incremental encodings, 98 minimum length checks, 919 point lookups, 533 transport lookups, and 23 malformed-input rejections pass. Nine large-range receipts at R=1,10^30,10^100: seven-record universal examples JSON/binary 1001/44, 1739/282, 3489/843 bytes. Unknown status retained.

Both format arms retain only serialized payload between epochs, decode once as needed; temporary object/frontier allocations during an epoch are outside the payload cap. All exact reference query outcomes are shared; pointwise fallback in logical campaign uses precomputed reference work receipts and charges those costs. 192 JSON reference epoch comparisons match EXTREMAL-14 logical costs. The DP teacher evaluates the exact byte-dependent transitions, 128 root/format/cap configurations, 4560 transitions, 8192 sequence leaves; offline teacher work 6775976, excluded from selected policy costs. All 25344 selected classifications exact and all retained caps satisfied. The following table gives reference proxy work, not measured time:

| cap | JSON point | JSON transport | JSON scoped | JSON DP | binary transport | binary scoped | binary universal | binary DP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|128|60048|118471|80284|60048|37382|39044|44481|26252|
|256|60048|118471|80293|60048|37382|39044|44481|26252|
|512|60048|114251|73724|56317|37382|39044|44481|26252|
|1024|60048|52638|39761|28135|37382|39044|44481|26252|

All binary candidates fit even 128 bytes in these small worlds; all fixed and DP binary policy costs independent of cap except the fixed cap-band heuristic. Binary transport retains at most 47 bytes and zero rejected builds (JSON transport at 128/512/1024 rejects 48/36/9 builds). Binary universal at most 83 bytes; its 48-epoch policy copies 783 bytes from 48 unchanged history rows and 155 retained records. Binary scoped copies 331 bytes from 48 history/29 record hits. DP is a privileged clairvoyant diagnostic and its selected work excludes finding the choices. Binary transport reduces proxy by 37.75% relative to pointwise; codec CPU cost separate from proxy.

### Post-exposure tight-cap and repair stress

Same public dev roots, 16/32/64/128 bytes. Matched no-gate and exact preconstruction-bound transport/scoped/universal traces; gate never changes retained payload or fallback outcomes. At 16 bytes it avoids 48/47/48 rejected builds respectively; 32 bytes avoids 21/6/23; 64 and 128 no vetoes. At 32 transport work 113005 -> 70870 (418 compatibility tests separate); scoped 64382 -> 60584 (719 tests), universal 115197 -> 72302 (566 tests). Three universal rejections at 64 remain. Gate overhead is not charged to the reference proxy, no timing claim. At 128 gates perform unnecessary compatibility tests; simple transport remains sensible on these fixtures.

48 actual append-history/cross-scope encoding transitions match cold bytes exactly (1941 total bytes in each); 48 history hits, 228 copied bytes, no record identity hits on this scope-changing fixture; 1126 vs 1306 integer encodes in measurement and writing passes. Additional exact empty-history universal singleton frontiers: N=9,R=0 JSON/binary 5285/99 bytes; N=65,R=1 259924/2482; N=65,R=10^100 286024/8639. Multi-byte support masks and arbitrary BigInt values verified. All stress uses selection-exposed public worlds.

Native microbenchmark harness runs real pointwise fallback, verifies expected results and logical parity, warms each configuration, then measures five rotated CPU repetitions per configuration with explicit GC outside timings. Reports elapsed and process CPU time, RSS/heap/array-buffer before/after snapshots, not peak or cache-only resident allocation. The dedicated Node workflow now runs the main, stress and timing harnesses and uploads receipts; no timing value claimed until native result retrieved. Prior EXTREMAL-18 native general and dedicated workflow succeeded on 0919b4d. This pass's exact source campaign and stress were replayed in V8. No new learned training model, no generated new training corpus, no protected roots, no neural causal claim, no paid inference. Next investigate packed direct lookup (avoid reconstructing expanded relative arrays) and native runtime results before further fitted control. The compact encoding changes the actual admission boundary, so previous learned byte heads are not calibrated for this format.


## EXTREMAL-20: direct packed witness execution

Frozen design: [FRONTIER_PACKED_REGISTRATION.md](FRONTIER_PACKED_REGISTRATION.md). Reproduce:

```sh
node gyms/Family380/frontier_packed_audit.mjs
node gyms/Family380/frontier_packed_policy.mjs
node --expose-gc gyms/Family380/frontier_packed_bench.mjs
```

### Previous native codec timing receipt

Dedicated Family380 exact replay succeeded on EXTREMAL-19 head b28d5f05d20f1ff8b1e3d72ec2210cfe10f1d0fb. [Actions run 46321974021](https://github.com/MoralityLabAI/EvalMath/actions/runs/46321974021), job 141531923806, emitted FAMILY380_TIMING. Node v22.23.5/Linux x64, AMD EPYC 9V74, four available parallelism, explicit GC outside timing. Five rotated repetitions on the 16 public roots, real pointwise fallback, generation/validation outside timings. Times in milliseconds for all 528 classifications per repetition:

| policy | median wall | min | max | median process CPU | max retained bytes |
|---|---:|---:|---:|---:|---:|
|point|8.764|7.284|11.421|26.969|0|
|JSON transport cap128|17.806|16.533|20.405|59.031|0|
|JSON transport cap1024|8.876|7.726|11.495|31.968|936|
|JSON transport cap4096|6.960|6.122|15.503|22.755|1158|
|binary transport cap128|7.715|6.301|10.859|28.925|47|
|binary scoped cap128|11.068|10.501|12.318|39.218|47|
|binary universal cap128|12.351|9.793|12.752|38.055|83|

Binary transport's median wall time improves over pointwise by about 12%, while its process CPU time is higher. Unrestricted JSON transport is faster in median wall/CPU time than expanded binary transport. This single hosted-run microbenchmark has overlapping time ranges, no independent system-level replication, and does not establish a robust speedup. Storage bytes are exact; process snapshots in the artifact are not peak cache memory. General verify was in progress when this old head was queried. No local hardware throughput inference.

### Direct packed lookup proof

F3/v1 representation unchanged. Open once: parse canonical unsigned and zigzag integers, validate full byte payload, scope/label/support padding and demand ranges, verify every prefix rational price by cross multiplication and labels exactly against current public history, including same-length history, and prepare suffix query signed prices. Keep a transient index of record anchor slots, support-mask byte offsets, demand span offsets and anchor demand. No expanded witness or relative-demand arrays are built by the packed reader. The view and encoded bytes must be immutable trusted solver products; structure checks cannot establish completeness of an arbitrary forged receipt. The index and suffix preparation are transient workspace outside the retained-byte cap.

For an applicable nuisance anchor j with positive surplus M = D*a_j - h_j*p_j, stream the support-mask present demands. Reject the record if any present focus-slot surplus is >= M; absence imposes no condition. This is algebraically equivalent to the original relative-demand inequalities. A surviving record under an extended transcript must satisfy every appended observation. Scan only present slots at each suffix observation, track maximal surplus and whether any maximizer has an incorrect label. The record is invalid exactly when that maximum is nonnegative and a tied maximizer has wrong label. Thus the stale-witness test is equivalent to the reference graph's wrong-surplus >= max(0,good surplus) predicate. Preserve ordered record checks, stale count, suffix-check short-circuit, and optional full counterexample witness. Status-only path materializes zero witnesses. If no valid covering witness remains, complete frontier with no stale covering records certifies safety; otherwise UNKNOWN and exact pointwise fallback. Incomplete frontier never certifies safety by absence of a witness.

BigInt is exact. The optional Number path is used only when 2R <= MAX_SAFE_INTEGER, D <= MAX_SAFE_INTEGER, every abs(p_i) <= MAX_SAFE_INTEGER, and D*R+abs(p_i) <= MAX_SAFE_INTEGER. All varint demand offsets, decoded demands, products and final signed surpluses are then exactly representable integers. Comparisons require no subtraction of two surplus values, so no additional overflow. Query and suffix scans choose this gate independently. Otherwise use BigInt. These guards do not depend on observed answer or hidden demands.

### Exact audit and matched execution

16 fresh public roots 38021100..38021115. 144 constructed receipts; 1799 point and 1728 transport lookups exactly match the full expanded reference including returned slot/witness, checks and stale/suffix counts. 3527 corresponding status-only calls match; 1798 forced-BigInt comparisons; 1564 definite transported results checked independently against explicit hypotheses; 628 stale-witness encounters and 165 unknown outcomes. 144 altered prefixes rejected, 144 rationally equivalent rescaled prefixes accepted. 17 malformed-input/truncation tests rejected. Additional unknown receipt and empty-history singleton fixtures N=9/65, R=0, R=2^51/2^52/10^100, multi-byte masks and near-safe-integer prices, force both arithmetic paths. No expanded vector is needed unless optional counterexample materialization is requested.

Matched policy audit: 256 trajectories (16 roots x four caps 32/64/128/1024 x four policies point/transport/scoped/universal), 768 epochs, three implementations expanded/packed-auto/packed-forced-BigInt. 25344 exact selected classifications, 47616 matched work/receipt field comparisons, 1536 exact next-payload and fallback-state comparisons; 192 epochs use actual live graph fallback rather than shared logical receipts. All correct, identical serialized cache and legacy verification work; no materialized witnesses in either packed policy. Compact policy opt-in packed mode expands only when U/S needs prior solver state for repair; T opens the packed payload, and newly encoded receipts also use packed direct lookup. Legacy proxy still charges previous per-query prefix work for matched comparisons. Report actual once-per-open prefix checks separately; packed mode additionally validates same-length prefixes, which expanded same-history lookup assumes bound to its trusted state.

At cap128 on these fresh roots:

| arm | legacy work | max retained bytes | expanded record decodes | packed repair record decodes | direct lookup calls |
|---|---:|---:|---:|---:|---:|
|point|68604|0|0|0|0|
|transport|30082|47|190|0|528|
|scoped|38158|52|111|111|362|
|universal|44462|80|207|207|528|

Transport has 1172 legacy prefix-price checks charged vs 132 actual packed open checks (including same-history validation), 1913 streamed demand integer reads during direct lookups and 528 Number-path calls; zero full witness materializations. Scoped and universal repair still expand their prior receipts and may incur additional validation; not claimed faster. At cap64 transport already fits and has same work, while universal rejects two candidates; cap32 all policies remain exact with rejections. These are operation counters, not wall-clock equivalence.

Native benchmark added: real fallback, 5 rotated repetitions per policy (point, expanded/packed/forced BigInt for transport/scoped/universal at cap128), identical exact logical receipts and outcomes. Separate high-reuse workload repeats 528 public queries 64 times on 16 fixed immutable transported frontiers, includes packed view opening once per repetition; reference expanded transport repeats prefix verification. Reports CPU/wall and before/after process memory snapshots, not peak allocations. It measures combined direct streaming, prefix reuse and numeric fast path, with forced BigInt comparator, not a causal separation of all low-level changes. New native workflow assertions and benchmark committed; V8 exact audits passed, native timing remains pending until a completed job receipt is retrieved. No new training corpus, protected data, paid inference or neural efficacy claim. Next use native timing to decide whether to optimize per-record scans/indexing or change repair representation; retain strongest fixed exact controls.


## EXTREMAL-21: selective packed repair

Frozen design: [FRONTIER_PACKED_REPAIR_REGISTRATION.md](FRONTIER_PACKED_REPAIR_REGISTRATION.md). Reproduce:

```sh
node gyms/Family380/frontier_packed_repair_audit.mjs
node gyms/Family380/frontier_packed_repair_policy.mjs
node --expose-gc gyms/Family380/frontier_packed_repair_bench.mjs
```

### Previous native packed timing (negative result)

Dedicated native Family380 replay passed at EXTREMAL-20 head 2416dc1533c9504c7355c4b9805e92b2a8b5faed. [Actions run 46323058821](https://github.com/MoralityLabAI/EvalMath/actions/runs/46323058821), job 141535414212, emitted FAMILY380_PACKED_TIMING. General verify was cancelled. Node v22.23.5/Linux x64, AMD EPYC 7763, four available parallelism, five rotated repetitions on public 38021100..38021115 roots, live fallback. Times in ms for 528 classifications:

| policy | expanded median wall / CPU | packed-auto median wall / CPU | packed-BigInt median wall / CPU |
|---|---:|---:|---:|
|pointwise|14.221 / 41.017|--|--|
|transport|10.526 / 36.996|12.731 / 39.743|13.517 / 49.553|
|scoped|16.858 / 63.390|20.812 / 72.210|19.614 / 71.208|
|universal|15.523 / 52.674|22.357 / 80.558|26.761 / 88.466|

Repeated lookup workload, 33792 lookups, same 67456 record checks and 82368 suffix checks: expanded 31.914ms wall/33.060ms process CPU; packed-auto 74.799/134.340; packed-BigInt 85.542/147.515. Wall ranges 31.160..35.371, 72.215..75.550, 82.679..92.607 respectively. Direct streaming is slower in this single hosted benchmark, including the repeated lookup workload, despite removing full dense expansion. The packed transport path still has lower median wall/CPU than pointwise on these roots; expanded transport is stronger. Do not infer universal speed or memory improvements. New optimization must include an expanded execution baseline and consider amortized sparse decoding and suffix-validation memoization rather than assume byte-stream parsing is cheap.

### Packed repair construction and proof

F3/v1 unchanged. Validate old payload, complete status, N/R, rational prefix, scope, and canonical field structure via the packed reader. Revalidate each old record against the appended suffix with the same maximal-surplus/tied-label criterion. Mark an anchor dirty if at least one old witness fails. All valid rows of a clean anchor retain their entire original raw byte span; an empty old group remains clean. Completeness follows from the EXTREMAL-13 cover argument: new hypothesis family is contained in old, and every old covering witness of that anchor survives, so coverage is unchanged. For dirty anchors only, materialize surviving witness records and seed the original anchored graph search. The new subsetPlan path returns subset_complete/subset_unknown, never standalone complete. It takes the count of clean rows as an offset in the original global record cap and checks dirty seed signatures/consistency independently. Preserve anchor and within-anchor order. Exact total receipt is complete iff the trusted clean cover and dirty subset both complete. Reassemble raw clean rows, raw retained dirty seeds and newly encoded records into a fresh self-contained byte buffer. Raw history spans reused only when literal numerators/denominator and labels are identical; rationally rescaled but equal prefixes must be rewritten. Existing incomplete/over-cap results reject insertion and preserve old cache. Scope changes use cold target graph search with old history span reuse, no prior frontier expansion; exact cross-scope partial repair is not implemented here. All trusted raw parts/indices immutable by caller; structural parsing does not prove completeness against arbitrary forged receipts.

### Exact audits

16 fresh public roots 38022100..38022115. 771 repair comparisons, including node/record/byte caps, forced BigInt, duplicate observations, rationally rescaled history, same-scope and cold scope transitions, multi-byte support masks and R=10^100; all match original reference status, reason, candidate size and admitted bytes. 510 complete admitted, 165 unknown, 96 over-cap; 6168 matched graph work field comparisons and 1968 repaired lookup comparisons pass. 2622 clean/780 dirty anchors, 2805 clean raw records, 834 stale records, 120 surviving dirty record materializations out of 4274 old records across repeated audit attempts. 2925 raw record hits, 1008 raw history hits, 12094 actually copied bytes; 306 extra dirty seed consistency checks. All 96 duplicate observations use zero graph nodes/materializations. All 96 rationally rescaled prefix tests rewrite old literal row bytes; 96 cold scope changes. Incomplete prior and mismatched history rejected.

Matched policy: 192 trajectories (16 roots, four caps 32/64/128/1024, transport/scoped/universal), 576 epochs, expanded, packed lookup with expanded repair, packed repair and forced-BigInt packed repair; all 25344 classifications exact, 50112 reference field comparisons, 1728 identical next-payload and fallback-state checks; 144 epochs use live graph fallback. Full expanded prior record decode and packed lookup witness materialization both zero in new repair mode. Legacy work and retained bytes exactly matched, actual repair/codec counters separate.

At 128 bytes on these new public roots:

| policy | work | max bytes | old expanded repair record decodes | new dirty materializations | clean raw records | stale records |
|---|---:|---:|---:|---:|---:|---:|
|transport|31566|42|0|0|0|0|
|scoped|42902|60|111|1|25|15|
|universal|46242|87|216|15|144|57|

Scoped includes 21 cold scope changes; universal has 126 clean and 50 dirty anchors. Universal validated expanded encoding rows fall from 339 to 180, scoped 155 to 129, with 789/316 copied bytes. Integer encode counts remain identical; the previous incremental encoder already reused unchanged record bytes, so the new gain is avoiding dense old record reconstruction/validation. Packed prefix scan, suffix scans, dirty seed checks and new output view validation can offset this benefit. At cap64 universal five rejected builds, at cap32 transport/scoped/universal 36/19/40, all exact identical to baseline. No speed claim from these counters.

Native benchmark added: expanded/packed/packed-repair policy runs, live fallback, five rotated CPU repetitions; separate repair-only stress of identical public prior bytes and appended/duplicate histories, 128 items x eight repetitions, exact byte and graph-count parity, timing and process memory snapshots. Dedicated workflow assertions added. This pass's exact source functions replayed in V8; native packed-repair timing remains unverified. Retained payload cap excludes transient offsets, dirty graph search, materialized seeds and process allocations. No protected roots, new training data, paid inference or neural claims. Next compare transient sparse numeric indices with byte streaming and expanded reference, memoize suffix validity once per record/history, and measure before changing the policy default.


## EXTREMAL-22: transient sparse index and immutable suffix memoization

Frozen design: [FRONTIER_INDEXED_REGISTRATION.md](FRONTIER_INDEXED_REGISTRATION.md). Reproduce:

```sh
node gyms/Family380/frontier_indexed_audit.mjs
node --expose-gc gyms/Family380/frontier_indexed_bench.mjs
```

### Previous native repair timing

Both workflows passed on EXTREMAL-21 head 797a96640ed213d903ec97365c641b17c849807c. [Actions run 46323730539](https://github.com/MoralityLabAI/EvalMath/actions/runs/46323730539), job 141537591401, emitted FAMILY380_REPAIR_TIMING. Node v22.23.5/Linux x64, AMD EPYC 7763, four available parallelism, five rotated repetitions on public 38022100..38022115 roots, live fallback.

| policy | expanded median wall / CPU ms | streaming median wall / CPU ms | packed-repair median wall / CPU ms |
|---|---:|---:|---:|
|transport|11.419 / 39.386|14.065 / 52.381|14.449 / 53.357|
|scoped|17.282 / 58.577|19.915 / 69.137|20.013 / 66.512|
|universal|16.853 / 54.395|23.926 / 86.996|21.334 / 76.137|

Repair-only workload (1024 repairs, 6208 graph nodes, 42848 output bytes): expanded 89.338ms median wall/187.603ms process CPU, packed repair 92.743/240.293. Wall ranges 73.921..112.067 and 85.051..111.461 respectively. Selective packed repair reduces dense reconstruction and improves universal wall time relative to streaming with expanded repair on this run, yet the expanded baseline wins median wall/CPU. No robust speed claim; same hosted CPU family is not an independent production replication.

### Indexed reader and memoization

Retain F3/v1 bytes unchanged. Opt-in indexed mode uses the already required validated opening scan to store each row's present slot IDs in Uint16Array (dimension capped at 4096, so slot index <=8191). Demand values use Float64Array when R<=MAX_SAFE_INTEGER, which exactly represents every stored integer; otherwise retain sparse BigInt values. The conservative original query gate still requires 2R<=MAX_SAFE_INTEGER and safe integer scaled surplus bounds for every coordinate before Number arithmetic. Forced BigInt or unsafe scaled query converts safe stored values back to BigInt exactly; huge demands remain BigInt. Neither path builds dense witness/relative arrays in status-only lookup. The old streaming default remains unchanged. Typed-array byte accounting counts IDs and Float64 values only; BigInt heap, object metadata, offsets, prepared queries and solver workspace are not included. All are transient outside retained payload.

Memoization is opt-in with indexed mode and local to a single immutable prefix-bound view. For each witness, lazily record the first failed suffix observation (or all-valid), including the number of observations tested. A witness's validity depends only on that witness and the bound public suffix, independently of the later requested price/focus. Thus reusing the result preserves ordered reference witness selection, stale count, unknown status and logical suffix-check counts. Actual suffix checks and memo hit/miss counters are separate. Prepared suffix numerators, denominator and labels are copied/derived on open, preventing external history-array edits from silently changing the bound view. Payload bytes are still trusted immutable solver products. No memo crosses a changed view/history. Prefix, cap and incomplete semantics unchanged. Packed repair continues using its existing streaming repair plan (no cross-view memo). Optional repair arm combines that exact selective repair with indexed memoized lookup.

### Exact audit

16 fresh public roots 38023100..38023115; 150 receipts (144 regular, five wide numeric, one incomplete). 3527 point/3527 transport comparisons, 10581 transport comparisons across indexed/no-memo, memo and forced-BigInt memo, plus 10581 status-only comparisons; 3240 definite transported outcomes independently checked against explicit hypotheses. 217 unknown outcomes, 144 changed prefixes rejected, 144 scaled-equivalent prefixes accepted, 144 view-isolation checks, 14 truncated inputs rejected. Wide fixtures N=9/65, R=0, 2^51, 2^52, 10^100 and prices at/above MAX_SAFE_INTEGER pass. All indexed lookup byte/varint reread counters zero after opening. Memo actual suffix checks 489 vs 8176 in no-memo on paired full/status-only calls (94.02% reduction), 7658 hits and 490 misses, logical suffix checks identical. The sparse audit's typed-array total across memo views is 14262 bytes, peak 1300 bytes (N=65); BigInt values excluded from typed bytes. Streaming reads count and indexed slot-read count cover different call mixes in this audit and are not directly comparable.

Whole-policy audit: 192 root/cap/policy trajectories (16 roots x caps32/64/128/1024 x transport/scoped/universal), 576 epochs, six implementations (expanded, streaming, indexed-no-memo, indexed-memo, forced-BigInt memo, indexed-memo with packed repair), 38016 classifications, 83520 reference field comparisons and 2880 identical next-payload/fallback-state comparisons; 144 epochs use live fallback. All correct, all retained caps and matched work counters satisfied, zero status-only witness materializations. At cap128:

| policy | reference work | max retained bytes | no-memo actual suffix checks | memo actual suffix checks | memo hits | peak typed index bytes |
|---|---:|---:|---:|---:|---:|---:|
|transport|25262|42|777|180|501|120|
|scoped|35220|50|0|0|264|130|
|universal|34212|92|0|0|337|360|

Transport: 76.83% fewer actual suffix checks; streamed/indexed-no-memo present-demand reads 1842, memo 1110. The fresh-history scoped/universal arms have empty suffix, so their memo hits avoid no suffix checks. Their execution-only index may cost more than it saves; don't select by memo hit count alone. Memo with selective repair avoids all full prior record decodes (scoped 110 -> 2 dirty materializations; universal 215 -> 11). Logical cost unchanged. No rejections at cap128/1024, cap64 universal rejects five, cap32 transport/scoped/universal reject 33/24/41. No pointwise arm in this six-way matched policy audit; the native timing harness includes it.

Native benchmark adds five rotated repetitions for point and all six modes of transport/scoped/universal at cap128, real fallback, and 33792 fixed-history repeated queries across expanded/streaming/indexed/memo/forced-BigInt memo with view opening included. Reports exact logical parity, actual checks, typed bytes, CPU/wall and process snapshots (not peak resident memory). Previous EXTREMAL-21 native passed; current V8 exact audit passed, new hosted timing unverified. No new corpus, neural efficacy, protected roots or paid inference. Next use completed timing to choose whether transient sparse indexing is worth its workspace; if memoization helps, compare a prepared expanded-record memo control to separate decoding representation from suffix reuse. Consider a shared suffix memo/repair plan only under an identical validated immutable view.


## EXTREMAL-23: prepared expanded execution, matched memo control

Frozen design: [FRONTIER_PREPARED_REGISTRATION.md](FRONTIER_PREPARED_REGISTRATION.md). Reproduce:

```sh
node gyms/Family380/frontier_prepared_audit.mjs
node --expose-gc gyms/Family380/frontier_prepared_bench.mjs
```

### Previous indexed native timing

Dedicated replay passed on EXTREMAL-22 head ccd42fbcc2452e7311e6dedf2c96dff7e4808279. [Actions run 46326883264](https://github.com/MoralityLabAI/EvalMath/actions/runs/46326883264), job 141547622403, emitted FAMILY380_INDEXED_TIMING. Node v22.23.5/Linux x64, Intel Xeon 6975P-C, four available parallelism, five rotated repetitions on public 38023100..38023115 roots. Same-run comparisons, not comparisons across hosted CPU types.

| execution | 33792 fixed-history lookups median wall ms | median process CPU ms | actual suffix checks |
|---|---:|---:|---:|
|expanded|25.347|30.774|91136|
|streaming|56.581|108.829|91136|
|indexed|54.445|98.374|91136|
|indexed memo|47.307|87.639|139|
|indexed memo forced BigInt|43.832|84.275|139|

Expanded lookup remains the strongest measured baseline on this run. Suffix memoization helps indexed execution relative to its matched no-memo control but does not close the representation gap. Whole-policy transport median wall expanded/streaming/indexed/memo/forced-BigInt memo = 6.234/8.817/7.683/7.326/7.969 ms; pointwise 8.118 ms. Fresh-history scoped/universal memo does not avoid suffix checks. The indexed memo uses 120 peak typed bytes on transport; this excludes all other transient allocation. No robust general speed or production throughput claim.

### Prepared expanded control

F3/v1 retained encoding and exact solver unchanged. Opt-in prepared mode consumes the existing expanded receipt after decode or build. Validate rational prefix prices/labels once, prepare signed suffix prices/label snapshots, use BigInt arithmetic and the reference relative-demand comparisons in original ordered records. The no-memo view recomputes suffix legality on every applicable witness. The matched memo view caches each witness's first failure or all-valid result and logical suffix-check count for one bound history. Memo allocation skipped when suffix empty. Optional witness output returns the immutable caller-owned original witness; status-only policy returns none. Prepared queries retain exact rational denominator semantics. The input frontier and payload are trusted immutable solver products, and validation does not prove completeness against forged receipts. Copying prepared suffix labels/prices protects against subsequent edits to input history arrays; it does not authorize mutating the trusted frontier. No memo persists across epochs or distinct views. Prepared prefix counters include same-length validation, while the legacy matched work proxy keeps its original per-lookup accounting. All new execution options default off.

### Exact matched results

16 fresh public roots 38024100..38024115. Audit 149 receipts (144 regular, four wide, one incomplete), 3493 point and 3493 transported requests, 6986 prepared full-output comparisons and 6986 status-only checks, 3493 sparse memo comparisons; 3280 definite outcomes checked against explicit hypotheses, 177 unknown and 1064 stale encounters. 144 changed prefixes rejected, 144 scaled-equivalent prefixes accepted, 144 prepared-history snapshot tests passed. BigInt/wide cases include N=9/65, R=0, 2^52, 10^100. Paired no-memo/memo actual suffix checks 8408 -> 515, 5760 hits and 384 misses; all logical counts, ordered witnesses and classifications match reference. Empty suffix does not produce memo hits in prepared implementation.

Full policy: 192 trajectories (16 roots x caps32/64/128/1024 x transport/scoped/universal), 576 epochs, four implementations reference/prepared/prepared memo/sparse memo, 25344 exact classifications, 50112 matched fields and 1728 identical next-payload/fallback-state checks; 144 epochs use live graph fallback. All retained byte caps satisfied, status-only witness materialization/return zero. At cap128:

| policy | legacy work | max retained bytes | prepared prefix checks | actual suffix no memo | actual suffix memo | sparse memo actual suffix |
|---|---:|---:|---:|---:|---:|---:|
|transport|26590|43|132|842|188|188|
|scoped|47009|58|264|0|0|0|
|universal|51743|79|264|0|0|0|

Transport legacy prefix-price count 1172 vs 132 actual prepared per-open checks including fresh prefix validation; memo 473 hits. Sparse execution peak typed bytes 130/190/310 respectively, prepared uses existing expanded records plus suffix and memo state (no typed index, no claim of lower heap). No rejections at 128/1024, cap64 universal five, cap32 transport/scoped/universal 33/24/39. Work and next state unchanged; fresh repair has no suffix to reuse. The prepared no-memo vs memo comparison isolates suffix computation under the same representation; prepared memo vs sparse memo compares representations with matched suffix counts (but also different opening/parsing work).

New native benchmark: 13 policy configurations (pointwise + three policies x four execution modes), live pointwise fallback, five rotated repetitions; 33792 high-reuse lookups across four modes with already-decoded expanded inputs, sparse opening included, preparation and loop time recorded separately. Process snapshots are not peak memory. Previous native indexed dedicated workflow passed; current source audits passed V8 and hosted assertions/benchmark committed, timing not yet retrieved. No new corpus, neural efficacy, protected roots or paid inference. Next use the measured comparison before choosing an execution default; consider precompiling per-batch query coefficients, and compare against prepared memo with identical suffix work rather than attributing gains solely to sparse representation.
