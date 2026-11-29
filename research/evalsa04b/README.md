# EVALSA-04B: causal stopping observability and cost-aware monitor acquisition

Status: handwritten proofs and exact finite controls. No Lean build or neural checkpoint. Companion [EVALSA-04](https://github.com/MoralityLabAI/EvalMath/pull/116), [QI-03](../../paper/active_quotient_fractional_information.md), [RMP-MG-01](https://github.com/MoralityLabAI/LoopedTransformers/blob/f86175f6a31c4d64f86f773df8e5cd78b70e5684/papers/rmp_looped_mechinterp/monitorability_gap/theory.md). Standard Bayesian decision theory, value of information, dynamic programming and Taylor bounds underlie this application.

## 1. Decision-specific dark fibers
Fix a finite horizon and full-information Bellman Q values for STOP and CONTINUE (a specified continuation action, or a full-information best continuation if explicitly granted). A(h)=Q_continue(h)-Q_stop(h). First decision observes o=g(h); afterward the same full-information oracle continuation is granted to both arms. STOP regret is E[A_+|o], CONTINUE regret E[(-A)_+|o]. The minimal one-decision conditional regret is
    L(o) = min(E[A_+|o], E[(-A)_+|o])
         = (E[|A||o] - |E[A|o]|)/2.
The optimal decision is CONTINUE iff E[A|o]>0 (tie STOP). L=0 iff positive and negative advantages do not both have positive conditional probability. Decision sufficiency is weaker than all-action predictive equivalence. If o' refines o, E L(o') <= E L(o) by conditional Jensen on absolute value. The difference is expected one-decision value of information; subtract measurement cost. This is payoff-weighted classification error.

On a fiber spanning [-N,P], N,P>0 with attained extrema, best deterministic worst-case regret is min(N,P). A randomized policy continuing with probability p has worst case max((1-p)P,pN); p=P/(P+N) attains PN/(P+N). Randomization cannot improve expected loss for a fixed prior since that loss is affine in p.

For a finite-horizon process with additive action costs, terminal STOP rewards and observed-history policy pi, expected total regret to the full-state oracle is E_pi sum_t [V^*_d(h_t)-Q^*_d(h_t,a_t)]. Expand Q and telescope in expectation. The sum of conditional one-step minimal losses along pi's own occupancy is a lower bound on pi's regret for binary actions; it is not a globally optimal partial-observation policy. Belief dynamics, observation costs and occupancy matter. If CONTINUE represents a hidden best-of-many action, granting that choice is an optimistic oracle relaxation. Never feed offline future correctness to an online actor.

## 2. Adaptive purchase of observations
Fix finite latent states i, positive prior masses w_i, integer advantages A_i, one-use binary probes j with nonnegative costs c_j and declared P_j(y|i). Probes are conditionally independent given latent state, do not change state or consume recurrence horizon in this toy model, and cost utility units. Otherwise include their effects in the original control process. With unnormalized masses w, remaining probe set S, W=sum_i w_i:
    T(w)=min(sum_i w_i (A_i)_+, sum_i w_i (-A_i)_+)
    B(w,S)=min(T(w), min_j in S [c_j W + sum_y B(w_i P_j(y|i), S-j)]).
B/W is expected regret plus probe cost. Induction on |S| proves optimality; every next branch is described by updated mass and remaining set. Fixed-all, blind and greedy acquisition are admissible comparators. Oracle full-state access is a reference lower bound, not a free available policy.

Complementarity witness: uniform hidden bits, A=(-8,+8,+8,-8). Either bit alone leaves conditional mean zero. Both bits resolve sign. With cost one each, greedy stops with loss 4; optimal buys both with loss 2. This violates diminishing returns of expected decision value. For A=(8,8,8,-8) optimal acquires one or two probes depending on first outcome, expected cost 1.5 and zero decision regret; fixed-all costs 2.

