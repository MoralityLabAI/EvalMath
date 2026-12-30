# RESEARCH-EFFORT-03 on the RTX 5080

**The higher cap recovered answers, and the panel had no correct low-cap answer that actually received additional generation tokens.** The same-seed continuation rose from 1/64 valid answers at 512 tokens to 14/64 at 1,024 tokens. Extra tokens were delivered on 54 tasks, yielding 13 recoveries and zero losses. The one correct low-cap continuation used 276 tokens at both caps. The deterioration hypothesis therefore remains unresolved at a delivered positive dose. Verification-gated high continuation produced the same 14 valid answers as forced high continuation and saved one call. Fresh high had the highest yield per token on this panel and solved fewer tasks in total.

## Development panel

All **64 tasks, 320 requests, and 320 responses** completed. The task-label oracles agreed on all 64 inputs, and the response verdicts agreed on all 320 candidates. The run used **60,472 prompt tokens and 207,848 completion tokens**, for **268,320 total**. All 320 responses contained a separate reasoning field. The development run retained 292 invalid candidates, including 245 cap truncations, 28 answer-schema failures, 18 envelope failures and one semantic error. There were no transport or metering failures. The overall peak was 80°C and 7,891 MiB used across 5,978 thermal readings. The client paused 84 times across both phases. [Development manifest](dev/manifest.json) · [Raw development trajectories](dev/journal.jsonl) · [Development token accounting](dev/metering.json) · [Full analysis and failure index](analysis.json)

The initial answer to `dev-affine-06` was correct and stayed correct in both low-cap rechecks, the high-cap recheck and the fresh high answer. The single well-formed, non-truncated semantic error was `dev-trace-02` in the high recheck, where the model undercounted `disagree_groups`. Its initial answer had already failed by truncation. The split-audit family produced no valid answers. Its 28 answer-schema failures concerned `overlap`. For example, the fresh high response to `dev-split-01` used the integer `0` where the task required a list of IDs. These failures were scored as generated.

### What the contrasts show

- **Higher cap, same seed and prompt.** High produced 21,769 extra completion tokens in aggregate. The 54 longer responses yielded 13 wrong-to-correct changes, and the 10 equal-length responses had identical validity. All 54 longer responses came from low-A continuations that hit their cap. The higher cap made room for completed answers on this panel. There was no opportunity to observe a loss on a correct low-A answer at a positive extra-token dose.
- **Same cap and prompt, different seed.** Low A and low B differed in validity on 2/64 tasks, in final text on 6/64 and in the reasoning text on 63/64. They differed in completion-token count on 13/64. Only one pair had two well-formed answers, and those answers agreed after normalization. The low rate of completed answers limits what the final-text comparisons reveal about revision variability.
- **Same high cap and seed, with or without the draft and recheck prompt.** High continuation solved five tasks that fresh high missed and lost none of fresh high's nine solves. The fifth-arm comparison bundles draft context with revision prompting. It identifies the joint treatment on these inputs. The experiment leaves their individual effects unresolved.
- **Stopping efficiency.** Gating high saved 471 tokens, or 0.43%, relative to forced high. Accuracy stayed at 14/64 and yield moved from 127.4 to 128.0 valid per million tokens. Only one initial answer passed, so the verifier rarely prevented a recheck. Fresh high yielded 130.6 valid per million with 9/64 valid. Gating low yielded 11.4 per million with the same single valid answer as the stop-after-initial policy, which yielded 23.2 per million. All five reconstructed policies had zero false accepts against the alternate oracle.

**Redesign the deterioration contrast first.** The 512/1,024 comparison mainly tested whether the model had enough generation budget to emit the answer. For a fresh study, give both conditions a fixed opportunity to emit the scored answer, then vary the computation available before that readout. Audit positive dose delivery among already-correct starting states on independent development tasks before committing confirmation compute. If retaining a chat experiment, pair fresh and recheck prompts over several registered seeds and include a same-draft control so the effects of sampling, draft context and revision instructions can be estimated separately.

