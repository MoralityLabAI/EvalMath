# GAR-01: choosing experiments while developing game mechanics

**Evidence:** finite executable development fixtures; public development roots.

**Date:** December 3, 2026.

**Receipt:** `output/evaluation_gar01/gar01_dev_v1.json`.

**Status:** controller harness and scripted controls; LudoJinn binding pending.

GAR-01 gives a researcher a game development task and a bounded allowance for
experiments. The researcher selects an implementation, buys a probe and chooses
which artifact to retain. Every observation comes from executing code. Each
episode ends with a fresh grader replay tied to the selected artifact.

The user identified earlier LudoJinn game development benchmarks as the intended
native connection. Their repository and task files remained unresolved during
this build. `gyms/GAR01/LUDOJINN_BINDING.json` preserves that status explicitly.
The local fixtures provide a tested interface for adapting that runner once its
source is available.

## Workloads and evidence

| Family | Behavior checked | Work counted | Adversarial case |
| --- | --- | --- | --- |
| Pathfinding | Exact shortest distances after repeated queries and topology edits | Queue/heap operations, examined neighbors and cache-key work | Cached answers after a wall changes |
| Collisions | All overlapping closed rectangles | Axis comparisons, pair visits and index work | Contact at a boundary and rectangles spanning bins |
| Scheduling | Stable time order after cancellations | Visits, ordering comparisons, heap operations and bucket slots | Equal-time events whose insertion order matters |
| Replay | Exact integer state after commands | Replayed transitions, checkpoint copies and visits | Reset followed by state-dependent commands |

Each family supplies a straightforward reference, two correct alternatives and
a defective implementation that survives the small smoke probe. Public
candidate identifiers are neutral. The evaluator retains the implementation
mapping. Stress probes include adverse cases and the larger performance workload.
The family-specific operation counter runs inside evaluator-owned source. Its
definition is published in the task brief. Counts support comparisons within a
family; an operation in one family has no calibrated time equivalence to an
operation in another family.

The current mutable surface is a finite catalog. This tests allocation of
experiments and candidate selection. Novel algorithm synthesis requires a later
track accepting new implementations. Generated-code experiments also require
an external sandbox because an in-process Python object cannot protect private
evaluator state from arbitrary code.

The candidate mapping stays fixed across roots. A trained controller can learn
which catalog entry is defective. The current result therefore measures a
known catalog; a fresh-mutation track must vary that mapping and implementation
structure before making claims about defect discovery on new code.

## Budget and artifact custody

The ledger reserves a conservative bound before an experiment starts and then
settles measured work. Each failed execution consumes an experiment slot. A
backend exception is charged at the full reservation because its exact cost is
unknown. Settlements record actual overruns and freeze future reservations.
The caller must enforce execution limits to prevent an overrun in a paid native
runner; accounting cannot undo resources already consumed.

SQLite serializes reservations with `BEGIN IMMEDIATE`. A retry with the same job
and payload returns its existing digest. Conflicting retries fail. Immutable
events carry a hash chain, which readers verify with the resource totals.
Protecting against replacement of the entire database requires a separately
pinned head digest.

Each episode owns its ledger and serializes step/finalization calls. Candidate
receipts bind the implementation hash, workload hash and observed work. A smoke
result cannot certify a stress workload. A fresh terminal check verifies the
same artifact and rejects stale evidence. Grading has a fixed allowance of one
terminal attempt with at most two stress replays, reported separately from the
actor's experiment budget. A failed terminal attempt stays terminal.

The current limits set model tokens and paid-compute microdollars to zero.
CPU time and peak memory have no enforcement claim in this pilot. Work counters
and bounded fixture sizes make the development run suitable for ordinary CI.

## Registered pilot

The protocol uses eight training roots per family to select the strongest fixed
candidate by mean verified work reduction. It then runs sixteen development
roots per family, with the same roots shared across five policies and two
experiment budgets. There are 64 generated development roots and 640 linked
policy episodes. Repeated episodes remain observations on those 64 roots.

The fixed policy receives its choice from training data. Round-robin tests the
catalog in a fixed order. Random samples legal tools until its allowance runs
out. Smoke-greedy ranks quick probes and spends its final slot auditing the
apparent winner. Audit-first checks a candidate with smoke and stress before
continuing. The policies use the public observation surface and purchased
evidence; the actor receives neither the private fixture nor its exact optimum.
Policy randomness has an independent seed per root, with the same prefix used
across that root's budget levels. An initial development run reused the same
policy seed across all roots. Its complete source snapshot and receipt are
archived in `output/evaluation_gar01/attempt0_fixed_random_seed.zip`.

For a valid artifact, let reference work be \(W_0\) and selected work be \(W\).
The measured gain is

\[
g=\max(0,(W_0-W)/W_0).
\]

