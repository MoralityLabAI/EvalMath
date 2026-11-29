# VESC-12: optimal asymmetric verification under hard pathwise budgets

Evidence: finite rational optimization, exact policy replay, and algebraic guarantees for the stated interface. No learned-model or physical research result.

## Terminal audit LP

Use the VESC-10 latent world and acquisition probes, but the external per-claim audit charges are now (1,2,3). Freeze a nonempty submitted set S before drawing a nonempty audit subset A. Every subset in the support must be affordable within the remaining budget. Release all of S iff all audited labels are valid. The external label oracle is perfect and the randomized audit draw is independent of latent labels conditional on the frozen history and pool.

Let D be the affordable subset family, and p_A the audit distribution. For every nonempty invalid set I within S, false acceptance is sum_{A disjoint from I} p_A. The supremum over I is attained at a singleton, since any miss of I implies missing each specified element of I. Consequently the robust constraint is exactly sum_{A containing i} p_A >= 1-alpha for every i in S. The condition is imposed even on label assignments incompatible with the posterior.

For each A let u_A=E[K 1(all A valid)], where K is the valid count in S. Maximize sum p_A u_A over the probability simplex with the per-item coverage constraints. Ties minimize actual Bayesian bad-release probability, then expected spend. This finite LP has an optimum at a vertex. A vertex with k positive coordinates must have k-1 independent active coverage constraints in addition to normalization; hence k<=|S|+1. Enumerating supports and active sets, solving square systems exactly, and discarding infeasible solutions enumerates all vertices, including degenerate ones. The uniform baseline restricts atoms to uniform subsets of a fixed positive size, available only if every subset of that size fits the remaining hard budget. It can mix sizes. It is a subset of the asymmetric design space.

The best achievable worst-item inclusion t* also has the finite minimax representation max_p min_i P_p(i in A) = min_{q in simplex(S)} max_{A in D} sum_{i in A} q_i, for nonempty D. Thus a required coverage t is feasible iff every nonnegative item weight vector q satisfies max_{A in D} sum_{i in A} q_i >= t sum_i q_i. Taking q proportional to costs gives the necessary expected-cost inequality, which is not sufficient. At costs (2,2,2) and budget 3, every feasible subset has at most one item, so inclusion 1/2 for all three is impossible despite expected cost lower bound 3. At costs (1,2,3), budget 3, alpha=1/2, mix {0,1} and {2} equally; this is feasible, but no uniform size design is feasible for the same full pool. The uniform baseline can still choose smaller publication pools.

## Replayable acquisition policies

The belief representation is the compatible latent rows with original weights, unused probe menu and remaining budget. For each legal probe, solve the independent child observation branches and add their unnormalized metrics plus probe spend. Compare with the terminal LP over all publication subsets and abstention. Bellman induction gives the lexicographically optimal value within this finite model. The implementation returns a tree: probe nodes name an item and outcome-indexed child trees; terminal nodes name the frozen submission and exact rational mixture over audited item subsets. Independent replay follows each supported latent row through its observed branches and enumerates every possible audit draw. It checks legality, hard budget, item coverage, valid releases, bad-release event and spend. This is a replayable policy representation, not a secure remote runtime or an exported Bayesian-constrained frontier policy.

## Executed results

24 existing VESC-10 parameter roots, three budgets (3,5,7), five alpha values (0,1/5,1/3,1/2,1): 360 paired cells, 720 replayed policies. 112 cells strictly favor asymmetric expected valid releases. The exact receipt has 2469 assertion groups including explicit enumeration of bad configurations for every generated design in the small design census and per-policy independent replay. Three targeted tests passed locally against the byte-identical VESC-10 world source.

At budget 7 on the 12 confirmation roots, average (uniform, asymmetric) valid releases:
alpha=0: 77/64,77/64;
alpha=1/5: 7567/6144,7567/6144;
alpha=1/3: 7775/6144,7775/6144;
alpha=1/2: 11/8,5849/4096;
alpha=1: 53903/36864,10103/6144.
The alpha=1/2 relative gain is about 3.85%, with actual episode bad-release probabilities 1225/12288 vs 1609/12288 and mean spend 11925/2048 vs 12421/2048. Equal worst-case ceilings do not imply equal actual risk or spend. The unconstrained alpha=1 endpoint is a control, not a safety result. There is no improvement at the tested tight ceilings in this small family; no general equivalence claim follows. These reused roots are a deterministic confirmation split, not fresh secret holdouts.

Reproduce:
    python scripts/check_receipts.py --only vesc_asymmetric
    PYTHONPATH=src python -m pytest -q tests/test_vesc_asymmetric.py

Limitations: exhaustive small-subset vertex enumeration scales poorly, uniform comparator uses full within-size uniformity, no independent LP optimizer cross-check is claimed, and the test harness does not isolate an external model process. Next: column generation using a knapsack pricing oracle, calibrated noisy external verification, and exact risk/reward frontier policy extraction for the separate Bayesian episode guarantee. Companion Compactification-Theory VESC12.md covers labeled subset-moment sufficiency.

Follow-up: [VESC-13 column generation](vesc_column_generation.md) implements exact scalable coverage feasibility with knapsack pricing and primal/dual certificates; general utility pricing remains separate.
