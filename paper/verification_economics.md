# VESC-01/04: verification economics and adaptive research acquisition

Evidence: algebraic identities under stated assumptions; exact finite synthetic mechanisms. No trained model, empirical ML-scale transfer, or Lean theorem is claimed.

Motivation: Ege Erdil and Daniel Kokotajlo's discussion of verification cost and uneven capability growth (uploaded transcript, 1:23:45–1:32:19). Treat the scientific setting as an acquisition problem: an experiment is useful insofar as it changes a decision at a defensible cost.

## Evaluation frontier

For square-integrable target Y, full history H and measurable representation Q=q(H), the Bayes squared risks satisfy
R(Q)-R(H)=E[(E[Y|H]-E[Y|Q])^2]=E[Var(E[Y|H]|Q)].
Proof: expand Y-E[Y|Q] into Y-E[Y|H] plus E[Y|H]-E[Y|Q]. The cross term vanishes by conditioning on H. This is a standard projection identity, not a novelty claim.

For feasible acquisition/storage policies P_B, let D(B)=inf over P_B of Bayes risk of the acquired transcript. A nested budget family makes D nonincreasing. State capacity, acquisition expense and evaluator fidelity are separate variables; an oracle representation of the answer is not a feasible cheap acquisition policy. Elasticity is meaningful only where D is positive and differentiable; subtracting an irreducible floor is optional and must be declared.

For finite actions with conditional expected target utilities u_a(H), the minimum decision regret caused by Q is E[max_a u_a(H)]-E[max_a E[u_a(H)|Q]]. The expression follows by pointwise Bayes optimization. In a two-state fiber with opposing optimal actions and gaps d1,d2 and prior p, unavoidable regret is min(p*d1,(1-p)*d2). A perfectly discriminating instrument is worth this amount in one-step expected utility units; subtract a cost only after using a declared exchange rate.

## Finite acquisition oracle

A static world has positive integer masses, binary terminal labels and deterministic probe outcomes. A history is its compatible row set, unused probe menu and remaining hard pathwise budget. Each probe can be used at most once; all costs are positive integers. Terminal utility is correct classification; tie-break by minimum expected acquisition spend. For posterior cell C, unnormalized stop reward S(C) is the larger target mass. For each feasible probe p, sum the optimal child rewards after partitioning C by its outcome. The unnormalized spend includes cost(p)*mass(C) plus the child spends. This recurrence is exact by induction on remaining probes. Costs are logical units, not wall time or FLOPs.

Routing world: f,z,x are independent fair bits. Flag observes f (cost 1); A observes z if f=0 and x otherwise (cost 2); B observes z if f=1 and x otherwise (cost 2); target observes z (cost 4). Flag alone has zero direct information about z. At B=3 adaptive flag-then-correct-probe achieves accuracy 1. Every fixed subset within budget 3 includes at most one of A,B and cannot include target. Its best accuracy is 3/4, achieved by A or B. Minimum perfect fixed budget is 4; adaptive is 3, a 4/3 budget ratio in this world.

Reversal world: z is fair and independent of mode m, with P(m=0)=3/4. Proxy=z XOR m costs 1; mode costs 2; target=z costs 4. Proxy accuracy is 3/4; proxy plus mode reaches 1 at cost 3. This is a synthetic model of scale reversal, not a measured small-to-large-scale transfer rate.

Exact accuracy at budgets 0,1,2,3,4:
- routing adaptive: 1/2,1/2,3/4,1,1; fixed: 1/2,1/2,3/4,3/4,1.
- reversal both: 1/2,3/4,3/4,1,1.
Routing squared Bayes risk: 1/4 with no probe or flag only, 3/16 with A only, zero with flag+A+B (the latter is an information comparison, not a budget-3 fixed schedule).

## Independent audit and next gates

See [VESC-10 integrated research acquisition gym](vesc_integrated_gym.md), [VESC-09 frozen external audit economics](vesc_endogenous_evaluation.md) and [VESC-06/08B independent evidence acquisition](vesc_independent_evidence.md) for the exact common-mode fault and adaptive diagnostic control extension.

The oracle enumerates feasible adaptive tree outcome pairs without Bellman maximization, and compares accuracy and expected spend at all ten world-budget cells. Fixed schedules enumerate probe subsets. The receipt asserts the explicit frontiers and squared risks. Reproduce from repo root:

    python src/spiral_ln/evaluation_vesc.py
    PYTHONPATH=src python -m pytest -q tests/test_vesc.py

A future noisy/stochastic campaign must use fresh held-out world families, explicit acquisition-time information sets, blinded target labels, predeclared cost exchange rates and independently frozen graders. Report false discovery, verification spend and target utility together. Scale-transfer experiments need actual target-scale measurements; synthetic reversal does not establish them. The companion Compactification-Theory VESC branch studies continuation equivalence, memory bounds and the difference between predictive and experimental sufficiency.
