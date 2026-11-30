# GAME-COMP-30: Price-conditioned metareasoning with controller overhead

Evidence: 16 main confirmation roots plus four deliberately selected deeper-lookahead diagnostic roots; 40 root/prior cases, six prices, 1,200 distinct evaluated policy trees. CPU only. No GPU, paid inference, or Lean proof.

## Protocol

Freeze GAME-COMP-29's retained development export (274 states, six prices per state, six mode regrets per price, 9,864 exact mode-regret values). Reconstruct each development posterior from its archived root and mask, verify inherited weights and partial table, and group training weights by root seed. Features are price, number of states, actions, compatible completions, informative cells, distinct quotient labels, and prior type. No hidden completion or test regret is supplied to the fitted controller. Fit a greedy cost-sensitive decision tree, depth at most four, minimum 24 examples per child. At a leaf choose the mode minimizing weighted regret. A split must improve weighted regret; the charged version additionally subtracts the training-price-weighted cost of two work units per split. This greedy local training criterion does not jointly optimize an entire tree or its own future continuations.

Use the six GAME-COMP-29 modes and work contract. Fixed modes have zero controller overhead. A learned tree incurs one dispatch unit plus two units per visited split (one lazy feature read and one comparison); the threshold baseline incurs three units, choosing lex if price times informative-cell count is at least 1/4 and Gini otherwise. The exact metareasoning oracle pays the same mode work, but its own offline selection overhead is excluded; it is a lower bound for the charged controllers. Evaluate query count, mode work and controller work over all compatible completions. Cost is E[Q]+lambda E[mode work + controller work]. These units are a stipulated logical proxy; full support, feature-read complexity, certification and setup are not measured in those units. Record CPU separately, including policy-tree traversal and lazy feature reads but excluding full support construction, fitting and audit; CPU totals are not per-episode latency or isolated benchmarks. No oracle CPU time was measured in the primary evaluation.

Main panel: four ambiguous roots each at (states, holes per action) (5,[4,3]), (6,[4,3]), (7,[5,3]), (8,[5,4]), seeds starting at 62000000 with 100000 spacing. Use the same shuffled permutation and balanced-observation generator. Of 37 candidates, accept 16, reject 18 terminal, one duplicate root orbit and two reachable-posterior overlaps. The four eight-state cases have 2,880 completions each. Separate diagnostics: screen a fresh seed stream starting at 63000000, alternating seven-state [5,3] and eight-state [5,4] problems; retain examples where a deeper mode chooses a different root query and its exact optimal costed continuation at uniform price 1/10000 strictly beats all four cheap modes. The exploratory screen stopped after about 18 seconds, finding four examples; their explicit seed IDs are frozen in the campaign. All four pass the same orbit exclusion. This is outcome-conditioned on the exact oracle, not a representative population or a selection on learned performance.

Use uniform and fixed lexicographic-anchor priors from GAME-COMP-26, inherited at every descendant. Test prices 0, 1/10000, 1/1000, 1/100, 1/10, 1. Root orbits are distinct from one another and the archived GAME-COMP-27 main, GAME-COMP-28 and GAME-COMP-29 manifests; exact reachable task-orbit separation from all retained GAME-COMP-29 training states passes independently. No full cross-campaign descendant decontamination is asserted.

## Results

Root-average total priced cost on the 16 main confirmation roots:

| Prior / price | Exact oracle | Best fixed mode | Threshold | Learned | Compute-penalized learned |
|---|---:|---:|---:|---:|---:|
| uniform / 0 | 1.505208 | 1.505208 | 1.508681 | 1.515625 | 2.282899 |
| uniform / .0001 | 1.506253 | 1.509484 | 1.51023 | 1.517475 | 2.283356 |
| uniform / .001 | 1.515653 | 1.519603 | 1.52413 | 1.534121 | 2.287465 |
| uniform / .01 | 1.608779 | 1.617907 | 1.66317 | 1.700581 | 2.328557 |
| uniform / .1 | 2.297734 | 2.511189 | 3.20266 | 3.365182 | 2.739479 |
| uniform / 1 | 4.565799 | 4.565799 | 11.414497 | 11.414497 | 6.848698 |
| anchor / 0 | 1.378449 | 1.378449 | 1.378449 | 1.405540 | 2.347778 |
| anchor / .0001 | 1.379386 | 1.379462 | 1.37988 | 1.407267 | 2.348247 |
| anchor / .001 | 1.387812 | 1.388579 | 1.39271 | 1.422810 | 2.352473 |
| anchor / .01 | 1.472079 | 1.479750 | 1.52110 | 1.578239 | 2.394733 |
| anchor / .1 | 2.211640 | 2.391455 | 3.29458 | 3.132533 | 2.817333 |
| anchor / 1 | 4.695555 | 4.695555 | 11.738888 | 11.738888 | 7.043333 |

