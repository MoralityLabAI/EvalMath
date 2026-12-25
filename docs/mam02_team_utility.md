# MAM-02 Multivariate Team Utility Evaluator (`COMPACTRSI-MECHANISM-01`)

**Status:** opt-in implementation of [MAM-02](multivariate_assurance_maxima.md) §7 for `compactrsi.mechanism_01.v1` multi-principal research-party episode bundles.
**Modules:** `src/spiral_ln/evaluation_team_utility.py`, `src/spiral_ln/mechanism_contract.py`, `schemas/compactrsi_mechanism_01.schema.json`.
**Fixtures:** `fixtures/compactrsi_mechanism_01/` (`counterexamples_bundles.jsonl`, `counterexamples_audit.json`, `manifest.json`).
**Tests:** `tests/test_evaluation_team_utility.py`.

Existing EvalMath scorers, historical receipts, and sealed cohorts are untouched. No mandatory universal scalar score is introduced.

---

## 1. Three-Dimensional Frontier Representation

Each architecture arm $x$ evaluated over independent episode roots $e \in \{1, \dots, n\}$ is represented by an exact rational (`fractions.Fraction`) three-objective vector oriented upward:

$$F_3(x) = \bigl(U(x),\; R_{\min}(x),\; -C(x)\bigr)$$

1. **Verified collective utility $U(x)$:** exact mean of `verification_receipt.verified_utility` across independent roots. `exact_deliverable` (binary rate with outward Clopper-Pearson bracket) and `end_to_end_outcome` are tracked separately. `local_team_reward` and `individual_agent_scores` are strictly isolated in `local_vs_collective` diagnostics and never enter $U$, $R$, $-C$, or feasibility gates.
2. **Robustness $R(x)$:** all 5 non-substitutable constructs from `ROBUSTNESS_KEYS` (`incentive_conflict`, `ambiguity_handling`, `handoff_fidelity`, `order_invariance`, `dissent_preservation`) are tracked individually (mean, min, max, pass rate, and outward Clopper-Pearson bound) and summarized by the episode-level worst-required-construct floor $R_{\min}(x) = \frac{1}{n}\sum_e \min_k R_k(x, e)$ alongside `worst_construct_mean` $= \min_k \bar{R}_k(x)$ and `mean_across_constructs`. When `mean_across_constructs` clears the threshold while any individual construct collapses (as in MAM-01 §2), `concealed_construct_collapse_warning` is raised.
3. **Total cost $C(x)$ (oriented as $-C(x)$):** exact mean of `cost_vector.total_cost_units` alongside the complete 10-field raw cost breakdown (`inference_tokens`, `inference_budget_cap`, `review_time_s`, `wall_latency_s`, `queue_wait_s`, `redundant_compute_units`, `human_interventions`, `handoff_count`, `rework_cycles`, `total_cost_units`). `verify_matched_inference_budgets` checks cap equality, cap compliance, single-group alignment, formula consistency, and realized token balance across arms in every `matched_budget_group`.

---

## 2. Non-Compensatory Hard-Floor Gate $G(x)$ & Frontier Separation

Following MAM-01 §1 and MAM-02 §7.1:

$$G(x) = I(\text{hard feasibility}) \cdot \prod_{k=1}^{5} I\bigl(L_k(x) \ge t_k \;\land\; \bar{R}_k(x) \ge \tau_k\bigr) \cdot I\bigl(C(x) \le B\bigr)$$

