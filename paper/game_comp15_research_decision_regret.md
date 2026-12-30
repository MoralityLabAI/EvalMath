# GAME-COMP-15: matched research-decision regret

Evidence: 72 synthetic worlds, 250 transcript checkpoints, 1736 completed
CPU continuation rollouts, independent final-certificate audit, and a small
development-fitted decision policy evaluated on disjoint confirmation seeds.
No LLM inference, Lean proof, or transformer experiment.

## Decision contract

A research state consists of an indexed finite observation table, a partial
injection for each action, and a trusted permutation promise. The hidden
transition table is available to the oracle and evaluator, not to the
decision policy. Define a fixed menu of applicable first decisions and a
fixed continuation policy. For a decision a and continuation random stream
s, let Q(a,s) count additional revealed transitions and V(a,s) count
coarsening DFS nodes, from this transcript to a valid minimality certificate.
The sampled cost is

    C_lambda(a) = mean_s [Q(a,s) + lambda V(a,s)].

The retrospective menu regret of a chosen action a is C_lambda(a) minus
min_b C_lambda(b) over applicable actions. This is a finite sampled policy
comparison: the minimum is over a restricted menu and two continuation
streams, not all possible adaptive query strategies or an expected-cost
optimum. Different decisions can consume a shared seed's random draws
differently. Every terminal certificate must be independently verified.
A small cost does not excuse an invalid certificate.

## Protocol

Fresh six-register GAME-COMP-11 worlds with base ranks 2, 3, 5 and
four seeds per rank (71520..71523, 71530..71533, 71550..71553).
Each seed generates six related variants: linear, affine, quadratic,
opaque, sparse2, sparse8. Seeds j=0,1 are development; j=2,3 are
confirmation. 36 worlds per split, six independent base seed groups
per split. Related variants and transcript checkpoints are dependent.

Construct a baseline transcript by fitting the affine prior and running
GAME-COMP-13 forward-only repair. Sample undecided states at 64,128,192
charged queries and the first universally closed state that lacks a
forward minimality certificate (deduplicate coincident checkpoints).
States after successful certification are omitted. This produces 125
decision states per split, 250 total; 118 support a proof attempt.
Every decision begins with the same prefix, same observations and same
affine fitting entries. Available first actions:

- query: acquire one transition using GAME-COMP-12 targeted rule.
- quadratic: acquire missing degree-two fitting entries and retain
  the resulting quadratic prior for the remainder of this branch.
- prove (only when the candidate is universally closed): run the
  GAME-COMP-14 propagated checker with cap 64 nodes, immediately stop
  on a certificate, query a cell distinguishing a refuting completion
  from the repaired candidate on refutation, otherwise query using
  the ordinary target rule.
- finish: query all remaining cells except each action's inferable
  last entry; refine the complete table.

Except for successful proof or exhaustive completion, every branch
continues with the same forward-only repair and targeted query rule
using its chosen prior. Two continuation streams per decision/action,
seed = root_seed*10000 + prefix_length*10 + rep. Proof is applicable
for 118 states, thus 2*(250*3+118)=1736 rollouts. The remaining cost
excludes the common prefix and counts the actual newly revealed cells;
last permutation entries are free. Times include prefix reconstruction,
branch execution and terminal certification, not the learned decision
model's prediction or training costs. No measured isolated CPU or
environment latency. No sequential learned policy rollout: the trained
policy selects one branch at a held-out checkpoint and the recorded
continuations evaluate that choice.

## Learned policy

Fifteen features reconstructed solely from the observed transcript:
queries, predicted quotient classes, largest class, singleton count,
unknown cells, min/max unknown per action, total affine contradictions,
low-weight contradictions, missing quadratic entries, repair cells,
universal closure flag, number of forced quotient transitions (zero
when closure fails), forward and inverse witnessed pair fractions.
No root ID, family, base rank, true partition, or unobserved transition
appears in the feature vector. Compute both distinction fractions only
when universally closed. All features and applicability are checked
again from the prefix by the analyzer.

Fit separate two-output ExtraTrees regressors for query, quadratic,
and prove, using only the applicable development states and mean
two-stream labels. Outputs are query savings relative to the known
remaining exhaustive cost (252 minus prefix length) and DFS node cost.
24 trees per model, max depth 4, min leaf 4, seed 71599; fixed
hyperparameters, no confirmation tuning. Finish cost is known exactly.
At each of four node prices lambda={0,.05,.25,1}, clip predicted
savings to [0,remaining] and nodes to [0,64], then choose the minimum
predicted cost with a fixed menu-order tie break. Train the models once;
no retraining across prices.

Baselines: fixed query, quadratic and finish; adaptive heuristic
chooses quadratic on any observed low-weight affine contradiction,
otherwise query; proof-if-closed tries prove if applicable and
otherwise uses adaptive; free-inverse tries prove only if all pairs
are already separated by inverse-augmented witnesses and otherwise
uses adaptive. Hindsight picks the lowest observed mean cost from
the menu using confirmation outcomes and is a retrospective reference,
not a deployable policy. The cost proxy does not charge all CPU work.
All comparisons on the same decision states and rollouts.

## Confirmation results

125 held-out states, 36 worlds. At lambda=0:

