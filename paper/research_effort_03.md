# RESEARCH-EFFORT-03: local shared-draft continuation diagnostic

Status: tested runner, no real model calls. Development only. This is a chat-level revision experiment with output caps, not a controlled intervention on hidden reasoning or recurrent state. It extends RE01/02; it does not implement RE01's full failure-classifier policy.

## Admission and protocol

Use an already available local text-only instruct model on the RTX 5080. Pin the checkpoint digest/revision, quantization, tokenizer/chat template, server build, context length and sampling settings. Use one sequential request at a time with an OpenAI-compatible server on literal IPv4 loopback, no tools, network fetches, redirects, remote endpoints or API keys. Verify the server supports the supplied seed and output cap, and meters prompt and completion tokens. Record any backend limitations, including hidden reasoning accounting and seed reproducibility. Keep a dedicated server with no other clients. Strict JSON final content is scored as returned; no output extraction or repair. A separate reasoning field is preserved in the journal but is not included in the next chat message. The backend may stop early, so a larger cap does not imply more generated tokens.

The runner first generates one low-cap answer. It forks the same text into two low-cap rechecks (different requested sampling seeds) and one high-cap recheck (same requested seed as low A), plus a fresh high-cap answer from the original prompt. Branch order is randomized per task; all branches run regardless of first-answer quality, with no verifier feedback. Alternate-oracle adjudication happens after all five calls. The generation policy never reads the verifier verdict. The two oracles share normalization/specification; the adjudicator is an independent algorithm, not a separately authored gold standard. All five arms use temperature 0.2. Run order, prompt bytes, raw responses, usage, finish reason, wall time, and pre-request GPU snapshots are journaled. Requests with missing/inconsistent usage or cap overruns stop the run and preserve the raw response. No automatic retries; a partial run is a distinct artifact. Use a new output directory for every run. Review logs before committing them.

Default phase: 8 RE02 smoke inputs (40 requests), then a frozen seed-5080 development bank of 64 input-distinct procedural tasks (320 requests, 16 per family). These inputs are disjoint by exact serialization, not necessarily by semantic mechanism. There are only four task families, all public or generated from public specifications. Default low/high caps are 512/1024 tokens. Maximum completion allowance: 28,672 for smoke; 229,376 for development. Prompt tokens are additional; total metered usage is reported. No empirical independent-family claim or sealed confirmation split is implied.

## Operator steps

Read AGENTS.md and the power skill. Run tests and freeze the exact model/backend and task-bank manifest before inference. Inspect nvidia-smi and existing workloads; avoid overlapping heavy training. Start cooled, with sufficient VRAM headroom and a separate live thermal monitor. With --gpu-index 0, the runner rejects the next request at temperature >=83 C; this is a pre-request check, not in-flight protection. Stop the run on thermal, OOM, server, or metering failures and preserve partial logs. Do not modify the task bank, thresholds or model in response to results.

Example commands (replace the three checkpoint/backend variables with verified local values):

```sh
PYTHONPATH=src python -m pytest -q tests/test_evaluation_research_effort.py tests/test_evaluation_research_effort_02.py tests/test_research_effort_03_runner.py
export MODEL='local-model-id'
export REVISION='checkpoint-digest-or-pinned-revision'
export BACKEND='server build; quantization; template; context; settings'
PYTHONPATH=src python scripts/run_research_effort_03.py --phase dev --out /tmp/re03-plan --model "$MODEL" --model-revision "$REVISION" --backend "$BACKEND" --dry-run
PYTHONPATH=src python scripts/run_research_effort_03.py --phase smoke --out /tmp/re03-smoke --model "$MODEL" --model-revision "$REVISION" --backend "$BACKEND" --gpu-index 0
PYTHONPATH=src python scripts/run_research_effort_03.py --phase dev --out /tmp/re03-dev --model "$MODEL" --model-revision "$REVISION" --backend "$BACKEND" --gpu-index 0
```

Change --endpoint only to the actual local server's port at http://127.0.0.1:PORT/v1/chat/completions. Keep seed and caps fixed. Compare the dry-run and actual dev task-bank digests. Locally tested default bank digest: 239ef5b30880bc4011c0af2247202272a75d5cfeb2a15079650fbf08eaaba57d. The manifest also records Python version and source hashes; audit any digest mismatch. The script uses the standard library and RE02 module; pytest is needed for tests.

## Required report

Report completed vs planned roots, all five arm accuracies, initial-valid denominator, valid-to-invalid and invalid-to-valid transitions, semantic/parse/truncation breakdown (overlapping categories as documented in summary), same-budget disagreement, high-vs-low wins/losses and how often high actually used more tokens. Keep the full per-family counts and all failed cases. Offline stop-if-pass policy estimates reuse observed trajectories without feedback; report valid yield, total prompt+completion tokens, valid per million tokens and false accepts. They exclude CPU verifier costs and are not measured adaptive execution latency or a matched-total-cost comparison. No forced continuation after a valid answer is claimed at the model's internal latent state level. A valid negative finding counts as a success.

Gate: BLOCKED for empirical confirmation. Preflight on real independent development-root summaries is pending; there are no genuine measured outcomes yet. Same-family procedural instances are exploratory, same-root branches are paired, and the two same-budget rechecks are a variability diagnostic rather than a calibrated 95/95 sham floor. Before causal or cross-family claims, audit root independence, acquire fresh families, freeze a meaningful effect floor and sealed confirmation, and run the repository planner with --report --strict. Preserve any negative or partial result. No provider calls, real GPU execution or hidden-state tests were performed in preparing this runner.
