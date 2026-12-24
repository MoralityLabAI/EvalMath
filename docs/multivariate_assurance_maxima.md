# MAM-01 — Multi-objective maxima and assurance-aware evaluation

**Status:** proposed evaluation-design note, 2026-12-24. Evidence: elementary mathematical proofs under the stated hypotheses and hand-checkable rational examples. No new model run, registered receipt, numerical optimizer, Lean theorem, or empirical certification. Extends [RLEA-01](rl_environment_admission.md), [evaluation design calculus](../paper/evaluation_design_calculus.md), [CLV-01](../paper/claim_level_verdicts.md), [adaptive reuse](../paper/evaluation_feedback_multigen.md) and [finite-sample inference](../paper/finite_sample_inference.md). Does not change existing evaluators, receipts or sealed cohorts.

## 1. The third dimension

A narrowly ranked contest often reports performance and cost while treating assurance as a binary admission gate. Yet two admitted candidates can differ in generalization, fidelity to the intended claim, robustness, or uncertainty. A small improvement in score need not compensate for a large reduction in assurance. Model this distinction instead of treating all improvements as one scalar.

For a feasible candidate x, let

\[
F(x)=(u(x),-c(x),a_1(x),\ldots,a_k(x)).
\]

Here u is independently verified usefulness, c is resource cost in declared units, and the a_i are separately registered assurance or construct-fidelity measurements (all oriented so larger is better). The particular measurements and units belong to the experiment, not to the notation. Safety, authorization, data custody, and mandatory validity predicates are **hard feasibility constraints**, not exchangeable rewards.

A candidate is Pareto dominated if another feasible candidate is no worse on every coordinate and strictly better on at least one. A point can be Pareto nondominated and still lack adequate assurance. Thus Pareto efficiency and permission to claim a result are different.

Recommended release decision:

\[
G(x)=I(\text{hard feasibility})\prod_{i=1}^{k} I(L_i(x)\ge t_i),
\quad
x^*\in\arg\max_{\{x:G(x)=1,\ c(x)\le B\}}u(x).
\]

The floors t_i, budget B, and estimation procedure for simultaneous lower bounds L_i must be registered before confirmation. If no candidate qualifies, return HOLD rather than lowering a floor after observing results. If an oracle is missing, return UNKNOWN for that claim rather than imputing a pass. Report utility, cost, each assurance coordinate, and claim-local verdicts even when no candidate qualifies.

## 2. Compensation is not qualification

Let the reported reward be S(s)=sum_i w_i s_i for s_i in [0,1], positive weights with sum 1. A change that reduces criterion j by h>0 is ranked higher whenever gains in the other criteria exceed w_j h after weighting. This is an elementary consequence of linearity, not an empirical claim about a model's intent.

**Exact rational example (invented, not a contest entry).** Five equally weighted families:

- x = (0.95, 0.95, 0.95, 0.95, 0.02): mean 0.764, worst required family 0.02.
- y = (0.72, 0.72, 0.72, 0.72, 0.72): mean 0.720, worst required family 0.72.

Neither dominates the other; the arithmetic mean ranks x higher. If all five families represent required constructs and the predeclared minimum is 0.40, x is inadmissible and y is admissible. This distinction is meaningful only if the family definitions and floor are independently justified; not every incidental diagnostic merits a hard gate.

**Proposition (nonidentifiability).** If x and y have identical observed utility and cost but different assurance coordinates, no function of utility and cost alone distinguishes them. Proof: equal inputs give equal outputs. Measuring an omitted coordinate requires new evidence or justified structural assumptions; merely changing scalar reward weights cannot recover unobserved information.

A smoother auxiliary training objective may be desirable when gradients or rewards saturate. It must not redefine the promotion criterion. In particular, a smooth surrogate for a minimum family score is not itself verification of any of the original family floors.

## 3. Gradient geometry of simultaneous improvement

The gradient-descent/ascent analogy applies locally when the candidate is parameterized by a real vector \(\theta\) and each registered differentiable coordinate \(f_i(\theta)\) is oriented upward (e.g. loss or resource cost multiplied by -1). This is an abstract optimization result; it is not an attribution to a particular researcher or evidence that real discrete search has differentiable objectives.

Let \(g_i=\nabla f_i(\theta)\) for a finite nonempty family. Let \(K=\operatorname{conv}\{g_i\}\), and let d be the closest point in K to the origin (Euclidean metric).

**Proposition (strict common-ascent criterion).** There exists a vector v such that \(g_i^\top v>0\) for every i if and only if \(0\notin K\). If \(d\ne0\), d is one such direction, and
\[
g_i^\top d\ge \|d\|^2 >0\quad\text{for all }i.
\]

