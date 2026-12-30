---
name: evalmath-mechinterp-power
description: Design, audit and gate evaluation plans for looped transformers, SAEs, BPD, Hypergames and other mechanistic experiments. Use before running any small-n, repeatedly reused, clustered, multi-arm or causal-intervention evaluation. Decide whether independent held-out units can resolve the minimum physically meaningful mechanism effect above matched sham variation. Prevent significance claims from 64 correlated outcomes or post-selection, and preserve exact finite proofs as a separate evidence class.
---

# EvalMath: mechanistic-resolution preflight

**Trigger:** Before allocating compute, drafting a gym, interpreting a small benchmark, reporting a mechanism, training a probe on reused puzzles, picking the best of multiple interventions, or claiming causal transfer. Also trigger on follow-up work with AF, PEF, NRF, LS-SAE, SMC, HG, LOOPSCOPE and BPD experiments.

Start from the declared *scientific effect*. Ask what physical change in a model's behavior would establish the mechanism: corrected task outcomes, paired future-logit changes, retained proof paths, donor-specific causal flips, or recoverable readout variance at a fixed intervention dose. A statistically significant tiny shift can still be too small to establish the proposed mechanism. Freeze this target and its control family before opening the confirmation data.

## Required order

1. **Find the independent unit.** Preserve source puzzle, generator world, task family, training seed and model checkpoint identifiers. Within-world tokens, loop steps, repeated probes, rank-matched random bases and alternative intervention doses are observations on the same unit. Count independent units separately from scored rows.
2. **Specify the minimum meaningful mechanism variation.** State a primary outcome, physical intervention dose, `delta_mech in the outcome's units, the direction, and the strongest competing null. Calibrate a matched sham distribution using independently generated *development* units. The relevant threshold is the maximum of the scientific minimum, reliable sham-variation envelope and measurement resolution. Distinguish this threshold from arbitrary 5% significance.
3. **Perform pre-data resolution planning.** Use `python skills/evalmath-mechinterp-power/scripts/preflight.py --pilot pilot.json --strict` with independent development-world paired effects and matched shams. Treat power as a planning estimate. For research handoffs add `--report` to emit a specific verdict and concrete next action with the separate statistical gate state; retain strict exit status. Do not pass a finished sealed confirmation cohort to `preflight.py` (it intentionally returns `AUDIT_PROVENANCE` / exit `2`).
4. **Freeze selection and tests.** Record candidate count, adaptive queries, researcher degrees of freedom, familywise error budget, minimum effect, independent root population, all controls, failure gates and a manifest hash. Use an independent sealed readout that remained untouched by architecture search.
5. **Run a causal discrimination test.** When the claim concerns a mechanism, require a physically matched sham or donor/null intervention, equal-dose controls and a measurable distinction between competing causal hypotheses. A linear probe, beautiful SAE feature, or statistically stable accuracy number on its own supports an observational claim.
6. **Score once and keep the scope.** For preregistered, zero-refit sealed confirmation cohorts with continuous/rate paired root effects, use `python skills/evalmath-mechinterp-power/scripts/confirm.py --manifest confirm.json --strict` (`EvalMath/mechinterp-confirmation-report/v1`): exact rational sign tests with Holm-Bonferroni over the full `planned_comparisons` family, caller-attested provenance (`zero_refit_artifacts`, `disjoint_from_development`, `heldout_sealed`), and `sham_diagnostics` reported separately so a single-draw sham outlier stays visible (including `order_statistic_is_sample_max` and `max_unit_ids`) without turning it into the threshold for an unrelated comparison such as candidate vs shared interface. For paired binary cases and cluster-level FSI-01 inference, apply `spiral_ln.evaluation_finite_sample`. A nonzero p-value alone cannot certify a practically important or identifiable mechanism. Archive raw paired outcomes, all discarded arms and source hashes.
7. **Assign an evidence class.** `exact finite domain`, `measured causal effect with prospective heldout`, `suggestive observational`, `power-limited` or `refuted`. Keep Lean-exhaustive theorems, toy synthetic laws and trained-model observations in distinct classes.

## Hard stop conditions

- Fewer than the planned independent roots, even if 64 or 8,192 scored outputs are available. One task transformed 64 ways is one task family for generalization.
- The minimum meaningful effect lies inside the matched-sham variation interval, or below measurement resolution. Increase the causal contrast or improve the instrument before expanding the same evaluation.
- The independent-development root-mean causal effect does not exceed the calibrated mechanistic variation floor. A larger *hypothetical target* cannot substitute for the observed pilot signal. In particular, all-zero paired root effects have sample variance zero, which makes a naive normal-power calculation wrongly forecast very few confirmation roots. See BPD-AMM-03's 64-root negative example and require redesign while preserving its untouched confirmation partition.
- A normal-approximation power estimate suggests fewer independent roots than are needed for even an all-positive exact sign test under the registered Bonferroni comparison family. The planner enforces this discrete minimum before returning READY.
- No sealed held-out readout, especially after iterative intervention or architecture selection. Allocate new root families rather than rerunning on the same 64 cases.
- Multiple baselines/intervention directions were screened and only the winner is reported. Account for the *actual* comparison family and adaptive use. Direction-count gates, such as 4/6 seeds, are weak evidence without world-level uncertainty.
- A parity or algebraically generated task comes with an exact specialized solver. Label it a structural ceiling and test the proposed neural mechanism separately.
- A negative or null result is used to claim equivalence. Pre-register an equivalence margin and prove the confidence interval is contained inside it.
- The null is calibrated on individual observations with shared roots. For a nonparametric 95th-percentile sham threshold at 95% confidence, even using the sample maximum needs at least **59 independent sham worlds**. Eight roots cannot calibrate that tail regardless of their number of repeated examples.

## Example

On HG-08, 32 independent synthetic worlds each contain 256 task states. The tied recurrent model's gain over a flat control was roughly 0.54 percentage points, and the family-adjusted signed p was about 0.70. Treat further identical 64-case sweeps as development diagnostics until an explicit causal contrast can produce an effect above the matched sham floor. If the target is ±5-point equivalence, compute the number of independent worlds needed for an equivalence interval to sit inside that margin.

On BPD/ARG-03, development data from 96 cases contained 103 reported paired comparisons and 19 nominal p-values below 0.05. Holm across the complete retrospective family left none below 0.05. Preserve separate prospectively registered decisions. The held-out 168-case ARG-03 split remains sealed.

## Output contract

Every research handoff must include `unit`, `n_units`, `n_cases`, `primary contrast`, `physical dose`, `scientific variation floor`, `matched-sham floor with confidence/source`, `planned and actual comparisons`, `estimated resolution/power`, `readout selection exposure`, `causal controls`, `verdict`, and `exact evidence provenance`. For small n, report *what further data would change the conclusion* rather than a false certainty.

### Compute allocation verdict

The v2 human-facing output (`--report`) includes `verdict`, `next_action`, `pilot_observation`, `statistical_gate`, `confirmation_authorized` and all original reason codes and metrics. The v1 machine output retains the deprecated `decision` field for existing automated guards and historical receipts. Never headline or quote that catch-all as a research verdict. The existing statistical gate and `--strict` exit code are unchanged. Treat the allocation output as an advisory next step, never permission to consume compute or open sealed data.

| Allocation | When to use it |
| --- | --- |
| `RESAMPLE_SPLITS` | An audit found overlap, leakage or an invalid split. Retire the invalid readout, freeze a fresh disjoint split and preserve the old receipt. Do not reroll a valid unfavorable result. |
| `ADD_FRESH_ROOTS` | More independent worlds are needed for sham calibration or planning. Preserve grouping; repeated splits of the same roots do not create new roots. |
| `ADD_FIT_SEEDS` | A paired, root-preserving variance audit identifies fit-seed variation as the dominant unresolved component; no independent calibration deficit or exact sign-test root minimum takes precedence. Count seeds separately from roots. |
| `REDESIGN_INTERVENTION` | Delivery failed or the intervention is below the scientific, sham, or measurement floor. |
| `READY_FOR_CONFIRMATION` | The existing statistical gate passes with no contradictory allocation evidence. Review the frozen protocol first. |
| JSON `null` | Necessary split or root provenance is not verified, or the blocker is unclassified. Audit instead of prescribing compute. |

An optional `allocation_diagnostics` object can provide audited booleans `invalid_splits`, `delivery_failed`, or `fit_seed_variance_dominates`. A true flag requires a nonblank `evidence_ref` pointing to the supporting receipt, echoed as `compute_allocation_evidence_ref`. The planner does not independently verify the referenced audit and does not infer seed variance from root-mean observations. A contradictory audited diagnostic can postpone a recommendation even when the legacy statistical gate passes.

See [resolution notes](references/resolution-and-evidence.md), [EvalMath FSI-01](../../paper/finite_sample_inference.md), [selection and adaptive reuse](../../paper/evaluation_feedback_multigen.md).

## Mixed-claim handoff

Use [CLV-01](../../paper/claim_level_verdicts.md) to keep a verified finite construction, exact engineering replay, directional pilot and untested transfer in separate records. The separate statistical gate remains binding for the empirical contrast. It does not discard a sibling finite witness or prohibit developing a new question. Do not infer equivalence, population refutation, or neural causality from either lane. Record the evidence-specific next action and retain all provenance.


## CV-02 development allocation (optional)

Use `python skills/evalmath-mechinterp-power/scripts/preflight_cv.py --pilot pilot.json --cv cv.json --out preflight.json --strict` after installing the EvalMath Python package. Omit `--cv` when no repeated-fit manifest exists. The wrapper preserves the original `decision`, reason codes and strict exit status; report `allocation_decision` separately from `development_allocation`. An unpowered confirmation design still requires independent roots. A failed signal floor requires intervention redesign. The optional manifest can recommend `RESAMPLE_SPLITS`, `ADD_FIT_SEEDS` or `ADD_FRESH_ROOTS` for development precision, with costs and provenance declared. These suggestions never authorize confirmation, never increase independent root counts, and never replace the original gate.

See `paper/evaluation_cv02.md` for the manifest schema, synthetic calibration and limits. Treat the covariance fit as exploratory: fitted nominal 5% tests reached 34% rejection under training overlap. Avoid importing any sealed outcome into the repeated-split planner.

## Reporting and compute priorities

For new reports use `--report` with the standard or CV preflight CLI. Lead with the claim-specific evidence verdict, the measured contrast, `verdict`, `next_action`, and every unresolved reason. Use the v1 output only for machine compatibility. Preserve immutable old receipts; do not mass-edit their labels.

| Reporting verdict | Meaning |
| --- | --- |
| `RESAMPLE_SPLITS` | Audited invalid split. |
| `AUDIT_PROVENANCE` | Independent development/root provenance unresolved. |
| `REPAIR_INTERVENTION_DELIVERY` | Audited physical delivery failure. |
| `NO_POSITIVE_PILOT_SIGNAL` | Observed directional mean is nonpositive; preserve the pilot and stop scaling the same contrast without a new rationale. |
| `TARGET_BELOW_EFFECT_FLOOR` | Declared target cannot resolve the scientific/sham/measurement floor. |
| `PILOT_EFFECT_BELOW_FLOOR` | Positive measured pilot mean at or below the floor. |
| `CALIBRATE_SHAMS` | Matched sham tolerance bound missing. |
| `ADD_FRESH_ROOTS` | Independent calibration or confirmation count insufficient. |
| `ADD_FIT_SEEDS` | Audited fit variance calls for repeated fits. |
| `SEAL_FRESH_CONFIRMATION` | A new untouched readout is needed. |
| `READY_FOR_CONFIRMATION` | Statistical planning gate passed; independent review still required. |

A primary next action is ordered by dependency, not a verdict on the entire project. Every other blocker remains visible in `reasons`. A weak development signal is not a population refutation or an equivalence claim. A finite witness, exact replay, or useful negative result retains its own evidence lane. No report automatically authorizes confirmation access, training, or compute.


## Storyworld and Hypergames authoring

When building or climbing Storyworlds, SWMD or Hypergames gyms, load [storyworld causal-inclination contract](references/storyworld-hypergame-inclinations.md). It distinguishes bounded character traits, pValue/p2Value *beliefs*, latent posterior microstates, world-generator roots and independent evaluations. A pValue is a belief pointer rather than a hypothesis-test p-value. Reward, legal-action, causal-sensitivity, calibration and submission metrics require separately declared gates.

An authored inclination such as `I0=1/2+Σβ_ix_i+Σγ_ij x_ix_j` is a deterministic game-design score unless a stochastic choice law is calibrated separately. Require visible feature provenance, an L1 bound on coefficients, a graph of causal parents, a registered matched do/sham intervention and a root-level evaluation. Distinguish a true exogenous intervention from conditioning on correlated evidence. The generic builder integration lives in `MoralityLabAI/GPTStoryworld` under `codex-skills/hyperworld-builder/` (HGW-04).

A generator's 1,024 posterior possibilities or thousands of decisions within one world cannot substitute for independent world roots. Use the strict preflight on development roots; the example HGW-04 fixtures intentionally fail confirmation. For new neural-model claims, pin generator and score hashes, matched candidate/baseline/sham cases, and post-selection exposure before sealed confirmation. Output `evaluation_finite_sample` JSON with `cluster_id` at the independent-root level. Keep exact finite posterior proofs separate from statistically estimated agent capabilities.