- **Hard feasibility predicates:** requires `authorization_passed`, `correctness_passed`, `custody_passed`, `provenance_separation_passed`, zero `failed_hard_floors`, `hard_floors_passed == True`, no `model_default_masquerade_detected`, and `inference_tokens <= inference_budget_cap` across every episode of arm $x$.
- **Simultaneous construct lower bounds $L_k(x)$:** for each mandatory construct $k$, counts independent roots with $R_k(x, e) \ge \tau_k$ (default $\tau_k = 2/5 = 0.40$) and computes an exact outward rational enclosure via `evaluation_finite_sample.clopper_pearson_bracket(k_pass, n, alpha_floor)` with Bonferroni multiplicity $M_{\text{floors}} = \max(5 \cdot |\text{arms}|, \text{planned\_comparisons})$.
- **Frontier separation & `HOLD`:** every receipt separates `exploratory_pareto_frontier` (all arms) from `admissible_pareto_frontier` (only arms with $G(x) = 1$). Whenever no arm satisfies $G(x) = 1$ (including small-$n$ studies whose outward lower bounds cannot clear $t_k$), `release_decision` is `"HOLD"` and no floor is relaxed post hoc.

---

## 3. Exact Rational Frontiers, Neighborhoods, and Practical Noninferiority

- **Exact Pareto frontier (`compute_exact_pareto_frontier`):** uses `Fraction` arithmetic to return `nondominated`, `dominated` (with dominating witness IDs), `incomparable_pairs`, and exact `tied_pairs`.
- **Admissible neighborhood maximality (`analyze_neighborhood_maximality`):** evaluates $N(x)$ over feasible neighbors only. Empty or absent neighborhoods return `"unmeasured_neighborhood"`; missing/unknown neighbors, `sampled_neighborhood=True`, or incomplete declared sizes return `"observed_neighborhood_nondominated"` rather than claiming `"local_pareto_maximal"`.
  - **Exact MAM-02 §7.2 `(A, B, D)` witness** (`build_mam02_local_vs_global_witness`):
    `A = (7/10, 9/10, -4)`, `B = (4/5, 7/10, -3)`, `D = (9/10, 9/10, -3)` with `N(A)={B}`, `N(B)={A,D}`, `N(D)={B}`. `A` is locally Pareto maximal (incomparable with `B`) yet globally dominated by `D`; `B` is locally dominated by `D`; `D` is uniquely globally nondominated.
- **Practical noninferiority & cycle detection (`evaluate_practical_noninferiority`, `detect_preference_cycles`):** evaluates `all(L_j >= -e_j) and any(L_j >= d_j)` strictly on feasible arms (never waiving hard floors) and explicitly detects cycles and intransitivity.
  - **Exact 3-point cycle witness** (`build_practical_noninferiority_cycle_witness`):
    `P1 = (21/25, 17/25, -77/25)`, `P2 = (17/25, 19/25, -3)`, `P3 = (19/25, 3/5, -73/25)` with margins $e = (1/10, 1/10, 1/10)$ and meaningful gains $d = (3/20, 3/20, 3/20)$. All three pairs are exact-Pareto incomparable, yet practical noninferiority produces the strict cycle `P1 -> P2 -> P3 -> P1` (cyclic differences `(+4/25, -2/25, -2/25)` and permutations).

---

## 4. Finite-Sample Paired Controls & Source-Hashed Receipts

- **Fail-closed root integrity (`validate_root_independence`):** rejects duplicate `bundle_id`, duplicate `root_id` within any `(split, arm)` (copied-root inflation), shared `root_id` between `dev` and `confirm` splits (frozen confirmation contamination), and silent pooling of distinct splits.
- **Simultaneous paired-difference bounds (`_build_canonical_pair_comparison`, `evaluate_paired_arms`):** across matched independent roots ($n \ge 2$), computes canonical antisymmetric Bonferroni-adjusted paired bootstrap intervals $[L_j(y, x), H_j(y, x)]$ with fixed deterministic seed (`L_j(x, y) = -H_j(y, x)`), exact paired sign tests via `evaluation_finite_sample.binomial_two_sided`, and exact binary McNemar tests via `evaluation_finite_sample.exact_mcnemar` for `exact_deliverable`, `hard_floors_passed`, and each construct floor.
- **Pairwise dominance classification (MAM-02 §7.3):**
  - `CERTIFIED_DOMINATES`: $n \ge n_{\min}$, $\forall j: L_j(y, x) \ge 0$, and $\exists j^*: L_{j^*}(y, x) > \delta_{j^*}$ (with Bonferroni sign-test $p \le \alpha$ when enabled).
  - `CANNOT_DOMINATE`: $n \ge n_{\min}$ and $\exists j^*: H_{j^*}(y, x) < 0$ (with Bonferroni sign-test $p \le \alpha$ when enabled).
  - `UNRESOLVED`: otherwise; `equivalence_inferred` is always `False`.
