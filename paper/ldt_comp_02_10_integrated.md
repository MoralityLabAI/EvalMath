# LDT-COMP-02–10: finite adaptive mechanism research

Companion to LDT-COMP-01, PR #126. Evidence classes: elementary proofs with stated assumptions, executed exact synthetic finite enumerations, unexecuted Lean candidates, prospective neural experiments. This is not a universal semantics for logical counterfactuals. No pretrained neural model was evaluated. BigInt rational arithmetic was chosen for the new self-contained Node verifier; existing Python oracle remains untouched.

## 02 — Dynamic quotient

Consider a finite latent state space, terminal utilities relative to a fixed zero-baseline action, fixed probe costs, and a finite horizon. Each probe has a kernel K(s',o|s) over joint next state and observation, and may repeat. Start a partition by equal terminal contrast vectors. Refine by the tuple of current class and, for every probe, every observation and destination class, the summed transition probability. Finite monotone refinement terminates. Any stable partition preserving the terminal label refines every iteration (induction), hence the result is coarsest among partitions preserving this contract.

For any initial belief, its pushforward to blocks determines expected terminal contrasts. A stable partition also determines each probe's observation law and posterior on blocks. Induction on horizon therefore gives equal optimal values in the original and quotient belief processes, including state-changing and stochastic probes. This is a lumpability/bisimulation style result, not a claim of novelty in POMDP theory or a minimal quotient for one fixed policy objective.

Executed example: six states, four stable classes [0,0,1,1,2,3], one refinement round. Over all weak compositions of mass 3 into six states and horizons 0,1,2, exact belief DP equals both quotient DP and a separately implemented alpha-vector enumeration of deterministic observation-contingent policy trees (168 cases).

## 03 — Noncommuting edits

Two deterministic edits f,g need not commute. For a fixed starting state, the point-mass TV distance between their ordered compositions is the indicator of inequality of their outputs. The exact census of all 27 maps on three states gives 588 noncommuting ordered pairs of 729 (2,187 point comparisons). This is a census, not an empirical frequency for transformer edits. Reset then flip differs from flip then reset. The dynamic quotient in 02 preserves probe order via the actual joint transition kernel, rather than an unordered set of probes.

## 04 — Distillation and identification

Natural behavior and physical-action interventions are identical in the 101 coupling witnesses from 01. A student conditional probability model B=U + q*(Z-U) fits the natural distribution at every q when Z=U. Off-support examples with (U,Z)=(0,1) provide Bernoulli(q) labels; constrained least squares over [0,1] yields qhat=t/n. For iid samples the exact MSE is q(1-q)/n, corroborated at all 101 q grid points and n=1,2,4,8,16,32 (606 checks of normalization and moment formula). Decide C iff 5*qhat>1. Exact binomial risk averaged uniformly over q=k/100 declines from 0.4289604 at n=1 to 0.01248941 at n=32. Worst grid regret declines from 0.8 to 0.07099075. These numbers are for this finite model, decision rule and prior, not LLM learning curves.

## 05 — Partial identification

Let Y0,Y1 be binary potential outcomes for Z=0,1, and assume consistency Y=Y_Z. In observed cell (Z,Y)=(0,0), missing Y1 can make effect 0 or +1; (0,1) permits -1 or 0; (1,0) permits -1 or 0; (1,1) permits 0 or +1. Consequently the sharp population interval is [-(p01+p10), p00+p11]. Independently setting each missing binary potential outcome realizes both extrema. Mixtures attain intermediate population effects. For a finite fixed population the values form a discrete grid. Under monotone response Y1>=Y0 the sharp lower endpoint is zero and the upper is unchanged. No independence or exchangeability is assumed. Enumerated 1,716 populations of six persons over eight types and 462 monotone populations; all 84 observed tables in each case attain the stated endpoint numerators. This is an operational potential-outcomes result; an interpretation as logical dependence requires the intervention contract.

## 06 — Complementarity and bounded reasoning

For k independent uniform bits, terminal gain +/-G by parity, each strict subset has zero expected gross information value, because at least one unseen fair bit randomizes the parity. For k>=2 and positive per-bit cost c, one-step greedy stops. Conditional on any strict subset, the remaining bits still have uniform parity. Backward induction: with m remaining bits, optimal continuation value relative to stopping is max(0,G/2-m*c). Thus root value max(0,G/2-k*c); all 252 subsets of k=2..7 checked at G=4k. The conclusion assumes only individual bit probes, positive additive costs, and no extra information. A noisy or partial probe menu requires its own oracle.

## 07 — Formalization

lean/FeedbackChannel/LDTComp.lean contains five candidate rational theorems: contrast equality iff constant offset, iff regret equality given maximizing indices, approximate optimizer regret, interval regret, and strict interval pruning. No sorry or extra axioms in source; not kernel checked in the chat runtime. Do not add to the verified Lean claims until replay succeeds:
    cd lean && lake env lean FeedbackChannel/LDTComp.lean
Finite corroboration: 20,625 optimizer comparisons and 91,125 interval certificates. These are not a substitute for Lean replay.

## 08 — Explicit predictor games

A policy pi maps empty/full to two-box (0) or one-box (1). The predictor fills with probability a if pi[1]=1, else 1-a. The expected commitment utility is p*(M+k*(1-pi[1]))+(1-p)*k*(1-pi[0]). This explicit generative contract is separate from an impossible perfect fixed-point stipulation. Every policy evaluated independently by enumerating ten equiprobable draws for the accuracy grid (2,464 values). At a=9/10,M=100,k=1 the unique best committed policy is [0,1], value 901/10. A policy-sensitive predictor may respond to randomization itself; an external mixture of deterministic endpoint worlds does not generally implement the randomized policy. Example: perfect prediction rewards pure C with 100, pure D with 1, but refuses any nonpure policy, which at p=1/2 yields 1/2 rather than external-mixture value 101/2.

GPTStoryworld companion draft PR #24: https://github.com/MoralityLabAI/GPTStoryworld/pull/24. Standalone Python game, 1,536 exact trajectories and sibling fixtures, separate committed policy regret and physical override gain. It has a reset/commit/step interface and JSONL logs; no existing engine replacement or neural opponent.

## 09 — Local counterlogical repair

Finite propositional hard constraints H, query Q, weighted soft constraints P_i. Among assignments satisfying H and Q, minimize weighted violated soft clauses; report infeasibility if the set is empty, otherwise minimum cost, all minimizing assignments and utility bounds. Classical truth inside each surviving model avoids deriving arbitrary unrelated facts from a discarded soft contradiction. Weights, hard/soft distinction and candidate universe are specified inputs, not inferred from logic itself. There is no canonical probability distribution over minimum repairs. Choosing which axioms are relaxable is a modeling problem. Exact enumeration checked 4,096 two-variable contracts against an independent one-soft-clause bitmask oracle and 512 three-variable weighted repair fixtures. Higher-dimensional truth tables occur in heldout gym packets.

## 10 — Recursive abstraction and certification

For intervals L_i<=v_i<=U_i, choose j maximizing L. For every i != j, v_i-v_j<=U_i-L_j, and regret of j is at most max(0,max_{i!=j}(U_i-L_j)). If U_i<L_j, i is strictly suboptimal. Verified all 91,125 three-action combinations of truth and radius grids.

Eight-state abstraction example: uniform 3 hidden bits, gains -8 except state 111 with +56. Query costs: one bit 1, two bits 8/5, three bits 3. Adaptive policy buys one bit then stops on zero, otherwise buys the next bit and repeats. Expected cost 1+1/2+1/4=7/4; gross value 7; net 21/4. Exhaustive search over all 128 fixed subsets gives optimum 22/5 (e.g. pair plus remaining bit, gross 7 minus 13/5). Direct three-bit oracle costs 3, net 4. Recursive search over all available masks agrees with adaptive policy.

Calibration: uniform prior q=k/100, k=0..100, Bernoulli intervention samples at cost 1/200, horizon 16. Exact posterior weights k^t*(100-k)^(n-t); backward induction on (n,t) compares stop value max(0,E[5q-1]) against sample cost plus two continuation branches. Visited 153 posterior states. No-sample 3/2, best fixed n=6 gives 1.528082264675, adaptive 1.5554747410052043, expected sample count 3.927219420655701, perfect free information 162/101. All fixed depths 0..16 checked against adaptive optimum. Receipt stores exact fractions.

Approximate finite-horizon guarantee (algebraic derivation, not machine checked): aligned state spaces/interfaces and histories, initial coupling exact, per-probe joint transition-observation kernel TV <= delta, common state-independent probe costs in [0,C], terminal relative utilities in [-G,G] and pointwise error <=epsilon on aligned states/actions. Couple transitions until divergence (probability <=1-(1-delta)^H). On matched trajectories costs cancel and terminal utility differs <=epsilon; otherwise total utility gap <=2G+HC. Hence uniform history-policy value error <=epsilon+[1-(1-delta)^H]*(2G+HC). Optimal approximate policy regret in original <= twice that uniform error. For a quotient map, the bound requires an aligned pushforward kernel or a valid coupling; behavioral similarity is insufficient.

## Reproduction and gym

Node 22 or a modern Node with ESM/BigInt:
    node scripts/run_ldt_comp_02_10.mjs verify
    node scripts/run_ldt_comp_02_10.mjs generate /tmp/ldt-comp
    node scripts/run_ldt_comp_02_10.mjs score heldout /tmp/responses.jsonl

The two campaign functions were executed in a JS runtime and their committed source contents fetched back to verify the match. Receipts pin Git blob SHAs; the CLI recomputes them and regenerates exact receipts. The CLI wrapper itself awaits repository checkout/CI replay; scorer normalization and duplicate-rejection core were executed. Generator produced 432 packets in memory, 48 roots x 9 families, 216 train/108 dev/108 heldout. Complete family input JSONs are unique across splits, with selected structural holdouts: new noisy observation kernels and horizon 3 (02), map dimension 4 (03), monotonicity constraint (05), parity depth 6–7 (06), four-variable truth tables (09). Shared templates remain; this is a diagnostic rather than an independently secret benchmark. Root IDs are distinct, inputs are not guaranteed disjoint by every individual scalar parameter. Public and evaluator-only outputs separated by the CLI with SHA-256 manifest. Score verifies normalized exact answers and tracks explanation presence, not reasoning correctness. Gold is deterministic and publicly reconstructible; use newly generated private roots for independent neural claims.

## Prospective cross-repo experiment

For DataGoblin/LoopedTransformers/SelfModels/BPD, freeze model pairs and mechanism sites before collecting data. Candidate shared components must be declared by an operational replacement contract (e.g. a tested common latent bit, a fixed input feature, or a mapped decision subroutine). Distinct neural representations require an explicit alignment map. Compare natural output agreement, physical-action override, independent shams of equal magnitude, and paired shared-component edits under matched roots. Measure q as paired difference of binary partner actions; on n independent roots Hoeffding gives confidence radius sqrt(2 log(2/alpha)/n) for differences in [-1,1]. Repeated generations on one root are not independent roots. Report interval, threshold crossing, intervention regret and calibration, with mechanism validity controls and no claim that edits establish counterpossible semantics.

Distillation: compare equal-budget natural-only, matched sham, and genuine off-support edited demonstrations, with a fixed student initialization/training schedule, separate heldout mechanism families and root-disjoint confirmation. Compare learned decision regret and factual accuracy, intervention effect error, null-edit specificity and generalization. Treat the synthetic exact learning curve as a sanity check only.

BPD: compare fixed compute, myopic value-of-information, two-step lookahead, learned complementarity and exact oracle under matched probe costs and seeds. Separate wall time, token count, inference loop count, regret and stopping overhead. Use no-op/reordered probes to test whether causal structure, rather than extra token budget, supplies the benefit. Keep answer and explanation scoring separate. Agent interaction: use companion Storyworld environment with hidden seeds, separate predictor and committed actions, prevent oracle data in prompts, evaluate physical overrides separately.

No neural checkpoints or Lean kernel available in current runtime. All empirical neural, broad logical-semantics, and native Storyworld integration claims remain open.
