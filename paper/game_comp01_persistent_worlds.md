# GAME-COMP-01: persistent-world continuation quotients

Evidence: elementary mathematical proofs plus finite executable checks, 2026-11-29.
No model inference, Lean verification, or commercial game-engine experiment.

## Motivation and scope

Demaine, Viglietta and Williams show how forgetting distant sprites changes the
complexity of generalized Mario under an explicitly encoded level model:
https://erikdemaine.org/papers/Mario_FUN2016/ .
The 2024 door-gadget and unbounded-counter results extend this story:
https://erikdemaine.org/papers/MarioDoors_FUN2024/ and
https://erikdemaine.org/papers/MarioUndecidable_FUN2024/ .
For nondeterministic constraint logic see Hearn and Demaine:
https://erikdemaine.org/papers/NCL_TCS/ .
GTA VI is motivation only; no complexity classification for that engine is asserted.

## Theorems

Let S be a finite set, A an explicit finite action alphabet, T a partial
deterministic transition function S x A -> S, and g a Boolean goal predicate.
A congruence preserves g, enabled actions and successor classes for every action.
The quotient preserves every executable action word, its final goal status,
reachability, and shortest goal distance (including infinity). Proof: induction
on word length lifts and projects every action, using the enabled-action condition.
The coarsest such congruence is equality of all continuation observations:
whether an action word is executable and, if so, its final goal status. Starting
with the goal partition, split by current class and successor class (including
a distinct disabled symbol). Each strict split increases the class count;
induction shows that after k rounds the partition separates exactly the
observations through length k. A stable partition is a congruence and every
congruence refines it.

For an explicitly encoded world of input size n, assume at most poly(n) local
configurations and b persistent binary flags. Given polynomial-time transition
evaluation and polynomially many enumerable actions, explicit graph search takes
poly(n) * 2^b time. When b=O(log n), reachability is in P. When b=poly(n),
implicit nondeterministic reachability is in PSPACE: a simple witness path is
shorter than the state count and a state plus a step counter uses polynomial
space. Savitch's theorem gives deterministic PSPACE membership.
These are upper bounds, not a hardness classification for arbitrary worlds.

### Exact memory separation

Fix m action indices and b retained bits (1 <= b <= m). Live state x is a b-bit
register, plus accepting and rejecting terminal states. Flip i toggles bit i
when retained and is a self-loop otherwise. An indexed probe i terminates with
acceptance exactly when x_i=1; dropped bits read zero. A parity probe at any
index accepts exactly when the retained register has odd parity.

In the indexed world, distinct live states disagree on some retained bit and
that probe separates them. Terminals differ by goal status; terminal and live
states differ by enabled actions. Thus the coarsest quotient has 2^b+2 classes.
In the parity world, parity determines every probe outcome and every successor
parity. Even and odd differ on a probe, and both terminals remain distinct.
Hence the coarsest quotient has exactly four classes for all b>=1.

For a b-bit counter with a single increment action, enabled until the all-ones
goal, states with different remaining distances are distinguishable by a
finite increment word. Its quotient has 2^b classes and the zero-start
shortest goal path has length 2^b-1. The counter itself has an easy closed-form
solution; long paths alone do not prove PSPACE-hardness.

### EvalMath readout bound

Under uniform x in {0,1}^b, with an independent uniform query i among retained
indices and a pre-query deterministic encoding Z=f(x) of at most M distinct
symbols, an exact indexed decoder requires M>=2^b. With average bit error e
for an optimal decoder, entropy gives

    log2 M >= I(X; Z) = b-H(X|Z) >= b(1-h2(e)).

Indeed H(X|Z)<=sum_i H(X_i|Z)<=sum_i h2(e_i)<=b h2(e).
For the fixed policy of retaining r coordinates and guessing the remainder,
accuracy is exactly (b+r)/(2b). This is a baseline, not a general optimum for
r-bit lossy encoders. The parity readout needs just one bit. The bound assumes
a single encoding before seeing the query and excludes external side channels.

## Complexity-positive families

