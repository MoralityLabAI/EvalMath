# RESEARCH-EFFORT-01: verification-gated agent effort

Evidence: finite synthetic replay; empirical transfer untested. Inspired by Factory's Enterprise Intelligence Index (https://factory.com/news/factory-enterprise-intelligence-index). No model or provider was called. The six prototypes are deliberately repeated across 48 labeled fixtures; they are not 48 independent research problems.

## Frozen synthetic protocol

Four policies share an identical 130-unit hard cap per fixture and at most two generation attempts: low/low, high/high, low/high, and low then failure-classified repair, high escalation, or separate verifier audit. Costs are invented positive integers: low 20, high 60, repair 25, verifier 5, classifier 3, audit 10. Charge all attempted work; reserve generation plus verification before an attempt. Stop at ordinary acceptance or after the attempt limit. The audit branch may adjudicate the current candidate once and terminates. Policy-visible hints may be wrong. The post-run gold validity bit is never supplied to policy selection. Each trace is keyed by action history. An accepted independently invalid output is a false acceptance, not a successful deliverable. Negative research findings count if independently valid.

| Policy | Valid | Accepted | Cost | False accepts |
|---|---:|---:|---:|---:|
| low/low | 8 | 16 | 2000 | 8 |
| high/high | 24 | 24 | 4680 | 0 |
| low/high | 24 | 32 | 3280 | 8 |
| failure-aware | 32 | 40 | 2656 | 8 |

The designed mixture favors targeted repair; the result is a constructive replay witness only. In the false-pass prototype, immediate escalation succeeds while every low-first policy falsely accepts. The ordinary verifier is fallible. The audit is represented by a supplied verdict, not a real verifier implementation. Fixed total caps do not imply equal realized spend; report both success at a common cap and successes per total cost. Do not infer statistical superiority or estimate model performance from these fixtures.

## Prospective task bank: 48 candidate slots, no sealed instances yet

Each cell is a proposed task type from the research program. Instantiate on a fresh pinned source snapshot, with an independent oracle and hidden tests, before enrollment. The names are fixed here as design slots; source artifacts, acceptance fixtures and root independence must be audited separately. Use different source families where feasible; related tasks share a root and must be clustered. Do not use these slots as confirmation data until the root manifest and gold hashes are sealed.

| Slot | Lean | Mechanistic interpretation | Numerical | Repository engineering |
|---|---|---|---|---|
| 01 | statement fidelity | donor swap replay | exact probability oracle | regression reproduction |
| 02 | missing hypothesis | matched sham | independent enumeration | minimal patch |
| 03 | boundary lemma | reset corruption | precision sensitivity | dependency isolation |
| 04 | quantifier mutation | wrong-bit accounting | seed replay | CLI error paths |
| 05 | countermodel construction | non-bit accounting | budget ledger | configuration migration |
| 06 | theorem refactor | continuation equivalence | uncertainty calculation | malformed-input rejection |
| 07 | dependency audit | displacement matching | rounding bound | artifact provenance |
| 08 | no-admit proof | shuffled-credit control | solver parity | deterministic replay |
| 09 | exact finite lemma | loop deterioration | null calibration | test-quality mutation |
| 10 | axiom audit | stopping-rule comparison | numerical stress case | data split audit |
| 11 | semantic equivalence | donor/root leakage | negative result reproduction | failure recovery |
| 12 | proof regression | intervention scope audit | alternative solver cross-check | independent build verification |

For Lean require pinned toolchain, exact elaborated target, kernel check and axiom audit. For mechanistic tasks require matched controls, immutable replay, verified delivered dose and claim-local verdicts. For numerical tasks require an independent exact or tolerance-declared oracle with hostile perturbations. For engineering require hidden acceptance tests, a clean base reproduction, a diff review and regression checks. Independent adjudication checks the complete deliverable, including honest negative findings. Audit each verifier with known-correct, known-wrong, equivalent, malformed and false-report candidates before deployment; a verifier failing these checks blocks enrollment. No new model training or remote execution is part of this draft.

## Prospective experiment

Run real tasks in isolated worktrees from identical initial state and model settings. Randomize policy execution order by root; keep retries and seeds within root. Freeze four policy prompts, visible classifier fields and routing, tool budgets, stop rules and model versions. Log full attempt and verification traces, actual provider input/output/reasoning token charges when available, tool CPU and wall time, and audit costs separately. Where reasoning tokens are unavailable, use metered billing units and state the limitation; do not mix provider credits with tokens. Enforce a common precommitted cap in the chosen units; preflight calibrates achievable effort settings. Primary efficiency is total independently valid deliverables per million metered inference tokens (all policy and verifier calls included); also report valid yield at a common cap, total spend, false accepts, audit/repair rates, and correct-to-incorrect transitions from independently checked intermediate drafts. No policy sees the sealed adjudicator. Use a separate trusted evaluator after termination. Preserve raw failed runs and valid negative findings.

Primary contrast failure-aware versus low/high; two additional registered comparisons versus low/low and high/high, family alpha 0.05. Choose a provisional meaningful difference of 10 points in valid yield at a common cap; efficiency target and safety threshold require development calibration. Match sham identical-policy reruns by root and independent seeds; use at least 59 independent development root families for a distribution-free 95/95 sham maximum. Collect and freeze fresh independent development roots before planning confirmation with the actual paired yield effects. A 48-slot panel is a starting bank, not a power calculation. Do not score a sealed readout until root provenance, verifier admission, metering, planned comparisons and preflight are reviewed. Use EvalMath FSI-01 for root-level paired inference; no equivalence claim from a null result. The synthetic planner regression deliberately has no verified independence, no sealed split and no measured real pilot.

## Reproduce

```sh
PYTHONPATH=src python -m pytest -q tests/test_evaluation_research_effort.py
PYTHONPATH=src python scripts/verify_research_effort.py --output /tmp/re01.json --pilot /tmp/re01-pilot.json
cmp /tmp/re01.json output/evaluation_research_effort/re01.json
python skills/evalmath-mechinterp-power/scripts/preflight.py --pilot /tmp/re01-pilot.json --report --strict
```

The last command must exit 2: a synthetic planner regression cannot authorize empirical confirmation. The receipt binds source bytes and the deterministic raw replay hash. The global receipt registry is unchanged pending review. Claim-local verdicts: finite replay verified by focused tests; empirical effect untested; preflight required on independent development observations.
