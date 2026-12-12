# EVALSA-05: complementary mechanistic probes and episode information covers

Status: handwritten theory and exact finite reference, no Lean certification or native model experiment. Companion [QI-03](../../paper/active_quotient_fractional_information.md), [EVALSA-04B](https://github.com/MoralityLabAI/EvalMath/pull/117) and [EIM-01](../../paper/eval_to_mechanism_eim01.md). The KL chain rule, Fourier characters on binary cubes, fractional covers and Bayesian experiment design are established mathematics. This is a specific coupling to recurrent mechanistic identification, not a priority claim.

## 1. Reset-root probe model
Let one reset episode draw fresh X in F_2^n. Under W0 it is uniform. Under alternative WT, for a nonempty support T, the probability of x is 2^-n(1+epsilon*(-1)^(sum_{i in T} x_i)), with 0<epsilon<1 fixed. The world label persists across episodes and fresh roots are independent conditional on world. Within an episode reveal distinct bits, optionally adaptively, keeping the same root; reset discards it. A probe bundle S reveals all X_i for i in S. Its cost w(S)>0 can include reset overhead and readout/intervention expense. To use the cover below, the cost of any episode ending at S must equal or exceed w(S), and the allowed terminal sets must contain every reachable final reveal set (including early stops with no probes, which contribute no information). The policy, any random tape and reset decision are world-independent conditional on its actual public history; bounded total actions suffice for the identities.

Marginal identity: if T is not contained in S, summing over any unseen bit of T cancels the parity term, so the S-marginal is uniform. If T is contained in S, its density relative to uniform is 1+epsilon*chi_T(x). Consequently

    KL(P0^S || PT^S) = kappa * 1[T subset S],
    kappa = -log(1-epsilon^2)/2.

All strict-subset marginal probes are powerless for detecting a pure parity interaction. Probes obtained on independent reset roots cannot reconstruct the joint bit pattern. A same-root multi-feature intervention is therefore a distinct experimental operation, with a declared joint distribution and cost. The model uses biased parity as an exact positive control for complementarity, not an assertion that a trained transformer's features follow it.

## 2. Adaptive completion identity and information cover
For any bounded adaptive within-root reveal policy, before the support T has been completed, each revealed history marginal agrees under both worlds. Conditional on the observed prefix and the chosen next bit, the distribution of that bit is uniform under W0 and WT unless this reveal first completes T. At completion the conditional alternative probabilities are (1+epsilon)/2 and (1-epsilon)/2 in an order determined by the prior revealed parity; the baseline remains uniform. The conditional KL is exactly kappa regardless of that order. After completion every further unrevealed bit is uniform under both. By the stopped transcript KL chain rule (policy action probabilities cancel), summing conditional increments across independent episodes yields

    KL(P0^transcript || PT^transcript) = kappa E0[number of roots whose final reveal set contains T].

An adaptive choice of the final set can correlate with outcomes; one must not simply condition on that set and assume its unconditional marginal is the same as a predeclared bundle. The conditional completion proof avoids that error. Reset must be observable and preserve no undeclared latent side channel. Arbitrary correlated noise, repeated reveals, hidden action-dependent changes or probes mixing roots need a new likelihood model.

For each alternative T_j, any baseline-vs-alternative test with both error probabilities <=delta<1/2 needs KL >= beta_delta=(1-2delta)log((1-delta)/delta). If N_S counts episodes ending at final set S, then

    sum_{S: T_j subset S} E0 N_S >= beta_delta/kappa.

Therefore baseline expected cost is at least (beta_delta/kappa) tau_f, where

    tau_f = min sum_S w(S) z_S
      s.t. z_S>=0, sum_{S: T_j subset S} z_S >=1 for each j.

Its dual maximizes sum_j y_j subject to y>=0 and sum_{j:T_j subset S} y_j<=w(S) for each admissible S. Weak duality and matching feasible rational objectives give exact certificates. An absent containing bundle makes identification impossible under this interface even with arbitrarily many reset roots. Fractional lower bounds concern expected counts; integer covers are not interchangeable. This is necessary, not an achievable stopping/sample guarantee.

More general dependent probes: for arbitrary finite worlds the conditional KL increment at public history h and action a is d_j(h,a)=KL(P0(.|h,a)||Pj(.|h,a)); its baseline occupancy-weighted sum is transcript KL. Replacing d_j by valid uniform upper bounds per abstract cell yields a relaxation and necessary cost bound, but may lose tightness or admit infeasible occupancies. The parity identity is exact because increments occur only at support completion. Do not sum marginal single-probe KL when observations share latent roots.

## 3. Exact certificate examples
- three pair interactions, max bundle two: fractional optimum 6, integer optimum 6; exact matching primal and dual certificates in report.json.
- three pair interactions, full bundle allowed: fractional optimum 3, integer optimum 3; exact matching primal and dual certificates in report.json.
- singleton alternatives, only pair bundles: fractional optimum 3, integer optimum 4; exact matching primal and dual certificates in report.json.
- overlapping interactions with setup cost: fractional optimum 5, integer optimum 5; exact matching primal and dual certificates in report.json.

The pair-interaction case with three binary features costs 6 cover units when only pairs can be purchased, and 3 when the full triplet is available at additive cost. This halves the specific information-cover lower-bound coefficient. Singleton alternatives with only pair bundles exhibit a 3 versus 4 fractional/integer gap.

## 4. Cost-aware identification pilot
For comparison, take a Bayesian binary classification problem with W0 versus a prior mixture of fixed alternatives. At every reset choose one bundle S and receive its joint observation on a new root; same-root sequential policies are not included in this separate pilot. Horizon is at most two reset episodes. Terminal wrong-classification loss L, bundle cost c(S). With unnormalized hypothesis weights w, stop loss is L min(w0,sum_j wj). Each bundle costs c(S) sum(w) and updates hypothesis masses by its likelihood. Induction gives a finite belief DP; use integer-scaled masses (D=16 for n=3, epsilon=1/2), with stop tie preferred. Compare greedy one-step, best fixed bundle sequence of length 0..2 with terminal Bayesian classification (known prior; no adaptive intermediate stopping), blind and adaptive oracle. Independent depth-two calculation enumerates the first bundle and each possible second decision separately. This is a Bayes-cost criterion, separate from the earlier uniform frequentist error constraint.

The sweep has six alternative-support families, three bundle cost schedules, four terminal losses and three priors: 216 cases; 39312 independent second-choice checks. Optimal strictly improves on greedy in 4, fixed sequence in 7. Mean cost+error on equally weighted designed grid:
- blind: 10.333333
- greedy: 10.207203
- fixed: 10.210097
- adaptive: 10.197944

The marginal checker enumerates n=2..5 all support/bundle pairs: 1300 marginal comparisons, 14382 prefix/next-bit conditional comparisons. 1000 pairs are exactly invisible, 300 informative. Integer probability rows normalize exactly. All checks passed in the reference runtime. These are constructed finite calculations, not sample estimates or neural results.

## 5. BPD/LSA empirical handoff
Define explicit candidate mechanisms (cue shortcut, proof path, multi-register interaction, null), true readouts and fixed native loop clocks. Give every probe a typed source root, donor, component/visit, target suffix, observation channel and cost. Include same-root joint interventions and independent-root controls. Measure single-component vs joint response distributions, and estimate held-out conditional divergence (or a conservative bound) under specified noise/quantization. For a learned model do not presume parity factorization or independence. Control intervention damage, baseline behavior, effect interaction, source labels and root-level multiplicity. Fit a probe policy on train roots, choose costs on dev, compare equal-compute marginal greedy, bundle greedy, fixed coverage and adaptive acquisition on a locked structural split. Compute identification error vs explicit candidate hypotheses; an observed mechanism label needs independent verification, and rejection of a candidate set does not prove a unique true mechanism. Charge feature extraction, intervention reruns, resets and verifier cost. Use QI-03 only if its IID reset assumptions hold, and the conditional transcript variant when the likelihood model supports it. No paid teacher or native checkpoints accessed.

## 6. Reproduce
Run node research/evalsa05/run.mjs --check (Node >=20). The committed report is regenerated exactly. All finite fixture arithmetic uses JS safe integer range; averages use floating point only for display. No external dependencies.