### Accuracy and response failures

| Family | Cases | initial | continue_low_a | continue_low_b | continue_high | fresh_high |
| --- | --- | --- | --- | --- | --- | --- |
| All | 64 | 1 | 1 | 3 | 14 | 9 |
| affine | 16 | 1 | 1 | 3 | 12 | 9 |
| paired | 16 | 0 | 0 | 0 | 0 | 0 |
| split | 16 | 0 | 0 | 0 | 0 | 0 |
| trace | 16 | 0 | 0 | 0 | 2 | 0 |

The categories below give each invalid response one primary cause. Cap-truncated replies may also have invalid JSON. The cap-hit count also includes any fully valid reply that ended at the cap.

| Arm | Semantic error | Invalid JSON or envelope | Invalid answer schema | Invalid at cap | All cap hits |
| --- | --- | --- | --- | --- | --- |
| continue_high | 1 | 6 | 9 | 34 | 34 |
| continue_low_a | 0 | 6 | 3 | 54 | 54 |
| continue_low_b | 0 | 6 | 4 | 51 | 51 |
| fresh_high | 0 | 0 | 10 | 45 | 45 |
| initial | 0 | 0 | 2 | 61 | 61 |

### Paired transitions

Cells are correct→correct / correct→incorrect / incorrect→correct / incorrect→incorrect. Each column uses the same tasks across its arms.

| From → to | All | affine | paired | split | trace |
| --- | --- | --- | --- | --- | --- |
| initial → continue_low_a | 1/0/0/63 | 1/0/0/15 | 0/0/0/16 | 0/0/0/16 | 0/0/0/16 |
| initial → continue_low_b | 1/0/2/61 | 1/0/2/13 | 0/0/0/16 | 0/0/0/16 | 0/0/0/16 |
| initial → continue_high | 1/0/13/50 | 1/0/11/4 | 0/0/0/16 | 0/0/0/16 | 0/0/2/14 |
| initial → fresh_high | 1/0/8/55 | 1/0/8/7 | 0/0/0/16 | 0/0/0/16 | 0/0/0/16 |
| continue_low_a → continue_low_b | 1/0/2/61 | 1/0/2/13 | 0/0/0/16 | 0/0/0/16 | 0/0/0/16 |
| continue_low_a → continue_high | 1/0/13/50 | 1/0/11/4 | 0/0/0/16 | 0/0/0/16 | 0/0/2/14 |
| fresh_high → continue_high | 9/0/5/50 | 9/0/3/4 | 0/0/0/16 | 0/0/0/16 | 0/0/2/14 |

Among initially correct answers that became incorrect, cells are semantic / invalid JSON or envelope / invalid answer schema / invalid at cap. The fresh arm is a separate answer to the original prompt.

| Family | continue_low_a | continue_low_b | continue_high | fresh_high |
| --- | --- | --- | --- | --- |
| All | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| affine | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| paired | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| split | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |
| trace | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 | 0/0/0/0 |

### Delivered tokens and seed sensitivity

| Family | High used more / same / fewer tokens | Extra completion tokens | Low A / high cap hits | A/B text disagreement | A/B well-formed answers differed | A/B validity disagreement |
| --- | --- | --- | --- | --- | --- | --- |
| All | 54/10/0 | 21769 | 54/34 | 6 | 0/1 | 2 |
| affine | 15/1/0 | 4459 | 15/4 | 3 | 0/1 | 2 |
| paired | 16/0/0 | 8192 | 16/16 | 0 | 0/0 | 0 |
| split | 7/9/0 | 1437 | 7/1 | 3 | 0/0 | 0 |
| trace | 16/0/0 | 7681 | 16/13 | 0 | 0/0 | 0 |

### Reconstructed stopping policies

