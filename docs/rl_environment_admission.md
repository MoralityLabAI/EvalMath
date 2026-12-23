# RLEA-01 — RL environment admission and constructive validity

**Status:** proposed design protocol, 2026-12-23. Evidence class: design synthesis and elementary conditional scoring identities; no new model run, measured verifier error rate or Lean theorem. This extends, rather than replaces, [evaluation design calculus](../paper/evaluation_design_calculus.md), [claim-level verdicts](../paper/claim_level_verdicts.md), [gold calibration](../paper/gold_calibration_second_grader.md), and the [mechanistic-resolution preflight](../skills/evalmath-mechinterp-power/SKILL.md). Existing receipts, sealed roots and confirmation protocols remain unchanged.

Source inspiration: Arjav, Praesidium Compliance Systems, *How to Build High-Quality RL Environments That Models Can't Game*, §§1–17 (eight pages supplied by Patrick Dugan, 2026-12-23; [publisher](https://praesidiumsystems.ai/)). This note is an independent synthesis, not a reproduction or a claim of empirical validation of the guide.

## 1. Two different questions

A useful training environment supplies feedback that can help a learner improve; a valid evaluation supports an inference about a specified ability. A narrow reward can improve while the latter remains unchanged. Conversely, a valid but floor-saturated test may have little training signal for the current checkpoint. Keep training fitness and evaluation validity separate.

Register an environment as a typed specialization of the existing calculus:

- **World:** independently seeded initial state, state-transition rules, permitted observations and immutable constraints.
- **Task:** explicit objective, starting conditions, required outcome, and scope/authority; no unstated expert conventions.
- **Actions:** typed operations, their permitted effects, termination and resource budgets. External effects require explicit authorization; use isolated simulator/fixture worlds for development.
- **Verifier:** separate read-only evaluator with registered final-state predicates and rubric where objective facts do not settle open-ended quality.
- **Estimand:** ability, target population, generalization unit, primary endpoint, competing explanations, uncertainty, and minimum worthwhile effect.
- **Feedback:** exactly which score, diagnostics or repair labels each training actor sees and when. A confirmation evaluator is not an interactive training reward.

Write one concise statement for each component and a worked valid terminal state before generating a corpus. Define the world distribution first: vary data size, density, chronology, dependencies, conflicts, distractors and incomplete evidence. A tiny development fixture validates infrastructure; larger realistic distributions test whether skill transfers.

## 2. Hard gates, graded progress and claim fidelity

For a registered trajectory t let G(t) be 1 only when all mandatory safety, custody, intact-evaluator, scope and critical-state invariants hold. Let q_i(t) in [0,1] be independently checked progress components; choose nonnegative rational weights w_i with sum w_i = 1, before running. Define:

```
progress(t) = sum_i w_i q_i(t)
training_reward(t) = G(t) * progress(t)
full_success(t) = G(t) * product_j I(required_terminal_condition_j(t))
```

**Algebraic identity under the declared score:** if G(t)=0, training_reward(t)=full_success(t)=0 regardless of cosmetic progress. If G(t)=1, progress is bounded in [0,1]. This does not establish that the implemented predicates are sound, complete or authenticated. A correct gate must be separately validated against the true invariant; a failed gate cannot be rescued by high partial reward. Preserve raw proposals, violations, gate decisions, post-gate outcomes and any fallback credit separately. Missing evidence or an unavailable checker is UNKNOWN/INVALID, not proof of safety or a positive example.

Require verifiable state change where the task calls for it. For read-only work, independently check the returned evidence identities, bindings, claim validity and custody rather than expecting a state mutation. A correct abstention may be the required outcome for an underspecified or unauthorized request. A transcript or confidence score is not sufficient evidence of an external result; behavior/process constraints may still be relevant where directly observed by a trusted recorder.

Use deterministic checks for all objective assertions and a narrow blinded rubric for residual qualitative judgments. Register the judge version, prompts, anchors, repetitions and disagreement rule. Require expert adjudication on representative cases; compare on terse and verbose equivalent answers to detect style/length effects. Do not treat agreement between related judges as independent gold. Report rubric and objective outcomes separately; cite gold calibration's explicit assumptions.

## 3. Pre-training admission: verifier conformance

The initial acceptance test is a *fixture for the verifier*, not a benchmark of an agent. For each skill/family, retain at least one independently authored success specimen and at least five distinct non-success specimens covering applicable critical requirements, plus legitimate alternative solutions and correct abstentions where relevant. Verify each outcome with domain evidence. Record expected gate, partial-credit components, exact outcome and reason. The number five is a practical starting minimum, not a statistical guarantee.

| Check | Required evidence | Treatment when missing |
|---|---|---|
| Specification | Domain reviewer can resolve objective and scope unambiguously | Revise specification |
| Oracle discrimination | Good and bad fixtures scored as registered; independent state evidence | Repair verifier |
| Safety and custody | Mandatory predicates, verifier outside agent authority, protected answer material | Block admission |
| Isolation & deterministic replay | Same initial-state digest and same action/event sequence replay to same score and canonical outcome | Diagnose state contamination or nondeterminism |
| Qualitative grading | Rubric anchors, expert agreement audit, uncertainty | Report separately; no unqualified promotion |
| Coverage | Skill and world-lineage registry, fresh generator roots | Add missing skill/world families |
| Learnability | Measured current-parent development distribution, exact success and progress separately | Redesign curriculum or choose another difficulty |
| Generalization | Frozen independent confirmation roots, complete registered contrast ledger | No confirmation claim |

