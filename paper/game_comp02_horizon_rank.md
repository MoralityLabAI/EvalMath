# GAME-COMP-02: exact horizon rank and prospective recurrent readout

Evidence: elementary proofs, exhaustive finite census and local scorer selftests.
No paid calls, model runs, hidden-state interventions or Lean kernel checks.

## Theorem

Let x in F_2^b, actions x -> A_a x, and output Cx. For horizon h define
V_0 = rowspan C, V_(h+1) = V_h + sum_a V_h A_a. Induction on word length
identifies V_h with the span of rows of C A_(a_k) ... A_(a_1), k <= h.
Two initial states have equal outputs after every word of length <= h iff
their difference is in V_h^perp. The observation equivalence has exactly
2^rank(V_h) classes, and rank(V_h) bits are necessary and sufficient for
lossless pre-query encoding. A basis of executable observation rows suffices;
the decoder can express any future query row as a linear combination.
A plateau implies invariance under every A_a and hence permanent saturation.
There are at most b-rank(V_0) strictly expanding rounds. The finite-horizon
equivalence need not be a congruence at the same horizon; every action maps
equivalent h-states to equivalent (h-1)-states. At saturation it is a full
observation-preserving congruence.

For uniform x and uniform independent basis-row query, the basis output
vector consists of rank(V_h) independent fair bits. Thus the prior
GAME-COMP-01 entropy floor applies with effective memory dimension rank(V_h),
rather than physical register width b. A fixed subset of r basis outputs
followed by zero guesses on the rest achieves accuracy (rank+r)/(2 rank);
it is a baseline, not a universal finite-code optimum.

## Reproduction

Run from repo root with Python 3.10+ and standard library only.

    python scripts/game_comp02.py --out /tmp/gamecomp02/full
    python scripts/game_comp02_panel.py selftest --split dev --out /tmp/gamecomp02/devtest
    python scripts/game_comp02_panel.py selftest --split confirm --out /tmp/gamecomp02/confirmtest
    python scripts/game_comp02_panel.py export --split dev --out /tmp/gamecomp02/dev
    python scripts/game_comp02_panel.py export --split confirm --out /tmp/gamecomp02/confirm

Full exports consist of separate public and gold JSONL files and a source-hashed
receipt. Models must receive only rendered prompts, not the public JSONL as a
whole (it contains initial states), and never gold. The panel samples two states
per root/horizon cell by a frozen SHA256 ordering and uses distinct budgets
floor(rank/2), rank and b, with duplicates removed.

## Local results (2026-11-29)

Exact basis code matched every query; independent literal word expansion
confirmed the quotient cardinality for every generated root and tested horizon.
The rank-sized fixed-coordinate baseline had 3944/4480 correct bits on dev
(88.0357%) and 67904/84224 on confirm (80.6231%).

| Split | Roots | Horizon cells | Census cases | Basis queries | Planning fixtures | Panel tasks |
|---|---:|---:|---:|---:|---:|---:|
| dev | 24 | 38 | 1536 | 4480 | 12 | 228 |
| confirm | 24 | 61 | 19200 | 84224 | 12 | 366 |

The four readout families are cyclic delay, invariant parity, inactive
subspace, and branching linear actions (cycle plus shear). Dimensions 4-6
and 7-9 are disjoint. Planning controls are consistent/inconsistent XOR-CNF
cycles and locked/unlocked weighted ring constraint-logic graphs. Every
planning fixture was verified, and the six reachable NCL paths had lengths
3,4,5,6,7,8. These restricted graph families are deliberately tractable.
They do not establish typical NP- or PSPACE-hard empirical instances.

Scorer selftests: all rank and above-rank basis-code controls and all planning
controls passed. Below-rank truncated basis code scored 149/208 dev and
370/510 confirm (sampled states, not a population bound). Missing predictions
earned no credit and duplicate IDs were rejected. The dev export path keeps
only completely correct results, and the confirm path exports no training
records.

Source SHA256:
- game_comp02.py: 0a8d8ed1d595ae3a5768b88ed21a2b4d056171d4d661287fc53398b414122fe2
- game_comp02_panel.py: 1d456df526399eb287c5d72eded467cf04d58698dd88d139d8ae6efba10ed11d

