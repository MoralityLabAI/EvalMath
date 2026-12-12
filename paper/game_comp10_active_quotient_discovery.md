# GAME-COMP-10: active discovery under a transition-query budget

Evidence: finite CPU experiments and independent product-graph receipt replay.
No model training, paid inference, Lean kernel checks or commercial game-engine
experiments.

## Partial information and certificates

Assume a known, enumerated finite state set S, a fixed action alphabet, and
known deterministic observations o(x). A query resets to a named state and
reveals the target of one previously unknown action edge. The learner stores
only revealed edges; repeated lookups into that cache cost nothing. Reset
access, the 64 initial observations, and CPU search effort are not charged.
This is an indexed-state transition-query interface, not the weaker
single-start membership-query setting of active automaton learning.

In the product graph, mark pairs with unequal immediate observations, and
repeatedly mark (x,y) when both action edges are known and their successor
pair is marked. Each mark supplies a concrete separating word, and the first
round in which it appears is the shortest separating word supported by the
revealed graph. Proof by induction on word length. A marked pair is truly
inequivalent under every deterministic completion of the partial table.
An unmarked pair is unresolved: lack of a witness is not equivalence.

A clique of marked pairs is a certified lower bound on the cardinality of
any exact behavioral quotient. Greedy coloring supplies a hypothesis with
no witnessed within-class contradictions, but can contain false merges,
false splits, and observed transition-closure conflicts. It does not certify
equivalence. At full table coverage, the distinction relation is precisely
the complement of continuation equivalence; its graph is complete
multipartite, so greedy coloring recovers the exact classes.

There is a simple obstruction to unrestricted early certification. If a
proposed class contains distinct states x,y and a missing transition from x,
then one can choose that unknown successor to have a different immediate
observation from y's successor (assign the latter if it is also unknown).
Provided at least two observations occur, this deterministic completion
violates the proposed equivalence while preserving every revealed edge.
Hence a partition with no singleton classes cannot be certified by an
incomplete table alone in the unrestricted deterministic setting. This
argument does not respect additional promises such as invertibility,
linearity or an exact known transition presentation. The tested worlds
are invertible, but the generic discovery policies do not use that promise.

For known linear transitions over GF(2)^b, each transition is determined
by the b basis-vector images, requiring b*m queries for m actions.
The extra zero checks used here test a necessary condition of linearity.
Additional validation can falsify a fitted linear hypothesis; finite sampled
validation cannot establish the promise itself.

## Frozen campaign

NumPy 2.3.5, six bits, 64 states, four actions. Four independent seeds for
each observability rank 2,3,5 and two labeling variants, for 24 roots.
Each world has a cyclic relevant-register action, two relevant shears,
and a nuisance update. Other nuisance updates cannot affect relevant
coordinates. Apply a random invertible linear scrambling of physical labels;
the opaque-label variant additionally permutes the state IDs arbitrarily.
Randomize action labels. Verify bijections, exact stable partition and
agreement with the hidden relevant-register equivalence. These are a small
family of synthetic generators, not a claim of general graph/topology
diversity. Paired seed variants are dependent.

All four generic policies start with the same 16-edge pilot, four random
states per action. Then:
- Uniform: sample an unqueried state/action edge.
- Walk: follow random actions and cached transitions, resetting after at most
  eight moves, falling back to an unqueried indexed edge if necessary.
- Adaptive suffix sweep: select the action with highest observed within-output
  successor discrimination rate, then complete its action column. Known
  suffix witnesses can be prepended to the completed action.
- Pair-targeted: compute a tentative greedy coloring and score missing edges
  by potential comparisons against known successors, weighted by witnessed
  successor distinction degree, emphasizing candidate same-class pairs.
  This is a heuristic for counterexample acquisition, not an optimal active
  automaton-learning algorithm.

At budgets 0,16,32,64,96,128,192,256 evaluate witnessed distinction coverage,
candidate partition errors, closure conflicts, explicit greedy clique lower
bounds, and complete-table certificate status. Learners do not access gold
partition, hidden rank, or unqueried edges. The evaluator computes the
gold partition and retrospectively checks hypothesis identification.
The suffix sweep and pair-targeted policies are not compute-matched; the
metric is unique environment transitions. No learned query surrogate yet.

