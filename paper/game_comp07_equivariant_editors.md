# GAME-COMP-07: learned latent editors and action conjugation

Evidence: three freshly fitted CPU GRU backbones, nine learned editors, exact
finite simulator and aggregate receipt audit. No Lean proof or transformer run.

## Mathematical contract

For physical states x in F_2^b, define the exact edit L_delta(x)=x+delta.
For a linear physical transition A, A L_delta = L_(A delta) A, by
distributivity. More generally, for word w, A_w L_delta =
L_(A_w delta) A_w. Thus exact single-action equivariance composes by induction.
If a latent decoder D obeys D(T_A(h))=A D(h) on an edit-closed domain and
D(E(h,delta))=D(h)+delta, both edit orders agree in decoded semantics.
Equality of latent vectors is stronger than this requirement: they may differ
inside a decoder fibre. Conversely, exact latent equivariance without an
edit-correctness condition is insufficient; the identity editor
E(h,delta)=h commutes with every transition. Latent MSE can also penalize
semantically irrelevant differences. The empirical regularizer below
does not enforce exact equivariance or identify a causal representation.

For the decoded-exact control, let x be the true current state and
e=D(h)+x the decoder error. The predicted edited continuation is
A_w(D(h)+delta), while the true edited continuation is A_w(x+delta).
Their difference is exactly A_w e, independent of delta. Every primitive
here is invertible, so full-vector correctness after any nonempty word
is equivalent to e=0. This gives a precise bottleneck target: improve
the current state decoder, then execute exact known dynamics. The control
uses a privileged symbolic simulator, and its conditional joint score is
not the probability of full-vector correctness because the scorer omits
originally incorrect baseline observations.

## Frozen protocol

    for seed in 70711 70712 70713; do
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp07.py --seed "$seed" --out "/tmp/gamecomp07/$seed.json"
    done

PyTorch 2.10.0+cpu and NumPy 2.3.5. 15 connected six-register, nine-edge
graphs, canonicalized under all 720 permutations; 8 train, 3 dev, 4
confirm. Nine-edge classes are disjoint from the previous eight-edge
families, but all primitive actions occur in training. Train one 48-unit
GAME-COMP-05 recurrent backbone per seed for 1800 AdamW steps. Freeze it.
For each backbone fit three residual MLP editors (54 -> 96 -> 48, tanh,
with exact no-op for zero delta). Each receives 700 AdamW steps, batch
128, LR .003, same initialization and training batches. Sample uniformly
nonzero initial delta, uniformly sampled source state and prefix depth
0..4, train-only graph actions; replay donor from altered initial state.
All arms execute the same loss branches (zero weights where disabled):
- align: mean of source and next-action donor latent MSE;
- semantic: align plus .5 times mean BCE of edited decoded physical state
  at those two locations;
- equivariant: semantic plus MSE between transition-after-edit and
  edit-after-transition with transformed delta.

Each seed uses the same radius across editors and Gauss-Newton: 1.5
times median of all nonzero source/donor latent distances over 24
training prefix settings. Radius values 8.7607, 8.5647, 8.7127.
This is a different radius calibration than GAME-COMP-06 and raw
between-campaign results are not a controlled comparison. Matched
editor training steps and graphs do not establish matched measured
FLOPs or total lifecycle cost against iterative editing.
No model or loss was selected on confirmation. All weights fixed.
The dev split is reported separately, not used for selection.

Confirm: each of four roots, three prefix depths (0,2,4), twelve
random initial states, twelve requested changes (six single bits,
six cyclic adjacent pairs). Both types occur in the training delta
distribution; double edits are not held-out delta types. Evaluate
48 queries over four length-two and four length-four words (withheld
from the one-action Gauss-Newton objective; words may occur in training).
The editor sees only h and delta at inference. Additional controls:
no patch, whole donor, six-step Gauss-Newton with full independent
basis and same radius, random direction and cyclically shifted wrong
delta matched to equivariant editor norm. The decoder-exact hybrid
thresholds the frozen neural head once, XORs the requested delta,
and uses known exact dynamics thereafter. Physical-state oracle
uses the actual state. Both symbolic controls have access to the
known simulator, and no neural continuation is used in these controls.

## Confirmation results

Three seeds, 5400 backbone and 6300 editor AdamW steps. 5184 intervention
cases and 248832 future observations per arm; 223872 clean-correct
observations (89.97%), 67215 affected and 156657 unaffected among them,
27030 novel-row affected, 5180 joint-eligible cases. Joint means every
originally correct observation agrees with counterfactual truth and
at least one clean-correct observation should change. All arms share
the same unedited neural baseline and eligible support.

