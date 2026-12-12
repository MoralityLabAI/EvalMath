# GAME-COMP-38: Policy iteration and final research closeout

## Final experiment

Two rounds of policy-conditioned initiation training use 36 fitting roots (24 seven-state and 12 eight-state) and 20 calibration roots (12 seven-state and eight eight-state). The frozen GC36 halting policy is the optional purchased procedure. Each round produces 648 candidate labels; 630 survive exact orbit exclusion, with 20 positive labels per round. The second round conditions on the actual round-zero balanced gate continuation, including future gate fees. Forty signed labels change and no sign changes. Both rounds fit raw and class-balanced depth-two trees. This is projected policy iteration, not a guarantee of learned improvement.

Complete calibration costs, averaged across two priors and two compute prices:

| Policy | Cost |
|---|---:|
| Terminal bypass | 1.733406689 |
| Round-zero raw | 1.736365609 |
| Round-zero balanced | 1.744431015 |
| Round-one raw | 1.736365609 |
| Round-one balanced | 1.745984765 |

Calibration selects the free bypass.

Evaluate 24 ordinary roots per width, plus eight previously evaluated diagnostics as a separate regression panel. The original test contains three seven-state roots whose descendants overlap the frozen halting curriculum. Preserve the original receipts and replace those roots solely by an overlap screen, using seeds 82000101..82000103. The corrected test has zero reachable matches to either retained new labels or inherited GC36 records over 59,899 posterior incidences. There are eight and fourteen unanimous roots in the respective ordinary panels. The replacements are a post-hoc contamination correction; the diagnostics are not fresh confirmation.

Uniform prior, price .0001, corrected panels:

| Policy | Seven states | Eight states |
|---|---:|---:|
| Terminal bypass | 0.940068 | 0.596750 |
| First-round raw | 0.940250 | 0.596895 |
| Second-round raw | 0.940250 | 0.596895 |
| Complete lazy | 0.940271 | 0.597142 |
| Frozen halting, purchase fees included | 0.940401 | 0.597287 |
| Exact restricted oracle | 0.939838 | 0.596750 |
| Memoized lazy | 0.940378 | 0.597204 |

All fitted controllers also lose to terminal on the ordinary panels at the other tested price/prior combinations.

## Exact policy improvement and memoization

For a fixed finite menu of informative query procedures, evaluate policy V on the acyclic posterior graph, then simultaneously replace each mode by a minimizer of immediate priced cost plus expected V on its response children. Preserve the current mode on ties. Induction over support size proves pointwise nonincrease of the new value. A fixed point satisfies the unique restricted Bellman recurrence. Strict improvement at some state for each non-tied policy change and finiteness give termination. The exact offline calculation is unpriced. Projection onto a learned gate family does not inherit this guarantee.

The independent audit checks 236 root/prior/price policy-iteration cases, 2,506 state-level monotonicity comparisons and 6,109 final optimum-state comparisons. At most one simultaneous improvement update was needed on this panel; that is an observation, not a general bound.

Cache the residual second-step minimum keyed by the response-child posterior. This preserves lazy lookahead decisions and tie-breaks. Charge one lookup per evaluated nonterminal child. Only six cache hits occur in the original test receipts; lookup costs exceed savings in each reported panel/condition. The independent verifier reconstructs 504 memo checks.

## Evidence and limitations

151 independent root-level replay jobs and 79 orbit-audit jobs passed. Totals include original and replacement tests plus calibration: 1,296 candidate labels, 2,524 policy trees, 16,653 decisions, 40,728 unanimous leaves, and 1,817,280 completion-policy paths. Paths and labels share roots and are not independent samples. The long audit initially timed out; hash-bound checkpoint batches completed. No GPU, LLM inference, or Lean kernel proof. Logical work prices exclude support generation and offline oracle selection, and are not calibrated CPU costs.

Local executed source SHA256:
- game_comp38.py: 3eb847a46258976ebdb4730f2506f559e4699f43fe503d5fca00ed732c32fafd
- supplement38.py: 2c7b3547a22ab35cecfeb6d1e54121810001d42c35ac74462b8ccc813174bb9b
- verify_game_comp38.py: 0b182b903bb0939c3c59f2bef524b4513fd7dc54e5bcd1bbfaff991b0196609e
- audit38.json: f970e6bbfee32bb95461e3731f20918cab8a34d5c62105c394719585f8972756
- verified_dev38.jsonl: 73612394806cf0d080970afb1736f6cd35fefe576115f2e435000cdf31325a96

The evidence archive and apply-ready source patch are delivered separately. Source synchronization and CI remain outstanding; keep this PR draft.

## Closeout of GAME-COMP-01..38

The strongest results are exact behavioral congruence and partial-permutation certificates, quotient projection, rational Bellman regret labels, price-dependent lower envelopes, exact pruning and anytime score bounds. Learned proof scheduling and initiation generally fail to beat cheap mathematical controls after accounting for controller cost. Difficult selected instances can have positive computation value even when representative tasks contain almost no profitable opportunities. The final mixed-width test establishes that the entry-gate failure is not solely a width-transfer issue.

Retain the verified development exports as research-decision supervision: 17 original export files containing 14,636 record incidences. This is a catalog, not a globally deduplicated dataset. Respect root grouping, inherited prior weights, existing fit/calibration tags, and cross-campaign task-orbit exclusion before a prospective experiment. Do not use evaluation labels as training data.

The finite permutation results neither classify the actual commercial GTA VI game nor establish performance of an adaptive transformer. A new experiment would require a real recurrent model, measured computation and a changed held-out distribution. There is no proposed GAME-COMP-39 continuation; this synthetic research programme is closed at GC38.