| Policy | Mean additional queries | Mean regret | Zero-regret decisions |
|---|---:|---:|---:|
| finish | 132.176 | 23.920 | 7 |
| quadratic | 113.692 | 5.436 | 46 |
| proof_if_closed | 111.072 | 2.816 | 77 |
| adaptive | 111.036 | 2.780 | 75 |
| free_inverse | 110.996 | 2.740 | 76 |
| query | 110.912 | 2.656 | 78 |
| learned | 109.768 | 1.512 | 85 |
| hindsight | 108.256 | 0 | 125 |

The learned policy saves 1.144 additional queries per decision versus
query, or 43.07% of its observed menu regret. Root-macro mean cost is
108.2049 versus 109.1979 for query, so the improvement is not solely
a result of unequal checkpoint counts. On development, learned cost
103.992, query 105.080, hindsight 102.996. Development is training
performance, not an independent evaluation.

| Node price | Query cost | Proof-if-closed cost | Learned cost | Hindsight cost | Learned proof decisions |
|---:|---:|---:|---:|---:|---:|
| 0 | 110.912 | 111.072 | 109.768 | 108.256 | 18 |
| .05 | 110.912 | 111.332 | 109.790 | 108.278 | 16 |
| .25 | 110.912 | 112.370 | 109.956 | 108.350 | 12 |
| 1 | 110.912 | 116.264 | 110.468 | 108.568 | 6 |

At zero price the learner chooses 99 query, 8 quadratic and 18 proof
branches. At price one: 109 query, 10 quadratic and 6 proof. Mean nodes
fall from .72 to .04. Confirmation family means at price zero:
linear/affine 105 for both learner and query; quadratic 113.646 vs
116.208; opaque 148.750 vs 148.729; sparse2 85.636 vs 87.727;
sparse8 94.761 vs 96.326. This is a small positive result on fresh
seeds of known generators, not unseen-world-family transfer. No
independent-case significance claim.

Local descriptive timing at price zero: mean branch seconds finish
.0040, learned .2102, query .2217, proof-if-closed .2229. Environment
queries are cheap in this simulator, so exhaustive completion is much
faster in measured local time than the compute-heavy repair strategies.
The learned model's inference cost is excluded. The savings of
22.408 queries over finish would offset the roughly .206-second
branch-time difference at about 9.2 ms of additional external cost per
query, under a simple additive cost model and these noisy timings.
This is an illustrative break-even estimate, not a measured deployment
latency guarantee. The node-price comparison is a distinct cost proxy.

## Evidence and reproduction

From repo root, with NumPy and scikit-learn:

    mkdir -p /tmp/gamecomp15
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/game_comp15.py --out /tmp/gamecomp15/receipt.json --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/analyze_game_comp15.py /tmp/gamecomp15/receipt.json --out /tmp/gamecomp15/audit.json --export /tmp/gamecomp15/verified_dev.jsonl

NumPy 2.3.5, scikit-learn 1.8.0. All 1736 completed rollouts independently
audited: 201423 charged extension cells, 1118 distinct final
certificate/transcript combinations (1106 forward, 3 inverse,
9 coarsening); all match the true quotient and satisfy universal
closure and minimality. Final coarsening audits used 8973 independent
search nodes. 236 attempted proof rollouts: 24 certified, 192 refuted,
20 unknown, 2448 charged proof nodes overall. The audit checks recorded
queries, feature reconstruction, applicability, matched seeds, node
bounds and final certificates; it does not independently rerun every
intermediate branch decision or search node. Full rollout traces are
in the receipt.

125 development-only JSONL decision records, each with task observations,
known transition transcript, available decision menu, proof cap and
features; targets contain both audited rollout costs per action and
their means. No confirmation records or hidden table in the training
export. Root grouping identifiers are metadata, not inputs to the
learner. Labels are empirical continuation costs under the specified
policy. A low-cost action is not a globally optimal strategy.

SHA256:
- game_comp15.py 0c85b44bd8d507f787756b20170f2884f2d6bc27c092bce28c9b66f84a18f13a
- analyze_game_comp15.py f0bd931cb48746a160fdc1634a48f3bb73b88f74ee5d3039028c8bc54817523d
- receipt.json dcda9f183c7d126306d1477fb5c41cb9e76cef532ba0036b008423ba27debc69
- audit.json 42a6e051ea098b09b7f4207193fe8065cefb65a30868efcf144e84b03660a1d9
- verified_dev.jsonl 44983d6156936af250a8b1b5c1d7b4ab1763ae4b0f1a79a23853c0101f0cd229

The container streaming launcher was unavailable; ordinary local CPU
batch execution succeeded. A NumPy integer report serialization error
was fixed after the first successful certificate audit; the analyzer
was rerun successfully. Elapsed times are nondeterministic. Zero paid
model calls and GPU use.

## GAME-COMP-16

Evaluate a sequential policy, not one-shot branch selection. Introduce
new world families (nonlinear structured dynamics, noisy priors, hidden
exception locations) and explicit costly query interfaces. Train on
development trajectories with multiple decision points and freeze a
confirmation policy before generating confirmation rollouts. Compare
against receding-horizon, fixed rules, and cheap symbolic certificates.
Charge all measured policy/verification computation separately from
environment calls. Include family-held-out splits and a fresh root-level
evaluation; estimate regret against stronger bounded search rather than
two-stream hindsight. Export checked decisions for DataGoblin, with
task/outcome separation and prospective evaluation roots excluded.
