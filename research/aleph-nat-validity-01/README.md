# ALEPH-NAT-VALIDITY-01: Do the loss lanes predict the skills we named them for?

**Evidence status: source audit and development protocol. No model inference or preflight verdict yet.** This is a test of predictive validity, not a causal claim about any corpus source or optimizer.

## What the run actually measured

The [pinned Aleph-A-1B pretraining report](https://github.com/MoralityLabAI/DataGoblin/blob/d0878d554b01d17cdba8eb3886e6697a8365254b/papers/pretraining/ALEPH_1B_PRETRAINING.md#32-held-out-validation-panel-dev_panel_gold) identifies four lanes, each with 65,536 positions: `research_taste_gold`, `open_swe_resolved`, `openthoughts3_gold`, and `teichai_frontier_gold`. Overall NLL is the fifth reported number, not a fifth independently sampled capability. The report records train exclusion and pins `AlephFunk/aleph-10b-stage-400m-gold-v1` revision `615c72f4dc72bd1c8f9fc8247ae31b45461fc6f2`, `dev_index.json` SHA-256 `727c93abc865f5e53194654253763479c4bb6179eb8e2c9e29017384c9f10da7`. This audit did not fetch the index/payload or verify train exclusion independently.

I recomputed the following deltas from the [pinned machine-readable checkpoint ledger](https://github.com/MoralityLabAI/DataGoblin/blob/d0878d554b01d17cdba8eb3886e6697a8365254b/papers/pretraining/data/anneal_trajectory_s82_s104.json). Positive means worse NLL.

| Pair | Overall | Research taste | SWE | OpenThoughts3 | Teichai |
|---|---:|---:|---:|---:|---:|
| s82 → s91 | +0.070723 | +0.097270 | +0.042435 | +0.061753 | +0.081442 |
| s91 → s104 | −0.160055 | −0.252302 | −0.123214 | −0.086818 | −0.177909 |
| s103 → s104 | −0.001960 | −0.004303 | +0.000765 | −0.003052 | −0.001252 |

This shows both reversals and lane-specific tradeoffs in the original signal, not downstream behavior. Do not reconstruct overall NLL from the displayed lane means; verify exact scored-label counts and aggregation in the original evaluator. The panel was queried repeatedly and informed training decisions. Even without weight-training contamination, it is a development instrument rather than a sealed estimate of transfer. Token positions are not independent samples of research judgment.

## Audit plan

1. **Recover and pin inputs before inference.** Verify the exact evaluator, `dev_index.json`, tokenizer, target masks, sample provenance, weights and model loop schedule. Reproduce token denominators and root-level NLL on a development slice. Map roots to source documents/projects/templates; check exact and near overlap with available train manifests and log the unmatched/unknown fraction. Never imply that missing provenance establishes disjointness. Separate public evidence and private data. Only use benign task roots; no exploit tasks or cryptanalytic research.
2. **Blind behavior to the source style.** Build new task roots authored independently of the original continuations. For each root, prepare a meaning-preserving paraphrase/order sham and a minimally changed evidence variant that flips the correct answer. Grade exact fields, test outcomes, or an independently authored rubric where there is no exact oracle. Keep controls on the same root. Include simple symbolic or lookup baselines and lexical/position shortcuts.
3. **Run teacher forcing and generation separately.** Per root, record full target NLL, answer/decision-only NLL, and raw generated verdict under frozen decoding and resource bounds. Compare correct-action score against a matched wrong action where well-defined. Report invalid outputs, abstentions, refusals to guess, and overruns. An instruction-following wrapper can dominate results on base checkpoints: freeze it and separately report fixed action ranking vs actual generation. Never correct raw outputs before measuring them.
4. **Check checkpoint ordering.** Start with the two known terminal artifacts in the ledger, s91 and s104. Add pre/post reversals such as s82 and s103 only if exact checkpoints remain available and comparable. No substitute for a missing artifact. Record renderer, tokenization, budgets, and hardware. Compare paired changes on identical roots; with a few checkpoints report direction concordance, not a general correlation claim. Add held-out checkpoint transitions before claiming predictive validity beyond these comparisons.
5. **Run EvalMath preflight when independent development observations exist.** Declare project/template families and independent roots, equal control budgets, smallest decision-relevant behavioral effect, and the multiplicity family (all four registered lanes and any additional promoted contrasts). Compute root-level paired effects and sham variation; use the inherited planner in strict report mode on development only. Do not pass fabricated effects. Freeze analysis before using sealed roots; group uncertainty by independent project/root. Keep the original development panel and the sealed behavior panel distinct. A favorable aggregate cannot cancel a failing lane.

| Original lane | Independent target | Wrong shortcut to expose |
|---|---|---|
| Research taste | Select a discriminating control, find a confound, or stop an uninformative pilot | Familiar research prose or author style |
| SWE | Produce a correct change for a benign held-out repo task with pinned tests | Familiar patch formatting, identifiers, or template |
| OpenThoughts3 | Solve a fresh math/algorithmic root and survive a changed premise | Copy the shape of the worked solution |
| Teichai frontier | Choose the warranted synthesis or abstain when evidence is insufficient | Fluent synthesis that ignores contradictory evidence |

**Claim-local gate:** classify each lane as behavior-aligned, loss-only, shortcut-sensitive, inconclusive, or not run. A lane stays useful for in-distribution optimization even if it fails as evidence for a named skill. Keep counts and denominators for each. The open gate at this commit is exact data/checkpoint access and a real independent-root development pilot. No training, paid calls, or evaluation compute was launched.
