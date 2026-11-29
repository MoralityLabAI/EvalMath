# VESC-11: hard-budget, false-acceptance-constrained discovery

Evidence: exact finite synthetic optimization, algebraic guarantees under the declared interface. No learned policy, physical scaling, or autonomous discovery result.

## Contract

Reuse the VESC-10 worlds (three claims, shared source flip, independent static local measurement flips, one-time proxy/source/target probes). A nonempty frozen pool S of m claims now permits a uniform sample of a distinct items, with a>=1 and audit cost 2a. Release the entire pool only if every sampled label is valid. Empty submission is free. External audit randomness is independent of the frozen labels conditional on S, history, and sample size. The objective is expected number of valid released claims, not VESC-10's penalized utility. Risk means the event of releasing at least one invalid claim. Hard budget B holds on every realized trajectory, including randomization. No graded audit outputs, model collection, or verifier faults are included.

If K of the m items are valid, all-pass probability is C(K,a)/C(m,a) (zero when K<a). The conditional expected valid release count is K times that probability and conditional bad-release risk is the probability times 1[K<m]. The oracle computes these exactly using integer masses scaled by the LCM of audit denominators.

## Two guarantees

Pool-wise robust: conditional on each frozen nonempty pool, every assignment of labels with at least one invalid item has acceptance probability <=alpha. This is a deliberately conservative contract, even for assignments that evidence already rules out. Under a uniform sample of size a, the worst assignment has exactly one invalid item, and the miss probability is 1-a/m. This is the equal-cost single-stratum case of VESC-09. If the sample size A is randomized independently of the frozen labels given the public history and pool, the condition is E[A]>=m*(1-alpha). Every sampled size must individually fit the budget. For a given pool, choose the distribution of positive feasible sizes maximizing expected valid releases with this mean constraint. A vertex of this simplex cut uses at most two sizes; enumerate feasible pure sizes and pairs straddling the threshold. Optimize recursively over acquisitions using scalar Bellman induction. The result is exact among policies using uniform within-pool sampling; it does not optimize posterior-informed asymmetric item-addressed audit designs.

Episode Bayes: require P(bad release)<=alpha under the declared prior over latent labels and faults and all acquisition, audit and policy randomization. This is a marginal event probability, not a worst-case conditional false-acceptance probability for a bad frozen pool, nor the fraction of released claims that are invalid. It relies on prior calibration. Pool-wise robust implies episode Bayes, since conditional on each bad pool the pass probability is <=alpha. The converse fails.

## Convex risk/reward recurrence

At each compatible-row state, unused menu and remaining pathwise budget, form the set of achievable (risk,expected valid releases) pairs, weighted by the original prior masses of the compatible rows. Terminal options enumerate all frozen subsets and feasible positive audit sizes, plus abstention. For each affordable probe, partition the rows by its observation. Its feasible outcome set is the Minkowski sum of the child sets, since continuation policies can differ across observed branches. Take the union over terminal and probe actions. Independent external policy randomization gives the convex hull of the deterministic policy points. Convexification commutes with Minkowski addition of finite sets, and dominated points can be dropped when seeking maximal utility at a risk upper bound. Hence retain only the increasing concave upper-left Pareto chain at every node. Intersect the root chain with risk<=alpha times its total mass; interpolate adjacent vertices when necessary. This is an exact value oracle under the stated interface. It does not yet export policy trees or a runtime policy collector.

## Exact census

Reuse VESC-10's 12 dev and 12 distinct confirmation parameter tuples, budgets 3,5,7, alpha in {0,1/100,1/20,1/10,1/3,1}. 432 root-budget-risk cells with both frontiers. 1248 assertion groups: 12 independent uniform audit enumerations, 12 exhaustive small policy-tree/hull comparisons, and 1224 ordering, feasibility and monotonicity assertions across the main worlds. Three targeted pytest tests passed locally. Local execution used the World/roots interface reproduced from the fetched VESC-10 source; the full repository and Lean suite were not executed.

Confirmation averages at B=7 (robust, episode Bayes):
- alpha=0: 14639/12288, 15161/12288
- alpha=1/100: 732949/614400, 218054231/168960000
- alpha=1/20: 147389/122880, 23573463021767/16919384064000
- alpha=1/10: 74207/61440, 528674045197/365773824000
- alpha=1/3: 47897/36864, 1523/1024
- alpha=1: 1523/1024, 1523/1024.

The zero-risk gap is legitimate: a calibrated belief may establish that every submitted item is already valid. The robust contract still audits every item at alpha=0. A unit test with three certainly valid claims and B=2 produces value 3 for episode Bayes and 1 for robust safety. No inference about real ML research costs follows from these toy values.

## Reproduce

    python scripts/check_receipts.py --only vesc_frontier
    PYTHONPATH=src python -m pytest -q tests/test_vesc_frontier.py
    PYTHONPATH=src python -c 'from spiral_ln.evaluation_vesc_frontier import receipt; print(receipt())'

The registered receipt stores exact aggregates and a digest of all per-root results. VESC-12 should integrate heterogeneous audit costs and posterior-informed asymmetric audit selection under worst-case per-item inclusion constraints, then recover executable optimal policy trees, construct prospective hidden worlds, and add independent labels from real scale-transfer experiments.

Follow-up: [VESC-12 asymmetric verification](vesc_asymmetric_verification.md) adds heterogeneous hard-budget audit costs, exact per-item coverage constraints, and replayable robust acquisition trees.
