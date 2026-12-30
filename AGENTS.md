# Instructions for agents working in EvalMath

Before proposing, training, scoring or interpreting a small or repeated evaluation, read [`skills/evalmath-mechinterp-power/SKILL.md`](skills/evalmath-mechinterp-power/SKILL.md) and run its preflight planner on independent development-root summaries. In particular, AF/PEF/SMC/LS-SAE/BPD/Hypergames evaluations with 64 individual outcomes require root-level accounting, a meaningful causal variation threshold, sham calibration and a sealed confirmation set.

For existing proofs and evidence labeling, follow `CLAUDE.md` and `REVIEW.md`. Preserve exact-rational receipt provenance, distinguish synthetic mechanisms from neural causality and avoid opening protected splits. Use `spiral_ln.evaluation_finite_sample` for paired binary and clustered FSI-01 inference, and `skills/evalmath-mechinterp-power/scripts/confirm.py` for preregistered, zero-refit post-run confirmation cohorts (with matched-sham diagnostics kept separate from unrelated paired contrasts). Reserve `preflight.py` strictly for pre-run development planning.

For mixed research outcomes, issue claim-local verdicts using [CLV-01](paper/claim_level_verdicts.md). Preserve checked finite constructions and engineering replays separately from empirical preflight decisions. Never let a constructive witness authorize a statistical or neural mechanism claim.

For new research handoffs, use the preflight CLI `--report` view. Report the specific `verdict`, `next_action`, `pilot_observation`, all blockers, and separate `statistical_gate`. The legacy v1 `decision` is machine compatibility only; never use its generic blocked label as the headline or project conclusion. Preserve historic receipts unchanged.
