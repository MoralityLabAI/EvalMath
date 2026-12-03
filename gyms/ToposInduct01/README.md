# TOPOS-INDUCT-01: finite abstraction induction

Exploratory CPU reference gym inspired by [meu Labs' Raven demonstration](https://meu-labs.net/raven/), [A-I-RAVEN](https://arxiv.org/abs/2406.11061) and reusable symbolic program libraries. This is an independently designed set-language proxy; it does not reproduce meu's proprietary architecture, full topos theory or the visual Raven benchmark.

## Protocol

A root is a hidden typed expression mapping two subsets of an opaque finite universe to a subset. The grammar has four atoms, complement and seven binary operations, including cardinality-sensitive rules. Enumerate expressions up to two operations and retain one representative per three-element-universe semantic signature. Learn a library by counting uniquely identified expressions on 64 separate training roots; freeze the resulting priority list. Evaluate 64 development roots, each with 3, 10 and 30 labeled examples and a 16-candidate inspection cap. Compare fixed enumeration, learned priority and three size/cost-matched sham libraries. Every candidate is scored on all 256 input pairs of a four-element universe using an independent set interpreter with new opaque labels. The active-query diagnostic chooses the most separating input by version-space partitioning and compares uniqueness against a random sequence with equal query count.

The primary registered development contrast is library minus fixed at 10 examples. Other support counts and active-query diagnostics are descriptive. Scientific effect floor 1/20, target 1/10, three sham contrasts per root, 95% quantile at 95% confidence. One planned primary comparison; 128 prospective confirmation roots proposed. Public development shares the grammar, recurrence prior and trained library, so independence is marked unverified; no confirmation population is generated or claimed sealed. Run EvalMath preflight in strict mode and archive its decision. A blocked decision is expected and prohibits confirmatory claims, not engineering smoke tests. Independent-world sampling and a private, frozen confirmation protocol are required before neural or causal claims.

The rule distribution intentionally repeats common composed programs. This measures reuse under recurrence, not creation of new operators or novel rule-family transfer. The library is a candidate-priority mechanism; semantic equivalence at support size is restricted by catalog construction. Exhaustive checking is finite evidence only. The match-count budget does not measure equal total training cost, token cost, wall time or energy.

## Run

From repository root:

```sh
python -m unittest discover -s gyms/ToposInduct01 -p 'test_*.py'
python gyms/ToposInduct01/gym.py --out /tmp/topos-induct-01
python skills/evalmath-mechinterp-power/scripts/preflight.py --pilot /tmp/topos-induct-01/preflight_input.json --out /tmp/topos-induct-01/preflight_output.json --strict
```

Expected preflight exit 2 means pilot-only, while malformed input or unexpected failures should fail CI. Outputs: deterministic source/split/catalog-hashed receipt, root-level paired outcomes and exact-verifier-approved training JSONL. The public dev roots are never exported as training data. Completion and verification fields must be separated from prompts before model input. No teacher/model is called here.

## Next experiments

Freeze a new root-family split; introduce held-out AST structures and larger universes; compare a learned macro-composition grammar against fixed enumeration with equal end-to-end budget. Add quotient certificates and transport into graph/algebra domains. Only after separate independent-root pilots and a sealed protocol, run local Inky Mini/looped models, including recurrence and memory ablations, log exact program semantics and distill verified train rollouts. Use a matched sham that controls library state size, update cost and token budget, and FSI-01 inference on independent roots. The present fixture does not test a transformer or measure neural causality.