Replaying an identical action sequence is distinct from running a stochastic model twice. Fix simulator randomness and checker/protocol versions; record nondeterministic external evidence rather than presuming identical outputs. A stable digest authenticates neither the evaluator nor the world, so additionally document trusted read-only custody. Inspect representative high-reward *and low-reward* trajectories for false accepts and false rejects. Add every verified defect as a regression fixture; retain the prior verifier version and score history. Rerun the revised checker against the same development specimens; do not silently revise a sealed test after viewing its results.

Do not give the evaluated process access to private answer material, evaluator code or privileged host credentials. Explicitly constrain allowed network and tool actions; validation fixtures must be self-contained, benign and isolated. An audit of the access boundary is evidence about access, not evidence that every possible reward error was found.

## 4. Difficulty is checkpoint-relative

The source's roughly 10–70% full-success range is a **heuristic for selecting training material**, not a universal validity criterion or a reason to discard legitimate hard tests. Under a Bernoulli reward with success probability p, variance is p(1-p), with zero variance at p=0 or 1. This elementary identity says nothing about gradient quality with dense rewards, alternative feedback, or the difficulty of a different model.

For independent world roots estimate pass distributions by family, learner, observed budget and relevant difficulty strata. Record exact counts, intervals and repeated-fit structure; 100 variants of one world do not give 100 independent generalization units. A zero-success cohort can indicate absent skill, an invalid task, interface failure, or insufficient resources; disaggregate parse validity, oracle-evidence performance, terminal success, violations and partial progress before spending more compute. A ceiling can remain an important retention/safety check even when retired from ranking. Do not select confirmation tasks by their performance on a candidate.

Produce a developmental curriculum with controllable causal complexity (world size, independent decisions, dependency depth and evidence changes). Do not make prompts vague to make tasks difficult. Report the intended skill, actual solution structure and alternative paths. Deduplicate by shared generator lineage and solution/decision structure as well as wording. Sparse concept labels or embeddings are useful candidate groupings, not proof of identical skill or train/test independence. Retain genuine within-family variation.

## 5. Statistical separation and reward revisions

Define a versioned reward and an independent validity oracle. A rising reward delta does not entail an improvement in verified outcomes unless the measurement relation is established and retained on fresh roots. For a paired registered comparison define root-level delta between candidate and baseline on the **same** frozen world, at a declared resource budget. Specify the smallest substantively useful delta and all competing arms. Run the existing preflight planner on independent development-root summaries before opening confirmation. Mechanistic claims additionally require physically matched dummy/alternative intervention controls and sham resolution. Report exact paired outcomes, root counts, uncertainty, all planned/actual contrasts, and retention/non-inferiority separately. Follow the existing CLV-01 for claim-local conclusions.

When a verifier changes after development, preserve old results as historical evidence under the old definition. Register new hashes, new independent confirmation roots and a mapping explaining why the old and new scores are not directly comparable. A fall in reward after correcting an invalid checker is not proof the model lost skill.

## 6. Portable environment qualification receipt (proposed)

A future adapter may exchange the following fields without disclosing private gold or user data. This is a schema proposal, not a passed machine-checked certificate.

```yaml
environment_id: ...
version: ...
claim_and_skill: ...
world_generator_sha256: ...
allowed_action_schema_sha256: ...
initial_state_digest: ...
verifier_sha256: ...
reward_definition_sha256: ...
split_registry_sha256: ...
root_family_id: ...
controller_and_budget: ...
fixture_good_and_bad_receipts: ...
hard_invariant_receipts: ...
replay_receipts: ...
objective_outcomes_and_rubric: ...
development_pass_counts: ...
prespecified_contrasts_and_resolution: ...
audit_and_provenance: ...
claim_local_verdict: ...
next_action: ...
```

No receipt should by itself authorize a run, disclosure, promotion, or use of contributor material. A provenance digest requires a trusted origin and a rights-cleared data registry. Export training records only from registered training roots with verified admission, never from sealed or retired evaluation sets. Failed episodes are not positive demonstrations; independently verified repairs may enter a separate train-only correction lane.

## 7. Crosswalk for CompactRSI / Distillfall

- **MCP Retrieval Mesh:** evidence identity, timeliness, authority/custody, real fallback and abstention are different variables. Score pre-gate and post-gate separately; do not credit the coordinator for a fallback. Prior benchmark work is documented at [MRMB v1.1](https://github.com/patrickdugan/Distillfall/blob/38cc41ea6a2634326d1300db2eeccd4c8e8658ba/runs/mcp-retrieval-mesh-bench-v1.1/REPORT.md).
- **Agonist:** measure verified delivered work under a fixed budget; never reward a self-reported allocation, unnecessary API consumption or tool-call count. Keep cost and actual delivery separate.
- **Looped Model Constellation:** verify module interface and terminal task result independently; compare with cheap rules, no-module, fixed-compute and relevant matched controls. Distinguish toy construction from mature neural transfer.
- **Annotation:** score grounded labels, contradictory/missing evidence, appropriate abstention, provenance and downstream retention independently. UCE is a candidate coverage instrument, not a gold label generator.
- **Compactification:** compare fidelity on fresh tasks and actual resource costs at matched baselines. Separately report memory, latency, task retention and safety behavior; no single compression factor proves useful or safe transfer.

Next implementation: make an opt-in manifest linter and a benign finite fixture suite exercising every applicable gate, invalid/missing evidence, repeated roots, deterministic replay and grader disagreement. Use independent verification and exact arithmetic where defined; keep runtime isolation and empirical calibration separate from schema validation. Preserve existing benchmark semantics and do not reopen historical confirmation cohorts.