| Arm | Affected /67215 | Novel affected /27030 | Unaffected /156657 | Joint /5180 | All bits /248832 |
|---|---:|---:|---:|---:|---:|
| none | 0 | 0 | 156657 | 0 | 166446 |
| whole donor | 60143 | 21693 | 149384 | 805 | 225326 |
| Gauss-Newton | 50766 | 14328 | 144475 | 162 | 207101 |
| align | 56357 | 19016 | 139944 | 201 | 209413 |
| semantic | 56815 | 18657 | 139280 | 145 | 208671 |
| equivariant | 54794 | 17373 | 135089 | 60 | 202029 |
| random | 10870 | 6456 | 136715 | 5 | 159905 |
| wrong delta | 26962 | 11797 | 106436 | 0 | 145245 |
| decoded exact | 65815 | 25957 | 154469 | 4316 | 237492 |
| oracle | 67215 | 27030 | 156657 | 5180 | 248832 |

| Editor | Multi-action latent commutation RMS per component | Decoded agreement /248832 | Mean patch norm |
|---|---:|---:|---:|
| align | .38712 | 201776 | 3.9588 |
| semantic | .40766 | 205863 | 3.8973 |
| equivariant | .38029 | 200294 | 3.8075 |

The equivariant editor improves latent RMS slightly relative to alignment,
while decoded agreement and joint transport worsen. It loses to alignment
on joint success in every seed (17 vs 54, 17 vs 71, 26 vs 76).
Mean patch norm also differs; norm-matched controls match only the
equivariant editor. The residual identity-like behavior is a possible
failure mode, not established as the empirical cause. The learned
alignment editor improves novel affected correction over Gauss-Newton
(70.35% vs 53.01%), at the expense of unaffected preservation
(89.33% vs 92.22%). Joint 3.88% vs 3.13%; only 201 vs 162 cases.

| Arm | Single-bit joint /2588 | Double-bit joint /2592 |
|---|---:|---:|
| donor | 475 | 330 |
| Gauss-Newton | 119 | 43 |
| align | 100 | 101 |
| semantic | 56 | 89 |
| equivariant | 20 | 40 |
| decoded exact | 2156 | 2160 |

| Prefix depth | Clean /82944 | Joint eligible | Whole donor joint | Align joint | Equivariant joint | Decoded exact joint |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 79860 | 1728 | 527 | 65 | 17 | 1728 |
| 2 | 73068 | 1726 | 176 | 50 | 14 | 1222 |
| 4 | 70944 | 1726 | 102 | 86 | 29 | 1366 |

The strongest non-oracle control is decoded exact: 83.32% conditional
joint and 95.44% absolute observation accuracy. It substitutes exact
dynamics rather than learning a superior latent edit. The depth-zero
conditional joint score is perfect, while recurrent prefix states
can contain readout errors; depth 4 is not monotonically worse than
depth 2. The experiment motivates a semantic bottleneck, not a claim
that symbolic computation is generally available in arbitrary tasks.

## Evidence and limits

Source SHA256 game_comp07.py:
2b3acf5a63a602176641f59056cabf86aa09cacc1f40b6af213fa2c5f39fd06c
Base game_comp05.py SHA256:
f35cccb9cf4aa43b946915b5d5af6e1f56b166906ab275e6964c728f56739dc1
Manifest SHA256 f7cd979bd558e120d7d9925ffeca27568ab61c13aa5fd5a1edcad40e3b5c8d75
Combined local receipt SHA256 3da8699f143e3e3536ebe688ac447018de928e174b63e1ad77843eb1312aa65f

All physical truth and requested query flips were cross-checked by direct
word replay against row-mask parity. The oracle passed all joint cases.
Local aggregation checked each arm's root/depth sum, shared clean support
and single/double subtotal equality. The JSON contains counters and training
loss logs, not per-case readout vectors or trained checkpoints. No independent
neural replay or per-case transport decomposition in this campaign.
No paid model calls or GPU. Four roots and three seeds, dependent cases;
no independent-case significance claim. The one fixed equivariance weight
does not falsify all possible equivariant editors. No semantic-only arm or
standalone equivariance arm, and no loss-weight sweep.

## GAME-COMP-08: semantic recanonicalization

Keep the recurrent backbone and exact physical oracle, but test a bridge
that decodes to canonical semantic coordinates and re-embeds into a latent
state, with learned dynamics thereafter. Separate the exact simulator from
the recurrent state: compare decode/edit/re-encode at edit time, periodic
decode/re-encode during action execution, learned binary transition, exact
binary transition, and oracle. Train canonical reconstruction across prefix
histories and enforce decoder-fibre or semantic equivalence instead of
pointwise latent donor MSE. Measure current decoder accuracy, per-step
transport error, reconstruction distortion and actual CPU cost. Use fixed
known semantic coordinates only in the positive control, then test
learned low-rank coordinates in partial-observability worlds. Freeze new
topologies and use matched seeds, query counts and budgets.
