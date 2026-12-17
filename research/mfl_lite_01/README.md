# MFL-Lite 01: tied-depth reasoning

Development-only synthetic feasibility pilot, 2026-12-08. Adapted from the design goals of [MFL37](https://github.com/facebookresearch/Mini-Frontier-Lab/blob/25de3af9be9063bb77c331ea509b99431908ed85/tasks/mfl37-looped-transformer-14b/README.md). This is an independent tiny PyTorch experiment, not an implementation of the official benchmark, a Harbor task, a pretrained LLM experiment, or a measured MFL score.

## Protocol and evidence

Four causally masked transformer layers, width 48, 77,288 parameters. Repeat block index 1 for the entire input on three quarters of the training updates; evaluate both depths using the same checkpoint. The separate flat model has identical parameter count and 304 updates versus 256 for the tied arm. Each fit has exactly 389,120 training layer-token visits, a proxy for compute, not FLOPs or wall clock. Inference block visits are 1.25x single-pass. Zero added parameters. Training seeds 11 and 29, 8,192 eligible training permutation roots and 64 disjoint development roots sampled without replacement, all starts at depths 0,1,2,4 per root. Roots are conditional on common fits; independence and sealed confirmation have not been audited. Development data is public and must never become confirmation data.

Primary endpoint is loop-minus-single correct classification on depths 2 and 4, with 32 binary outcomes per root aggregated across two fits. Retention is depth 0 and 1; it is only a synthetic control, not evidence of general ability preservation. Two matched layer-visit donor shams replace the repeated-block residual with a cyclically shifted residual across starts at the same depth within each root. These shams can damage other abilities and do not establish mechanistic specificity. One planned primary comparison; remaining contrasts descriptive. Scientific minimum effect 5 pp, target 10 pp, root-level resolution 1/32, 95/95 sham planning quantile, 128 hypothetical confirmation roots. No confirmation authorized.

| Arm | Reasoning / 2048 | Retention / 2048 |
|---|---:|---:|
| Single | 564 | 1158 |
| Double | 547 | 1157 |
| Flat | 502 | 1151 |
| Donor sham 1 | 471 | 1084 |
| Donor sham 3 | 473 | 1039 |

Primary pilot observation: NO_POSITIVE_PILOT_SIGNAL (-17/2048, -0.8301 pp). Seed 11 +12/1024; seed 29 -29/1024. The tied checkpoint's single-pass advantage over flat (+62/2048) is a separate descriptive observation, not a proof of recurrence benefit. The strict planner returns AUDIT_PROVENANCE, BLOCKED, expected exit 2; worst observed sham 40.625 pp, target below estimated floor, no independent calibration attestation, no sealed readout, no resolvable confirmation size at the declared effect. Stop scaling this contrast. No equivalence claim.

## Replay

Base EvalMath commit 814bc8f4bdac895f13c2811a204ba711503b8516; preflight blob bc45006d675378ab963aae42dd3270939e25e150. Python with PyTorch 2.10.0+cpu; one thread, deterministic algorithms. From repository root:

    python research/mfl_lite_01/verify.py
    python research/mfl_lite_01/verify.py --replay

Both verification modes passed locally, including fresh training replay with identical receipt and planner-input SHA-256. Compact receipt stores all 20,480 outcomes as bits; verifier independently reconstructs counts, root identities, raw receipt and planner input, and reruns strict preflight. No official MFL data used. The upstream planner output is reproduced exactly. No full repository test suite or hosted runner was used.

## Next experiment MFL-Lite 02

Freeze a new development root bank and train with a paired-depth objective: a single-pass classification loss plus a double-pass classification loss and a prespecified auxiliary margin rewarding correction of difficult errors. Compare with original mixed-depth training, equal charged block-token budget, and matched residual controls. Audit donor shams for preservation effects; analyze seed variation before increasing model size. Confirm on genuinely inaccessible independent roots only after EvalMath gates pass. Instrument actual FLOPs, tokens and wall-clock separately before accelerator promotion.

Cross-tokenizer MFL11 adaptation is a separate workstream. Start with exact string/byte-event alignment and a finite normalization test on synthetic tokenizations before on-policy distillation. Compare sequence likelihood (including segmentation ambiguity) to naive token alignment and same-tokenizer controls; test teacher-score invariance and student gradients. No MFL11 experiment or Harbor integration has been run in this bundle.