Each row totals the observed calls on the reconstructed path and checks the last answer. The estimates exclude verifier CPU cost and describe offline policy yield.

| Policy | Valid | Calls | Prompt tokens | Completion tokens | Total tokens | Valid per million | False accepts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stop_after_initial | 1 | 64 | 10652 | 32518 | 43170 | 23.2 | 0 |
| fresh_high | 9 | 64 | 10652 | 58274 | 68926 | 130.6 | 0 |
| forced_high | 14 | 128 | 23708 | 86146 | 109854 | 127.4 | 0 |
| stop_if_pass_else_high | 14 | 127 | 23513 | 85870 | 109383 | 128.0 | 0 |
| stop_if_pass_else_low | 1 | 127 | 23513 | 64101 | 87614 | 11.4 | 0 |

## Method and admission

The Windows host reported an RTX 5080 Laptop GPU with NVIDIA driver 577.05 and a 16,303 MiB framebuffer. At server admission the GPU was at 65°C, 23% utilization, and 4,626 MiB in use, leaving 11,677 MiB available. The driver listed an existing Python compute process under WDDM without per-process VRAM attribution. It was left running. The local server used one slot, a 4,096-token context, full CUDA layer offload, and no prompt caching or context shifting. The live watchdog sampled roughly twice per second and would terminate the server at 83°C, including during generation. A separate process paused the request client at 80°C to allow cooling while retaining any in-flight reply and keeping the watchdog active. The cooling pauses make wall times unsuitable for a policy latency comparison.

The run used the already cached Qwen3-4B chat checkpoint at revision `1cfa9a7208912126459214e8b04321603b3df60c`. The Windows and WSL caches inspected during admission yielded no suitable local 7–8B instruct checkpoint. This is a single-checkpoint run under the current request. The earlier Cloud handoff discussed two Bonsai checkpoints. The source model was converted from BF16 and locally quantized to Q4_K_M. The GGUF SHA-256 is `3c94a02384e1a1c783df7c7c228c3366eb52102550120264f14e0d488b14e530`. The server was llama.cpp build `12686` (`82dd97047`). The publisher template was pinned and passed explicitly. The server returned the reasoning channel separately and counted it against the generation cap. The runner passed only the verbatim final-content field of the initial response into each recheck. Requests used temperature 0.2, the registered seeds, and the 512 and 1,024 completion-token caps. [Model and server admission](admission.json) · [Pinned template](chat_template.jinja) · [Thermal journal](thermal.jsonl) · [Cooling journal](cooling.jsonl)

The runner and test sources match starting commit `75e56066f6507277ae0cfd3857b92eb148593005`. The later branch head `e98002c292cc89effeb7b8fd3e5563547bc8a8ce` supplied the historical bank receipts. Before inference the model-bound manifests froze both banks with seed `5080`, with development SHA-256 `239ef5b30880bc4011c0af2247202272a75d5cfeb2a15079650fbf08eaaba57d` and smoke SHA-256 `bc444187e2ebf3605cdc0fb904838a09e7cfc9891e0b9e355f11c50d5e805ee7`. Admission probes replayed a fixed seed at 16 tokens and reproduced the prefix at 32 tokens. Probe calls used a separate counting prompt. The per-phase metering checks reconciled prompt usage with the rendered prompt's tokenizer count and completion usage with backend generation timings. Server-wide counters agreed with the phase totals. Reported token cost includes prompt and completion tokens, including the separate generated reasoning channel. The runner used a dedicated loopback endpoint with one request at a time. The request audit confirmed it sent only the task instructions, task input and, for rechecks, the initial candidate. The verification and reference algorithms ran after all five requests for each task. They use separate algorithms with shared task specifications and normalization. [Admission probes](probes.json) · [Smoke plan](smoke-plan/manifest.json) · [Development plan](dev-plan/manifest.json)

### Public smoke