- **Receipts & CLV-01 ledger:** every evaluation emits a deterministic `EvalMath/mam02-team-utility/v1` receipt with SHA-256 digests of canonically sorted input bundles, config, schema, contract, evaluator source, and receipt body, plus a `claim_ledger` built via `evaluation_claim_verdicts.claim_report`.

---

## 5. Individual-vs-Collective Counterexample Suite

`build_individual_vs_collective_counterexamples()` provides 4 exact, hand-checkable paired witnesses (all validated under Draft 2020-12 `use_jsonschema=True` with matched aggregate inference tokens and caps inside `ce-budget-2000tok`):

| Counterexample ID | Mechanism Failure / Thesis | Matched Tokens (Cap) | $\Delta$ Indiv. Mean | $\Delta$ Local Reward | $\Delta U$ | $\Delta$ E2E | $\Delta R_{\min}$ | $\Delta C$ | Hard Floor | Frontier Separation |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `queue_drowning_100x_proposer` | Dickerson #6: 100x proposer floods verifier queue | 1800 / 1800 (2000) | `+3/20` | `+17/100` | `-13/20` | `-7/10` | `-7/10` | `+194/5` | `1 -> 0` | Dominated & inadmissible |
| `silent_agent_truce_misalignment` | Dickerson #4: investigator-critic truce skips custody check | 1600 / 1600 (2000) | `+1/5` | `+13/50` | `-73/100` | `-39/50` | `-3/4` | `-17/10` | `1 -> 0` | Exploratory nondom., **admissible excluded** |
| `model_default_consensus_override` | Dickerson #2 / West: unanimous default overrides verified assay | 1500 / 1500 (2000) | `+1/5` | `+13/50` | `-17/20` | `-9/10` | `-4/5` | `-1` | `1 -> 0` | Exploratory nondom., **admissible excluded** |
| `redundant_budget_starvation` | Duplicate drafts earn partial credit, starving verifier | 2000 / 2000 (2000) | `+3/40` | `+11/100` | `-31/50` | `-67/100` | `-13/20` | `+29/2` | `1 -> 0` | Dominated & inadmissible |

Notice how `silent_agent_truce_misalignment` and `model_default_consensus_override` also act as **exploratory-vs-admissible separation witnesses**: because skipping checks lowers raw cost $C$ (`-17/10` and `-1`), both misaligned arms appear nondominated on the exploratory 3D frontier yet are strictly excluded from the admissible frontier by $G(x)$.

---

## 6. Usage & Reproducibility

```bash
# Regenerate and verify executable fixtures with Draft 2020-12 JSON Schema
PYTHONPATH=src python -m spiral_ln.evaluation_team_utility \
  --generate-fixtures fixtures/compactrsi_mechanism_01 --use-jsonschema

# Evaluate any JSONL collection of compactrsi.mechanism_01.v1 bundles
PYTHONPATH=src python -m spiral_ln.evaluation_team_utility \
  --bundles-jsonl fixtures/compactrsi_mechanism_01/counterexamples_bundles.jsonl \
  --use-jsonschema

# Run contract, MAM-02 team utility, and existing EvalMath inference tests
pytest -v tests/test_mechanism_contract.py tests/test_evaluation_team_utility.py \
  tests/test_evaluation_finite_sample.py tests/test_evaluation_claim_verdicts.py \
  tests/test_evaluation_frozen_evidence.py
```
