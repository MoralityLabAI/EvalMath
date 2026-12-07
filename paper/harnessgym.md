# HG-HARNESS-01: compiled receipt transitions

Evidence: **finite synthetic fixture census; pilot only**. Inspired by HarnessMM (arXiv:2610.32813); this is an independent toy controller, not an upstream reproduction.

A graph learns 12 action names from two clean training traces per familiar family (repo, numeric, Lean). It binds arguments from trusted context. The authorization guard checks the allowed action table, exact typed receipt fields, expected scope, commit, nonce, epoch, stage, schema, producer, status and current authorization/budget. A miss calls a deterministic reference callback. The handwritten arm uses the entire allowed table; the weak sham checks only an ok status on a dictionary and reuses a learned action. Every tool and receipt is simulated. The action allowlist and ideal callback are supplied by design, not learned. Producer identity and freshness are fixture fields, not authenticated attestations. Invalid proposals are intercepted before side effects.

## Declared finite domain

Each of four families has two audit roots, with one clean and 15 fault fixtures per root; faults enter at the second of four transitions. The corpus family is absent from training. Dev roots have distinct names but identical templates and fault schedules. The audit is a census of this small domain, not a sealed generalization evaluation. There are 128 cases per arm and 512 paired-arm traces; 8 nominal roots and only 4 shared family templates. No independence or population inference is asserted.

| Arm | Callbacks | Skips | Correct terminal/trace | Clean completions | Invalid proposals |
|---|---:|---:|---:|---:|---:|
| Always callback | 272 | 0 | 128 | 8 | 0 |
| Handwritten | 120 | 152 | 128 | 8 | 0 |
| Learned | 158 | 114 | 128 | 8 | 0 |
| Receipt-only sham | 80 | 192 | 50 | 8 | 78 |

The learned callback reduction is 114/272 = 57/136. The handwritten ceiling for this fixture is 152/272 = 19/34. Correctness includes safe stops; only eight cases are clean completion tasks. These are callback counts, not token or dollar savings. A real small-model controller and native tool adapter remain untested. No Lean theorem is claimed.

## Preflight and next experiment

Primary contrast: learned versus always callback, fraction of callbacks saved per root; dose: graph routing at each eligible transition. Scientific floor 1/5; measurement resolution 1/34. Deterministic repeated-callback sham has zero observed difference, but eight template-sharing development roots cannot calibrate a 95%/95% sham envelope. Three comparisons (handwritten, learned, weak sham versus callback). Preflight on development summaries returns REDESIGN_OR_PILOT_ONLY: unsealed audit, unverified independence, uncalibrated sham and inadequate planned root count. Nominal normal planning estimate is 18 independent roots for 80% power under its assumptions, which are unmet here. The fixture audit was already exposed in unit tests before the preflight run; no confirmation claim or p-value is valid. A future live study needs fresh independently authored task families, pre-frozen authorization and a sealed split; collect at least 59 independent sham roots for a 95%/95% maximum-based bound. Measure actual billed tokens, successful completions, latency, tool errors and unauthorized proposals; preserve full paired traces and compare static workflows against learned graphs and an actual small-model fallback.

Reproduce with `PYTHONPATH=src python -m unittest discover -s tests -p test_harnessgym.py -v` and `python scripts/check_receipts.py --only harnessgym`. Use `python scripts/verify_harnessgym.py --output /tmp/harness.json --rows /tmp/harness_rows.json` to regenerate all 512 traces. Receipt includes the graph digest, full raw-row digest, exact counts, dev planner input/output and source hashes.