The linear probe is a separate structural control. Query zero and all six
basis vectors per action (28 edges), then 16 distinct random validation
edges from the remainder. Evaluate the full reconstructed table and its
quotient. Interpret it as conditional on a linear-dynamics promise;
the opaque-label tests intentionally violate that promise.

## Results

Pooled fraction of true inequivalent pairs with a witnessed separating
word (percent), and exact hypothesis count across 24 worlds:

| Queries | Uniform coverage | Walk coverage | Suffix sweep coverage | Pair-targeted coverage | Uniform exact | Walk exact | Sweep exact | Targeted exact |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 57.83 | 57.83 | 57.83 | 57.83 | 0 | 0 | 0 | 0 |
| 16 | 57.99 | 57.99 | 57.99 | 57.99 | 0 | 0 | 0 | 0 |
| 32 | 58.64 | 58.74 | 60.61 | 59.23 | 0 | 0 | 0 | 0 |
| 64 | 61.52 | 62.11 | 79.58 | 63.30 | 0 | 0 | 0 | 0 |
| 96 | 66.67 | 68.11 | 94.64 | 69.89 | 0 | 0 | 18 | 2 |
| 128 | 74.43 | 76.28 | 96.23 | 78.87 | 0 | 0 | 19 | 4 |
| 192 | 93.08 | 92.65 | 96.54 | 95.34 | 7 | 8 | 21 | 17 |
| 256 | 100 | 100 | 100 | 100 | 24 | 24 | 24 | 24 |

At 96 queries the suffix sweep identifies 8/8 rank-two, 4/8 rank-three
and 6/8 rank-five quotients. It identifies 10/12 linearly labeled and
8/12 opaque-labeled worlds. The greedy clique reaches the true quotient
cardinality in 20/24 worlds at that budget; this gives a lower bound
on cardinality, not a certified partition. None of the incomplete-table
hypotheses is certified by the unrestricted certificate gate.

Linear probe: 12/12 linearly labeled worlds reconstructed exactly, with
zero observed violations and 12/12 exact quotient hypotheses. Under opaque
labels, 12/12 rejected by the 44 observed edges (zero checks included);
2661/3072 total table entries differ from the linear extrapolations, and
0/12 predicted partitions are exact. These results show value of the
correct structural promise and a misspecification control. They do not
measure how reliably an arbitrary nonlinearity would be detected.

All generic policies ultimately consume 256 transitions per root, 24576
charged generic queries in total, plus 1056 queries in the structural
control. Every recorded distinguishing witness was replayed using only
revealed edges (1007044 checks, repeated across policies and budgets).
The independent stdlib verifier reconstructs the table from each trace,
checks table hashes and trace agreement, uses reverse product-graph BFS
on the actual invertible transitions to regenerate every budget's
distinction relation, validates cliques, recomputes greedy coloring,
closure conflicts and gold comparison, and audits linear predictions
with an independent forward pair closure. All 768 budget records pass.
It checks recorded evidence rather than independently rerunning query
selection or regenerating the hidden worlds.

## Reproduce

    mkdir -p /tmp/gamecomp10
    OPENBLAS_NUM_THREADS=1 python scripts/game_comp10.py --out /tmp/gamecomp10/receipt.json
    python scripts/verify_game_comp10.py /tmp/gamecomp10/receipt.json

SHA256:
- game_comp10.py d1a9869d907a3efda949269624a8420d1c67fcd9b9415d40ce3d85ba5c78299e
- verify_game_comp10.py 4d38c1d9c86dc68e0dbec70d977761f133fc3a7eaaef934b185468033085443d
- receipt.json 9f684bfd1b363eed0bf366ce9bc66635f67fbda0a746dc3fc08b1f4732d1824f
- audit.json 641282ed6906c9f24effcb520fa6c3fd0ce71fc1c15fefc6b282c303389ef726

## GAME-COMP-11: learn to buy evidence

Train a query-selection surrogate on freshly generated development roots,
using only partial tables and observed distinctions as features. Label
candidate queries by their verified marginal witness gain and certificate
progress on development worlds. Compare cost-matched random, sweep,
pair-targeted and learned policies on frozen new confirmation generators.
Report both query count and CPU selection time. Add an active automaton
learning setting with only single-start reset/word membership queries and
explicit equivalence-oracle or bounded-conformance assumptions. Keep
structural hypothesis selection and falsification distinct from formal
certification. Export verified counterexample words, query decisions and
receipts for DataGoblin distillation after splitting roots; no training
data export from the current inspected confirmation-free census.
