# ProofCompactBench v1 — certificate-graded proof compaction

Status: exact synthetic development gym; native cost lane requires a successful trusted Lean receipt. CPU only. No model evaluation or corpus admission yet.

Companion research: [Compactification-Theory PR #324](https://github.com/MoralityLabAI/Compactification-Theory/pull/324), [MathCan PR #300](https://github.com/patrickdugan/MathCan/pull/300), [DataGoblin PR #125](https://github.com/MoralityLabAI/DataGoblin/pull/125). This gym is separate from RHProofDistillation, which scores Lean reconstruction.

## Exact families

| Family | Submission | Validity | Optimization |
|---|---|---|---|
| factoring | helpers | admissible capture, helper and parent-size cap | total modeled closure cost |
| scheduling | order | topological order, all nodes once | peak live weight |
| retention | keep | inclusive interval capacities | minimum extra reloads |
| uniform | basis | independent rows with identical common kernel | rank |
| continuation | classes | observation/successor congruence | minimum classes |
| repair | order | corrected legal schedule | peak live weight |

Synthetic cost models are defined in each packet. They are not measured Lean costs. The gold oracle uses subset DP versus exhaustive topological orders; interval greedy versus exhaustive subsets; factoring subsets versus an independent parent-budget DP; rank-nullity versus state enumeration; and explicit-state partition refinement versus invariant row-space closure. Alternative valid optima receive full credit. Invalid or missing answers score zero; feasible suboptimal answers receive 0.5+0.5*(optimum+1)/(cost+1). Report validity, exact optimum rate, mean score and per-family results separately.

96 public roots grouped into train (64 roots/384 tasks), calibration (16/96), development test (16/96). All 576 public prompts are unique. Test roots use larger structural dimensions. The public generator/gold are visible; this is not a sealed benchmark. An extra 32 stress roots passed all 192 tasks. A separate operator-held seed and private root generation provide fresh instances, but 32-bit seeds and shared generator families do not establish contamination resistance. Check private prompt collisions and keep gold outside the model's context. Hold out new structural families for scientific generalization. No real GRH proofs are included in training examples.

## Commands (Node >= 20; no dependencies)

    cd gyms/ProofCompactBench
    node bench.mjs self-test
    node bench.mjs build-public /new/pcb-public
    node bench.mjs build-private /new/pcb-private OPERATOR_SEED 64
    node bench.mjs grade /path/dev_test.gold.jsonl /path/predictions.jsonl /new/score.json
    node bench.mjs export-train /path/train.gold.jsonl /new/train-candidates.jsonl

Give only the corresponding public JSONL packets to the model. Predictions are JSONL objects with exactly id and answer; the answer is the typed certificate described in the packet. Unknown/duplicate IDs fail closed. Public and gold artifacts are separate and hash-pinned in the build manifest. Export refuses calibration/test/private roots. DataGoblin candidates must undergo its own tokenizer, collator, deduplication and mixture admission; admitted_tokens=0.

## Native proof-cost lane

Native validation stays in Compactification-Theory's pinned Lean 4.35.0 workflow. Its matched inline/factored fixtures use identical statements, exact baseline axiom set, independent module replay, 3 compile trials, local reachable closure object count, parent count, .olean size and RSS/time. The source transformation is a trusted restricted action menu, not arbitrary model-submitted Lean. Import only an operator-trusted successful CI artifact with externally recorded SHA-256; do not let a model supply its own receipt/hash. The menu grader checks receipt shape, pair identities, replay, equal allowed axiom sets, and metric accounting. It does not rerun the kernel or attest artifact provenance by itself.

    node native.mjs self-test
    node native.mjs packets /path/native-factoring.json TRUSTED_SHA256 > native.public.jsonl
    node native.mjs grade /path/native-factoring.json TRUSTED_SHA256 predictions.jsonl

The six native tasks choose inline or factored to minimize total local closure objects. Smaller parent size alone cannot win. Compile wall time, peak process RSS and file bytes are separate measured secondary outcomes, not rewarded noisy single-trial estimates. Both actions must already pass validation to admit a fixture; incomplete/failed receipts fail closed. No claims about real GRH proof equivalence, verifier savings, or trained model performance. Native receipt tests use mock data only; the actual Compactification-Theory native run must be green before admitting cost labels.

For Aleph post-training: compare fixed recurrent depth, learned stopping, matched visits, and exact solver baselines on fresh roots. Meter valid/optimal answers, recurrent visits, and verifier cost separately. Train on permitted verified certificates only. A native proof-writing task (rather than restricted choice) requires sandboxed Lean execution, exact challenge comparison and axiom audit, separate authorization, and fresh holdouts.

## Evidence

The core self-test executed in the session JS engine: 576/576 public reference certificates, 192/192 additional stress certificates; 9 rejection/relabel/missing-answer controls. Native menu receipt validator passed 8 synthetic controls, including a smaller parent with larger closure. Hosted CI separately replays actual CLI operations. See receipt.json.

## Fable API decision-trace lane (v2)

This is the explanation-required teacher path. The legacy bench.mjs certificate-only interface remains for regression compatibility. The trace grader requires six distinct explanatory sections with at least 270 words combined (target 450–850), a final typed certificate, exact task-specific evidence, a distinct alternative certificate and its checked feasibility/cost, an optimality claim and confidence. Explanations should be reader-facing mathematical research records: decisions, derivation, alternatives, reproducible checks, limitations and falsifiable next experiments. No private thinking transcripts are collected. Numerical evidence and the alternative are independently recomputed; prose completeness is checked mechanically but mathematical truth and usefulness of prose require independent review. Padding cannot establish proof quality. Only optimal, fully accepted train-root records can be exported as candidates. Never supervise unreviewed prose as truth.

Run from the EvalMath root:

    cd gyms/ProofCompactBench
    node trace.mjs self-test
    node fable.mjs self-test
    node bench.mjs build-public ./dataset
    node trace.mjs packets ./dataset/train.gold.jsonl ./train.trace.public.jsonl
    node fable.mjs preview ./train.trace.public.jsonl ./preview --limit 24 --effort high --max-tokens 12000

Preview is offline and costs zero. It writes exactly the public request payloads, for inspection before a paid run. For the actual Anthropic API, set ANTHROPIC_API_KEY through your shell or secret manager; never store it in Git or the output files. The runner defaults to claude-fable-5-2 and supports claude-fable-5-1 as an explicit alternative. Uses Anthropic Messages SSE, API version 2026-10-21, adaptive effort, no sampling overrides or tools. Check account model access and pricing before running. Model information: https://platform.claude.com/docs/en/models/fable-5-2/overview . Pricing assumptions as of 2026-11-29: Fable 5.2 $8/$40 per million input/output tokens; 5.1 $10/$50. Adaptive thinking can consume the output cap; only final visible text is retained. Review provider retention and terms, especially permission for downstream model training, before using any outputs in DataGoblin.

    node fable.mjs plan ./train.trace.public.jsonl ./plan --limit 24 --effort high --max-tokens 12000
    node fable.mjs run ./train.trace.public.jsonl ./fable-run --model claude-fable-5-2 --effort high --limit 24 --max-tokens 12000 --max-usd 15 --execute

Plan uses the provider token-count endpoint, no generation. Run requires explicit --execute and a local dollar ceiling. Before each generation, count input, reserve estimated input + margin and maximum output cost, and durably log the reservation. The local estimate is not a hard provider billing guarantee; set your account/workspace spending cap separately. Sequential calls, no automatic retries, no unbounded continuation. Ambiguous API failure stops the run and retains its full reservation; malformed or truncated output is logged separately and receives no trace credit. New output directories are required; use --offset for additional batches and reconcile previous IDs before resuming. Each batch writes a manifest, ledger, final visible responses, parsed predictions and summary. Keep all run artifacts outside public Git. Use --effort xhigh or max only as a deliberate comparison with budget. The API path is for the six exact synthetic task families; arbitrary native Lean rewrites and native receipt choice are separate lanes, not sent to Fable by this runner.

For partial batches, grade against the full train set (unattempted tasks count as missing), or a locally selected matching gold slice. No gold goes to the API.

    node trace.mjs grade ./dataset/train.gold.jsonl ./fable-run/predictions.jsonl ./trace-score.json
    node trace.mjs export-fable ./dataset/train.gold.jsonl ./train.trace.public.jsonl ./fable-run ./teacher-candidates.jsonl

The export contains only optimal accepted train certificates, structured facts, alternatives and unreviewed attributed teacher explanations. The export-fable command verifies the packet file hash, exact gold-derived prompt, response ID, request reservation, visible-text hash and parsed prediction against the local API ledger, then attaches teacher/model/effort/usage provenance to each row. This is consistency evidence, not a provider-signed receipt. The generic export-train remains for non-Fable inputs. Retain native and finite evidence boundaries. Before admitting text into Aleph, check provider rights, manually or independently review prose, retain model provenance and API usage from the ledger, deduplicate, tokenize and admit against the existing mixture. Zero tokens are admitted by the gym. A Fable run is not itself an independent verifier.

### Sanitized-feedback repair & 2026-11-29 pilot receipt

`fable_repair.mjs` runs a separately budgeted repair round (`preview|plan|run|self-test`) on non-accepted tasks using sanitized verifier feedback only (never exposing gold answers, optimum values, or numeric scores). See [FABLE_PILOT_REPORT_20261129.md](FABLE_PILOT_REPORT_20261129.md) and [CAMPAIGN_RECEIPT_20261129.json](CAMPAIGN_RECEIPT_20261129.json) for the completed 24-task initial + 6-task repair `claude-fable-5-2` pilot (`24/24` optimal certificates, `18/24` initial / `22/24` post-repair acceptance, `$3.51` total spend, `training_ready=false`, `admitted_tokens=0`).
