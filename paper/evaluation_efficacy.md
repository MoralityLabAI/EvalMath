# EET-01--03: Evaluation efficacy as finite fault detection

**Version 0.1 (2026-12-03). Evidence:** algebraic identities with proofs below, six exact synthetic receipt checks (25 Bayes cases, 45 ROC cases, 510 parity projections, plus witness checks), seven Python tests. No model or judge was run, no production trace was collected, and no Lean proof is claimed.

The practitioner diagram “Which AI eval technique actually works” motivates questions about trace acquisition, regression testing and judge calibration. The [evaluation consensus project](https://evals-consensus.ai/) is a separate methodological motivation; the diagram's placements are not treated as measured effects or consensus findings. This work extends the [design calculus](evaluation_design_calculus.md), [BPD-01](bpd_interventional_separation.md) and the existing judge measurement module. The mathematics here uses declared finite laws; it is independent of the empirical rankings.

## EET-01: Observation-limited detection

Let P and Q be finite probability laws for clean and faulty execution records. An acquisition map T induces laws p and q on observable symbols. A detector d(z) in [0,1] reports a fault with that probability. Its false-positive rate is sum p(z)d(z), and its true-positive rate is sum q(z)d(z). Randomization is independent conditional on the observed symbol.

**T1 (algebraic identity).** Under equal priors, maximum classification accuracy is (1+TV(p,q))/2, with TV = sum |p-q|/2. Proof: each symbol contributes at most max(p(z),q(z))/2, achieved by choosing its more likely class, and the sum of maxima is 1+TV. This is the normalized two-law form of BPD's weighted fibre floor.

**T2 (finite optimization identity).** For a false-alarm allowance alpha in [0,1], the maximum true-positive rate is obtained by accepting all q-positive/p-zero symbols, then filling the remaining p-mass budget in descending q/p order, possibly randomizing at the boundary. Proof: the zero-cost symbols can always be accepted. For positive p, substitute x(z)=p(z)d(z). The objective is sum (q/p)x, subject to 0<=x<=p and sum x<=alpha. Transferring available mass from a lower-ratio to a higher-ratio symbol weakly increases reward; the greedy fill is optimal, including ties, zero q and endpoint budgets. This is the elementary finite Neyman-Pearson construction.

Any deterministic coarsening U of T can only reduce this frontier: a detector on U(T) can be implemented on T by composition. TV also contracts under coarsening by the triangle inequality. These are information ceilings, assuming the finite laws are known; they do not guarantee that a learned detector attains them.

## EET-02: Exact trace synergy

Take uniform binary traces of length n>=1. Clean traces have even parity and faulty traces odd parity. For any coordinate subset of size k<n, every observed bit pattern has exactly 2^(n-k-1) completions of each parity. The induced laws coincide; optimal balanced accuracy is 1/2, and the TPR ceiling is alpha for randomized detectors with FPR<=alpha. At k=n the supports are disjoint and TPR=1 is possible at FPR=0. The proof is exact for this family and includes the empty observation. Exhaustive checks span n=1..8 and all 510 coordinate subsets. A semantic parity checksum, if already trusted and available, would suffice in one bit; the lower bound concerns raw coordinate acquisition only. Full traces in actual systems need not be sufficient for latent fault labels.

## EET-03: Differential judge calibration

Let prevalence a be true success probability. Let s=P(judge accepts|success) and f=P(judge accepts|failure). The expected reported score is q=f+(s-f)a.

**T3 (algebraic identity).** If two policies share the same s>f, ordering by q preserves ordering by a. With policy-specific calibration, reversal is possible: A has true score 3/4, s=4/5, f=1/10, reported 5/8. B has true score 2/3, s=1, f=1/4, reported 3/4. These are synthetic population parameters, not model measurements.

**T4 (sharp interval, algebraic identity).** Assume rectangular calibration bounds fl<=fh<sl<=sh with s in [sl,sh], f in [fl,fh]. For known population q, feasible a lies in the closed interval

    [max(0,(q-fh)/(sh-fh)), min(1,(q-fl)/(sl-fl))].

An empty interval means the assumptions and q are inconsistent. Proof: at fixed a the feasible q values fill the interval [fl+(sl-fl)a, fh+(sh-fh)a] by affine continuity over the rectangle. Solve both inequalities for a and intersect [0,1]. Every point satisfying them is feasible. A q of 5/8, s in [3/4,1], f in [0,1/4] permits a in [1/2,5/6]. To guarantee A>B under independently varying rectangles, A's lower endpoint must exceed B's upper endpoint. Sampling uncertainty requires additional simultaneous confidence coverage and is outside this identity.

## Reproduction and prospective extension

    PYTHONPATH=src python -m pytest -q tests/test_evaluation_efficacy.py
    python scripts/check_receipts.py --only eet

Receipt: [eet01_03_v0_1.json](../output/evaluation_efficacy/eet01_03_v0_1.json). Test alternatives independently enumerate binary classification rules and quarter-grid randomized rules; parity checks use explicit trace enumeration.

EET-04 should add weighted coverage under a declared fault prior; EET-05 should optimize adaptive acquisition under resource budgets and EET-07 should study score/reliability reversals under shifting family prevalence. Before model studies, run the repository's mechinterp-power preflight on independent development roots, define a causal effect and matched sham where applicable, and seal confirmation roots. This exact synthetic work has no sampling power estimate, physical dose or protected split; its unit is a finite law or coordinate projection, and its comparisons are exhaustive fixtures rather than statistical tests. No protected data were accessed.