Exact arithmetic: common denominator D=4, k remaining probes, terminal loss D^k T(w); probe adds c_j W D^k, then recurse on w_i times outcome numerator at k-1. Fixture integers fit JS safe integer range. Independent enumeration constructs every admissible decision tree and evaluates it state by state.

## 3. Local causal geometry
At reference latent state h, C=Dg(h), a=DA(h), beta=||a P_ker(C)||_2. For beta>0 a unit v in ker C has a v=beta; equivalently rank([C;a])>rank(C). Fix coordinate metric and continuation contract. A can be nonsmooth when future optimal actions switch; restrict to a differentiable region or use directional estimates.
With second directional derivative norms bounded by M_g,M_A over both signs through radius r,
    ||g(h +/- rv)-g(h)|| <= M_g r^2/2
    |A(h +/- rv)-A(h) ∓ r beta| <= M_A r^2/2.
If r beta > |A(h)|+M_A r^2/2 then the two endpoints have strictly opposite advantages by Taylor's theorem. Positive beta alone need not flip the decision; zero beta does not rule out nonlinear effects. Euclidean closeness supplies no total-variation bound for noiseless observations. Use exact readout aliases, declared noise/quantization or bounded observers. Natural donor and norm-matched controls help separate semantic effects from damage.
Fixture g(x,y)=x+lambda*y^2, A(x,y)=b+k*y+q*y^2 at origin. y is first-order observation-null and beta=|k|. Both signed endpoints have exactly equal observation; choosing x=-lambda*r^2 makes each equal to the base observation without changing A. Integer checks use r=n/8 and scale 64. These constructed polynomials do not establish learned semantic directions.

## 4. Executed reference
Run node research/evalsa04b/run.mjs --check (Node >=20). Enumerated every advantage vector in {-8,-4,0,4,8}^4, three prior patterns, three noise pairs (flip 0 or 1/4) and three cost pairs. Equally weighted designed grid, not sampled model population. 16875 systems matched brute oracle; 1248750 tree evaluations (74 per system), 1875 alias identities and 1875 refinement checks.

| Policy | Mean total loss | Decision regret | Probe cost | Mean probes |
|---|---:|---:|---:|---:|
| blind | 1.1529 | 1.1529 | 0.0000 | 0.0000 |
| greedy | 0.9071 | 0.7709 | 0.1362 | 0.2433 |
| optimal | 0.8796 | 0.7098 | 0.1698 | 0.3291 |
| all | 2.4215 | 0.4215 | 2.0000 | 2.0000 |

Optimal strictly improves on greedy in 976 cases, fixed-all in 16605, blind in 4726. Geometry: 3780 integer-scaled configurations, 696 sufficient crossing certificates, 960 actual opposite endpoint crossings, 2400 positive-beta cases without crossing, 6 zero-beta cases with base-to-endpoint crossing. Report.json contains full receipt.

## 5. Native BPD/Baby Goblin handoff
Pin checkpoint, structural roots, native recurrence clock/readout and halt cap. Collect complete deterministic native trajectories or repeated stochastic continuations for offline Q estimation. Fix target verifier and utility minus measured latency/visit cost. With stochastic rollouts estimate conditional expected advantage rather than hindsight-best realized path. Fit visible-only and bounded latent monitors on train roots, calibrate features/costs/thresholds separately and lock test roots. Report paired regret, correctness, visits and synchronized wall time including monitor overhead. Match equal-readout donor pairs at the same input and clock when available. For differentiable fitted advantage proxy, estimate observation-null direction via VJP and row-space projection, report Jg*v, signed radius ladder, rerun native suffixes and verify endpoints. Include random, readout-aligned, norm-matched, no-op and native-step controls. Distinguish repair from damage. A proxy and finite radius grid alone do not certify true advantage gradients or Hessian bounds.
Suggested acquisition hierarchy: native logits/history, update norm, one bounded projection, expensive verifier or extra visit if available. Compare calibrated fixed, greedy and adaptive policies at real costs. Never use offline labels as features. Native execution needs an accessible checkpoint/runtime; no native model run or local GPU access claimed.
