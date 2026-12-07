# EVAL-CI-01/02: contextual observability and evidence acquisition (draft v0.1)

Evidence classes: algebraic derivations below; exact finite JS enumeration; **Lean source prepared, kernel and axiom verification pending**. Source motivation: Abdelnabi and Bagdasarian, [AI Agents May Always Fall for Prompt Injections](https://arxiv.org/abs/2605.17634), conditional observational ambiguity. The finite TV and sequential acquisition extensions are original work here. No deployed model or security performance result.

## Definitions and derivation

Let p and q be nonnegative rational class-conditional probability masses on a finite observation alphabet X, each summing to 1. Conditional error costs add; under equal priors divide all losses by two. Arbitrary prior-weighted masses use the same pointwise decision formulas, but the normalized identity changes.

Allow at x costs q(x), deny costs p(x), and terminal defer costs c(p(x)+q(x)), c >= 0. A randomized policy mixes costs with nonnegative weights summing to 1. Therefore each pointwise loss is bounded below by the smallest cost, attained by a deterministic minimizer. Binary risk is sum_x min(p(x),q(x)). Since 2 min(a,b) = a+b-|a-b|, this is 1-TV(p,q), with TV = half the L1 distance. Free terminal defer makes zero loss possible by deferring everything; this represents the stipulated objective and does not imply benign completion. Charge defer as noncompletion to preserve the binary utility bound.

## Sequential extension

Suppose one optional observation y from a fixed finite evidence source has class-conditional joint masses p(x,y), q(x,y), consistent with the coarse marginals. No independence assumption. For each coarse x, write P=sum_y p(x,y), Q=sum_y q(x,y), and m=P+Q.

S = min(P,Q,c m) (stop).
F = sum_y min(p(x,y),q(x,y),c[p(x,y)+q(x,y)]) (refined).
B = k m + F (buy).

At each x the minimum is V(x)=min(S,B). Any policy stopping uses one of the three terminal costs, each >= S. Any policy buying pays k m plus terminal costs each >= the corresponding pointwise minimum, hence >= B. A deterministic chooser attains V. Summing V over x gives the global minimum. Randomized mixtures do not improve the unconstrained linear objective, by the same convex-combination argument (only the binary randomized bound is explicitly modeled in the Lean draft). A fixed terminal decision ignoring y proves F <= S. For m>0, buy is weakly optimal iff k <= (S-F)/m. Ties are allowed; at zero mass use the undivided minimum. With nonnegative masses and c,k>=0, all costs are nonnegative; free evidence gives V=F. No budget-coupled global frontier, repeated queries, adaptive source selection, compromised evidence source, or estimation uncertainty is modeled.

## Finite exact checks

The unchanged EVAL-CI-01 fixture has 243 deterministic policies across 3 distributions. The EVAL-CI-02 fixture enumerates all 35 ordered 4-cell integer mass vectors summing to 4, all 1,225 distribution pairs, and c,k in {0,1/4,1/2,3/4,1}. For each of 30,625 parameter cases, it enumerates 144 global deterministic policies (3 immediate stops plus 9 contingent buy branches at each of two contexts). All 4,410,000 losses use integer numerator units with common denominator 16; each grid optimum equals the Bellman formula. Checks cover refinement inequality, nondecreasing optimal loss with k, free evidence equality, zero-mass contexts and ties. The source was executed in the chat JavaScript runtime before push; a separate Node replay and hosted CI are pending.

Example: p=[2,0,1,1]/4, q=[0,2,1,1]/4, c=1. At x=0, evidence fully separates the two classes and k*=1/2; at x=1 it is uninformative and k*=0. At k=1/4, conditional acquisition at x=0 only yields summed loss 3/4, compared with 1 for either always-stop or always-buy. At k=1/2 acquisition at x=0 breaks even. At k=0 the optimal summed loss is 1/2. Under equal priors halve these values.

Reproduce from the repository root:
```sh
node gyms/EVAL-CI-01/evalci01.mjs > /tmp/ci01.json
node gyms/EVAL-CI-01/sequential01.mjs > /tmp/ci02.json
cd lean
lake exe cache get
lake build
lake env lean axioms_check.lean
```

The Lean file uses the repository's pinned toolchain and Mathlib. It states the lower bound and an attaining policy for each optimization; see the draft entries in lean/CLAIMS.md. No new axioms, placeholder proofs or compiled-code evaluation are used in the authored source. Do not label any theorem kernel-verified until the hosted check finishes. This is an exact-math study; no empirical preflight or confirmation data are used. Future Control Harness integration must supply externally verified current evidence and estimate the loss/cost model from independently authorized benign simulations.
