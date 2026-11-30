# GAME-COMP-32: Balanced value-of-computation curriculum and exact lazy scoring

Evidence: 16 balanced development roots, 32 ordinary ambiguous confirmation
roots and six independently screened positive-VOC diagnostics. Uniform
completion prior, fixed price 1/10000 query equivalents per logical unit.
All 228 evaluation policy trees independently verified. A supplementary
audit verifies every one of the 227 eligible development screen roots.
CPU only. No LLM, GPU or Lean kernel proof.

## Exact lazy finalist evaluation

Use the shared first-stage score bundle and terminal-probability finalist
set from GAME-COMP-31. The cheap action is the terminal-probability
winner, with label Gini and response diversity as tie-breaks. The optional
deep procedure chooses among the maximum-terminal-probability finalists
by residual weighted label impurity after the best second query, then
lexicographic cell. A singleton finalist set needs no extra work.

For finalist a let its score R(a) be the sum over nonterminal response
children of the minimum, over informative second queries, of the sum
of weighted label impurities of their response children. Every summand
is nonnegative. Evaluate finalists in cheap Gini/response order, and
their response children in descending posterior mass, then bitmask order.
Maintain the best fully evaluated pair (R,cell). If the partial sum and
cell are lexicographically no better than that incumbent, the candidate
cannot win, even if every remaining child contributes zero. Within a
child, stop evaluating second actions at the first zero residual
impurity, since the minimum cannot be negative. The first finalist
always receives a complete residual value; every skipped candidate
cannot improve the incumbent. This proves exact equivalence to full
finalist scoring, including ties. By induction on posterior size,
identical choices give identical query and certificate trees.

This implements sequential deterministic early termination of scores.
It does not learn how to purchase an arbitrary next candidate score.
A learned gate chooses whether to run the optional procedure as a whole.
The cheap singleton check bypasses the gate. More general dominance
relative to a menu of cheap actions would require a larger policy menu;
here the cheap action is fixed to terminal probability.

## Exact restricted value labels

Use the two-mode menu terminal and lazy lookahead. At posterior S of
mass M, each mode chooses an informative cell a and has local work w:
the shared number of informative first-cell score bundles plus any
lazy candidate and second-action scores actually evaluated. The exact
scalar Bellman value is the minimum over modes of

    M*(1+price*w) + sum_y B(S_y),

with zero at unanimous-label leaves. Conditional costs take the
specified first mode and then optimal restricted continuations.
Net VOC is conditional terminal cost minus conditional lazy cost,
divided by M. Positive values justify buying lookahead under this
offline oracle and work contract. Its own selection computation is
unpriced; it is a lower bound, not a zero-cost deployable policy.
The work contract excludes support/label generation, feature
construction and the exact stopping test. It counts candidate scores,
not FLOPs or seconds.

## Screening and training

Every task is a seven-state two-permutation-action partial table with
five and three missing entries respectively, giving 720 completions.
Generate as in GC25, with balanced binary observations. Fix uniform
weights. Screen for ambiguous labels and root-orbit novelty against
GC27 main, GC28, GC29, GC30 and GC31 manifests, and all previously
screened ambiguous root orbits in this campaign. Only tied-finalist
roots are eligible for a positive or nonpositive training label.

Development seeds start 68000000; retain the first eight eligible
positive and first eight eligible nonpositive roots. The screen stops
at the quota (1729 proposals). Ordinary main seeds start 69000000;
accept the first 32 distinct ambiguous roots regardless of label
(59 proposals). Diagnostic seeds start 70000000; retain the first
six positive roots (1198 proposals). No diagnostic result enters fit.
The ordinary panel represents the screened ambiguous-task generator,
not all worlds, arbitrary posterior histories or a natural deployment
distribution. Diagnostics are selected using oracle benefit. All 54
retained root orbits and seeds are distinct. Because every training
root has 720 compatible completions, every proper informative
descendant has strictly fewer and cannot be isomorphic to one of
these training roots. This establishes within-campaign reachable
training/test separation, not comprehensive cross-campaign descendant
decontamination.

