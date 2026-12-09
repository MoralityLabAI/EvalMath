# EBM-03: Episodic Storyworld development benchmark

Evidence: synthetic construction and exact engineering replay. Neural transfer UNTESTED.

Each of 64 deterministic development groups contains two ownership permutations differing by a transposition of the owners of two colocated keys. Four branches start independently from the original history: immediate recall, move one of the colocated keys to a different existing room, move a third key to another room, move the first key and restore it. Each branch is rendered twice, with forward or reversed statement order and explicit timestamps. Query asks for all people in a fixed sorted order. Higher time wins. No sentinel is used. The targeted branch separates twins, while the original, third-key and restore branches agree between twins. A last-appearance dict oracle and an independent regex/timestamp-max parser agree on 1024 prompts and 5632 answer positions. The generator asserts distinct prompt strings and case IDs. All three focused local tests passed. No model run.

## Reproduction

From repository root:

    PYTHONPATH=src python -m pytest -q tests/test_evaluation_episodic_storyworld.py
    PYTHONPATH=src python -m spiral_ln.evaluation_episodic_storyworld /tmp/ebm03
    diff /tmp/ebm03/ebm03.json output/evaluation_episodic_binding/ebm03.json

The generator emits development_prompts.json, development_gold.json and a source-hashed receipt. Prompt rows include root and ID; gold contains branch, side, variant and the answer. Gold separation is a convenience, not confidentiality: the generator, seed, IDs and ordering are public. Give the model only prompt strings in shuffled order and keep roots/answers in evaluator metadata. All groups are development-only. No confirmation data is generated, opened or committed. A separate privately seeded generator and semantic/isomorphism overlap audit are required before claiming root-disjoint confirmation. There are only four size strata and a single controlled grammar, so generalization to open-ended episodic narratives is untested. The fixed sorted query and full-history prompt support recomputation; these are behavioral controls, not a causal readout.

## Proposed scoring and gates (not a frozen neural protocol)

Score exact JSON array, per-position accuracy, full 4-branch signature, twin target discrimination conditional on correct immediate recall, unchanged-position specificity, and chronological-order invariance. Record invalid outputs explicitly. Group all 16 rows by world root; report group-mean contrasts and uncertainty separately from row counts. Never treat variants or twin pairs as independent empirical samples. For a causal test, require a donor-state transplant at a preregistered read position/dose, matched same-root sham and context-recomputation control. Collect independent development data, declare effect floor and comparison family, calibrate shams, then run EvalMath preflight --report --strict. No model or sham data exists. Empirical n_units=0, n_cases=0, pilot_observation absent, verdict not evaluated, statistical_gate not evaluated, confirmation_authorized=false. Next action: collect development baseline and redesign access-controlled prompt/harness before attempting causal transport. Exact construction and engineering replay remain separate per CLV-01.

Global receipt registry, full-suite testing, answer-label balance audit and Lean formalization remain outstanding.
