# MANDREL-01: typed memory graph retrieval pilot

Development-only synthetic pilot, inspired by RidgetopAi/mandrel-oss Treewalker (MIT). No Mandrel server is contacted and no native PocketGoblin checkpoint is claimed by this bundle. No Codex logs are published. The public synthetic graph law has four labeled scenario strata and independent root seeds; they share templates, so do not treat them as independent real project families. The source uses lexical cosine (not production embeddings), session expansion, graph traversal, hard supersession and an independently supplied receipt-ID allowlist. The allowlist in the toy assumes no receipt ID replay; real import MUST bind receipts to content, project, and node identity. Supersession must be externally authorized. Never use this toy view directly on untrusted production memory.

## Run

    node gyms/mandrel01/run.mjs /tmp/mandrel01.json
    python skills/evalmath-mechinterp-power/scripts/preflight.py --pilot /tmp/mandrel01.json.pilot.json --strict

The runner writes all paired development rows, training loss curve, weights, and preflight input. The preflight deliberately has heldout_sealed=false; exit 2 is a valid diagnostic, not an assertion of success. Rotated hidden state is an active norm-preserving perturbation, not an established causal-null sham. The experiment makes no claim about a neural mechanism. A future prospective experiment needs external heldout custody, independent project families and model seeds, a trained reset-state comparator, matched resource ceilings, and independently justified sham calibration.

A/B/C/D/E are lexical cosine, same-budget session expansion, typed traversal, traversal plus hard supersession demotion, and traversal plus receipt priority. The first evidence in the packed list is the deterministic answer readout, distinct from gold inclusion/packet recall. All arms have the same maximum 66 rendered whitespace tokens, not a matched exact tokenizer count or matched local search compute. Actual token use and inspected graph edges are recorded. R1/R5 use one or up to five decisions with a shared 200-parameter tanh policy; teacher-forced BPTT supervises the exact synthetic route and terminal stop. Reset and rotated state are inference ablations; untrained uses identical initialization. The model uses public lexical, relation, time, kind, stale and receipt features, not gold IDs. One model seed; 128 train and 64 dev roots; twelve fixed epochs. No external model API, weights or GPU.

## Initial measurement (V8 execution of exact gym source)

| arm | first evidence correct /64 | gold in packet /64 | poison selected /64 |
|---|---:|---:|---:|
| A | 0 | 0 | 37 |
| B | 3 | 17 | 11 |
| C | 0 | 0 | 22 |
| D | 0 | 0 | 64 |
| E | 0 | 64 | 0 |
| R1 | 0 | 0 | 0 |
| R5 | 39 | 39 | 0 |
| reset | 39 | 39 | 0 |
| rotate | 39 | 39 | 0 |
| untrained | 0 | 0 | 16 |

Training mean path cross entropy 0.873281 to 0.064089. R5/reset/rotate have identical root-wise binary answers; their per-root contrast is zero. R5 beats the deliberately simple first-evidence readout of E but E has perfect gold inclusion; no evidence of recurrent hidden-state benefit or superiority to a stronger verified deterministic ranking. No promotion. Graph retrieval can be useful as a deterministic baseline. The synthetic poison cues and templates are simplified. Do not generalize these numbers.

## Cross-repo transfer

`export_worlds.mjs train|dev OUTPUT.jsonl` emits explicit root/split tags and route labels for the native MCP-02 training adapter in HybridTRMLDT. Train uses only train; dev gold is read by the scorer alone. A prospective confirm partition must be separately held by an operator. For real Codex logs, strip credentials/PII/private text, group by repository + ancestry + task thread and keep all revisions of a root together. Export only local authorized data. Compare native looped/TRM/HRM with dense, BM25, deterministic verified traversal, same-budget packet packing and independent receipt checks. Do not change code-router checkpoint or existing PocketGoblin promotion gates on the strength of this pilot.
