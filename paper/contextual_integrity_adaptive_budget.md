# EVAL-CI-03: Adaptive verification under realized query budgets (v0.1)

Extends EVAL-CI-01/02 and the finite contextual observability model in
[contextual_integrity_evidence.md](contextual_integrity_evidence.md).
Evidence status: mathematical derivation and exact finite enumeration, not
empirical or kernel-verified for the CI-03 recurrence. CI-02 Lean remains
pending after the original failed build. No deployment claim.

## Single request

Let p(w), q(w) be nonnegative **joint** class-conditional masses on a
finite set of possible evidence vectors w, each normalized to one.
For equal class priors, divide all class-conditional summed losses by two.
The experiment represents masses by integers with sum 4 per class and
costs by quarter-units; expected-loss denominator is 32.

A history h assigns observed values to queried sources. P_h and Q_h
are the compatible class masses and M_h = P_h+Q_h.
A source s has positive integer resource charge u_s and nonnegative
per-unit probability-mass fee k_s. Query budget b is pathwise, not an
expectation. Query each source at most once. Evidence sources may be
arbitrarily correlated. No independence between sources is assumed.
Terminal defer costs c M_h; allow costs Q_h; deny costs P_h.

S(h) = min(P_h,Q_h,c M_h).

V(h,b) = min { S(h), min_{s unqueried, u_s <= b}
    [ k_s M_h + sum_y V(h extended by s=y, b-u_s) ] }.

The inner minimum over no feasible query is omitted. For an empty
history V is the summed class-conditional optimum; divide by 2 for
equal-prior expected loss. Proof by induction on remaining unqueried
sources: at a leaf the three terminal costs have the stated minimum.
Every feasible nonterminal policy either stops or chooses a source
and specifies a feasible subtree after each outcome. The inductive
lower bound applies to every subtree, even zero-mass branches. Choosing
a minimizing source and each minimizing continuation attains the
bound. Hence the recurrence gives a deterministic optimum. Random
mixtures respecting the cap on every path cannot beat this unconstrained
linear objective. Stop is selected first on ties in the fixture.
With a larger budget all old trees remain feasible, so V is nonincreasing.
A fixed subset strategy is one feasible adaptive tree; greedy is
another, with no optimality guarantee.

## Two independent requests, a shared cap

Known laws for requests 1 and 2 are independent; objectives add, and
budget B is consumed by the realized sequence of queries across both.
Use normalized prior-weighted masses in this paragraph so M at a
request root equals 1. Let W_2(b) be the standalone second-request
optimum at remaining budget b. At a first-request stop leaf h, the
optimal continuation cost is M_h W_2(b). Replace the first-request
terminal expression by S(h)+M_h W_2(b); the rest of the same recurrence
applies. Independence makes W_2 depend on b and the second law only.
By the induction above, this attains the two-request optimum. An
advance reservation (b1,b2) with b1+b2<=B is feasible online by
honoring the reservation, so the online optimum is weakly better.
Generalization to a known sequence of independent requests follows
by backward induction. Correlated requests require a posterior state
for future laws; the present code does not handle that case.

Integer implementation: each request has total unnormalized mass 8.
For the batch, multiply first-request terminal and query numerator
costs by 8, add M_h times the second-request integer optimum at the
remaining budget, and divide the final batch numerator by 256.
This is cumulative expected loss, not a mean per request.

## Exact replay scope

Source: `gyms/EVAL-CI-01/budget01.mjs` at
0c2c95886e3c8036b14ecb412096203648ec5874.
The pure function executed in the chat JavaScript runtime before push.
It enumerates all feasible decision-tree losses independently of the
memoized bitmask Bellman solver; a tree may have identical loss to
another tree. Counts are tree-loss evaluations, not unique values.
No real agent, external action, live evidence or model evaluation.

32 normalized joint-law pairs (7 named fixtures and 25 deterministic
generated pairs) × 4 defer costs × 3 fee vectors × 2 resource vectors
× 4 budgets = 3,072 cases; 98,709,120 tree-loss evaluations, all exact
matches. Budget 4 unequal-resource witness adds 254,046 evaluations.
The separate batch grid is 49 ordered named-law pairs × 2 defer costs
× 2 fee vectors × 4 budgets = 784 cases; 715,596 first-tree and
independent second-continuation tree evaluations, all exact matches.
Batch counts deliberately do not claim a Cartesian enumeration of
every two-request tree combination. By independence and additive loss,
the second request can be optimized separately at each remaining budget.

| Budget | Cases | Tree losses | Strict adaptive vs fixed wins | Strict adaptive vs greedy wins |
|---:|---:|---:|---:|---:|
| 0 | 768 | 2,304 | 0 | 0 |
| 1 | 768 | 19,584 | 0 | 0 |
| 2 | 768 | 624,384 | 50 | 71 |
| 3 | 768 | 98,062,848 | 50 | 95 |

14/784 shared-cap cases strictly beat the best advance reservation.
These are exact fixture counts, not statistical effect estimates.

## Witnesses

XOR: class determined by A xor B; every marginal bit is independent
of class under equal priors; two selected bits identify it exactly.
Zero-fee greedy stops with risk 1/2; optimum and best fixed pair have 0.

Selector: class determined by B if A=0, C if A=1. A has zero marginal
information but selects the relevant observation; two adaptive
queries suffice. With budget 2, zero fee, terminal defer cost 1,
optimum 0 and best fixed subset 1/4.

Shared cap: first law p=[0,2,2,0,0,0,0,0]/4,
q=[0,0,0,4,0,0,0,0]/4. Second law
p=[3,1,0,0,0,0,0,0]/4, q=[4,0,0,0,0,0,0,0]/4.
Resource charges [1,1,2], fees zero, defer cost 1, total budget 2.
Best advance reservation spends 2 on first and 0 on second with
cumulative expected loss 128/256=1/2. Online policy obtains 120/256
=15/32 by passing unused resource to the second request. Absolute
gain 1/32, relative reduction 1/16. No expectation-based relaxation
of the hard cap.

Boundary checks: budget zero, identical class laws, disjoint laws,
zero-mass branches, free deferral, unequal fees/resources, full
three-source budget. All grid checks enforce exact equality,
budget monotonicity and domination of feasible comparator policies.

## Handoff

Run `node gyms/EVAL-CI-01/budget01.mjs > budget_receipt.json`.
The fixture emits full selected witness policies and counts.
The focused workflow checks this output with Node, alongside CI-01
and CI-02, and uploads receipts. Hosted status is separate from the
original chat execution. No scientific confirmation data generated.

For native Control Harness integration, model externally verified
receipts as known evidence channels only after independently checking
provenance, revocation, expiry and scope. Estimate joint laws and
resource charges on benign simulations, lock the policy and test
fresh worlds. Preserve distinct objectives for legitimate completion,
unauthorized execution, deferral and cost. The next formal step is a
Lean induction over finite decision trees with budget feasibility;
the current Lean source formalizes CI-01/02 only.
