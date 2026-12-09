# EBM-04C: Exact query-weighted archive allocation

Evidence: synthetic mechanism result; exact combinatorial optimization under declared record and query contracts. Neural transfer UNTESTED. Base commit 7290f861c62b24b437b092d2cf1f46f74ffa534d.

## Archive contract

Reuse the 64 public EBM-03 development roots and the first binding permutation. Use its two location rounds as epochs 0 and 1, followed by two seeded room-assignment epochs 2 and 3. Bindings remain fixed; each key has one value per epoch. Treat consecutive equal values as one version interval. Mandatory records retain ownership and the current version per key (2k records), including the start of the current interval. Historical budget B is additional to these mandatory records. Every historical interval is an atomic unit-cost record with key, value, start, end. The current state can therefore answer some historical queries for free. A query for an uncovered interval abstains. There is no guessing, inference from correlated keys, arbitrary codebook compression, or free lookup of dropped history. Interval metadata is included in the record abstraction, but no byte equivalence or indexing-cost claim is made.

Each past epoch e=0,1,2 supplies k point queries with weight w_e each and one joint snapshot query with weight k*w_e. Joint queries are all-or-nothing. Profiles: uniform (1,1,1), early (8,2,1), recent (1,2,8). Budgets 0,4,8,12,16. Profiles and all intervals are known at allocation time, making this an offline oracle, not an online learning result. No distractor namespaces in this stage. All comparisons use the same archive abstraction and public development fixtures.

## Exact allocation theorem

Let N optional historical records be independently selectable at unit cost, and let all query weights be nonnegative. A point query has zero or one required record; a compound query has a set of required records. A query is certified answerable exactly when all its required records are retained. Let J be the number of compound queries. For every subset of compound queries, form the union U of their required records. Skip infeasible unions of size greater than B. Fill spare capacity with individually highest-weight unselected records, using summed point-query weights per record. Evaluate the full objective and select the best candidate.

Proof: every generated candidate is feasible. Take any optimal archive S*, and choose the enumerated subset consisting of exactly the compound queries satisfied by S*. Its required union is contained in S*. Filling with the highest-weight point records obtains point value at least that of S*, while preserving every selected compound query. Nonnegative weights ensure extra satisfied queries cannot reduce the score. The candidate therefore attains the optimum. Empty requirements, zero budget, B>=N and tied weights are allowed. Runtime exponential only in J, with sorting and per-candidate polynomial work. This is a representation-relative optimum; other encodings may outperform it.

For an inverse log, partition the optional records into per-key newest-first chains, with feasibility restricted to prefixes. For each enumerated compound-query union, enforce the minimum prefix length required on each key. A multiple-choice knapsack DP indexed by processed keys and number of occupied slots maximizes the additive point weights over feasible prefix lengths. Select the candidate maximizing the full score as above. The same optimal-subset proof applies. This models the predecessor-access constraint of a reverse delta chain; the decoder validates interval values rather than benchmarking a physical replay engine. With independent certified intervals, every feasible inverse archive is feasible in the interval archive, establishing weak dominance. Strict gaps are workload-dependent.

## Results

64 roots, 3 profiles, 5 budgets, 5 policies, 4,800 archive evaluations. Exact root-mean normalized weights in receipt. Independent exhaustive subset and prefix-constrained search agree in all 90 checks (first eligible small fixtures); four focused tests pass. All selected archives are independently checked against explicit values at each queried epoch. Baselines: recent-ending intervals; best union of whole snapshot requirements (deduplicated and no additional point fill); individually highest point weights; exact inverse-prefix allocation; exact interval allocation.

At B=8, uniform: 71.61%,70.78%,58.71%,72.06%,72.77%; early: 49.48%,87.03%,88.38%,52.22%,88.55%; recent: 90.36%,88.24%,90.48%,90.48%,90.48%. The large early-history gap is mostly attributable to direct interval access: optimized checkpoint and point-greedy are already near interval-optimal in that regime. Joint complementarity is separately witnessed by a three-record test with budget two, point weights 1,1,3 and a compound query of weight 10 requiring the first two records. Greedy score 4 versus optimum 12.

## Replay

    PYTHONPATH=src python -m pytest -q tests/test_evaluation_episodic_allocation.py
    PYTHONPATH=src python -m spiral_ln.evaluation_episodic_allocation > /tmp/ebm04c.json
    diff /tmp/ebm04c.json output/evaluation_episodic_binding/ebm04c.json

Local focused CPU tests: 4 passed in 0.47 seconds. Local harness used copied root and oracle definitions from pinned EBM-03 source; GitHub DNS resolution failure prevented a full checkout. Raw per-root values and masks reproducible via run(); receipt contains their canonical SHA-256 and module digest. No Lean or global receipt registry change. Full repository CI not run.

CLV-01 empirical lane: no neural model, n_units=0, n_cases=0, pilot_observation absent, verdict/statistical_gate not evaluated, confirmation_authorized=false. No empirical sham, dose or power estimate. No confirmation set generated or opened. Next: study robustness to unknown or shifting future-query distributions (minimax regret, online eviction without access to deleted history), then carry a preregistered access-controlled contrast into BPD. Run repository preflight --report --strict with independent measured development roots before confirmation.
