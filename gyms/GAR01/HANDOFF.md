# GAR-01 continuation

Repository: `MoralityLabAI/EvalMath`

Branch: `research/gar01-ludojinn-game-dev-20261203`

Entry point: `scripts/run_gar01.py`

Protocol: `gyms/GAR01/PROTOCOL.json`

Evidence: `output/evaluation_gar01/gar01_dev_v1.json`

The pilot has 43 focused tests and 12 receipt checks. Fixed selection achieves
57/64 successful roots with one experiment each. Audit-first reaches the same
success count with four experiments and adds 0.8243 percentage points of mean
verified work reduction. EvalMath's planner returns `REDESIGN_OR_PILOT_ONLY`.
The full catalog ceiling also succeeds on 57/64 roots. Preserve these outcomes
when designing richer LudoJinn tasks.

Read `AGENTS.md`, `CLAUDE.md`, `REVIEW.md` and the evaluation preflight skill.
Inspect the committed source hashes and reproduce the focused receipt before
changing the experiment. The receipt records a development pilot over a finite
catalog of implementations. A train-selected fixed candidate is the main
baseline. Every policy receives the same task and reservation limits.

## LudoJinn connection

The user reports earlier LudoJinn work on game development benchmarks. Retrieval
in this session left its repository and files unresolved. The pending binding
records that gap. Obtain its exact repository, branch, file or conversation
pointer and inspect the original benchmark before choosing the native workload.

Implement the existing `Backend` interface over one headless LudoJinn task.
Bind each candidate to the source revision and each test result to its workload.
Provide conservative bounds for `work_units` and `oracle_calls` before a tool
runs. Preserve LudoJinn's existing independent unit and source-root custody.
Use `validate_native_binding` to check metadata, then verify every declared hash
against the checked-out files. The metadata check alone supplies no execution
evidence. Record native replay parity and its outcome in a separate receipt.

## Controller work

Read the pilot's `preflight` decision and per-root outcomes. Check whether a
proposed controller beats the strong fixed choice under the registered budget;
include the complete diagnostic suite among the controls. Keep operation-count
claims within each family's stated measurement. A wall-time comparison needs
matched process conditions and separate timing receipts.

Train-only trajectories retain failed attempts, the observation seen before each
action, consumed resources and the final selection. They are candidates for
DataGoblin admission. Train a controller through the public observation API and
measure its overhead. Route any later language-model rollouts according to the
user's established Inkling-2-Mini preference; model execution needs a verified
available endpoint and an explicit token allowance. The current allowance is zero.

## Gates for subsequent claims

A separate evaluator process must own the oracle, test roots and resource
counter before introducing generated code or an untrusted actor. The current
Python API provides a disciplined interface for scripted controls.

Create new structural populations for a prospective study. Freeze the controller
and comparison family before a custodian seals confirmation roots. Run EvalMath's
strict preflight on independent development roots first. Record all screened
arms and apply the repository's finite-sample machinery to the registered study.
The existing final/confirm constructors deliberately reject access.

## Commands

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_evaluation_gar01*.py' -v
python scripts/check_receipts.py --only gar01
python scripts/run_gar01.py --family collisions --split train --index 24 \
  --policy audit_first --experiments 4 --output /tmp/gar01-train-receipt.json \
  --trajectory /tmp/gar01-train-trajectory.json
```

Temporary output paths above are examples for local verification. Persist any
accepted research artifacts with their source hashes and exact split provenance.
