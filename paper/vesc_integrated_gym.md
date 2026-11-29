# VESC-10: integrated procedural research acquisition and frozen audit

Evidence: exact finite synthetic control and small independent brute-force verification. No LLM, training, physical ML scaling or actual scientific discovery is claimed.

## Interface

Three candidate claims have independent Bernoulli validity bits Z_i. A shared persistent source fault G flips all cheap measurements; independent fixed per-claim measurement errors E_i can flip them again. Cheap proxy i reports Z_i XOR G XOR E_i (cost 1). Source diagnosis reveals G (cost 2). Target verification reveals Z_i exactly (cost 3). Every probe is used at most once. World parameters are declared rational priors with denominator four, and the hidden outcomes are sampled privately in the episode adapter. Local measurement faults here are static, not the accumulating execution faults in VESC-08; no claim of integrated dynamic repair has been made.

A policy submits a frozen subset S. Empty submission is free. A nonempty submission costs two units for a single uniformly sampled exact audit; all claims are released if that audit passes, otherwise none. The auditor draws only after submission freezes. The objective is expected valid releases minus twice expected invalid releases; ties prefer lower bad-release probability, then lower spend. All policies have the same hard pathwise budget, and probes must reserve the audit cost. The audit is perfect on the sampled claim only. No false-acceptance target is imposed on these policies; bad-release probability is reported separately.

## Exact oracle

A belief state is the compatible finite latent rows with their prior masses, unused probe menu and remaining budget. If m claims are submitted and k are valid, pass probability is k/m. Conditional on the latent row, expected valid and invalid releases are k^2/m and k(m-k)/m; the probability of a bad release is (k/m)*1[k<m]. For each admissible probe, partition the current rows by outcome, recursively optimize each child, and add its unnormalized expected metrics. Compare with terminal submission over all subsets. The resulting lexicographic Bellman optimizer is exact by induction on the number of unused probes; costs are logical units. This is an upper bound for policies under the declared priors and interface, not a universal bound on research productivity.

Compare optimal adaptive, optimal fixed probe subset with posterior-dependent terminal choice, one-step greedy acquisition, adaptive without source diagnosis, adaptive proxy-only, adaptive target-only, and no acquired evidence. All terminal decisions use the same oracle. Greedy is one specific no-positive-immediate-gain stopping rule; it is not a bound on all heuristics.

## Census

Twelve distinct development and twelve disjoint confirmation parameter tuples (seeds 611290 and 611291), budgets 3,5,7, seven policies: 504 policy-world-budget cells. The confirmation split is reproducible, not a secret prospective holdout; there was no fit or hyperparameter selection. All expectations integrate the latent distribution exactly. 1128 assertion groups include 12 explicit terminal audit comparisons and 12 exhaustive two-claim decision-tree comparisons, 24 memory controls, and 1080 budget/ordering checks. Four targeted pytest tests passed. Mean confirmation utility at budget seven is 32473/24576 adaptive, 15851/12288 fixed, 3929/3072 no-source, 2393/2048 greedy, 415/384 target-only, 3193/3072 proxy-only, 19/24 no evidence. Adaptive bad-release probability is 157/4096. Larger utility does not necessarily imply lower bad-release probability.

Matched acquisition memory control: acquire all three proxies and source diagnosis for five units and reserve two for auditing. Retain or erase the source observation before terminal selection; no further probe is allowed. The retained policy improves utility strictly on all 24 worlds. Mean confirmation utility is 15491/12288 vs 3193/3072 (21.29% relative gain). Expected spend can differ slightly because empty submission skips audit. This is evidence for the costed decision value of retaining source identity under the fixed interface, not a neural memory experiment.

## Reproduction and agent interface

    python scripts/check_receipts.py --only vesc_gym
    PYTHONPATH=src python -m pytest -q tests/test_vesc_gym.py
    PYTHONPATH=src python -m spiral_ln.evaluation_vesc_gym

The compact registered receipt contains exact aggregate metrics and a SHA-256 digest of all deterministic per-root rows, recoverable with the last command. The episode adapter exposes public priors, remaining budget, legal probes and observed transcript. A collector must keep the Episode instance and both independent evaluator seeds private, pass only public() and probe outputs to the policy, and withhold submit() truth metrics until evaluation is over. Python private attributes are not a security sandbox; process isolation and a model/API collector remain to be implemented. Use new parameter families and evaluator-held seeds for prospective learned evaluation. The current gym omits dynamic execution repair, varying target costs, and adjustable multi-item audit schedules; these are concrete extension gates.

Companion Compactification-Theory VESC10.md develops the exact observational-state quotient and the source-memory ablation interpretation.

Follow-up: [VESC-11 constrained discovery frontier](vesc_constrained_discovery.md) adds adjustable uniform audit sizes and separate robust and Bayesian false-acceptance constraints.