All eight tasks and 40 responses passed the technical audit. Both label algorithms agreed on all eight inputs and all 40 response verdicts. Metering reconciled **7,185 prompt tokens and 27,093 completion tokens**, for **34,278 total**. Valid deliverables by arm were 0/8 initial, 0/8 low A, 0/8 low B, 2/8 continuation high, and 2/8 fresh high. The initial arm hit its cap on all eight smoke tasks. Smoke served as the execution check. Its task outcomes were archived separately from the development results. [Smoke manifest](smoke/manifest.json) · [Raw smoke trajectories](smoke/journal.jsonl) · [Smoke token accounting](smoke/metering.json)

### Tests and replay

All 26 prepared RE01–03 tests passed with Windows localhost sockets enabled. The first sandboxed test run passed 25 and encountered WinError 10013 on the HTTP adapter. A repository receipt check verified 39 of 40 on Windows. The remaining CV02 verifier imports the Unix-only `resource` module and regenerated identically in Ubuntu WSL. The two pre-inference setup failures sent zero model requests. [Test status](tests.json) · [Setup attempts](setup-attempts.json)

Run `python output/evaluation_research_effort/re03/rtx5080/verify_re03_local.py` from the repository to regenerate the review in memory, check the archived bank commitments and validate both source and artifact digests. This replay uses no model weights. For a fresh GPU run use the archived `run_re03_local.py` as the operator wrapper around `scripts/run_research_effort_03.py`. Supply `--checkpoint`, `--model`, `--server`, `--revision`, `--repo` and a fresh `--out` directory. On a fresh copy of the same checkpoint, save `admission.json`'s `checkpoint_source_files` object as `_download_hashes.json` beside the source weights so the wrapper can verify them. Run the pacing helper as `python pace_re03_local.py <out>` in a separate Windows process if the temperature approaches 80°C. The helper used psutil 7.2.2. [Reproducibility receipt](receipt.json)

## Confirmation and next experiment

**Verdict `AUDIT_PROVENANCE`. Statistical gate `BLOCKED`.** The observed rows cover four shared procedural task families. Every task shares its input across five arms, and the three rechecks share the same initial draft. The three registered comparisons concern the cap intervention, same-budget sampling sensitivity, and the combined draft and recheck prompt. Initial-to-arm transitions describe paired changes after the initial response. There are zero provenance-audited independent research-task source worlds. The physical cap intervention allowed 512 additional generation tokens. The realized delivery is reported above. There is no registered scientific or measurement floor, no independent 95/95 matched-sham calibration, and no sealed fresh readout. The strict reporting planner rejected the unset effect floor. An independent-root effect or power estimate remains unavailable. The two low-cap seeds estimate within-task variability. A 95/95 sham bound based on a sample maximum would require at least 59 independent sham worlds. [Preflight input](preflight-input.json) · [Preflight decision](preflight.json)

For the next experiment, use one frozen weight-tied recurrent checkpoint with an exposed state and fixed readout. Encode each input once, verify state identity at depth 2, then save the actual recurrent states after 2, 4, and 8 steps. Keep the input tokens, positional treatment, readout head and answer decoding fixed. No additional text enters the recurrence. Test repeatability at the same depth. For the matched sham, execute the additional loop calls but discard their state updates before the depth-2 state is read out. Meter loop operations and readout and verification costs separately.

Register the paired valid-deliverable change from depth 2 to depth 8 as the primary endpoint, with correct-to-incorrect transitions as a safety endpoint. A verification-gated policy would read out at depth 2 and proceed to 4 and 8 only when its candidate fails verification. Compare its yield and measured compute with fixed-depth policies, including a cost-matched comparison, and record false accepts. Acquire fresh independent source worlds, define the minimum practically meaningful benefit and tolerated loss, calibrate matched shams on development data, and use the strict planner before opening a sealed confirmation readout. Binding the intervention to recurrent updates gives BPD and RLT a fixed-input depth contrast and an explicit stopping signal to test.
