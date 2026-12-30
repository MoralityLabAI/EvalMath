# HG-HARNESS-04: spending-capped acquisition

Evidence: exact finite parameter census and a Bellman identity for the declared model. Extends HG-03 with nonuniform probe costs, erasures and projected traffic. No model inference, native tool timing or real billing is measured. This is a separate finite economic abstraction, not an integration into the HG-02 broker.

## State and objective

Eight latent worlds are three binary coordinates. Positive integer prior weights are fixed. Each target edge is a parity mask with an integer future callback count (traffic). The edge can be compiled only when its value is unanimous on the surviving support S. The terminal callback charge R(S) is the sum of traffic over nonunanimous edges. A one-use probe j costs c_j positive integer callback units and either reveals a parity value with known probability p_j or erases. Erasures are independent of the world and prior probe outcomes. There is no incorrect observation, model error, changing goal or additional learning during terminal execution. Probe costs are charged even when erased. Projected traffic and all probe laws are assumed known; planner CPU and authoring costs are excluded.

With unused probes U and remaining hard budget b, the Bellman recurrence is

    V(S,U,b) = min(R(S), min_j [c_j + sum_o P(o|S,j) V(S_o,U\{j},b-c_j)]).

The inner minimum is over affordable unused probes. Erasure leaves S unchanged; other outcomes intersect S with the observed parity fibre. Posterior probabilities are normalized prior mass on S. By induction on |U|, any deterministic policy either stops or selects a first probe and a continuation for each positive-probability observation. The recurrence takes the minimum over these options; randomization cannot improve this expected objective. Positive costs and world-independent erasures make a probe with constant answer on S or p_j=0 dominated: it cannot change the posterior, and its continuation can be executed with at least as much budget and the remaining useful probes. The implementation prunes these actions; the separate unnormalized-mass solver retains them. Stop wins ties. Every executed probe deducts its cost before any child state, so every path stays within the hard cap. This proof concerns the specified finite decision process only.

The comparison arms are stop, passive uniform choice over affordable informative unused probes, weighted pair-separation-per-cost (information), one-step expected terminal reduction less cost (myopic, stops when nonpositive), and Bellman. All use the same safe unanimity rule and stop when no unresolved edge remains. Passive and information keep buying informative probes even when future traffic cannot repay them. The model permits adaptation to probe erasures. Since all worlds have positive mass and observations are linear parity constraints, this domain does not establish useful answer-value-dependent branching beyond the success/erasure pattern.

## Exact audit

The grid has four target traffic profiles, caps 0/2/4/6, traffic multipliers 1/3/8, three availability profiles (certain, half, mixed), and two positive priors: 288 cells. The four probe masks are 1,2,3,4 with costs 1,1,3,1. The two priors are uniform and weights (1,1,2,2,3,3,4,4). The separate development grid uses caps 1/3 and traffic multipliers 2/5 (96 cells); it shares the same templates. Each cell represents an exact expectation over latent worlds and erasures, not sampled trajectories. The reported totals sum equally weighted parameter cells, not empirical task frequencies.

| Policy | Acquisition | Residual callbacks | Total | Worse than stop | Strictly worse than Bellman |
|---|---:|---:|---:|---:|---:|
| Stop | 0 | 4320 | 4320 | 0 | 168 |
| Passive | 11499/16 | 2367 | 49371/16 | 82 | 216 |
| Information | 621 | 2166 | 2787 | 58 | 142 |
| Myopic | 355 | 4577/2 | 5287/2 | 0 | 80 |
| Bellman | 413 | 8085/4 | 9737/4 | 0 | 0 |

Bellman saves 7543/17280 of stop cost (43.65% for this grid), and stops initially in 120 cells. All 288 Bellman costs equal the independent unnormalized-mass recurrence, and all five policies stay within their cap in every cell. The independent solver includes constant and always-erased probes. The policy replay separates acquisition and residual expense and computes maximum positive-probability path spend. No population or safety claim follows.

Witnesses: a target XOR with traffic 5 and two certain coordinate probes at cost 1 each has optimal total 2, while myopic stops at 5. With both probes half-reliable, information spends 23/4 in expectation while Bellman stops at 5. For a single traffic-1 edge and a perfectly informative cost-2 probe, information pays 2 while Bellman stops at 1. Zero caps, zero traffic, no probes, always-erased probes and break-even ties are tested.

## Preflight and limitations

Unit: finite parameter cell with shared templates; 96 development cells, 288 audit cells, five paired arms. Primary planning effect is normalized Bellman improvement over stop, dose is optional bounded acquisition at each state, minimum effect 1/20, four planned comparisons, exact arithmetic resolution zero. Identical repeated stop has zero deterministic sham difference; the planner's nominal 95/95 rank 95 over 96 cells is not a calibrated independent-world tail. The planner was run after the exploratory grid had been inspected; audit was unsealed. It reports REDESIGN_OR_PILOT_ONLY because independence and sealing are unverified. Nominal 37-unit normal planning estimate does not establish resolution in real workloads. No p-values, protected splits or Lean theorem. Future work needs actual trace uncertainty, correlated or erroneous probes, independently authored workflows, measured callback prices and planner overhead, and a sealed evaluation. A pathwise cap on acquisition is not a cap on total execution cost.

Reproduce: `PYTHONPATH=src python -m unittest discover -s tests -p test_harness_budget.py -v` and `python scripts/check_receipts.py --only harness_budget`. `python scripts/verify_harness_budget.py --output /tmp/hg04.json --rows /tmp/hg04_rows.json` regenerates exact audit rows, development planner input and witness traces. The receipt hashes all relevant sources and raw rows.
