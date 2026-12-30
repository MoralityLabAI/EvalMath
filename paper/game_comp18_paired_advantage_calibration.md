# GAME-COMP-18: paired-advantage prediction and group calibration

Evidence: 54 finite worlds (18 reused training worlds and 36 fresh calibration
and test worlds), 206 decision states, 1374 audited continuation rollouts.
No LLM inference, Lean proof, or transformer training.

## Statistical contract

Let B be a fixed conservative first-decision rule. For an applicable action a
and a common continuation seed s, write C(a,s)=Q(a,s)+lambda V(a,s), where Q
counts additional physical transition queries and V counts coarsening DFS
nodes. The observed paired advantage is the average of C(B,s)-C(a,s) across
two matched continuation streams. Both branches use the fixed conservative
continuation after their first action; their pseudorandom draw consumption
can differ. Subtracting the common transcript cost is immaterial to the
difference. A forest predicts this paired advantage directly, rather than
predicting a standalone action cost and treating its tree variance as
calibrated uncertainty.

Freeze the fitted estimator and choose its maximum predicted-advantage
applicable action, allowing the baseline a=B with exact predicted advantage
zero. On each calibration seed group G, compute the maximum over selected
decisions of predicted minus observed advantage. Let M be the maximum of
these group scores and zero. A proposed departure is authorized only when
its predicted advantage exceeds M. For exchangeable calibration and new
seed groups, a frozen predictor and identical group construction, the rank
argument gives simultaneous coverage of the sampled advantages within a
new group with probability at least n/(n+1), using n calibration groups.
Indeed its score cannot exceed every other score except with probability at
most 1/(n+1); ties can only help. This is marginal over new groups and is
not conditional coverage for each accepted action, a guarantee about the
true expected continuation cost, or a guarantee along an adaptively
deployed sequential trajectory. Our deterministic seed panels do not
establish exchangeability; the coverage experiment is descriptive.

## Protocol

Use GAME-COMP-17's 18 training worlds and 134 checkpoints, with one existing
audited rollout and one additional independent seed per applicable action.
No GAME-COMP-17 confirmation roots enter training. Price lambda=.25.
Fit one scalar ExtraTrees regressor for each of query, quadratic, prove
and finish, predicting average paired advantage against the conservative
action at that transcript. The 16 GAME-COMP-17 features and model
hyperparameters (24 trees, maximum depth 5, minimum leaf 4, random seed
71899) are fixed. Baseline advantage is explicitly zero at prediction.

Use six new calibration seed groups 71800..71805 and six test groups
71900..71905. Each group has a pseudorandomly chosen base rank in {2,3,5}
and three related worlds: cubic (familiar), fifth (compose one action with
a reversible five-control XOR shear), cross_sparse (exchange two outputs
in each action at arbitrary inputs). The last two are new generator types
relative to training. All actions are permutations on 64 states.
For each world select one checkpoint from query behavior and one after
quadratic refitting from early-quadratic behavior; prefer a closed
partition, then closest budget to 128, then lower budget. Selection uses
only transcript features. Every root supplied both checkpoints.
Evaluate all applicable actions, two common seeds per action. Use the
conservative continuation from GAME-COMP-17 and its 32-node proof cap.
The experiment tests first-decision selection on fixed checkpoints, not
new sequential deployment of the calibrated gate. No new size split,
explicit purchase of rollout evidence, or measured CPU-cost comparison.

## Results

Training: 134 cases, 888 rollouts (444 reused and 444 newly executed).
Calibration: 36 cases, 244 rollouts. Test: 36 cases, 242 rollouts.
All calibration and test worlds use fresh, disjoint base seeds.

Calibration group maxima: 11.911921, 2.555015, 1.889479, 16.139487,
2.088417, 4.408257. Threshold M=16.139487 query equivalents.
The nominal exchangeable-group rank bound for six calibration groups
would be 6/7. Empirical test coverage is 33/36 individual decisions and
3/6 complete groups. The largest test overprediction is 20.536285.
The maximum predicted advantage on test is 12.893428: the calibrated
gate authorizes zero departures. It therefore realizes the baseline
cost on every test decision; this is an abstention outcome, not evidence
of effective calibrated intervention.

