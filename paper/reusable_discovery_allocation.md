# RDA-01: expected reusable discovery under a compute budget

Evidence: algebraic finite-horizon recursion and exact finite synthetic examples. No empirical productivity, causal mechanism, economic calibration or model-training claim. Companion to CLV-01 ([PR #132](https://github.com/MoralityLabAI/EvalMath/pull/132)); the statistical confirmation gate remains binding.

Let a declared finite latent world determine every action's signal and a set of verified artifact IDs. A trusted synthetic environment owns these outputs. A research state records posterior support, completed actions, already held artifact IDs and remaining integer compute budget. A positive cost is paid for each action. Explicit prerequisites and a closed external evidence gate constrain availability; in particular the optimizer cannot spend its way through a closed confirmation gate. The artifact utility dictionary is an externally supplied, illustrative preference over distinct reusable objects, not a verdict count. Repeated verification of the same object yields no second object utility, though its signal may help later decisions. A genuinely new scoped verification or counterexample can be a distinct registered object.

With U additive over unique artifacts, price lambda, legal actions A(s), and observation branches o with probabilities given by conditional masses, the Bellman identity is

V(s) = max(0, max over a in A(s) of [-lambda c(a) + sum_o P(o|s,a)(U(new artifacts) + V(s'))]).

This maximizes expected incremental reusable value less compute charge subject to a hard budget. Proof: any nonempty policy chooses a legal first action, pays its cost and branches on the observed signal and awards. Conditional continuation is optimal by induction on remaining budget (strictly decreases). Stopping yields zero. The finite maximum is attained. No independence across actions is assumed: the shared latent row persists. Scope: declared deterministic responses conditional on finite latent worlds, nonnegative additive registered object utility, static authorization, known cost and prior, each action at most once.

## Why raw value/compute is insufficient

The exact finite control includes an unlock trap: cheap gives value 3 for one cost unit; derive_invariant costs one and unlocks compile, which costs two and gives value 10. Budget 3, price 1. Immediate ratio picks cheap and has optimal continuation value 2. Deriving first reaches 7. Regret 5. A scouting case with equally likely routes, route cost 2 and utility 8, scout cost 1 and budget 3 gives scout-first net 5 vs immediate route net 2. The ratio-first regret is 3. A closed-gate empirical confirmation with hypothetical utility 100 remains inadmissible. A reusable obstruction can earn value in the negative-result case; cosmetic repetition with no new object or useful information should stop. A relay with the same latent signal is not independent information.

An independent exhaustive reference enumerates all complete contingent plans for the eight tiny fixtures, summing latent mass times final inventory utility less spend. Compare every first-action value to the Bellman solver. A tie at zero includes stopping. All arithmetic is Fraction; no trained model, paid job or confirmation data.

## Learning research taste

Export public decision packets, action values and optimal action sets only from independently verified, explicitly train-registered synthetic tasks. Keep development fixtures out of the train pool; preserve root lineage and report regret, compute, unique verified objects and invalid gate actions independently. Do not train an agent on the future realized hidden row or use a utility number as proof of correctness. Empirical calibration of prior probabilities, object identity, utility and cost is a later human/independent-review task; this is not a universal reward function or a license to alter evaluation gates.

Reproduce:
`python -m pytest -q tests/test_evaluation_research_allocation.py`
`python scripts/verify_evaluation_research_allocation.py --output /tmp/rda01.json`

The focused CI emits a source-hashed deterministic receipt. This draft awaits global receipt registration and broader review.
