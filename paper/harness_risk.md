# HG-HARNESS-05: correlated feedback and bounded false authorization

Evidence: exact finite model, exploratory parameter census. This extends HG-04 with a noisy likelihood and one projected binary action value. No model, native certificate checker, or real execution is invoked.

## Model

The true action bit X has a declared Bernoulli prior. A persistent flip F is drawn independently once with probability q. Three cheap one-use probes of cost 1 each return X xor F xor E_j, with independent Bernoulli(e) errors E_j. One diverse probe costs 2 and reports X with independent error 1/4. An ideal certificate costs 4 and reveals X exactly. All probes charge their cost, and the hard acquisition budget decreases before proceeding. Future traffic T is the number of callbacks needed if the agent falls back. Compilation costs zero subsequent callbacks in this model, even if wrong; a separate risk constraint controls authorization. The independent certificate is a stipulated truth oracle, not an implemented production proof system. Its cost, soundness and independence need external validation.

At history h the aware controller computes exact posterior masses over (X,F). The naive controller assigns independent marginal cheap-probe error q+e-2qe to each observation. It therefore has the right one-probe likelihood but the wrong joint likelihood whenever the shared fault induces dependence. At any terminal history, the planner may compile the MAP bit only if its modeled posterior error is at most epsilon, otherwise fall back or acquire another affordable unused probe. Certificate-only permits compilation only after the exact certificate. No-cert removes that action. Stop always falls back. Ties conserve acquisition spend. With normalized posterior and unused probes, the Bellman value minimizes expected acquisition plus terminal fallback cost; compile has zero cost when eligible. Backward induction over unused probes proves optimality within each planner's assumed likelihood and admissible action set. A separate unnormalized-mass solver recomputes the nominal optimum. Forward enumeration over true latent worlds and terminal paths independently charges the chosen actions and evaluates actual joint error mass, conditional error given compilation, and worst compiled-leaf error.

If a calibrated model authorizes only on histories where P(wrong | h) <= epsilon, summing over its compiled terminal leaves yields P(wrong and compiled) <= epsilon P(compiled) and, for positive compilation probability, P(wrong | compiled) <= epsilon. This is an identity under the stipulated model; it does not protect against likelihood misspecification, adaptive source selection outside the modeled policy, or other authorization conditions. One wrong bit may affect every downstream invocation of that compiled edge. The bound is per edge selection and does not certify a workflow with multiple edges, execution safety or repeated-use risk. No incorrect action is executed by this experiment.

## Audit

288 audit cells cross cap 0/3/4/6, traffic 2/8/16, common-flip probability 0/1/10/1/5, independent cheap error 0/1/10, prior 1/2 or 3/4, and risk 1/20 or 1/10. The 96 development cells use caps 2/5 and traffic 4/12. Each cell is an exact expectation, not a sampled task. Equal cell weighting is a declared sensitivity grid, not a measured workload distribution. All five arms stay within the pathwise acquisition cap. Nominal optimum agreement is 1440/1440. The correct-model policies agree with their actual costs and respect each cell's posterior limit; the naive policy violates it in 59 cells, with maximum actual compiled-leaf error 1/2.

| Arm | Acquisition + fallback cost | Risk-limit violations | Sum of false-auth mass across cells |
|---|---:|---:|---:|
| Always callback | 2496 | 0 | 0 |
| Naive | 2224169/2000 | 59 | 101267/10000 |
| Aware | 3182873/2500 | 0 | 92033/20000 |
| Aware no certificate | 7490349/5000 | 0 | 120103/20000 |
| Certificate only | 1728 | 0 | 0 |

The naive arm's lower charged cost excludes the consequences of incorrect actions. The aware arm saves 48.99% of the stop cost and 15.01% relative to aware without the exact certificate, while respecting its model-relative threshold. Certificate-only is exact in this model. These figures are expected callback units, not tokens, dollar costs or measured latency.

Witness: uniform prior, persistent flip 1/5, cheap independent error zero, risk 1/20, traffic 12, cap 3. Three agreeing cheap probes give nominal error (1/5)^3/((1/5)^3+(4/5)^3)=1/65, actual error 1/5. Naive costs 3 with false authorization mass 1/5 and every compiled leaf exceeds its risk limit. Aware costs 12 and falls back. At cap 4, aware buys the stipulated certificate and pays 4 with zero error. The diverse probe is not sufficient to reach the 1/20 threshold in this witness. Boundaries include cap zero, traffic zero, deterministic truth and risk zero.

## Preflight and scope

Unit: parameter cell with shared noise-model assumptions. 96 dev and 288 audit cells, five paired arms. Planning contrast: normalized aware savings over stop, scientific floor 1/20, target 1/5, four planned comparisons, exact arithmetic resolution zero, deterministic repeat-stop sham zero. Preflight on dev before the initial audit returned REDESIGN_OR_PILOT_ONLY (independence unverified, readout unsealed); nominal 60-unit estimate and order-statistic rank 95 are not evidence of real-world power or sham calibration. The grid and tests are exploratory. No protected split, population inference or Lean theorem. Next: uncertain q/e and common failure domains, risk composition across a graph, authenticated exact certificates, real recorded traces and an independently calibrated error model. Planner overhead and downstream error losses are unmeasured.

Reproduce: `PYTHONPATH=src python -m unittest discover -s tests -p test_harness_risk.py -v` and `python scripts/check_receipts.py --only harness_risk`. `python scripts/verify_harness_risk.py --output /tmp/hg05.json --rows /tmp/hg05_rows.json` regenerates exact audit rows, independent optima and development planner input. Source and row digests are recorded in the receipt.
