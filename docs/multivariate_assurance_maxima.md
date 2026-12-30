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


## 7. MAM-02 — Frontier-first reporting (proposed, 2026-12-25)

Replace the **headline** binary task-completion table with a two- or three-objective
frontier and a claim-local evidence ledger. Preserve the historical exact completion
metric and mandatory checks as separate fields. A research question is not a task
checklist: a checked partial result, a decisive counterexample, and an unmeasured
claim should not all collapse into a single failure bit. Conversely, an impressive
partial construction must not be called a complete result.

### 7.1 Default dimensionality

Use two objectives at a genuinely matched resource budget, and three when efficiency
varies:

\[
F_2(x)=(U(x),R(x)),\qquad F_3(x)=(U(x),R(x),-C(x)).
\]

- **Utility U:** independently verified, task-relevant outcome value, optionally
  graded by preregistered substantive milestones. Credit only demonstrated partial
  outcomes with a justified value scale. An exact solution remains separately recorded.
- **Robustness R:** independent generalization or construct fidelity, measured on
  fresh roots and required shifts; report each non-substitutable construct separately.
  Do not reward repeated variants of the same root as independent evidence.
- **Cost C:** measured complete cost in the declared budget unit (wall time, tokens,
  bytes, or money). Include necessary precomputation, verification and amortization;
  retain the raw cost vector when the exchange rates are not justified. Missing
  costs are unknown, not zero.

These are default axes, not a universal choice of objective. Specify two or three
scientifically meaningful axes *before* comparing candidates, and keep all
non-compensatory safety, authorization, correctness and custody requirements
outside the reward as hard feasibility predicates. Mandatory construct floors
also remain separate; a high R aggregate cannot replace them. Verified partial
utility need not clear the release gate. A report should distinguish exploratory
frontiers from admission-qualified frontiers.

A weighted average can be supplied for a declared downstream decision, but is not
the default scientific ranking. Changing units monotonically preserves exact
Pareto dominance; it need not preserve gradient geometry, effect sizes or scalar
ranking. Fix meaningful units and margins in advance.

### 7.2 Local maxima are neighborhoods, not leaderboard positions

Register an admissible neighborhood N(x) on the candidate design space: for
example, one change to an evaluation recipe at equal resource budget, a nearby
checkpoint, or a bounded change in an independently checkable proof artifact.
Specify the relation, permitted changes and budget before optimizing. All compared
points must satisfy the same hard constraints. For F oriented upward:

\[
y\succ x \iff (\forall j:F_j(y)\ge F_j(x))\land
(\exists j:F_j(y)>F_j(x)).
\]

A locally Pareto-maximal point has no feasible dominating neighbor in N(x).
Globally nondominated points require the same condition over the entire declared
feasible set. Report **observed neighborhood nondominated** when only a sampled
neighborhood was examined; an empty or incompletely measured neighborhood does not
establish a meaningful local optimum. Report the examined neighborhood size and
unknown comparisons. A point may be globally nondominated yet be inferior for a
specific registered budget or use case.

**Exact illustrative witness (algebraic, not empirical).** Let three feasible
candidates with normalized U,R and cost units have

| Candidate | U | R | C (lower better) |
|---|---:|---:|---:|
| A | 7/10 | 9/10 | 4 |
| B | 8/10 | 7/10 | 3 |
| D | 9/10 | 9/10 | 3 |

Set N(A)={B}, N(B)={A,D}, N(D)={B}. A is locally maximal since B trades
robustness for utility and cost. D dominates A globally and B locally. If all
three clear the same completion threshold, a Y/N table makes them identical.
If none clears the final exact-result condition, the same table also loses
all distinctions. This is a finite hand-checkable counterexample to equating
binary saturation or local nondominance with global optimality.

### 7.3 Honest frontier under finite observations

Use simultaneous paired intervals for the **differences** across independent
roots, not independent intervals for every individual row. Let
[L_j(y,x), H_j(y,x)] enclose F_j(y)-F_j(x) jointly under the registered
sampling and multiplicity plan. Declare certified dominance only if all lower
bounds are nonnegative and at least one is strictly positive. A predeclared
practical effect floor may strengthen the strict-improvement condition.
If the upper bound for any coordinate is negative, y cannot dominate x on that
evidence. Otherwise mark unresolved unless the dominance condition is met.
Do not infer equivalence from overlapping intervals or missing measurements.
If all relevant neighbors have been measured and certified non-dominating, a
local frontier claim is conditional on that neighborhood, those bounds and
feasibility. No neural, causal or population-level claim follows from an exact
synthetic witness.

For practical reporting one may register tolerated noninferiority margins e_j
and strictly positive meaningful gains d_j. Distinguish the resulting
"practically preferable" rule (all L_j >= -e_j, some L_j >= d_j) from Pareto
dominance; the relaxed rule need not be transitive. Never use it to waive a
hard floor or to claim a mathematical maximum. The existing independent-root
preflight and sealed-confirmation rules still govern empirical promotion.

### 7.4 Report format and anti-Goodhart contract

Headline: a 2D plot or 3D scatter/frontier, with uncertainty, candidate labels,
feasibility flags and explicit unmatched budgets. A compact table is an accessible
fallback. Every report also states:

- the current frontier, dominated candidates, unresolved comparisons and which
  candidate is preferred **for a stated budget and objective tradeoff**;
- the independent roots, raw measures, frozen objective definitions, explored
  neighborhood, measurement/seal exposure, and simultaneous bounds;
- the substantive next experiment or missing evidence that could change the frontier;
- a separate exact-check/claim ledger (CLV-01), with completion status,
  mandatory gates, and claim-specific evidence class.

Use independently justified subgoals for partial credit (e.g. verified evidence
selection, decision correctness, calibrated abstention or valid symbolic
subresult), not verbosity, number of unchecked steps, self-reported confidence,
or a grader's unvalidated proxy. Deduplicate dependent milestones, retain
invalid and abstained denominators, and measure shortcut and format-only
baselines. A negative research finding can be high-value evidence about a
hypothesis without earning task-success credit. No score may conceal an
invalid authorization, incorrect exact proof, or untested required construct.

For existing examples, use **West/Annotation** with verified label utility,
swap/shift robustness and cost; **South/Agonist** with verified benign research
outcomes, fresh-project transfer and cost; **Compactification** with retained
verified utility, shifted-depth/generalization fidelity and measured resource
usage. The official NDIF score remains untouched: show supplemental construct
fidelity and cost alongside it, not as a replacement contest ranking. Model
runtime and external tool behavior are separate measurements.

### 7.5 Implementation boundary

This is a reporting and evaluation-design amendment to MAM-01, not a new
empirical result or an implemented scorer. A follow-on opt-in implementation
should validate exact rational finite frontiers, incomparable points, local
versus global maxima, empty/missing neighborhoods, practical noninferiority
cycles, ties, copied-root inflation, simultaneous interval rules and hard-floor
failures. Generate deterministic source-hashed receipts and independent tests;
run the registered preflight on real development summaries before empirical
confirmation. Existing score APIs, historical receipts and sealed data remain
unchanged. Do not introduce a mandatory universal scalar score.
