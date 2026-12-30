# GAME-COMP-24: quotient-space hypotheses and minimax certificate progress

Evidence: 48 fresh permutation worlds, 44 eligible refutation roots,
88 matched streams, 440 continuation episodes and four terminal
screens. A supplementary frozen-quotient control has 44 certified
episodes. CPU only; no learned policy, LLM, GPU or Lean proof.

## Quotient projection theorem

Let K be a partial injection for each permutation action on finite
physical states S. Suppose p is observation-respecting and universally
closed: every compatible completion preserves p. Every such permutation
induces a permutation on p-blocks, mapping blocks onto blocks of equal
physical cardinality. Write q for the partial quotient table containing
all forced class transitions.

If an action has unqueried members of a nonsingleton p-block, universal
closure requires every unused physical output to belong to its single
forced target block. Thus its block transition is determined. If a
quotient transition remains uncertain, its source is a singleton and
the possible output blocks are unused singleton blocks. More explicitly,
if unused outputs span multiple blocks, every unqueried physical input
must be a singleton; any nonsingleton with an unknown member would
contradict universal closure. All compatible completions map those
singletons onto singleton blocks. The unknown quotient row is exactly
an arbitrary bijection of its missing singleton sources onto its missing
singleton targets.

Every completion of q obtained by these bijections can be lifted to a
compatible physical completion: for forced block maps complete the
remaining physical partial injections within each matched block, and
use the chosen singleton assignments elsewhere. Actions are independent.
A physical query whose quotient transition is already forced cannot
exclude any possible completed quotient table, conditional on any legal
response: the residual physical bijection within that block can be
completed with the specified edge. A query to an uncertain singleton
transition restricts the completed quotient tables precisely by its
observed singleton target. These conclusions concern the fixed partition
p and its coarsenings. An algorithm that changes its candidate partition
or uses other structural promises has a different decision interface.

Consequently if u_a is the number of missing entries in quotient row a,
sum_a max(0,u_a-1) additional queries suffice to determine the entire
quotient transition table. This count is also necessary for exact table
reconstruction under the unrestricted permutation-completion promise:
with two or more unseen singleton sources in a row, a transposition of
their images produces different compatible tables. It need not be
necessary for determining only the minimal behavioral partition.
Refining the completed quotient and lifting its classes through p
produces the true minimal physical observation congruence. This follows
by induction on action words: all observations of a physical state
are the observations of its p-block under quotient evolution.

For a proposed coarsening h of the p-blocks, weight each p-block by its
physical size. The forced quotient edges must induce a consistent
injective map on h-blocks of equal summed weight. This condition is
necessary and sufficient for a compatible quotient completion preserving
h. Complete the partial h-block map within equal-weight strata.
Within every matched pair of h-blocks, already mapped p-blocks have
equal weights; subtracting those weights leaves equal numbers of
unassigned singleton p-blocks, which can be bijectively matched.
The observation-respecting condition on h is additionally required
when using it as an observation congruence.

## Experimental policies

Use GAME-COMP-23's screen and GAME-COMP-21's six-register,
four-action permutation world. Fresh fixed seeds 72800..72847;
12 roots per family (quadratic, sparse, opaque, cluster), ranks
2,3,5 balanced. Screen with the existing 32-node proof budget at
the fixed checkpoints. Stop at the first compatible coarsening
refutation; if certified first, audit the terminal screen. Eligible
roots: quadratic 10, sparse 11, opaque 12, cluster 11.
44/48 eligible; two distinguished and two certified screens.

For each eligible root, use two streams and identical starting
transcripts, five first-query policies:
- target: ordinary targeted acquisition.
- witness: random unobserved difference between current repaired
  candidate and refuting completion.
- physical: GAME-COMP-23's sixteen physical completions, maximizing
  empirical Gini information about actual minimal quotient.
- direct: search quotient coarsenings directly. Seed with the
  identity and observed refutation quotient; randomized breadth-first
  merger search, 64 popped-node cap, stop at eight feasible coarsenings.
  Propagate compulsory mergers, reject forbidden pairs, and branch
  on size-incompatible blocks or additional permitted mergers.
  This is a bounded diversity heuristic, not exhaustive enumeration.
  Sample sixteen quotient completions allocated approximately evenly
  over these coarsening proposals. Recompute actual minimal quotient
  labels. Maximize empirical Gini information over uncertain singleton
  cells, with response-diversity and lexicographic tie breaks.
