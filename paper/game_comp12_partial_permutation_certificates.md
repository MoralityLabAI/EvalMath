# GAME-COMP-12: deterministic quotient certificates over partial permutations

Evidence: elementary proof, 216 discovery episodes on 72 finite worlds,
independent receipt verifier, exhaustive four-state completion census.
No trained query policy, Lean proof, commercial game-engine or transformer run.

## Exact universal closure criterion

Let p partition a finite set S, with N indexed states. Each action is promised
to be a permutation of S. Its known input/output pairs form a partial injection.
The unknown inputs may be bijectively matched to the unused outputs in any
order, independently for each action. The observation of every state is known
and must be constant on each partition block.

For a given action and block B with |B|>=2, collect the classes of its
observed successors; if any input of B is unqueried, also collect the classes
of ALL unused outputs. Universal closure holds iff this set contains exactly
one class for every such block. Singleton blocks always satisfy closure.
For a singleton, the successor class is forced exactly when its corresponding
set of possible classes contains one class. All non-singleton successor
classes are forced whenever closure holds.

Proof: sufficiency is immediate because all compatible outputs of each member
are in the same class. If two observed successors differ in class, they already
violate closure. If a known successor and an unused output differ, assign
that output to an unknown member; if the unused outputs themselves occupy
two classes and at least two members are unknown, assign one from each.
When just one member is unknown, some known member and unused output must
differ if the set has multiple classes. In every case these two assignments
are injective, and the remaining unknown inputs can be bijectively matched
with the remaining outputs. Thus a violating completion can be constructed.
The code returns an explicit such completion for a failed closure test.

Once universal closure holds, construct the partial quotient transition table
using only forced class transitions. If every pair of classes has an
observation-distinguishing word entirely in this forced table, the partition
is minimal for every compatible completion. Proof: closure implies
observational equivalence within each block by induction on words; the
distinguishing words imply inequivalence across blocks in every completion.
This is a sufficient minimality test. It need not characterize every
universally minimal partition when singleton transitions remain uncertain,
because different completions may have different distinguishing words.

## Exact minimum closure query count with known true partition

Let s_max be the largest block size and s_1 the number of singleton states.
For A independent permutation actions, the minimum number of state/action
queries required to prove universal closure, given the true congruence p
and the trusted permutation promise, is

    A * (N - max(s_max, s_1)).

Proof: a total permutation preserving p induces a surjective map on the
finite set of blocks, hence a bijection on blocks. It maps each block onto
its target block, of equal size. Consider any transcript certifying closure.
If an unqueried input lies in a non-singleton block, all unused outputs must
lie in its forced target class by the criterion above. For the true action,
all unqueried inputs therefore belong to that one source block, by bijective
block correspondence. At most s_max inputs can remain unqueried. If no
non-singleton member is unqueried, at most s_1 inputs remain. This gives
the lower bound for each action. Attain it by querying all inputs outside
a largest block, or querying all non-singleton members, whichever costs
less. In the first case all unused outputs lie in the corresponding
target block; in the second all unqueried sources are singletons.
Both certify closure. For equal-sized non-singleton blocks of size s,
the quotient transitions are all determined and the bound is A(N-s).
When p is also minimal, the forced quotient table then certifies minimality.
For mixed partitions, especially singleton-heavy partitions, closure alone
can be much cheaper than certifying minimality. The formula is not a
lower bound tightness claim for discovering unknown p or for arbitrary
minimality certification.

## Protocol and reproduction

From repository root:

    mkdir -p /tmp/gamecomp12
    OPENBLAS_NUM_THREADS=1 python scripts/game_comp12.py --out /tmp/gamecomp12/receipt.json
    python scripts/verify_game_comp12.py /tmp/gamecomp12/receipt.json

NumPy 2.3.5. Reuse GAME-COMP-11 world families with fresh seeds
71220..71223, 71230..71233, 71250..71253. Six binary registers, 64 physical
states, four permutation actions, known free observation table. Six families:
linear, affine, quadratic, opaque relabeling, 2-cell and 8-cell sparse
transposition perturbations. 72 worlds (12 per family), three policies
per world. Actual quotient may change from the base rank; worlds sharing
a base seed are related, not independent samples.