| Test policy | Mean remaining query-equivalent cost |
|---|---:|
| Conservative | 59.277778 |
| Ungated paired advantage | 57.236111 |
| Group-calibrated paired advantage | 59.277778 |
| Retrospective best sampled branch | 54.916667 |

Ungated paired prediction saves 73.5 query equivalents across 36 decisions,
46.8% of the observed baseline regret gap relative to the best sampled
branch. It proposes 22 departures: 8 improve and 14 worsen the sampled
cost; the other 14 decisions retain baseline. Net savings by family,
12 decisions each: cubic +61.75, fifth +37, cross_sparse -25.25.
Net savings by six test seed groups: -3.75, -1, -23.75, +85.25, -12.75,
+29.5. The two positive groups dominate the average. No significance or
reliable unseen-family superiority claim is warranted. The two-stream
costs are noisy policy-specific labels. The small training seed count
and large calibration residuals limit inference.

## Independent audit

All 1374 terminal certificates passed (959 unique transcript/partition
combinations): 1277 forward, 77 inverse, 20 coarsening. Independent
reverse-product and block-set checker used 1286 coarsening invocations.
127500 charged extension cells and 2440 decision events checked.
The verifier reconstructs prefix features and available decisions,
validates trace responses, terminal universal closure and minimality,
and checks recorded node totals and subsequent conservative actions.
It refits the estimator and reproduces all calibration and test rows.
It does not rerun every intermediate query decision or proof node.
134 training-only export records contain two sampled costs per action
and paired advantages. No calibration or test records enter the export.

Reproduce from repo root with Python 3.13, NumPy 2.3.5 and scikit-learn 1.8.0:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp18.py /tmp/gamecomp17/dev.json --out /tmp/gamecomp18 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/verify_game_comp18.py /tmp/gamecomp18

Source SHA256:
- game_comp18.py 83c1353b46a082971bc2f3f7512b1afe87cc8cbef20e339989a602c67af7c3d4
- verify_game_comp18.py 29de075e288f8c981491c4e6a679a811746d9d27ec9f4b30fd0eaf2a9d0a9df9

Evidence SHA256:
- train.json 3453ce499f147fc76fdf06e7e8ba93c7ae06502860618a60a35bb1fd13ff82cf
- cal.json 3497d5d6b44b5d72927bdd656374904aaea8cc4e08b031585ddfba142fdbb5a0
- test.json 4146bf16ccdf5e418bfe5a193b37983190885550864bf577d51ea078d348c196
- summary.json 247efc07201f760100fc44193662bf3f593ea49859c3745020dd38ea5013d85c
- audit.json da3260b43533a8ab7f96799256038eb7cbfdb68dc8666a03d9a29b14b4a0295f
- verified_dev.jsonl fd3aa58d177f14bfc5f2bbcd3354f2e3fdeb5e2eaa869e830f5a7ae2a1f0e910

Streaming execution was unavailable; ordinary local subprocess execution
completed. The first attempt compared JSON list traces to in-memory tuples
and failed before completion; normalize both to tuples and rerun.
CPU only, zero paid inference. Wall-time fields in the receipts vary on rerun.

## GAME-COMP-19

The empirical failure of a global calibrated gate motivates a narrower
decision menu with cheap verifiable features and more independent base
groups. Use predeclared action-conditional or difficulty-stratified
calibration only with sufficient independent groups; validate coverage
and realized decision utility separately. Estimate downside and upside
costs per decision, rather than optimizing mean gain alone. A more
tractable alternative is to learn a conservative proof scheduling rule
with a certificate-based zero-node control. Test such a rule on complete
fresh sequential episodes, then investigate costed simulation evidence
and larger worlds. Do not claim a reliable uncertainty guarantee from
the present six-group calibration.
