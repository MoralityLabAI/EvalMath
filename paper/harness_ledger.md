# HG-HARNESS-07: persistent execution risk and generation-bound certificates

Evidence: exact finite schedule census. Extends HG-06 from a terminal pair of actions to a known sequence of requested executions. No live tools, models or certificates are invoked.

Each domain-generation key has a persistent independent Bernoulli(q) binding fault. Each compiled invocation also has a fresh independent Bernoulli(p) execution fault. A stipulated exact certificate repairs the binding for that key on acquisition, without changing past execution outcomes or the fresh fault law. A newer generation revokes the old certificate; the schedule never rolls back. The reference fallback costs one callback and is exact in this model. A certificate costs two or three callback units and is charged against a hard acquisition cap; compiled invocation cost is zero. The schedule and possible laws are known in advance. No observations or adaptive changes during execution, no real authentication or process isolation, and no downstream damage charge. The compiler plans deterministically; the ledger is an abstract state machine, not an online production broker.

Let D be the set of generation keys exposed by at least one uncertified use, and N the number of compiled uses. Under each stipulated law, failure probability for any execution in the sequence is 1-(1-q)^|D| (1-p)^N. This follows from independence across keys and fresh invocations, including certified invocations. D never shrinks; a later certificate cannot refund prior risk. A robust guard takes the maximum over the supplied finite family. A simpler domain union guard takes max(|D|q+Np); a per-use union guard takes max(U(q+p-qp)+(N-U)p), where U is the number of uncertified invocations. Both upper bound actual risk in the declared model. The stale ablation incorrectly permits a certificate from any earlier generation of the same domain to stand in for the current one. Certificate-only requires a certificate on every compiled use and still charges fresh risk. Stop always falls back. All arms have identical future schedule and cap; fallback wins ties, followed by existing binding then certification.

The planner minimizes acquisition plus fallback cost by dynamic programming over position, budget, certificate mask, exposed key mask, uncertified use count and compiled use count. Backward induction over remaining positions establishes the recurrence; monotonicity of risk ensures that enforcing the prefix cap agrees with a terminal cap for a fixed plan. A separate complete-plan enumeration checks joint optimality. Direct enumeration of persistent worlds with independent fresh survival factors checks actual risk in every selected trace, including the stale ablation. A certificate is bound to a generation key in this model; a real adapter must also bind artifact identity, scope, verifier and authorization context, with atomic revocation checks.

## Exact audit

216 cells: four six-use schedules (repeat, alternate, one generation change, interleaved generation changes), three finite law families, caps 0/2/4, workflow risk thresholds 1/20,1/10,1/5 and certificate prices 2/3. The 96 development cells use shortened schedules, caps 1/3 and thresholds 0/2/25. The cells share templates and are equally weighted. Values are exact callback-equivalent units, not measured traffic or costs.

| Arm | Total cost | Compiled invocations | Certificate spend | Risk-violating cells |
|---|---:|---:|---:|---:|
| Stop | 1296 | 0 | 0 | 0 |
| Per-use union | 970 | 378 | 52 | 0 |
| Domain union | 710 | 609 | 23 | 0 |
| Joint | 710 | 609 | 23 | 0 |
| Certificate only | 1212 | 186 | 102 | 0 |
| Stale | 700 | 630 | 34 | 7 |

Joint saves 586/1296 of fallback cost and 260/970 of per-use cost, with 142 strict improvements over per-use. Domain union matches joint cost in every grid cell: exact product accounting gives no additional economic gain here. The stale ablation executes 13 stale uses and violates risk in seven cells. No policy exceeds its acquisition cap. All 216 joint costs match the independent complete-plan search.

Witnesses: with q=1/20, p=0, six uses of one key, eps=1/20 and no acquisition budget, joint permits all six while per-use permits one. With q=0 and p=1/20, joint permits one. With q=1/5, p=0, a zero-risk threshold, a two-unit budget and one revocation after three uses, strict joint costs five (three fallbacks and a certificate); stale costs two but fails with probability 1/5. Off-grid, q=p=1/20, two uses of one key, eps=29/200, budget zero: exact joint risk 1141/8000 permits both uses; domain union risk 3/20 permits only one. This witness establishes a finite strict separation despite the negative grid result.

## Scope and preflight

Unit: finite schedule/parameter cell, 96 development and 216 exposed audit cells, six matched arms. Primary contrast: joint savings over per-use, normalized by fallback cost; dose: generation-aware risk accounting at each compiled invocation; scientific floor 1/20, target 1/5, five planned comparisons, exact arithmetic resolution zero. Repeat deterministic baseline sham zero by construction; no independent 95/95 sham calibration. The preflight is retrospective after exploratory inspection and declares unsealed readout and unverified independence. REDESIGN_OR_PILOT_ONLY is required, regardless of nominal power estimates. No protected split, population inference or Lean theorem. Independence across generations and fresh failures is stipulated; actual correlated revocations, imperfect certificates, adaptive feedback and runtime faults require further work. Joint vs domain union is a negative economic result in this grid, not an equivalence claim for all schedules.

Reproduce: `PYTHONPATH=src python -m unittest discover -s tests -p test_harness_ledger.py -v` and `python scripts/check_receipts.py --only harness_ledger`. The verifier regenerates raw rows with `--rows /tmp/hg07_rows.json`.
