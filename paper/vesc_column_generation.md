# VESC-13: exact column generation for hard-budget audit coverage

Evidence: exact rational optimization on synthetic integer-cost pools. No learned policy, empirical research result, polynomial-time guarantee for column generation, or measured wall-time speedup.

## Coverage problem and dual certificates

For a fixed nonempty submitted pool of n claims, let D be the nonempty audit subsets whose total positive integer cost fits the pathwise budget B. VESC-12 establishes that worst-case false acceptance <= alpha is equivalent to inclusion probability >= 1-alpha for every item. Consequently the maximum feasible minimum inclusion is

    t* = max_{p in simplex(D)} min_i sum_{A containing i} p_A
       = min_{q in simplex([n])} max_{A in D} sum_{i in A} q_i.

The optimum worst-case false-acceptance ceiling is 1-t*. If D is empty no nonempty audit is possible under the declared contract. If some item is unaffordable but D is nonempty, t*=0 and a point mass on that item is a dual certificate.

When every singleton is affordable, use the equivalent fractional packing/covering pair

    z = max sum_i y_i, y>=0, sum_{i in A} y_i<=1 for all A in D;
      = min sum_A x_A, x>=0, sum_{A containing i} x_A>=1 for all i.

Here z>0 and t*=1/z. A restricted problem seeds every singleton and deterministic cyclic greedy subsets, solves the finite packing LP by exact rational simplex with Bland's pivot rule, and prices the current packing weights with a 0-1 knapsack DP. If its maximum affordable weight exceeds one, add the violating subset. Otherwise all omitted constraints are satisfied. Normalize y and x by z to obtain q and p. The implementation independently checks their feasibility, every sampled subset's cost, and equality of the dual knapsack price and the primal minimum-coverage guarantee. Each nonterminal iteration adds a new subset, so finite termination follows; the number of iterations may be large.

At an intermediate restricted optimum z_R and pricing maximum s, the restricted primal gives t*>=1/z_R, while q=y/z_R gives t*<=s/z_R. Thus even interrupted runs admit a certified interval after exact pricing. The full solver currently runs to equality rather than exposing an interruption API.

Pricing has O(n min(B,sum costs)) DP transitions, excluding rational bit complexity and the tuple-copy cost of this reference implementation. It is pseudopolynomial in the integer budget, and the repeated exact simplex solves need not be polynomial. Column count is not a wall-clock speedup.

## Local evidence

852 small cost-vector/budget cases (one through four items with costs in {1,2,3}) compare against full affordable-subset enumeration with the same exact LP solver. The five larger deterministic synthetic pools check primal/dual certificates without enumerating all subsets; feasible-subset counts use a counting DP. The registered receipt has 857 assertion groups. Three targeted pytest tests passed locally, including independent brute-force pricing checks and coverage boundary controls. The source, tests, verifier and receipt were copied to GitHub with matching blob hashes.

| n | B | Affordable nonempty subsets | Retained columns | Rounds | Optimal t | Support |
|---:|---:|---:|---:|---:|---:|---:|
|8|15|127|13|1|2/5|5|
|12|28|2047|33|11|28/57|12|
|16|46|33812|53|24|1/2|2|
|20|55|539017|66|29|1/2|2|
|24|61|8388607|66|22|61/123|24|

Reproduce:
    python scripts/check_receipts.py --only vesc_columns
    PYTHONPATH=src python -m pytest -q tests/test_vesc_columns.py
    PYTHONPATH=src python -m spiral_ln.evaluation_vesc_columns

The direct module prints complete certificates. The registered receipt preserves a digest of them and the exact summary. These are synthetic costs drawn with seed 611303, not empirical verification expenditure. A larger 32-item exploratory invocation was stopped by its short timeout and is not evidence of completion.

## Remaining utility objective

VESC-12 maximizes expected valid releases at a required coverage, rather than maximizing coverage itself. For that LP the dual separation subproblem is max_{A in D}(u_A + sum_{i in A} lambda_i), where u_A=E[K*1(all audited items valid)] for a fixed frozen pool, K is its valid count, and lambda_i>=0 are coverage multipliers. The general u_A is nonadditive, so the additive knapsack pricing solver above is not an exact utility optimizer. For three independent fair validity bits, u_A is 1, 5/8, and 3/8 at audit sizes 1,2,3; the increments differ. One exact branch-and-bound pricing approach uses monotonicity of u_A under adding items, bounding every feasible extension of a partial audited set P by u_P plus its multiplier sum plus the additive knapsack optimum on the remaining items and budget. The bound is mathematical; a utility-pricing implementation and scaling experiment remain open.

Companion Compactification-Theory VESC13.md derives sparse certificate and early-stop bounds. Hosted CI and Lean formalization have not been run locally.
