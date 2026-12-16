# FG-LDT-01 exact speculative decoding contracts

Source: arXiv:2611.33896v1. Canonical CPU gym: MoralityLabAI/DataGoblin branch research/fg-ldt-01-20261201.

For normalized target p and true proposal conditional q, accepted mass is min(p_i,q_i); rejection correction mass is max(p_i-q_i,0). These sum to p_i per token. Rejection mass equals sum of positive target-minus-proposal residuals. After k accepted tokens, correction is sampled from normalized residual at that conditional prefix. If all proposals accepted, emit a target bonus token. Repeated cycles preserve finite emitted-prefix law. For parallel independent slots the proposal conditionals ignore previous draft tokens; for correlated proposals use actual conditionals. The target law uses the identical sampling transform (temperature, top-k/p, masks). Greedy uses target argmax and deterministic tie-breaking.

Python exact arithmetic: 225 ternary p/q grid pairs and 2187 complete length-four sequence laws (729 binary first-order kernel pairs at widths 1/2/3); all passed locally. A separate synthetic PyTorch reference passed 152 forced rejection/bonus cache rollback cases. Floating error is not covered by rational proof. No Lean kernel check available in the execution sandbox.

Formal follow-up: prove min/max split over nonnegative rational vectors; finite sums give reject mass; induct on emitted prefix length over cycle boundaries including truncation/EOS. Prove cache transition refinement independently of probabilistic law. Compile with repo-pinned Lean/Mathlib and check no sorry/axiom additions; attach receipt before claiming kernel proof.
