# ProofCompactBench decision packet v2.1

The default remains the frozen v2 packet and grading behavior. Explicit opt-in:
```sh
PCB_TRACE_VERSION=v2.1 node trace.mjs self-test
PCB_TRACE_VERSION=v2.1 node trace.mjs packets GOLD.jsonl TRACE_V21.public.jsonl
PCB_TRACE_VERSION=v2.1 node fable.mjs preview TRACE_V21.public.jsonl NEW_PREVIEW_DIR --limit 24
PCB_TRACE_VERSION=v2.1 node trace.mjs grade GOLD.jsonl PRED.jsonl GRADE_V21.json
```

On PowerShell set $env:PCB_TRACE_VERSION = "v2.1" before running the commands. Use the same version for repair and export. Exact public packet hashes and provider ledger guards still apply. The evidence field is cumulative live weight at allocation including every live vertex, not only immediate predecessors. Sinks are freed after allocation. The numeric grader remains the existing v2 grader.

Use matched roots and fixed model/effort to test whether the v2.1 wording reduces schema rejections; do not treat the pilot as causal evidence. No new paid API calls were made. Existing v2 receipts remain pinned, and teacher training admission is unchanged.

Next benchmark extension: positive star-bound gaps, convention-dependent optimal schedules, explicit interval primal/dual witnesses, reachable-ideal threshold cuts, and independent observation/pullback provenance. The procedural certificate verifier is on the paired DataGoblin research branch.