- minimax: use only forced quotient transitions and observations.
  Shortlist six uncertain singleton cells by descending unresolved
  degree, ascending number of possible outputs, then lexicographic
  order. For each, enumerate every possible singleton response and
  infer the last missing image when applicable. Compute newly
  witnessed distinctions using forward and inverse words. Maximize
  worst-case progress, then mean progress across possible responses,
  then lexicographic order. This guarantees the stated minimum
  increase in distinctions for the fixed p, not an acquisition
  saving or optimality over all possible queries.

For each ensemble method use sixteen additional draws solely for
score evaluation, with separate pseudorandom streams. Direct draws
reuse the same found coarsening proposals; physical draws reuse the
two deterministic anchors and sampling mixture. These are fresh
conditional draws, not necessarily disjoint tables, independent
worlds or posterior samples. Evaluate every chosen cell on both
selection and fresh ensembles. The two empirical distributions
differ, so compare policies within the same scoring distribution.

Each selected query is acquired from the oracle, then every arm
continues with the same GAME-COMP-21 structural scheduler and
common continuation seed. Adaptive draw consumption can diverge.
Charge subsequent physical acquisitions plus .25 times subsequent
proof nodes. The common prefix and screening work are excluded.
Report direct hypothesis search nodes and process CPU separately;
a .25 charge per generation node is a secondary accounting
sensitivity, not a claim that generation nodes cost exactly the
same CPU as proof nodes. CPU includes selection and continuation
including prefix reconstruction, but excludes evaluation-only draws,
common screening and independent final audit. The physical and direct
methods share sixteen selection samples, not matched total computation.

## Results

| Policy | Additional queries (88 episodes) | Proof nodes | Mean priced cost | Mean process CPU seconds |
|---|---:|---:|---:|---:|
| target | 12350 | 112 | 140.65909 | .40856 |
| witness | 12218 | 72 | 139.04545 | .42373 |
| physical | 12369 | 93 | 140.82102 | .44691 |
| direct | 12379 | 108 | 140.97727 | 1.83376 |
| minimax | 12337 | 113 | 140.51420 | .65040 |

| Policy | Root wins/ties/losses vs target | Mean gain | Stratified bootstrap 95% gain interval | Gain excluding best root |
|---|---|---:|---|---:|
| witness | 15/16/13 | 1.61364 | [-1.30114,5.06818] | .61919 |
| physical | 10/25/9 | -.16193 | [-1.71591,1.07102] | -.40698 |
| direct | 9/26/9 | -.31818 | [-1.32955,.61648] | -.48837 |
| minimax | 7/33/4 | .14489 | [-.23018,.57969] | -.02616 |

Average two streams within a root, then resample roots within family
5000 times. Intervals are descriptive conditional on the selected
generators and screening policy. No reliable superiority established.

Direct search generated 606 feasible coarsening proposals across
88 streams (including anchors); 68 streams reach eight proposals.
Actual distinct minimal quotient counts in the sixteen selection draws:
eight in 67 streams, seven in two, five in three, three in six, two
in ten. All 88 physical ensembles contain two distinct minimal
quotients. Direct and physical choose different first cells in all
88 streams. Direct incurs 2245 generation nodes, mean 25.51136;
including these at .25 yields mean total priced cost 147.35511.
The minimax shortlisted winner guarantees strictly positive
witness progress in 74 streams (37 roots). Its downstream cost
advantage is small and uncertain.

| Query choice | Direct selection score | Direct fresh score | Physical selection score | Physical fresh score |
|---|---:|---:|---:|---:|
| target | .525727 | .540880 | .277401 | .276697 |
| witness | .654557 | .666223 | .355066 | .352983 |
| physical | .661162 | .683860 | .428267 | .363873 |
| direct | .804155 | .699556 | .346029 | .358949 |
| minimax | .594168 | .591395 | .297211 | .299703 |

The direct sampler increases hypothesis diversity and maximizes its
selection score, with a .10460 mean drop on fresh conditional draws.
It still has the highest direct fresh score, but increases both
priced discovery cost and measured CPU cost relative to target.
Fresh draws are conditional on the same coarsening proposals and
cannot establish generalization to the unknown compatible-world
distribution. The information objective is not a cost-to-certificate
objective. No training examples are exported from this evaluation.

## Supplementary frozen quotient control

