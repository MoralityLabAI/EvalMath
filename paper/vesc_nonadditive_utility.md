# VESC-14: exact nonadditive scientific utility pricing

Evidence: exact finite optimization, synthetic joint-validity laws and local tests. No learned-agent result, empirical scientific yield, or measured wall-clock speedup.

## Fixed-pool utility master

Let S be a fixed submitted pool of n claims, K its valid count, D its nonempty affordable audit subsets under positive integer item costs and hard budget B, and t=1-alpha the required minimum inclusion probability. Define u_A=E[K 1(all labels in A are valid)]. The master maximizes sum_A p_A u_A over a probability distribution on D with each item inclusion >=t. Its dual minimizes eta-t sum_i lambda_i with lambda_i>=0 and eta>=u_A+sum_{i in A} lambda_i for every A in D. The full problem is finite. A feasible seed distribution is required; VESC-13 can supply one when coverage is feasible, or the included constructive bin-partition seed can be used at its achievable coverage. The implementation does not itself decide infeasibility for arbitrary t, or optimize the publication subset or acquisition policy.

Seed all affordable singletons and the feasible distribution's support. Because u_A is nonincreasing under inclusion, M=max over affordable singletons of u is a lower bound on every feasible dual eta. Writing eta=M+delta, delta>=0, turns the restricted dual into max t sum lambda-delta with constraints sum_{i in A} lambda_i-delta<=M-u_A. All RHS values are nonnegative, allowing the exact primal simplex to start with its slack basis. Its dual is a nonnegative subprobability cover; pad any unused mass with a singleton attaining M. This recovers a feasible probability distribution of equal objective value. The code checks primal and dual feasibility and equality using rational arithmetic.

## Exact pricing

For each explicit latent validity configuration z with probability w_z, store the nonnegative weight w_z |z|. The utility u_A is the sum of these weights over z containing A. At a branch-and-bound node with already audited subset P, remaining candidates R, residual budget b, and multiplier sum L(P), every feasible extension A=P union T has

    u_A + L(A) <= u_P + L(P) + knapsack(R,b,lambda).

This follows from u_A<=u_P and additive pricing of the multiplier term. Precompute suffix knapsack tables for a deterministic order of items; keep a bitmask of surviving latent scenarios. The reference DFS explores include/exclude branches, evaluates every nonempty partial feasible set as an incumbent candidate, and prunes only when the upper bound cannot exceed the incumbent. Thus it returns an exact maximum; its worst-case search remains exponential. The table construction uses O(n min(B,sum costs)) rational DP transitions, excluding bit complexity, and the scenario bitmask calculations depend on explicit scenario count.

Add a maximizing subset whenever the pricing value exceeds eta. Such a subset is absent from the restricted master. Otherwise the dual is globally feasible and the returned restricted primal is globally optimal. Finite termination follows from adding a distinct column per nonterminal round. For any intermediate master with value V_R and exact price q, the full value is between V_R and V_R+q-eta, so the residual gives a certified anytime stopping rule. The reference implementation runs to equality rather than exposing a stopping tolerance.

## Executed local evidence

The receipt has 148 assertion groups: 48 complete master comparisons against affordable-subset enumeration, 96 independent exhaustive pricing comparisons (two weight vectors for each master), and four larger synthetic cases with checked primal/dual certificates and a feasible-seed comparison. Four targeted pytest tests passed, including 162 further exhaustive pricing cases, a known rational optimum, rejection of an infeasible seed, and independent scenario replay. An independent local SciPy HiGHS floating-point LP cross-check of all 48 small masters passed with maximum absolute objective difference 4.44e-16. SciPy is not required to reproduce the exact receipt; this numerical check is supplementary and was not added as a repository test.

| n | budget | coverage t | affordable subsets | retained columns | pricing rounds | total visited nodes | exact optimal utility | seed utility |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8|15|1/2|137|27|18|1131|223/130|25/26|
|12|18|1/3|2047|38|25|3741|1069/272|31/12|
|16|31|1/3|32767|65|48|14644|101543/21414|706/249|
|20|32|1/3|524287|101|80|42236|20965/3783|665/156|

The synthetic larger worlds use 12 weighted scenario draws from a two-component validity mixture with declared seeds; these are sparse finite priors, not empirical fault statistics. Logical column and search-node counts do not imply equivalent elapsed-time gains. In the largest pool the 80 exhaustive pricing passes would each scan 524287 subsets, whereas the actual search visits 42236 partial or complete nodes in total. This counts the DFS visits, not simplex pivots, DP transitions or scenario-weight computations.

Reproduce:
    python scripts/check_receipts.py --only vesc_utility
    PYTHONPATH=src python -m pytest -q tests/test_vesc_utility.py
    PYTHONPATH=src python -m spiral_ln.evaluation_vesc_utility

The complete module receipt includes exact mixtures, multipliers and eta. The registered summary stores their digest and source hashes. Code and receipt blobs match the locally executed files. Full repository CI and Lean remain outstanding.

Next: the scenario-survival quotient (Comp Theory VESC14) gives a second exact pricing algorithm with complexity parameterized by the number of surviving latent scenario classes. Test it against branch-and-bound, especially with dense and sparse priors; the number of scenarios and their verification/acquisition cost must remain visible.
