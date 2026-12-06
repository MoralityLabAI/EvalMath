# CV-02: weighted development allocation and repeated-fit calibration

Evidence class: synthetic only. Paper crosswalk: Eve, Varoquaux, Moreau,
arXiv:2606.12552v2, definitions 3.1–3.2 and Appendix D.10 and D.13–D.16.
The benchmark-adjusted delta of each predictor is its held-out paired loss
contrast minus the same fitted predictors' paired contrast on an independent
large reference population. The variance-ratio approximation uses the
first split variance divided by the across-population variance of the
mean delta over K splits. The discrete crossing uses a separate outer
test population and the first fitted predictor, keeping training size
constant. The outer grid is coarse and the risk estimate is finite.
The study-only redundancy uses the ratio of mean pair covariance to
mean marginal pair variance on intersecting validation roots, then
multiplies by the test fraction. It is a triage statistic, not an
independent-root count or a calibrated estimate of sample gain.

## Planning model

CV-02 adds a sixth random factor: the mean of independent training-root
shocks shared by splits with overlapping training sets. For a normalized
weighted estimator, its exact variance multiplier is the sum over
training roots of the squares of their summed row weights divided by
the corresponding training set sizes (divide before summing).
The other five coefficients follow CV-01 with weights in place of
equal row weights. Available weighting modes: row, split then fit then
root, or root then split then fit. The default is root-balanced.
Declare the estimand prospectively; changing the weighting can change
the optimal design.

Pairwise half squared differences identify moments in expectation under
this assumed model. Fit the six components with nonnegative least
squares, and retain rank and condition diagnostics. The observed
condition number was about 1135: weak identification and unreliable
plug-in inference are possible. Candidates are audited for root-group
custody, preservation of old fits, action semantics and train-set
manifest hashes. The caller must independently attest provenance.
Rank designs by projected variance reduction per declared cost unit.

## Reproduction

    PYTHONPATH=src:. python -m pytest -q tests/test_evaluation_cv.py tests/test_evaluation_cv02.py
    PYTHONPATH=src python scripts/verify_evaluation_cv02.py --output /tmp/cv02.json --raw /tmp/cv02-raw.json

24 local tests passed. The verifier caps single-process address space
at 6 GiB and each fitting arm at 25 seconds on Linux. Local final run:
5.263 CPU seconds, maximum measured paired-fit CPU time 0.002920 seconds,
peak RSS 107660 KiB. No model checkpoints were loaded, no subprocesses
were used. One initial JSON serialization failure was fixed by
converting NumPy scalars. The final receipt records hashes for four
sources and a hash of rounded raw panel summaries; --raw regenerates
the raw panel summaries.

## Synthetic results

60 independent procedural parity study populations, 60 roots each,
four views per root, 20 stratified random holdouts, two stochastic
fit seeds per split, paired signal and sham six-parameter probes.
4800 logistic SGD fits. A separate 4096-root benchmark per population
estimated risk, and a separate 768-root outer population was used for
the test-size variance curve. The 5/10/20-split sample gains via the
variance ratio were 3.5802, 6.1806 and 10.4214. The 500-panel-bootstrap
95% intervals were [2.2215,5.787], [3.903,9.5381] and [6.2492,15.6188].
The coarse discrete crossings were 4x, 4x, 16x; two fixed-split fit
seeds yielded 1.4628x by the variance ratio. The signal arm gained
0.17457 mean held-out accuracy over sham. This is a synthetic
probe demonstration, not causal evidence for a transformer.

Six covariance regimes x three weighting modes x 100 trials.
The allocation oracle used the known covariance and cost schedule;
the fitted planner matched it in 482/600 root-weighted, 532/600
row-weighted and 503/600 split-weighted trials. The modes used
different simulation draws. Candidate costs (illustrative work units)
were 84 new roots, 260 more fit seeds, 242 resampled splits; these
are unequal budgets, so compare marginal gain per cost. The root
dominant regime favors fresh roots for the root-balanced estimand
and resplitting for the row/split estimands. Nominal 5% null rejection
in the training-overlap regime was 70/75/76% naive and 28/34/27%
fitted, versus 4/5/10% known-covariance (root/row/split).
Do not use the fitted planner for significance testing.

## Power-preflight interface

Use the optional wrapper, which leaves the original preflight script
and its evidence decision intact:

    python skills/evalmath-mechinterp-power/scripts/preflight_cv.py --pilot pilot.json --cv cv.json --out preflight.json --strict

The original evidence decision and strict status are authoritative.
The separate allocation_decision identifies the missing independent
roots, inadequate contrast, unverified custody or readiness; nested
development_allocation ranks candidate split/seed/root extensions
when the evidence decision calls for more independent roots.
Optional cv.json fields:

- development_only and provenance_verified: true (independently audited)
- cost_unit: nonempty common cost unit
- development_roots and confirmation_roots: disjoint ID lists
- train_by_split: split ID to training root IDs
- training_manifest_sha256: SHA-256 of compact sorted-key JSON of
  train_by_split with each root list sorted, UTF-8
- rows: [{key:[root,split,fit],effect:number}, ...]
- candidates: action to {keys,train_by_split,training_manifest_sha256,cost};
  keys is the full proposed observation design including the pilot.

Failed manifest checks return PILOT_ONLY for development allocation.
Never use confirmation outcomes in the planner. Keep external root and
sham provenance audits. The calibration does not establish coverage
under general correlated data, adaptive selection, or actual BPD fits.
No matched-budget adaptive-policy outcome experiment was run.