The unpenalized tree chooses lex when price > 0.1 or support <= 2; otherwise terminal probability. It never invokes a deep mode. The penalized tree is a single lex leaf, which still incurs its defined dispatch charge. Neither beats the best fixed mode on the main panel at any tested price. This is a failure of the tested controller family and work contract, not a lower bound on achievable learned scheduling. The exact oracle retains a gap at intermediate prices. For the uniform main panel at price .1, it costs 2.297734 vs 2.511189 best fixed; for anchor 2.211640 vs 2.391455. CPU timing fields are descriptive and use a different accounting unit from the logical price. Full-support scoring itself remains expensive.

## Strict deeper-reasoning diagnostic

For each uniform root at price 1/10000, the gap is the best cheap first-mode cost minus the best deep first-mode cost, each with exact optimal costed continuation, divided by root mass. The gaps are strictly positive:

| Seed | States | Best mode | Exact gap |
|---|---:|---|---:|
| 63000077 | 8 | gini2 | 29909/300000 |
| 63000300 | 7 | pruned | 26539/900000 |
| 63000358 | 7 | pruned | 26743/900000 |
| 63000397 | 8 | pruned | 32029/600000 |

At that price, root-average uniform cost is 2.527827 exact adaptive, 2.538792 fixed pruned, 2.592905 fixed terminal (rounded), 2.594200 learned and 3.254818 compute-penalized learned. Deeper lookahead can be strictly valuable in this restricted menu, even after its logical mode work is charged. It is not selected by either fitted controller. This diagnostic is intentionally selected for deep-mode benefit; its average is not a population estimate. Do not add its labels to development without creating another untouched confirmation panel.

## Independent verification

20 roots, 40 root/prior cases, 45,504 compatible-completion incidences, 149,466 scalar Bellman states, 1,200 stored trees (fixed-mode trees reused across prices), 35,952 internal decisions, 65,224 unanimous terminal leaves, 1,365,120 completion-policy paths. Independent tuple-posterior enumeration, product-graph labels and exact scalar costed Bellman recurrence check oracle decisions, all controller and fixed-mode decisions, local work and overhead, cost triples and terminal labels. Check all four diagnostic gaps. Independent orbit checker confirms 20 root orbits, 15,358 reachable nonterminal posterior incidences in dimensions shared with training and 1,172 canonical comparisons with no training overlap. The eight-state roots are disjoint from training by state count. Refit the same greedy tree algorithm to reconstruct its serialized structure; the training labels themselves are inherited from the previous audited export, not independently regenerated in this run. No confirmation data exported for training.

The first independent audit exceeded the execution timeout. The final verifier uses sparse bitmask decoding, lazy independent features and per-root resumable checkpoints; the full final-source audit passed. Reproduction with the supplied archive, Python 3.13.5, NumPy 2.3.5, scikit-learn 1.8.0, Linux multiprocessing:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python game_comp30.py . --workers 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp30.py . --workers 4 --batch 12
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp30.py . --workers 4 --batch 4
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_game_comp30.py . --workers 4 --batch 4

Delete audit_partial.json before a clean audit. The audit checks its checkpoint source and receipt hashes. The diagnostic seeds are fixed; probe_diag.py records the exploratory screening method, whose wall-time stopping point may vary. Timing-dependent receipts vary across reruns. The three archived earlier manifest files and exact development export are required inputs.

SHA256:
- game_comp30.py ead8717971127d3810fc4fad228f1a0923171ff6f09d04f48043e46d0e1a3d66
- verify_game_comp30.py fa529e8e164ac374e35acba22fb06943f67604c2aafafff7a2d15f07a933277c
- manifest30.json 2ddcd04e1af8d48da58757ed47977174277af4b7370caa63301186700a846c94
- models.json 0671bc6a052ba18a2a53c82b54e7b9f62ddff72efa630d0c669ad0c26819e7e4
- receipt30.json 040c34b8b661ff1d8a278148d9255c1f5a7a0abb2bb60dfae210b8974d6a9387
- audit30.json fe6e36ebfc232cc1cd0800f3e098c1dd7b96a7a3b75b8cbb89ee07b8b2a38eb2
- train29.jsonl d82c49c6f5c2fea8c66aa25595a458350dd67d28854e7e9d6b8bd42f256b2b4a

## GAME-COMP-31

Build an independent, deeper-mode-benefit development generator and retain the four diagnostic roots as untouched tests of the frozen campaign. Train a cost-sensitive *value of computation* gate that first runs a cheap procedure and purchases lookahead only when expected costed continuation improvement exceeds the incremental work and controller overhead. To label that decision exactly, augment the metareasoning state with already-computed scores and paid work: compare stop, compute another score, and query actions. Include cheap exact bounds to avoid unnecessary scoring, and use matched logical cost plus measured CPU controls. Separate support construction and certification costs. No GAME-COMP-31 run is claimed.
