# VESC-09: frozen audit economics under endogenous evaluation

Evidence: algebraic and finite rational minimax results, not a trained agent, an empirical estimate of evaluator corruption, or a verified forecast of RSI.

## Identifiability and audit contract

An internally controlled score can be constant at one for every external label configuration. Without a restriction linking scores to labels, the score transcript identifies no external error rate. Freeze the population of research claims, their stratum membership, and their external truth labels before the independent audit draws its private randomness. A perfect external test observes a fixed item's truth label at declared cost. Reject the pool on the first invalid claim; accept on all pass. No side information beyond binary pass/fail is observed. This is a frequentist bound on false acceptance of a fixed bad pool, not a posterior probability of badness conditional on passing. Independence of the labels themselves is unnecessary. Independence of sampling from the frozen labels conditional on the declared design, and integrity of the external tests, are essential.

## Finite minimax theorem

For stratum sizes n_i, costs c_i, hard audit budget B, and at least K invalid claims, define the feasible allocations m by 0 <= m_i <= n_i and sum c_i*m_i <= B. The unknown invalid-count vectors k satisfy 0 <= k_i <= n_i, sum k_i = K. The worst case with at least K equals the worst case with exactly K: removing invalid labels cannot decrease the all-pass probability for a fixed audit design.

For a uniform sample without replacement inside each stratum, the conditional all-pass probability is
    A(m,k) = product_i [binom(n_i-k_i,m_i)/binom(n_i,m_i)].
The convention is binom(a,b)=0 for b>a. A randomized allocation p has false-acceptance probability bounded by max_k sum_m p(m)*A(m,k). The exact minimax value is
    v = min_p max_k p^T A[:,k] = max_q min_m A[m,:] q.
Both distributions lie on finite simplices. A feasible primal/dual pair with matching objective certifies the answer by weak duality. Removing coordinatewise dominated allocations is valid because additional samples cannot increase the all-pass probability.

The minimax reduction also covers adaptive binary audits: condition on an auditor's internal random seed and follow its counterfactual all-pass branch. This fixes a feasible list of items, irrespective of the actual labels. All-pass occurs exactly when every item on that list is valid. A policy that stops early after a failure has the same false-acceptance probability. Randomizing each stratum's item identities by a uniform permutation symmetrizes the policy without worsening its worst-case risk; the resulting list induces a distribution of allocations. Hence adaptive pass/fail acquisition alone cannot beat the minimax mixture. This does not cover informative graded responses, additional provenance observations, changing populations, or audit-dependent labels.

Equal unit costs give the standard uniform sample minimax law binom(N-K,m)/binom(N,m), for m=min(B,N). The matching lower bound follows by assigning K invalid positions uniformly across the full population: every fixed m-item set has the same average miss probability.

## Exact witness

Two strata of four claims; costs (1,2); K=2; B=5. Feasible maximal allocation rows (1,2),(3,1),(4,0), with invalid-count columns (0,2),(1,1),(2,0). The exact matrix is
    [[1/6,3/8,1/2],
     [1/2,3/16,0],
     [1,0,0]].
The primal allocation probabilities (3/5,2/5,0) make each column's payoff 3/10. The dual probabilities (9/25,16/25,0) give the first two rows payoff 3/10 and the third 9/25. Thus v=3/10 and the best fixed allocation has worst-case miss probability 1/2. These are exact conditional risks in this toy problem.

## Repeated research rounds

Freeze each round's pool and design before its fresh audit randomization. If the conditional false-acceptance probability in each round is bounded by alpha_t, and the nonnegative predictable allocations satisfy sum_t alpha_t <= alpha almost surely, then the probability of ever falsely accepting a bad round is at most alpha. Proof: condition on the pre-draw filtration (including the frozen pool and external labels), apply the conditional bound, and sum the resulting expectations using the union bound. No independence between rounds is needed. Optional selection of rounds or stopping must be included in that filtration. This is familywise error control, not a guarantee on each accepted claim or on the cumulative number of true discoveries.

A common-mode verifier defect breaks the perfect-label premise. If all external checks fail to identify invalid claims on a shared event of probability beta, then a bad pool passes with probability at least beta on an all-pass acceptance rule in that model. More calls to the same flawed verifier do not remove that floor. Independent source acquisition and calibration are separate costs (VESC-06/08B).

## Reproduction

    python scripts/check_receipts.py --only vesc_endogenous
    PYTHONPATH=src python -m pytest -q tests/test_vesc_endogenous.py

305 local assertion groups: 284 independent sampling enumerations, 18 finite games with exact primal/dual certificates, and three equal-cost controls. Three targeted tests passed after fixing the expected list of feasible allocations in a unit test. Full repository CI and Lean verification remain open.

Next: costed noisy auditors with common-mode verifier failures; audit-state quotients with evolving interfaces; blinded scale-transfer research tasks.
