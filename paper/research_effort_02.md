# RESEARCH-EFFORT-02: finite verifier admission and public agent task bank

Evidence class: exact finite domain and engineering replay. Eight public development instances in four constructed task families; zero frontier-model calls, zero empirical independent roots, no sealed confirmation. This extends RESEARCH-EFFORT-01's synthetic policy replay. The tasks are adapted from the candidate slots, not sampled enterprise or neural research workloads. The two oracle implementations share the task specification and report constructor; their agreement checks distinct algorithms, not independent authorship or specification completeness.

## Executable admission

| Family | Positive property | Negative property | Independent oracle pair |
|---|---|---|---|
| Paired sign | p=1/64 | p=1/2 | Binomial tail vs enumeration of fair signs |
| Finite affine map | no collisions | 12 collision pairs | Buckets vs pair enumeration |
| Continuation trace | clean | 2 wrong bits, 1 non-bit, 3 disagreeing map classes, 2 corrupt resets | Affine bit maps vs last-reset parity |
| Split audit | disjoint | 2 duplicate rows, 2 overlapping roots | Set intersections vs occurrence counts |

The label is about the property being studied. A correct negative finding is a valid deliverable. All four negative instances pass. Exact rational representations and order-independent witness lists are permitted. No candidate code executes. JSON duplicate keys, nonfinite constants, incorrect envelope and oversize input are rejected. The hardened verifier additionally checks the whole answer with exact types (including integer versus boolean or float) and declared equivalences only. The weak control checks the JSON envelope and is deliberately inadequate, not a measured production verifier.

| Verifier | Accepted valid | Rejected valid | Accepted invalid | Rejected invalid |
|---|---:|---:|---:|---:|
| Envelope-only | 16 | 0 | 52 | 40 |
| Semantic | 16 | 0 | 0 | 92 |

The 108 labeled responses include wrong values, false property claims, missing and extra fields, duplicate keys, malformed text, numeric type swaps, zero denominator and duplicate witnesses. The audit's candidate labels come from known mutations of the alternate oracle answer. The two correct variants per instance include whitespace/key-order or substantive equivalent encodings. Tests also compare both oracles on 1,496 additional grid instances: 125 sign-count configurations, 650 affine maps, 378 continuation traces, 343 split configurations. These are exhaustive for the declared grids only. The fixture bank and gold-generating source are public; do not count mutations, grid instances, or the four task types as independent model roots. No claim of zero false-positive risk outside this bank follows.

## Run and reproduce

```sh
PYTHONPATH=src python -m pytest -q tests/test_evaluation_research_effort.py tests/test_evaluation_research_effort_02.py
PYTHONPATH=src python scripts/verify_research_effort_02.py --output /tmp/re02.json
cmp /tmp/re02.json output/evaluation_research_effort/re02.json
PYTHONPATH=src python scripts/verify_research_effort_02.py --prompts > /tmp/re02-prompts.json
PYTHONPATH=src python scripts/verify_research_effort_02.py --score paired-02 --candidate /tmp/response.json
```

The scoring CLI prints an acceptance bit and exits 0 for accepted or 2 for rejected. The public prompt export contains inputs and instructions only. The evaluator and receipt stay on the scoring side; agents receive one exported task and their registered policy prompt. Restrict their environment so they cannot inspect evaluator files, use network access to retrieve the public gold, or edit the verifier; public fixtures are an integration smoke test only even with those restrictions. Do not use arbitrary agent-written code as candidate input.

## Next stage: metered agent smoke test (not yet run)

Freeze the model version, supported low/high settings, prompt hashes, provider metering units and a common per-root cap before sending requests. Use the RE01 four policy definitions; for structured-output tasks, a failure-aware classifier may observe only transport errors, parse errors and the acceptance bit. Register a concrete routing rule, repair prompt and cost ledger before execution. Start each policy from the same task without cross-policy state. Record raw candidate, attempt index, policy, task ID, model/effort, generation usage including reasoning where metered, verification and classification charges, stop reason and acceptance bit. A separate adjudicator evaluates retained candidates at the end. Record intermediate valid-to-invalid transitions only when later attempts were actually run; avoid attributing counterfactual trajectories to an unexecuted policy. To study deterioration, add a separately budgeted mandatory-continuation arm, registered before the trials.

This stage admits the finite semantic verifier for these public inputs only. It does not instantiate Lean kernel, real checkpoint, or repository-patch verifiers. The next smoke test needs an authorized metered inference adapter and sandbox isolation; neither is supplied by this bundle. Actual development roots, independently verified labels, a calibrated sham floor, an empirically meaningful cost/valid-yield target and a sealed confirmation set are absent. Statistical gate: BLOCKED; empirical pilot observation: NOT_COLLECTED; next action: acquire real independent development roots and metered traces, then use the repo preflight --report --strict on the resulting root summaries. Do not reuse the synthetic RE01 regression as an empirical preflight. The global receipt registry remains unchanged pending review.