The two nonprivileged policies fit degree-one ANF candidates, refine the
predicted table to a proposed observation partition, and query until a
universal closure and forced-distinction certificate succeeds, an observed
closure conflict refutes the candidate, or a fully known table shows
nonminimality. On failure fit degree two, reusing already queried cells;
on another failure reconstruct the table and compute its minimal partition.
The target policy selects an action exhibiting a possible closure
violation, tries to query outside the largest remaining exempt source block
or singleton group; for minimality queries it favors completing an action.
Uniform chooses among remaining unresolved entries uniformly. Both infer the
last output of any action at no additional charge. They receive neither
true partition nor family in candidate selection. The known-partition
control receives the true partition and otherwise uses targeted querying.
The evaluator and oracle are in-process, not security-isolated. Complete
physical table baseline costs 4*(64-1)=252 queries under the permutation
promise. No probabilistic acceptance or degree promise is used for the
certificate. Structural hypotheses serve only to propose partitions.
One deterministic randomized stream per root and policy.

## Results

Every policy returned the correct minimal partition with a valid universal
certificate in every world, 216/216. Mean queries, 12 episodes per family
per policy; the known-partition control is privileged.

| Family | Target | Uniform | Known partition |
|---|---:|---:|---:|
| linear | 221.667 | 251.750 | 221.333 |
| affine | 221.667 | 251.750 | 221.333 |
| quadratic | 223.250 | 250.500 | 203.667 |
| opaque | 252.000 | 252.000 | 221.333 |
| sparse2 | 252.000 | 252.000 | 208.833 |
| sparse8 | 252.000 | 252.000 | 209.583 |
| all | 237.097 | 251.667 | 214.347 |

Target saves 1073 queries relative to complete reconstruction across its
72 runs; uniform saves 24, known-partition control saves 2711. Both
nonprivileged policies use exhaustive fallback on all opaque and sparse
worlds (36/72). Each accepted 25 first-degree and 11 second-degree
candidates directly; 59 stages ended in observed conflict and 24 in
nonminimality per policy. Thus the new certificate handles sparse
exceptions safely, but the proposal-and-fallback policy does not
efficiently discover their altered quotients. The known-partition
control achieves the exact closure bound on 46/72 worlds; target on
24/72. The bound averaged 157.78, much lower than actual certification
cost because many altered worlds have singleton-heavy quotients.

For the 24 linear/affine roots, means stratified by actual quotient size:

| Classes | Target | Uniform | Known partition / exact closure bound |
|---|---:|---:|---:|
| 4 | 193 | 252 | 192 |
| 8 | 224 | 251.5 | 224 |
| 32 | 248 | 251.75 | 248 |

## Independent audit

The verifier reconstructs partial injections from charged traces, checks
against the full truth, and independently tests universal closure by
enumerating feasible distinct successor pairs. It derives all forced
quotient transitions and checks distinction using a reverse product graph.
It also verifies recorded closure counterexamples against the prefix
transcript and independently compares the final equivalence relation
against complete-world observations. 216 certificates, 50624 charged
queries, 310 stages, 211 recorded compatible violating completions and
145653 distinguished class pairs passed.

An independent small census enumerates every distinct partial permutation
on four states (209), every partition (15), and every compatible full
permutation. 3135 partial/partition cases, 5760 enumerated completion
checks, 2269 constructive counterexamples and 120 optimal closure-bound
checks passed. The receipt audit does not rerun the exact query-policy
decision or reconstruct every intermediate candidate interpolation; it
checks soundness of final certificates and recorded conflicts and witnesses.
The tiny census tests the closure criterion, not completeness of the
forced-word minimality condition.

SHA256:
- game_comp12.py ffa55d6ed10db4df93e677cd319043aa79e684046f8a4d44af7c87cedf9d6ef6
- verify_game_comp12.py 05f1d8f9f620b9f836929cac9a29dd83e347c4cfc0f120893067dd0f4550c109
- receipt.json ef0dd3f11ab439cbc61206cfb6cd507e7d7124e67d2ce6de5347eef2dbdf2ff0
- audit.json 75f7c907e300237f6e48249a4b7367c4163118d606512fae2724092b1ab5e22c

## GAME-COMP-13: sparse-exception repair and complete minimality tests

Replace wholesale fallback after a closure violation with selective repair:
retain the structural transition prior as a proposal, learn an exception
set from observed disagreements, and update the candidate partition by
propagating witnessed distinctions backwards. Compare against the existing
fallback with matched fresh worlds and exact certificate scoring. For
singleton-heavy partitions, investigate a complete universal-minimality
test: search for a compatible permutation completion admitting a proper
observation-preserving coarsening of the proposed partition. If found,
produce a completion and coarser congruence as a counterexample. If not,
a sound finite proof of infeasibility certifies universal minimality.
Start with exhaustive tiny worlds, then compare constraint-based search
against the sufficient forced-word criterion. Charge query count and
verification compute separately. This follow-up is not implemented here.
