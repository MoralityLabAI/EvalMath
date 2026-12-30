# EVALSA joint architecture/evaluation research bridge

Status: research index and evaluation contract. Canonical EVALSA-10 synthesis implementation and all exact receipts live in [LoopedTransformers PR #426](https://github.com/MoralityLabAI/LoopedTransformers/pull/426), pinned [54c7d71](https://github.com/MoralityLabAI/LoopedTransformers/tree/54c7d71fd325f0b9f44530bdc9203f05f54c29e7/research/evalsa10). Earlier campaigns remain independently reviewable; links to open PRs are not claims of merge or Lean certification. No new checkpoint training in this bridge.

## 1. Evaluation-to-architecture contract

Given independent binary gains x on constraint edges, specify the exact target Hx, available communication graph C, fixed readout root, input ownership/access contract, legal recurrent clock, resource caps and nonnegative scalar tariffs. EvalMath owns target semantics, observation/policy conditions, verifier and root custody. LSA owns typed registers, schedule grammar, resource accounting and actor implementation. The synthesis oracle searches the declared upward-tree grammar only. For each nonroot subtree J, rank of H restricted to its assigned columns is the minimum exact fixed-length upward message width, with a matching partial-syndrome encoder. This composes with EVALSA-07's causal frontier and EVALSA-09's observation/bit-capacity floor, provided the access restrictions are enforced. There is no inference from symbolic payload or visit cost to GPU speed, real activation width or trainable parameter count.

Resource profile: (depth, payload bits, active links, shortcuts, peak message width). Enumerate rooted trees and active input ownership; retain exact nondominated profiles. Weighted optimum and infeasibility are certified within the finite grammar by exhaustive enumeration. Validate any alternative optimal witness with the same constraints. Reference results: 36 configurations, 269,500 feasible designs, 1,411 distinct resource profiles, 97 Pareto profiles, 12,928 exact gain replays. See pinned canonical receipt. Cost units are constructed, not actual hardware measurements.

## 2. Joint campaign crosswalk

| Campaign | Source | Evaluation-relative invariant or experiment |
|---|---|---|
| 01–03 | [EvalMath #115](https://github.com/MoralityLabAI/EvalMath/pull/115), [LSA linear #423](https://github.com/MoralityLabAI/LoopedTransformers/pull/423) | Predictive capacity, schedule congruence, projected commutators |
| 04 | [EvalMath #116](https://github.com/MoralityLabAI/EvalMath/pull/116) | Finite optimal stopping, residual certificate, constructed learned policy |
| 04B | [EvalMath #117](https://github.com/MoralityLabAI/EvalMath/pull/117) | Stopping-specific alias regret, complementary observations, causal geometry |
| 05 | [EvalMath #118](https://github.com/MoralityLabAI/EvalMath/pull/118) | Conditional interaction-completion KL and information-cover costs |
| 06 | [EvalMath #119](https://github.com/MoralityLabAI/EvalMath/pull/119) | Certified lattice potential, context-scoped reuse and verifier pricing |
| 07 | [EvalMath #121](https://github.com/MoralityLabAI/EvalMath/pull/121) | Observable cycle rank, exact locality depth and schedule dependency |
| 08 | [EvalMath #123](https://github.com/MoralityLabAI/EvalMath/pull/123), [DataGoblin #149](https://github.com/MoralityLabAI/DataGoblin/pull/149) | Target-relative curriculum value and separating covers |
| 09 | [EvalMath #124](https://github.com/MoralityLabAI/EvalMath/pull/124) | Exact observation/memory floors and fitted tied linear recurrent filters |
| 10 | [LoopedTransformers #426](https://github.com/MoralityLabAI/LoopedTransformers/pull/426) | Exact synthesis from target cut ranks and resource caps |

## 3. Teacher gym and empirical gates

EVALSA-10 contains 180 public architecture synthesis tasks with separate answer keys and exact witness scoring. Feasible tasks require a communication tree, input ownership, cost and resource tuple; infeasible tasks require an argument within the declared grammar. The scorer accepts equal-cost alternative valid witnesses and checks exact feasibility/cost; a human or independently checked derivation rubric must validate reasoning. Public size-based partitions are regression data, not a sealed benchmark. Source-root grouping matters across different costs and target variants of the same graph. For actual distillation, use approved train roots and newly generated private structural holdouts. Do not expose answer keys to the teacher or train on dev/test roots.

Prospective native trial: pin model identity, masks, clocks, actual input access, target, root and cost accounting. Compare local tied propagation, optimized tree with bounded messages, matched shortcut control and unconstrained global actor. Keep both predicted structural feasibility and measured native success; a symbolic solution does not establish learnability. Measure actual recurrent visits, bytes, FLOPs, latency, verifier cost and independently held-out performance. Add gauge/label randomization, sham shortcuts and source-root controls. Capture native counterexamples and causal transfer tests for BPD, then include validated train traces in SYNVAL only after provenance and contamination review. No teacher calls, native checkpoint access or hardware reservation made here.

Reproduce canonical reference from the pinned LoopedTransformers checkout: `node research/evalsa10/run.mjs --check`. Score teacher responses with `node research/evalsa10/run.mjs --score responses.json`.
