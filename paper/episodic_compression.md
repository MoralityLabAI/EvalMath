# EBM-04B: Bounded version logs and novelty saturation

Evidence: synthetic mechanism result and algebraic identity for lossless change-only compression. Neural transfer UNTESTED. Base commit ca0948e8467467900c0ecfb5875b55ce76ea53ba. Workload reuses EBM-03 development roots and twin branches with 16 distractor episodes in 1, 4, or 16 distinct namespaces. 64 root groups, 128 twin streams per novelty level and 5,760 policy snapshots (45 arms). No confirmation generated.

## Contracts and finite results

Five policies share total persistent record budgets 32, 64, 128: raw FIFO, latest per key, change-only FIFO, current-first eviction (discard oldest superseded version first, then oldest record), and current-first plus an explicitly preselected target first-round checkpoint. Checkpoint duplicates are charged; it uses 2k extra records. Checkpoint policy is privileged with advance knowledge of this historical readout. The checkpoint is consulted only for that specific cutoff. There is no periodic checkpoint sweep here; general historical access and adaptive selection remain open. Record counts exclude scratch computation and do not measure bytes. All queries use retained records, no original prompt; the oracle alone retains the stream. Final live-key accuracy covers every namespace, not just target. Time is increasing and values non-None.

An unbounded change-only log preserves all prefix states: by induction, removal of a write equal to the preceding value of the same key preserves every subsequent state until the next change, and original timestamps are kept. It need not preserve the event-occurrence history. Checked all prefixes of 384 streams. Raw totals 35,904 per novelty stratum; retained 26,664, 27,244, 31,768 respectively. Bounded change-only logs have no such guarantee. When all distinct keys encountered fit in a current-first store, no latest version is evicted: at an overflow, at least one superseded record exists. No-op suppression does not affect the latest value. This invariant assumes monotonically growing key universe (no deletes), chronological writes, and a fixed capacity at least the maximum distinct keys. For the anchored policy the remaining capacity is reduced by checkpoint storage.

At 64 slots and four namespaces, current-first full target continuation recovery is 128/128, historical 0/128; anchor full 64/128, historical 128/128. At 128 slots with four namespaces anchor recovers both 128/128. At sixteen fresh namespaces all 128-slot policies fail target full continuation recovery; anchor preserves historical 128/128 while live-key recovery across all scopes is 117/187. Latest and current-first retain 128/187 live keys. Average total live keys are 25, 55, 187 across novelty levels. The fixed namespace distribution is synthetic. Historical checkpoint protection can displace useful current information; no causal claim. No-op suppression and eviction are separate design choices.

## Replay

    PYTHONPATH=src python -m pytest -q tests/test_evaluation_episodic_compression.py
    PYTHONPATH=src python -m spiral_ln.evaluation_episodic_compression > /tmp/ebm04b.json
    diff /tmp/ebm04b.json output/evaluation_episodic_binding/ebm04b.json

Local focused CPU tests: 3 passed. Local harness copied root and oracle function definitions from pinned EBM-03 source; no full repo checkout or full CI. Receipt includes module hash and canonical raw row digest. All results are development-only. No Lean or global receipt registry change.

CLV-01 empirical lane: n_units=0, n_cases=0, pilot_observation absent, verdict/statistical_gate not evaluated, confirmation_authorized=false. No neural dose, effect floor, sham calibration, comparison family or power estimate. Next action: derive query-dependent checkpoint allocation and compare an information-minimal inverse-change archive, or collect independent model development observations for access-controlled causal protocol. Run preflight --report --strict before a confirmation plan. No model results or protected split access.