The credited gain equals zero when correctness, evidence binding or budget
checks fail. Success requires an accepted artifact and \(g\geq 1/10\).
The receipt keeps research expenditure separate from gain. It also records the
best correct catalog implementation per root as a privileged structural ceiling.
That exhaustive grader calculation is outside the controller's observations.
Training selection, ceiling audits, mutant probes and matched shams each have
their measured auxiliary costs recorded alongside the episode totals.

The primary contrast is audit-first against the train-selected fixed candidate
with four experiment slots. The registered scientific floor is a ten-point
increase in verified relative work reduction. Eight policy/budget comparisons
belong to the planned family. A cosmetic sham repeats the fixed policy under a
new ledger filename. It checks implementation invariance within these
deterministic fixtures; it supplies no neural causal control.

The independent sampling claim concerns generated workloads within the four
fixed mechanics. Generalization to new mechanic families remains unmeasured.
The receipt includes every root and discarded candidate diagnostic so later
analysis can preserve this scope.

## Preflight and confirmation

### Development outcomes

All 12 receipt checks passed over 64 workload roots and 640 policy episodes.
The strong fixed choice was selected using 32 separate training roots.
With four available experiment slots, the observed outcomes were:

| Policy | Successful roots | Mean verified work reduction | Experiments used per root |
| --- | ---: | ---: | ---: |
| Train-selected fixed candidate | 57/64 | 57.9665% | 1 |
| Round-robin catalog audit | 57/64 | 58.7907% | 3 |
| Random legal experiments | 38/64 | 39.9878% | 4 |
| Smoke-greedy then audit | 57/64 | 57.9665% | 4 |
| Audit-first | 57/64 | 58.7907% | 4 |

The exhaustive correct-catalog ceiling also has 57 successful roots, with mean
gain 58.7907%. Seven roots offer less than the required 10% improvement within
this catalog. They remain in every denominator. Audit-first gains 0.8243
percentage points over the fixed policy while using four experiments per root.
That improvement falls below the registered ten-point scientific floor.

At two experiment slots, round-robin already reaches the same catalog ceiling.
The other structured policies match the fixed candidate's 57 successful roots;
random achieves 19/64. The result favors a compact, reliable baseline for this
finite catalog. Additional research actions need harder opportunities or richer
native tasks to justify their expense.

All 64 defective-candidate cases pass smoke and fail stress. The selected
artifacts pass the grader, every charged episode remains within its allowance,
and the matched cosmetic shams have zero effect. The committed training example
contains two successful experiments and one rejected experiment, followed by
selection of a verified collision implementation with exact gain 518/785.

### Prospective gate

The verifier supplies independent development-root summaries to the repository's
mechanistic-resolution planner. It reports the outcome and complete reasons in
the receipt: `REDESIGN_OR_PILOT_ONLY`, because the readout is unsealed and the
observed effect falls below the scientific floor. The pilot population is public, a
sealed confirmation manifest has yet to be created, and no trained controller
has been evaluated. The API rejects `final` and `confirm` split requests.

The current artifact reports finite executable checks and descriptive policy
results. Repeated development use supplies no prospective significance claim.
For a later model study, freeze the chosen controller, compare it with the
strong fixed and complete-suite controls, calibrate matched interventions on
new development roots, then apply `spiral_ln.evaluation_finite_sample` to the
registered confirmation study.

## Training records and native adapter

`Episode.export_training()` accepts completed training episodes. It preserves
failed experiments with their preceding observations and result evidence. Root
and split provenance remain attached to the export. Development export raises
an error. These records are marked candidate-only for DataGoblin custody; this
change performs no corpus admission or model fit.

`Backend` supplies candidate enumeration, a conservative probe bound and
execution. A native LudoJinn adapter should implement those methods over its
existing benchmark runner. The binding records a repository revision, evaluator
hash, candidate catalog hash and root-manifest hash. Metadata validation checks
the shape of that contract; execution and parity must produce separate evidence.

## Reproduction

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_evaluation_gar01*.py' -v
python scripts/verify_evaluation_gar01.py
python scripts/check_receipts.py --only gar01
```

The receipt stores SHA-256 hashes for the implementation, focused tests,
protocol, adapter status and this note. Its deterministic outcomes regenerate
without network access. See `gyms/GAR01/HANDOFF.md` for a single-episode command
and the native integration sequence.

## Source

The workflow was motivated by [Game Autoresearch](https://github.com/gameautoresearch/gameautoresearch.github.io/tree/main/.agents/skills/game-autoresearch),
including its early correctness checks, experiment records and budget ledger.
The inspected skill blob was `df2018830894f3937537927a8e3ee1b76a8efcaa`; the
inspected ledger blob was `7d8d558bf77fb23a3bbcf54cab7f1c134327c863`.
GAR-01's fixtures and transactional ledger were written for this repository.
Upstream numerical performance claims are outside this pilot's evidence.
