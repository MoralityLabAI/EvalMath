# RESEARCH-EFFORT-03 results

## Admission and execution

The prepared RE01–03 suite passed all **26 tests** at `75e56066f6507277ae0cfd3857b92eb148593005`. The two public fixture oracles agreed on the expected answer for each of the 72 frozen inputs. This checks the finite labels. Agreement on generated responses remains unmeasured.

The attached Cloud workspace exposed no NVIDIA PCI device, NVIDIA device node, driver telemetry, or `nvidia-smi`. GPU utilization, temperature, free VRAM, and GPU workloads on the local RTX 5080 were unavailable. The workspace had no local GGUF or safetensors checkpoint in the inspected model locations and no available inference backend. Admission stopped before starting a server or sending a model request. No raw trajectories, token-usage rows, or partial inference failures exist for this attempt.

The requested follow-up uses two locally available Bonsai 2 4B checkpoints on the RTX 5080. Their exact identities and revisions await local admission. Run each on the same frozen panel and report checkpoint-specific outcomes. The repeated panel adds a model comparison on the same inputs.

| Phase | Planned inputs per checkpoint | Planned requests per checkpoint | Completed inputs | Model responses |
| --- | ---: | ---: | ---: | ---: |
| Public smoke | 8 | 40 | 0 | 0 |
| Generated development | 64 | 320 | 0 | 0 |

The archived [smoke manifest](smoke/manifest.json) and [development manifest](dev/manifest.json) freeze the inputs, prompts, seed `5080`, and caps `512` and `1024`. Model and backend fields are admission placeholders. The development bank reproduced the registered SHA-256 `239ef5b30880bc4011c0af2247202272a75d5cfeb2a15079650fbf08eaaba57d`. All 72 inputs are distinct by exact serialized family/input pair. The 64 development cases contain 16 each from paired sign tests, affine collisions, finite traces, and split audits.

On the local host, pin each checkpoint file digest and publisher revision, quantization, tokenizer and chat template, server build, context length, and decoding settings. Confirm seed handling and tokenizer-based prompt and completion usage before smoke. Use a dedicated loopback endpoint, sequential requests, and live monitoring that stops in-flight work at 83°C. The runner's `--gpu-index` guard checks temperature before requests. Compare the real manifests to the archived task-bank hashes before proceeding. Save each model and phase in a fresh output directory and preserve partial logs if interrupted.

## Claim-level status

| Claim | Evidence | Status |
| --- | --- | --- |
| The frozen bank reproduces and the two label algorithms agree on it | Finite fixture audit and source hashes | Verified for all 72 inputs |
| The runner preserves one shared draft, omits evaluator feedback and tools from requests, and rejects invalid token usage | Source inspection and prepared regression tests with mock replies | Checked in tests. Live request isolation and metering await smoke |
| Additional computation damages correct answers | Paired outcomes at measured doses | Untested |
| Verification-gated stopping improves valid yield per metered token | Reconstructed policy outcomes and token totals | Untested |
| Native recurrence improves depth allocation | Controlled internal-depth comparison | Untested |

All five arm accuracies, paired transition matrices, deterioration counts, same-budget disagreement, and token yields are unmeasured overall and in each family. The results table uses completion counts for admission status. It carries no accuracy estimates.

The registered comparisons have distinct interpretations. `continue_high` versus `continue_low_a` keeps the visible draft, recheck instruction, and requested seed the same while changing the cap. Report high-cap wins, losses, finish reasons, and how often completion tokens actually increase. A comparison restricted to cases where more tokens were generated is descriptive because membership depends on the observed completions. `continue_low_a` versus `continue_low_b` measures seed sensitivity under the same recheck and cap. `continue_high` versus `fresh_high` uses the same cap and requested seed and compares the combined effect of supplying the draft and asking for revision. The initial answer has its own seed and lower cap, so its transitions describe what happens after branching from that answer.

For each family and checkpoint, the requested paired matrix crosses initial validity with validity at each arm. The runner's parse and length flags can overlap. Its envelope-valid, non-length category also includes malformed answer objects. A review of the raw candidates must identify schema and type failures before inferring any semantic deterioration. The five offline policies count prompt plus completion tokens on their observed paths and report last-answer validity and false accepts. These estimates exclude CPU verification cost and use the observed offline paths. The gated-versus-forced high continuation contrast tests the same high branch when both policies continue. The stop-after-initial baseline shows the cost of attempting repairs on failures.

There is no directional finding to preserve yet. If the cap rarely changes generated length, redesign the depth-delivery contrast before scaling it. If seed-driven disagreement is comparable to revision-driven changes, add matched fresh and revision arms over multiple paired seeds with the same cap. If gating shows no efficiency gain despite a delivered continuation dose, audit verifier error and recovery yield against the stop-after-initial and forced-continuation baselines before changing the policy. Preserve the frozen panel and its first completed results in every case.

## Empirical confirmation gate

**Verdict `AUDIT_PROVENANCE`.** Next action is to admit the local run for exploratory evidence and assemble independently sourced development worlds for confirmation planning. Pilot observation is unavailable. The statistical gate is **BLOCKED** and confirmation is unauthorized. These are handoff fields. The repository preflight invoked with `--report --strict` rejected an empty pilot with `ValueError: pilot worlds required`, so it produced no report or power estimate.

The independent unit for confirmation is a provenance-audited research-task source world. There are zero verified independent development units and zero measured cases. Each arm reuses its task input, the two checkpoints reuse the same panel, and all procedural cases draw on four shared family specifications. The cap dose is permission to generate up to 512 more completion tokens, with realized delivery still unknown. The three diagnostic comparisons above are planned and zero were measured. The scientific and measurement floors remain unset, the matched 95/95 sham bound is absent, and no fresh sealed confirmation readout exists. Calibrating the 95/95 tolerance bound by the sample maximum requires at least 59 independent sham worlds. The public fixture and bank are already exposed and remain exploratory.

## Proposed native recurrent-state experiment

Use a single frozen weight-tied recurrent checkpoint with an exposed recurrent state and a fixed readout. Encode each fixed input once. Save the state after two loop steps and branch from that exact state at depths 2, 4, and 8, holding the tokens, template, readout, and deterministic decoder fixed. Apply the readout to each saved state with the same answer-token cap. No textual recheck or new autoregressive tokens enter the recurrence between depths. Check early-state identity across branches and log actual loop calls, cost, and latency.

Use a same-depth replay to check repeatability, and a matched compute sham that executes the extra loop calls but discards their state updates before applying the readout. The primary contrast is paired change in verified deliverable rate at depth 8 versus depth 2, with correct-to-incorrect transitions a prespecified safety outcome. Compare a verification-gated policy against fixed depths on the valid-yield versus measured-compute curve, including verifier and readout costs. Record the proposed effect floor and control family before opening a fresh confirmation readout, then plan resolution from independent development roots and shams. This setup gives BPD and RLT a fixed-state depth intervention and a stopping signal to test prospectively.

[Source-hashed admission receipt](receipt.json)