**Proof.** For any g in K, the convex segment d+t(g-d), t in [0,1], remains in K. Minimality of d gives nonnegative right derivative of its squared norm at t=0, hence \(d^\top(g-d)\ge0\). Take g=g_i. Conversely, if 0 is a convex combination of the gradients, dotting that combination with a strict common ascent vector would make 0 strictly positive, a contradiction. Compactness of the finite convex hull ensures existence of d. When d=0 no strict common ascent direction exists; this does not establish a global Pareto optimum, a local maximum, or absence of a higher-order improvement. QED.

**Finite rational examples.**
- Gradients (1,0), (0,1): d=(1/2,1/2), both directional derivatives 1/2, and norm squared 1/2.
- Add (-1,-1): 0 is their equal convex combination; no strict common ascent direction exists.
- Gradients (1,0), (-1,0): d=0, a shared direction orthogonal to them gives zero first-order change but says nothing about second-order behavior.

When a hard differentiable inequality \(h_j(\theta)\ge0\) is active, an allowable direction must at least satisfy \(\nabla h_j^\top v\ge0\); this is a necessary first-order condition, not a sufficient guarantee of feasibility for nonlinear boundaries. For equality constraints use the corresponding tangent restriction under applicable regularity conditions. Any candidate update must be independently checked against the original feasibility predicates. In discrete game/environment design these gradients are replaced by predeclared, finite paired changes and an explicit admissible neighborhood.

### Measurement uncertainty at the gradient level

Suppose estimated gradients \(\hat g_i\) have simultaneous norm-error bounds \(\|g_i-\hat g_i\|\le\epsilon_i\) in a common justified coordinate system. For any v, Cauchy–Schwarz gives
\[
g_i^\top v \ge \hat g_i^\top v - \epsilon_i\|v\|.
\]
Strictly positive lower bounds for every i establish a strict common first-order direction under the assumptions. If a lower bound crosses zero, the claimed simultaneous improvement is unresolved, not disproved. The same logic applies to paired finite differences using simultaneous uncertainty bounds rather than differentiability. This does not establish that a finite step improves all objectives or that a candidate generalizes.

## 4. Confirmation under adaptive development

For a single prospectively selected frozen candidate, let L_i be a valid one-sided lower bound for assurance coordinate i with error at most \(\alpha_i\) under the registered sampling law. By the union bound, all \(a_i\ge L_i\) simultaneously with probability at least \(1-\sum_i\alpha_i\), without requiring independence *between* coordinates. The marginal confidence procedures still require their own sampling/cluster assumptions. Thus if all lower bounds meet predeclared floors, the probability of falsely clearing one or more true floors is at most the allocated total error budget, under those assumptions.

If multiple candidates are compared on the same confirmation set, a single-candidate bound cannot be applied after selecting the best. Register the actual candidate/contrast family and control it simultaneously, or use an independent untouched confirmation set after adaptive development. Repeated public leaderboard submissions are not independent scientific roots. A retrospective association between submitted designs and scores does not identify a causal mechanism.

For a paired binary construct in which both presentations must be correct, use underlying-pair success as the independent Bernoulli outcome, not two presentations as independent units. Full-pair correctness, consistency, invalidity and human-label agreement remain separate; see the West Judgment Admission handoff. Apply the [mechanistic preflight](../skills/evalmath-mechinterp-power/SKILL.md) before confirmation for empirical mechanism claims, and a distinct post-run confirmation scorer when available. Do not pool sham diagnostics with unrelated contrasts.

## 5. Design implications

- A proof-oriented optimization game should separate compact artifact, validation cost, and the assurance supported by an independently checked claim. The mathematical model is agnostic to the specific proof system; do not infer real-world security from acceptance alone.
- An interpretability game should distinguish public readout accuracy, required-family paired fidelity, and independent generalization. Keep the official contest score unchanged; a supplemental research score is not an official leaderboard result.
- A research coordination game should measure delivered verified utility at fixed authorized resource budgets, while preserving custody, abstention, and human control as independent requirements.
- Compactification should separate resource savings from capability/retention floors. An apparently efficient result with an unresolved required construct is a useful negative or exploratory result, not a qualified improvement.

The target is not more dimensions for their own sake but measurement of the constructs that cannot legitimately compensate for each other. Keep the raw vector, its uncertainty, the feasible set, and the Pareto comparison in every receipt.

## 6. Next qualification (not completed)

Implement an opt-in exact-rational checker for dominance, declared scalar and constrained rankings, complete/invalid pairs, and simultaneous-bound admission using synthetic benign examples. Include ties, empty feasible sets, missing measurements, a compensated floor failure, and a copied-root counterexample. Independently reproduce fixtures and generate source-hashed receipts before making a machine-checked claim. Extend the formal catalogue only after Lean replay. No existing benchmark scorer or historical receipt is changed by this note.