| Screen | Proposals | Terminal | Unique finalist | Eligible nonpositive | Eligible positive | Orbit rejection |
|---|---:|---:|---:|---:|---:|---:|
| Development | 1729 | 946 | 553 | 219 | 8 | 3 |
| Main | 59 | 26 | 23 | 7 | 2 | 1 |
| Diagnostic | 1198 | 660 | 386 | 133 | 6 | 13 |

Fit two depth-three DecisionTreeRegressors, min leaf 3, seed 32099,
to signed net VOC using GC31's eleven shared-stage summary features.
No hidden completion enters the features. Balanced gives equal weight
to the 16 retained roots. Weighted assigns the positive class total
weight 8/227 and the nonpositive class total weight 219/227, distributed
equally within class. This is a descriptive class-prevalence correction
from a quota-stopped screen, not calibrated importance weights for an
arbitrary deployment state distribution. Descendants may have a
different prevalence and feature distribution. Both models use a
manual tree traversal with one dispatch plus two work units per split.
Purchase lazy lookahead only if predicted net VOC exceeds the price
times the incurred gate work. This conservative threshold is a
heuristic comparing purchase to the cheap fixed procedure; once
the gate has run its own work is sunk. The controller is not an exact
optimal computation policy. No price feature is used, as price is fixed.

Compare terminal, full finalist evaluation, exact lazy evaluation,
balanced gate, prevalence-weighted gate and exact two-mode oracle.
All policies stop on unanimous support labels and evaluate all
compatible worlds. Fresh solver/cache per arm; process CPU timing
covers entire policy-tree traversal, excludes setup and independent
audit, and is collected in a fixed arm order. No random-order
isolated marginal-computation benchmark or single-episode latency
claim is made.

## Results

| Main arm | Expected queries | Expected mode work | Expected overhead | Mean priced cost | CPU seconds (sum) |
|---|---:|---:|---:|---:|---:|
| terminal | 1.722049 | 12.677951 | 0 | 1.723316 | .161914 |
| full | 1.713455 | 69.179340 | 0 | 1.720373 | .267330 |
| lazy | 1.713455 | 58.713542 | 0 | 1.719326 | .234701 |
| balanced | 1.720486 | 30.575174 | 3.309722 | 1.723875 | .202110 |
| weighted | 1.720486 | 27.598090 | 3.732292 | 1.723619 | .183392 |
| oracle | 1.713455 | 29.111458 | 0 | 1.716366 | .300820 |

| Diagnostic arm | Expected queries | Expected mode work | Expected overhead | Mean priced cost | CPU seconds (sum) |
|---|---:|---:|---:|---:|---:|
| terminal | 2.578704 | 18.053704 | 0 | 2.580509 | .055046 |
| full | 2.481481 | 233.755556 | 0 | 2.504857 | .126856 |
| lazy | 2.481481 | 207.937037 | 0 | 2.502275 | .107369 |
| balanced | 2.527778 | 170.670370 | 7.188889 | 2.545564 | .101661 |
| weighted | 2.561111 | 66.283333 | 9.263889 | 2.568666 | .065245 |
| oracle | 2.481481 | 182.774074 | 0 | 2.499759 | .168827 |

The balanced fit purchases at four ordinary roots (one of two
positives); the weighted fit at two (one positive). The exact oracle
purchases at both positives and no other ordinary root. Across their
ordinary policy trees the balanced and weighted fits purchase at
60 and five internal nodes respectively (unweighted incidences).
Both learned gates slightly increase ordinary priced cost over
terminal. On diagnostics the balanced gate purchases at five of
six roots and the weighted gate at two of six. Their diagnostic
mean costs are lower than terminal, higher than fixed lazy and the
oracle. Balanced root labels reduce static-gate collapse but do not
establish a learned win on ordinary confirmation. Diagnostic gains
cannot be treated as population averages.

Full and lazy trees are identical on all 38 test roots. Lazy reduces
expected logical mode work by 15.13% main and 11.05% diagnostic,
including the shared first-stage charge. Measured process CPU totals
decline by 12.20% and 15.36%. CPU observations are descriptive; no
end-to-end discovery or GPU/transformer speedup is claimed.

## Independent audit and export