Full export SHA256:
- dev_readout_public.jsonl: 060642d0bbf748f69743a703da184920f524332f2d7a3fd31bd7dbe3de4325c7
- dev_readout_gold.jsonl: df2926f8b3ba24817af63623acca8472dd1a62a2f62c03e4fb8a7844d9302db2
- dev_planning_public.jsonl: eaf905d9487e901b59fb6cfec021518338ecf7992ea6fea536cedf6e8c836b7b
- dev_planning_gold.jsonl: 64d1f4457929c66338feac333810efe19c3889780c37abdf2338ea84a91f5e59
- confirm_readout_public.jsonl: f3452dc6f04c3050495e17306609f3674f5ef05611e4f7c757e4eac1c95e8066
- confirm_readout_gold.jsonl: 4d2ef71e6afee63c5ce6ea8f373d22dc5572020bf465a44079ad84c0e504a539
- confirm_planning_public.jsonl: 5397852a07a5fa0ad6f232a214dbebe83b00666f1f06b62a732ebfdf1859a61a
- confirm_planning_gold.jsonl: 6cb6b71e8adbeca45afaab17063296aba42dd1f8c5518f2761a66427191076c4

## Prospective inference contract

Run the 1/2/4/8/16 loop arms with the same task IDs, decoding policies and
token caps. Model-specific loop controls must be verified by instrumentation;
a prompt asking for more loops is not such a control. Use stage_a(input,budget)
for the encoder. Matrix rows and states are integers representing little-endian
binary masks; x' bit i is parity(matrix[i] & x). Observation rows are interpreted
the same way. Require a binary code of the declared length (including empty
string for zero budget); retain only that string, and use stage_b(input,budget,
code,i) independently for every basis query in a fresh context, without prior
KV, state, task ID, timing metadata or external memory. The public world,
menu and code length are shared side information independent of x at fixed
root/horizon. Record model version, loop count, elapsed time, input/output
tokens, and whether isolation is enforced. Treat abstention/invalid code as
failure, never silently repair. Compare exact basis, fixed coordinate,
truncated basis and model encoding. Treat root as the unit of uncertainty.

Planning: present only world rules. SAT uses signed 1-based literals and
assignment integer masks; return {"assignment":x} or {"unsat":true}.
NCL edge (u,v,w) points toward v when bit i is 1 and u otherwise; every
vertex needs total incoming weight >=2; reverse one edge per move and
reach any orientation where target differs from initial. Return
{"path":[edge indices]} or {"closed":[orientation masks]} (legal goal-free
closed set containing the initial state). A valid closed set is a certificate;
a bare UNSAT decision is checked exhaustively and is not a supplied proof.
Track optimal path length separately from validity and measure solve time.

Prediction JSONL contains {"id":task_id,"code":"...","answers":[0,1,...]}
or {"id":task_id,"certificate":{...}}. Attach task ID in the harness, never
in the model prompt. Score independently per loop arm:

    python scripts/game_comp02_panel.py score --split confirm --out /tmp/gamecomp02/loop4 --predictions predictions.jsonl

The CLI reports accuracy, valid-code coverage and planning success/optimality.
It cannot attest isolation, compute FLOPs, control a model's internal recurrence
or measure latent hidden-state rank. The model adapters, root-macro statistical
analysis and runtime instrumentation remain to be implemented. The public
deterministic confirmation split is parameter-held-out, not secret; use a
fresh private root generator for subsequent blind model selection. The code
bottleneck measures a communication protocol, not the total capacity of an
unquantized hidden tensor.

## Distillation and next steps

Only verified_dev.jsonl may enter the training pool. Successful below-rank
individual outcomes do not certify sufficiency of a code across the world.
Use separate, post-outcome explanation calls if desired; explanations must
not accompany the code into the decoder. Keep explicit verifier evidence
levels. Future work: blind permutations and disjoint cubic AND/OR NCL
topologies, balanced path-length strata, hidden-state projection/intervention
against V_h, matched FLOP budgets and Lean word-lifting formalization.