The succinct SAT world chooses assignments one variable at a time and accepts
exactly satisfying assignments. Its reachability problem is NP-complete by
the identity reduction from CNF-SAT; a witness has n choices.
The explicit oracle expands the assignment tree and is exponential in n.

NCL worlds encode each weighted edge by its orientation, allow reversal of
one edge while keeping inflow at every vertex at least 2, and accept when a
designated edge has reversed relative to the start. This implements the
standard configuration-to-edge NCL decision problem. The general succinct
family inherits its PSPACE-completeness. The small fixtures are smoke tests;
they do not demonstrate typical-case hardness or difficult reductions.

## Reproduce the finite pilot

From repo root, Python 3.10+ and standard library only:

    python scripts/game_comp01.py
    python scripts/game_comp01_hardness.py

First receipt: 28 parameter cells (indexed/parity b=1..10, counter b=1..8,
m=12), 593 independent product-graph pair checks (b<=4),
4,642 concrete/quotient certificate pairs across all starts; two forged
certificates rejected. SHA256 of game_comp01.py:
a782d158a4098d09130c26ebe2a7cf6ae5279a5ace0691e2e98bac4bd5f5ab91

At b=10 the indexed world has 1,026 states/classes; parity has 1,026 states
and 4 classes, a 256.5x reduction. At b=8 the counter has 256 states/classes
and distance 255. At b=4, indexed/parity have 18 states and 18/4 classes.

Second receipt, SHA256 of game_comp01_hardness.py:
545e473f4ddcbac78f7720ca6ff56ecc12c9663afa8173776ae1b33821cc715c

| Fixture | States | Classes | Solvable | Certificate |
|---|---:|---:|---|---|
| SAT | 15 | 8 | yes | actions 0,1,0 |
| UNSAT | 15 | 4 | no | closed set of all 15 states |
| OR parallel NCL | 6 | 6 | yes | actions 1,0 |
| AND locked NCL | 2 | 2 | no | closed singleton 0 |

The verifier checks goal-reaching paths and closed goal-free sets containing
the start. Shortest distances are compared via BFS; the path verifier alone
does not certify optimality. The oracle expects well-formed trusted graph
and certificate structures and is not a hardened untrusted-input parser.
Explicit quotient computation itself can be exponential in succinct input
size. This pilot claims semantic compression, not end-to-end speedup.

## Prospective gym: GAME-COMP-02

1. Freeze matched roots, with split-disjoint graph topologies and permutations.
   Generate bounded memory, full persistent state, and parity/count/symmetry
   workloads. Include separate observation-only aliasing: changing physical
   world transitions is a different intervention from hiding state from a model.
2. Hold the underlying world fixed while varying the encoder, recurrence budget,
   and action horizon. Compare full-state, fixed-coordinate, random hashed,
   exact quotient, and learned encoders. Keep the oracle's goal and transition
   graph in separate gold; public tasks contain only instance rules, current
   state or declared observation, and permitted action interface.
3. Start with SAT and NCL small exact enumeration. Add graph-disjoint
   AND/OR constructions, satisfiable/unsatisfiable and reachable/unreachable
   balanced within feasible strata. Record exact distance, reachable component
   size, action-label congruence violations, minimum distinguishing suffix,
   success, replay-validity, abstentions, inference tokens and time. Distinguish
   proof length from solving time. Freeze solve budgets before evaluating models.
4. For the looped-transformer arm sweep 1,2,4,8,16 loops at matched input and
   output conditions. Match inference FLOPs separately from loop count. Compare
   recurrent state probes against the known indexed and parity readout floors.
   For any abstract action plan, lift and replay it on the concrete world.
5. Distillation records should include rules, query/goal, action proof or
   closed-set certificate, and verifier result. Require explanations of the
   decisive persistent flags and any proposed quotient, then verify the claimed
   equivalence on finite reachable closures. Never label timeouts as impossible.
   Evaluate unseen graphs separately; no model training or API calls in Stage 01.

Candidate formalization: a Lean theorem for action-labelled congruence
word lifting, an indexed-memory injectivity lemma, a parity congruence
and the finite-state bound. Formalization remains future work.