The independent tuple-posterior solver reconstructs full residual
scores before testing early exits, compares lazy selected cells with
the complete minimum, and independently recomputes scalar Bellman
values, all 54 retained root labels and 228 complete policy trees.
Audit counts: 765 tied-finalist exact score checks, 4346 scalar
posterior states, 3349 policy decisions, 7460 unanimous terminal leaves,
164160 completion-policy paths, and 38 identical-tree checks. Refit
the same regressors for independent feature and policy replay. The
screen arithmetic is checked; terminal and unique-finalist rejection
classifications are not individually independently replayed.

The balanced export contains 16 exact root records, eight positive,
eight nonpositive. After fitting and evaluation, a separate audit
recomputes every one of the 227 eligible development screen labels,
including the 16 fitted examples. It confirms 2090 exact lazy checks
and 11219 scalar posterior states across those 227 roots, eight
positive and 219 nonpositive. All 227 task orbits differ from test
roots; descendants have smaller support. Export the 227 records
separately as verified_screen_dev.jsonl. This is a development-only
superset, not new independent confirmation data. No refit on the
supplementary export or test data was performed. Each record includes
both weighted numerator cost pairs, mass, price and exact normalized
net VOC. Avoid double-counting the 16 balanced examples when using
the larger file.

## Reproduction

Use the archive with Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0.
Earlier scripts and five manifest inputs are included. From the
extracted directory, use existing dev.json, main.json and diagnostic.json
to reproduce policy receipts and audit:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp32.py . run
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp32.py . --workers 4
    # Repeat three times for a clean supplemental audit:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit_screen32.py . --workers 4 --batch 80

For clean screening, remove dev.json, main.json and diagnostic.json,
then call game_comp32.py . dev --limit 512 --accept 8 repeatedly until
both quotas are met, followed by main --limit 256 --accept 32 and
diagnostic --limit 800 --accept 6 until complete. Do not call a
completed screen again, since its CLI assumes the quota is not yet met.
Keep batches in order and do not mix checkpoints with changed code.
Remove screen_audit_partial.json for a clean supplementary audit.
The checkpoint verifier binds its own source and development file,
not every transitive dependency. Receipt timing fields vary on rerun.

SHA256:
- game_comp32.py f70c9c2cc02472330e8dff5bc8f7cf0a96e71355ddb04bbfa033d671d57d4a42
- verify_game_comp32.py 58e48e593611a78e4824345887c7b316e6408a8e5b34b22ad2a40d8a1dd8e212
- audit_screen32.py d019db98999a7f153a5f8cac8f608d363a7a4a0bea6ec47cf755a9692ebedd4b
- dev.json 493776ac98fb2a4f9821e07a179c9d58f3c976fb5ff19b4c934c9aa592be0a25
- main.json 851a32ff5e541c56fac78b9213079b3112143ada9aa508408b21f0d29b9ea5f2
- diagnostic.json c5ebe65388c41c64ee85de7db0cd079604f710b46ad4e7e7f085978752401efd
- receipt32.json 158e148845c0fb977502689724740d453bf94fdcd40ea1efe37e71cd4d9060ec
- audit32.json 8a1e9835c6e3511ca5a07ee9a8fca41f79575cefbdb05de8436f4683d1c5e0d6
- screen_audit.json efc065454b1196f147c906aa973cc76c9ed1193aa81c8d42a151a0ffcb87d648
- verified_dev.jsonl 9ebf654f1b38fa5b91832b7f5f6cc9d8237681ba34e4e6545add3056e2a7ca3b
- verified_screen_dev.jsonl eec799a6a3f0a1d4a3fdc6e537def1fbbffeab5c498513bbb85de84cb70cba20

## GAME-COMP-33

Freeze the larger eligible-root export and design a genuinely incremental
computation controller. Expose the incumbent and partial finalist scores,
charge each additional response-child score, and allow stop with the
best completed candidate. Start with deterministic lower bounds and
test alternative orders that seek early zero impurity and strong
incumbents. Learn a ranking or stop rule only for the residual choices,
under a fixed cost contract and fresh seed/orbit-disjoint ordinary and
diagnostic panels. Exact oracle labels must condition on the augmented
computation state; distinguish clairvoyant benefit from the information
available to a real controller. Reproduce measured isolated marginal
CPU and complete policy-tree costs. No GAME-COMP-33 experiment is claimed.
