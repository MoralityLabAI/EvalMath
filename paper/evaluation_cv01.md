# CV-01: Resampling as an allocation problem

Motivation: Eve, Varoquaux and Moreau, arXiv:2606.12552 (user-supplied thread).
This is an independent synthetic design extension, not a reproduction of the
paper's empirical results. Upstream full text was unavailable during this work.

## Model and exact identity

For oriented paired intervention-minus-sham effect Y[r,s,f] assume a common
mean plus mutually independent, zero-mean additive random effects A[r], B[s],
C[s,f], D[r,s], E[r,s,f]. Here r is a genuine independent root family, s a
validation split and f a fit seed nested in that split. For a declared schedule
of N rows, let n[k,l] count rows with level l of factor k. The pooled row mean
has variance sum_k v[k] * sum_l n[k,l]^2 / N^2, conditional on the schedule
under the specified model. This follows by collecting the coefficients of
each independent factor. It is exact arithmetic; the independence assumption
is not an empirical fact about overlapping CV training sets.

Five half-squared pair differences identify components in expectation.
Writing p,q,r,s,t for same-root same-split different-fit; different-root
same-fit; different-root same-split different-fit; same-root different-split;
and different-root different-split, respectively, their expected values are
C+E, A+D+E, A+C+D+E, B+C+D+E, A+B+C+D+E.
Thus A=t-s, B=t-r, C=r-q, D=s-p-B, E=p-C.
The pair counts are not independent sample sizes. Clip negative estimates
only for exploratory design scoring and retain the raw values.

The current pooled-row target can overweight roots repeated across more fits.
Adding one fresh root to every fit can increase variance when root effects
dominate. CV-02 must compare root-balanced and split-balanced estimands and
use paired, cost-matched candidate schedules.

## Reproduction and evidence

    PYTHONPATH=src python -m pytest -q tests/test_evaluation_cv.py
    PYTHONPATH=src python scripts/verify_evaluation_cv.py > /tmp/cv01.json
    python -c "import json; assert json.load(open('/tmp/cv01.json')) == json.load(open('output/evaluation_cv/cv01.json'))"

11 local tests, exact independent covariance sum and finite Rademacher
moment enumeration. Synthetic allocation calibration: 472/600 correct under
illustrative equal costs. Null simulations: 10,000 across five variance regimes;
the known-covariance oracle rejects 4.65–5.35%, while a known marginal variance
with false row independence rejects 12.8–46.25%. Neither result calibrates
a fitted inferential procedure. Receipt: output/evaluation_cv/cv01.json.
No neural model or sealed holdout was run. No Lean theorem claimed.

## CV-02 agent handoff

Work CPU-only, in a research branch; keep confirmation partitions sealed.
Read skills/evalmath-mechinterp-power/SKILL.md and its preflight script.
Use CV-01 only to recommend development compute; the original preflight and
registered inference remain authoritative. Never convert repeated predictions
into new independent worlds.

1. Retrieve and pin the upstream paper and code. Reproduce the precise sample
   gain and loss-correlation estimator, document the estimand and assumptions.
2. Add group-stratified repeated holdouts with 5, 10 and 20 splits, paired
   model/sham fits, at least 2 seeds, group and training-set hashes, and measured
   CPU costs. Audit every pilot and candidate manifest before scoring; audit
   training overlap, root provenance, split balance and confirmation exclusion.
3. Add covariance from training overlap, heterogeneous roots and split
   selection; compare pooled, root-balanced and split-balanced weighting.
   Compare clipped moments against shrinkage/REML and uncertainty-aware
   allocation; use independent synthetic panels with calibrated costs,
   including regimes where fresh roots are optimal, and test fit-seed
   reproducibility, missing support, ties and low signal.
4. Calibrate allocation regret and interval coverage under independent
   reference populations, deterministic replay and adaptive selection.
   Keep exact paired/cluster confirmation inference separate. Report null
   false-positive rate, power, regret and worst-case cost; give Monte Carlo
   uncertainty. Compare against fixed 5/20 splits and root-only/seed-only plans.
5. Build one tiny procedural adapter/probe fitting pilot on BPD or
   LoopedTransformers using development roots only. Do not rerun fixed
   deterministic logits as though they were independent fits. Integrate a
   planning-only JSON output in the preflight skill, with fail-closed
   missing provenance. Do not grant READY from the CV planner.
6. Run local tests and CI; add the receipt to scripts/check_receipts.py,
   archive hashes and failures, and open a draft PR with a pinned bundle.
   Budget: CPU only, 6 GiB hard process-tree limit, 25 seconds per model arm.
   Report blockers and negative findings; no model claim without real runs.
