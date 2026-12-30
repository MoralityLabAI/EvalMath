# TF-01: Adaptive RL task factory

Status: finite verified development fixture and exact screening law. No trained-model, reward-learning, mechanistic or generalization claim. No protected splits were opened.

## Contract

Candidate generation, exact validation and strict integer grading precede any model call. Four synthetic adapters cover pointer chains, ownership-transfer storyworlds, single-bit Boolean repair and three-bit GF(2) systems. A candidate must have exactly one solution; blank, generic text, wrong integer, string-encoded integer and Boolean controls must fail. These are toy fixtures rather than the production gyms. A hint produces a new revision digest while retaining the root and gold. The attempt ledger keys measurements by revision, harness, model and phase, permits ordered infrastructure retries with stable trial identity and seed, and rejects duplicate terminal verdicts. Agent token/time exhaustion counts as failure; infrastructure failures do not. The caller must supply truthful outcome classifications. No live sandbox, gateway, or independent grader service is implemented.

Root labels are insufficient for independence: 128 generated labels contain 100 distinct unhinted task payloads (pointer 32, storyworld 32, Boolean repair 28, binary nullspace 8). The cross-split audit checks exact payload and root overlap. It is not a proof against isomorphic tasks, shared templates or statistical dependence. For future work, partition generator families by latent world/parameter group before generating roots; keep confirmation inaccessible until registration. The synthetic hint is only a revision-contract fixture; it does not establish useful rescue levels.

## Exact discovery law

Proposed pilot rule: cumulative stages 2, 4, 8, 16 valid attempts. At 4 or later all successes trigger easy-drop; at 8 or later all failures trigger audit-zero. At 16, observed success fraction in [1/5, 4/5] triggers retain-pilot; otherwise tail-review. Thresholds are design choices, not calibrated operating points. The 2-attempt stage currently records data without stopping. For independent identically distributed Bernoulli trials with success probability p, transition mass from k successes after n trials to k+j after n+d is C(d,j)*p^j*(1-p)^(d-j). Absorbing decisions remove that mass from the active state set. In particular the early easy-drop mass is p^4 and the early audit-zero mass is (1-p)^8. Exact rational recurrence checked against all 65,536 fair-coin full transcripts.

| True p | Early easy-drop | Early audit-zero | Retain-pilot | Expected valid attempts |
|---|---:|---:|---:|---:|
| 0 | 0% | 100% | 0% | 8 |
| 1/4 | 0.39% | 10.01% | 57.97% | 15.15 |
| 1/2 | 6.25% | 0.39% | 91.83% | 15.22 |
| 3/4 | 31.64% | 0.0015% | 48.39% | 12.20 |
| 1 | 100% | 0% | 0% | 4 |

Discovery decisions are cost-saving triage only. At p=1/2 the rule loses 6.25% of tasks to early easy-drop, so a four-success screen cannot certify ease. At p=1/4, over 10% of tasks trigger a zero audit even with a correct grader. Use fixed independently sampled confirmation attempts (or a separately preregistered anytime-valid procedure); never reuse the selection outcomes for ordinary fixed-n intervals. Preserve tail tasks and report selection probabilities and audit yield. The recurrence assumes stationary independent trials; model attempts in real harnesses can violate these assumptions.

## Reproduction

Run `PYTHONPATH=src pytest -q tests/test_evaluation_task_factory.py` and `PYTHONPATH=src python scripts/verify_evaluation_task_factory.py --output /tmp/tf01.json`. Compare with output/evaluation_task_factory/tf01_v1.json. The receipt contains the manifest digest, all source SHA-256 hashes, exact probabilities and 14 checks. Eight targeted tests passed in the development container before publication. All source files are verified against local Git blob IDs. Full repository CI is separate.

## TF-02 prospective integration

Use the existing BPD/Storyworld/pointer/Boolean/nullspace adapters rather than these small proxies. Freeze task/environment/grader/checkpoint/harness identifiers; keep reference answers outside agent-visible payloads. Add independent oracle/control generation, malformed input schema checks, real execution receipts, costs, per-family yields and stronger near-duplicate/group audits. Register concrete hints as separate revisions and include matched hint-length/placebo controls. First collect development roots only to estimate root-level variation and calibrate sham effects; run skills/evalmath-mechinterp-power/scripts/preflight.py --strict on those summaries before allocating a confirmation panel. For a future training comparison, the primary contrast is held-out exact task accuracy after matched optimizer, model initialization, token/FLOP and inference budgets for factory-selected versus uniformly selected training tasks. Use independent training seeds and group-disjoint heldout roots; record training-seed and root variation separately. Proposed minimum meaningful gain: five percentage points, subject to preflight and explicit registration before confirmation. Actual power, sham floor, dose, and final comparison family are unmeasured; verdict REDESIGN_OR_PILOT_ONLY until those gates are satisfied. No model run or learning effect is claimed here.

Source inspiration: user-supplied article "How we built our RL task factory", Part 4. This note and code are original synthetic fixtures and finite mathematical analysis; the article's text and private data are not redistributed.
