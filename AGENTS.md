# Instructions for agents working in EvalMath

Before proposing, training, scoring or interpreting a small or repeated evaluation, read [`skills/evalmath-mechinterp-power/SKILL.md`](skills/evalmath-mechinterp-power/SKILL.md) and run its preflight planner on independent development-root summaries. In particular, AF/PEF/SMC/LS-SAE/BPD/Hypergames evaluations with 64 individual outcomes require root-level accounting, a meaningful causal variation threshold, sham calibration and a sealed confirmation set.

For existing proofs and evidence labeling, follow `CLAUDE.md` and `REVIEW.md`. Preserve exact-rational receipt provenance, distinguish synthetic mechanisms from neural causality and avoid opening protected splits. Use `spiral_ln.evaluation_finite_sample` for paired and clustered inference after a protocol is frozen.

For mixed research outcomes, issue claim-local verdicts using [CLV-01](paper/claim_level_verdicts.md). Preserve checked finite constructions and engineering replays separately from empirical preflight decisions. Never let a constructive witness authorize a statistical or neural mechanism claim.

For paired-judgment qualification and measurement invariance (West Judgment Pilot, AgonistBench, AnnotationBench), use the opt-in [WJA-01](paper/west_judgment_admission.md) gate (`spiral_ln.evaluation_west_judgment` and `spiral_ln.evaluation_west_judgment_adapter`), extending [RLEA-01](docs/rl_environment_admission.md) and CLV-01: keep objective truth separate from human preference, treat human disagreement as uncertainty rather than adjudicated gold, and require both correctness and consistency gates plus manifest lint passage before exporting training examples. Cross-reference PR #148 phase separation without modifying its semantics or reopening historical cohorts.

For new research handoffs, use the preflight CLI `--report` view. Report the specific `verdict`, `next_action`, `pilot_observation`, all blockers, and separate `statistical_gate`. The legacy v1 `decision` is machine compatibility only; never use its generic blocked label as the headline or project conclusion. Preserve historic receipts unchanged.