After observing the main panel, test the deterministic reconstruction
bound on the same 44 eligible transcripts. Freeze p, acquire all
but one unknown quotient entry per action, infer the last, refine
the resulting complete quotient, and lift. This is an exploratory
control, not a predeclared sixth main-panel arm. No policy randomness
is required. Audit the complete induced quotient and the lifted
minimality certificate independently from the revealed trace.

44/44 pass. Total 6964 additional queries, mean 158.27273, no DFS
nodes, mean process CPU .003776 seconds before independent audit.
Only .81818 physical queries per root are avoided relative to full
permutation reconstruction from these prefixes: most remaining
uncertainty is in singleton blocks. Compared with the target arm's
root-average cost, the frozen strategy wins/ties/loses 6/5/33 and
costs 17.61364 more query equivalents per root on average. Bootstrap
95% gain interval [-26.61371,-9.58516]. CPU timing is descriptive
and collected in a separate run; no controlled speedup claim.
The strategy illustrates the real distinction between minimizing
external experiments and minimizing local computational work.

## Independent audit

444/444 main-panel certificates (440 continuations, four screens),
276 unique terminal transcript/partition records, 346 forward,
80 inverse, 18 coarsening. Independent coarsening checker used
895 nodes. 4848 screening and 61653 extension cells checked,
54 screening proof attempts and 825 continuation decision events.
Verify 606 feasible coarsenings by weighted edge consistency,
5632 completion tables by compatibility and independent
reverse-product quotient reconstruction, 57376 information-score
checks via the posterior variance identity, and 20302 minimax
response evaluations via independent reverse-product reachability.
Reconstruct first queries and recorded bounded proof outcomes.
Audit verifies feasible proposals and samples, not every generation
search node or all later targeted acquisition decisions.

Exhaustive one-action four-state reference: enumerate all 209
partial permutations and 15 partitions, keep 866 universally closed
partial/partition cases. Explicit physical completions induce
exactly the directly enumerated quotient completions: 1320 physical
and 1053 quotient completions summed across cases. 4672 feasible
coarsening decisions agree with explicit completion enumeration.
1748 legal physical query projections pass, including the claim
that observing a forced quotient cell cannot restrict the set of
compatible quotient tables. This census covers four-state
one-action worlds; the proof covers the general independent-action
permutation promise.

Reproduce from repository scripts directory, with NumPy and
scikit-learn and CPU multiprocessing:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp24.py --out /tmp/gamecomp24 --workers 4 --batch 4
    # Repeat with the same output directory until all 48 roots finish.
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp24.py /tmp/gamecomp24 --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp24_freeze.py /tmp/gamecomp24

The streaming launcher was unavailable; two larger batches hit
execution limits. Completed root checkpoints were retained, and
smaller batches completed the panel. The audit command reported
a timeout, but its full audit.json and output had been written
and were checked. No GPU or paid inference. Timing fields vary.

SHA256:
- game_comp24.py c4725dd00ce51bfbcfa1404f2a1f3c366f10db678688f84bab12610d82932796
- verify_game_comp24.py 3ea5b0fce04ee680a5e62a7abb043aa284cacf446e08870ad3adc2e9a1f73f35
- game_comp24_freeze.py 359fb0e509bdea031635b946ec786c4d013fc69e95c1af13b34bdcf67fcb283f
- receipt.json 46e9fa56f35e92d6cf6f6509a5cc2811fb4636468ac9a845081d92b19e186cfb
- audit.json a5be8d38d861feb17c40575b6270d356f242e1fe688fc634e6660f8cb58d1552
- freeze.json 76143c6291abc0cc761d9d8d1364582921fc65b133a56628c2e18b78e6769ba7

## GAME-COMP-25

Use the quotient projection theorem to formulate an exact small-domain
decision problem for minimizing queries to identify the minimal quotient.
Given the partial quotient table, enumerate compatible completed
quotient tables, group them by minimal behavioral congruence and
compute Bellman optimal query costs under a specified completion
distribution, or worst-case completion. Terminate as soon as every
compatible completion induces the same minimal congruence. Separate
the optimal query policy from the cost of computing it; bound the
finite reference to small ambiguity sets. Compare its actions with
Gini and minimax witness progress. This would test the direct link
between information and certification cost and provide verified
regret labels for DataGoblin. No GAME-COMP-25 experiment is claimed.
