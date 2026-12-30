# ESF-01 Comprehensive EvalMath Referee Report

**Campaign:** ESF-01 (EvalMath Synthetic Foundry)  
**Pinned EvalMath source revision:** `3c9afc089d4e3ef57b876d19952a270fe44944dc` (103 curated documents + 103 native `src/spiral_ln/` modules)  
**Pinned DataGoblin context revision:** `2b472ec6c63c46c29b62616c58314d5cb9c70d8a` (100-config research catalog + GoblinWorld Atlas)  
**Referee engine:** Claude Fable 5.2 (`claude-fable-5-2`) via shared DataGoblin Message Batches budget ledger (research-only custody; zero training export)  
**Independent CPU verification:** Local operator-authored exact rational (`fractions.Fraction`) solvers and native module checks (zero GPU allocation; Aleph pretraining untouched).

---

## 1. Executive Summary & Evidence Taxonomy

Across four reconciled Fable 5.2 batches (Wave 1 calibration, Wave 1b six-panel high-effort review, Wave 2 bounded-observation follow-up, and one Integrated Synthesis; total reconciled spend **\$8.617204** within the existing shared budget ledger, leaving **\$0.384928** usable + **\$8.000000** uncommitted safety reserve untouched), six specialized referee panels reviewed the entire EvalMath mathematical program alongside DataGoblin's 100-configuration catalog and GoblinWorld.

Every finding is classified strictly by evidence level:

| Evidence Class | Program Status | Representative Verified Core |
|---|---|---|
| **Universal Proofs (U)** | Strong algebraic core; several scope/quantifier gaps require explicit hypotheses | Disjoint-update commutation; category-channel order embedding (`Phi`); running-maximum law (`Multigen Prop 1`); selection KL containment (`Thms A–B`, strengthened by `Thm B'`); Hausdorff moment bounds (`CPF`); LP primal/dual cover bounds (`QI-03`); bipartite incidence rank (`Leak Topology Thm 1`). |
| **Finite Witnesses (F)** | High exactness, often over-generalized beyond tested grid sizes | 5-cell leak capacity witness `z=(1,-2,1,1,-1)` and `193/99/91/8` 2×2×2 census; `OQP27` 24-vertex witness; `COL-EVAL-01` 531-root / 546,847-state odd-core census; `MP-01` 4-hypothesis VOI vs entropy counterexample. |
| **Synthetic Mechanisms (S)** | Rich toy loops; non-identifiability and split-leakage hazards identified | Multi-generation mutation/drift chains (not exact images of `sim.js`); `CPF-03` 42-prompt procedural mutations; `EIM-01` synthetic closed loop; `DG2-002-PLE` partition-lattice revocation oracle. |
| **Empirical Results on Trained Models (E)** | Sparse; mostly prospective or pilot-only | `COL-EVAL-02` (`PILOT_ONLY`, null sham floor); `COG-08` (64 roots × 2 seeds); `CPF-04..07` (prospective/spec only); `AIRIS` (native learning comparison pending). No transfer to Aleph or looped transformers is empirically established in this campaign. |

---

## 2. Campaign Execution, Truncation Accounting & Independent CPU Receipts

All paid Fable responses—including truncated responses—are preserved honestly in local research custody (`runs/esf01/`, excluded from git and training corpora). No scientific content was invented for truncated calls.

| Wave | Batch ID | Effort / `max_tokens` | Panels | `end_turn` / Total | Reconciled USD | Disposition |
|---|---|---|---|---|---|---|
| Wave 1 (calibration) | `msgbatch_01SvDPfT9cNvR228YeKBZFjm` | `high` / `24576` | 6 | 0 / 6 (`max_tokens`, 0 visible chars) | \$3.649444 | Preserved calibration receipt: `effort=high` with 19k–51k input tokens exhausts 24,576 tokens in adaptive thinking. |
| Wave 1b (calibrated) | `msgbatch_012z6WhoERdGc2ZdUpfTbLRA` | `high` / `36000` | 6 | 5 / 6 (`feedback`, `fidelity`, `mechanisms`, `recursive`, `frontier` complete; `filtration` reached 31,421 chars then hit 36,000 before closing `action`) | \$3.940236 | 5/6 panels parsed cleanly and executed bounded CPU gym actions (`judge`, `cpf`, `revocation`, `selection`, `cpf` under `structural_shift`). `filtration` rejected cleanly by gate and preserved. |
| Wave 2 (follow-up) | `msgbatch_01FPJskMyQK3UXc7Lih9bqo4` | `medium` / `16384` | 2 (`feedback`, `mechanisms`) | 1 / 2 (`feedback` complete, 18,146 chars; `mechanisms` hit `max_tokens` at 1,579 chars) | \$0.746604 | `feedback` audited actual `judge/structural_shift` observation, uncovered ceiling-predicate ambiguity, and proposed exact discriminating fixtures. |
| Integrated Synthesis | `msgbatch_018MaYYPSN23oazGUjStDwPE` | `medium` / `24576` | 1 | 1 / 1 (`end_turn`, 21,794 chars) | \$0.280920 | Produced 14 claim updates, 10 ranked repairs, and 10 next-experiment specifications. |

**Total ESF-01 Reconciled Spend:** **\$8.617204** (`$62.997868 -> $71.615072` on shared ledger; `$0.384928` usable remaining; `$8.000000` reserve untouched).

### Independent CPU Verification Outcomes (Executed Locally)

1. **Integration Bug Repaired (`capacity` family):** `tests/test_evaluation_synthetic_foundry.py` initially failed 4/51 tests because `evaluation_synthetic_foundry.py:244` compared the 2-tuple returned by `collision_counts_direct` directly against the `dict` returned by `collision_counts_lattice`. Repaired to assert exact agreement on `(joint_record_pairs, observed_record_pairs)`, `strict`, and `collision_ratio`; all 51 baseline tests + 16 new tests (**67/67**) now pass.
2. **Wave 1b Bounded CPU Gym Actions (5 executed panels):** All 5 valid panel selections executed deterministically (`count=16`, `split=development`, `seed=20261129`), emitting `16/16` unique exact tasks each with verified `freeze_sha256` and `observation_sha256`.
3. **Independent Verification of Fable Ticket 8 (`COL-EVAL-01` Split Contamination) — CONFIRMED:** Over all 333 valid odd parameters $d \equiv 1 \pmod 4, \gcd(d,6)=1, d \le 2000$, we independently verified the exact divisor-embedding identity $T_d(g \cdot m) = g \cdot T_{d/g}(m)$ (including exact halvings and branch choice) across all **251** embedded pairs with $g \equiv 1 \pmod 4$. Under the existing SHA-256 `parameter_split(d)`, **172 of 251 (68.5%)** embedded pairs straddle splits (e.g., `d=145` in `holdout` vs `d/g=29` in `train`; `d=169` in `train` vs `d/g=13` in `holdout`). This confirms a genuine structural split-contamination defect in `COL-EVAL-01`.
4. **Independent Verification of Fable Ticket 9 (`UGCS-02` Eq. (5) Normalization) — RESOLVED / VERIFIED NORMALIZED:** Fable's Recursive Panel flagged that $\mathbb{E}_c[Z_c(z)] = (1+z/q)^{|E|}$ requires dividing by $q^{|V|}$ (cut off in excerpt). Direct inspection and execution of `src/spiral_ln/game_space_partition.py` verified that `direct_partition` explicitly returns `total / (q ** game.vertices)`, matching `annealed_coefficients(game) = (C(m,k)/q^k)`. The code convention is mathematically consistent; the paper excerpt/definition should keep the $q^{-|V|}$ normalization explicit.
5. **Independent Verification of Fable Ticket 1 (`judge` Ceiling Predicate) — RESOLVED & LOCKED:** Wave 2 Feedback and Integrated Synthesis proved that two logically independent predicates—Predicate A (`observed >= 1 - judge_error`, i.e., $d \ge c$, or $\varepsilon_1 \ge 1/2$ for $a < 1$) and Predicate B (`observed >= true_accuracy`, i.e., $d \ge b$)—fitted the two public examples. Testing Fable's exact separating fixtures `F1=[4,0,3,1]`, `F2=[6,6,1,3]`, and `F3=[9,3,2,2]` confirmed `solve("judge", ...)` implements **Predicate A**, now locked by regression test `test_judge_discriminating_predicates_f1_f2_f3`.

---

## 3. Most Significant Mathematical Contributions vs Unresolved Weaknesses

### Top Program Contributions
1. **Selection Inside a Divergence Budget (`selection_law_kl_containment`, `evaluation_feedback_multigen`):** Clean quantitative envelope bounding single- and multi-round i.i.d. best-of-$K$ phantom gain via $\lambda_K = \ln K - (K-1)/K$ and exact running-maximum order statistics.
2. **Correlated Proof Fidelity (`CPF-01..06`):** Replaces the naive $\alpha^k$ multi-critic independence fallacy with conditional coupling bounds and certified-rejection adaptive auditing.
3. **Active Quotient Identification Ladder (`QI-01..04`):** Unifies zero-error integral set-cover complexity (`QI-01`), noisy KL change-of-measure budgets (`QI-02`), primal/dual LP fractional hitting sets (`QI-03`), and symmetric allocation (`QI-04`).
4. **Exact Finite Mechanism & Filtration Benchmarks (`BPD-01`, `NW-01`, `COL-EVAL-01`, `IRC-02`, `HG-01`):** Establishes exact rational ceilings (Brier floor, readout Bayes ceiling, routed test-collection cost, interface-relative Nerode quotients) where Monte Carlo estimation of $O(10^{-4})$ margins would require $\sim 10^7$ samples.

### Convergent Unresolved Weaknesses (Cross-Panel)
1. **Unidentified Latent Floors & Non-Identifiability Traps:**
   - *3-Rater Shared-Difficulty Blindspot (`feedback` E1, re-verified in Synthesis):* Mixing 50% easy items (all raters exact) and 50% hard items (independent fair-coin raters) yields a $2^3$ table byte-identical to conditional independence with $\hat{e} = (2 - \sqrt{2})/4 \approx 0.1464$, whereas true marginal error is $1/4$. A 4th rater detects misfit via unanimous mass $9/16$ vs $17/32$ (and exact 4-body Walsh residual $W_4 = 1/4$).
   - *Exchangeable Critic Moment Non-Identifiability (`fidelity` E1 + `frontier` E1/E2):* Pairwise rates $(m_1, m_2)$ leave the triple-accept rate $m_3$ unidentified across the exact interval $[m_2^2/m_1,\; m_2 - (m_1 - m_2)^2/(1 - m_1)]$ and leave the persistent blindspot floor $P(\Lambda = 1)$ unidentified.
2. **Terminal Partition Width $\neq$ Online Recurrent State Width (`mechanisms` E8 + `frontier` Repair #3):** Unconstrained terminal set partitions (as in `DG2-002-PLE` and ESF-01 `revocation`) lower-bound, but do not equal, achievable per-step recurrent memory width (e.g., majority-of-3 uniform bits has terminal 2-block regret `0` vs online 2-state automaton regret `1/8`).
3. **Structural Split Leakage in Hash-Keyed Generators (`mechanisms` Repair #2 + `recursive` Repair #3):**
   - `COL-EVAL-01` hash splits leak `172/251` (`68.5%`) divisor-embedded orbit graphs (CPU-verified above).
   - Game-space (`UGCS`) splits without gauge-orbit canonicalization $c \sim c + d\rho$ leak isomorphic gauge classes across train/test.
4. **Missing Hypotheses & Regime Boundaries:**
   - `BPD-01` refill inequality requires order-preserving/monotone dynamics; XOR parity loops reverse it (`final_effect = 1`, `all_pass_effect = 0`).
   - `FAW-02` calibration utility $V(m) = n(A_m - 1/2) - c m$ has even/odd parity plateaus ($A_{2k} = A_{2k-1}$), breaking concavity and making myopic 1-step stopping strictly suboptimal.
   - `QI-03` integrality gap grows unboundedly ($\ge k/2$ on $\mathbb{F}_2^k \setminus \{0\}$, where fractional cover is $2 - 2^{1-k}$ and integer cover is $k$); integer bounds govern one-shot noiseless probes while fractional bounds govern divisible noisy samples.
   - `FRC` top-$q$ coverage fails under $b$-ary miss feedback ($b \ge 2$) or false-negative rate $\beta > 0$ (where repeating high-mass queries beats distinct probes).
   - `Noise-ceiling law` requires controller independence from fixed label noise given truth; item-level memorization of noisy labels exceeds $1 - \eta$.
5. **Empirical & Verification Hygiene Gaps:**
   - `CPF-03` uses 3 held-out families (minimum one-sided sign-test $p = 1/8 > 0.05$); at least 12 sealed mechanism families are needed.
   - Receipt checks that import the same module as the claim verify regression reproducibility, not independent mathematical correctness.
   - `filtration` Wave 1b and `mechanisms` Wave 2 clipped at `max_tokens` and remain open for compact re-issue in a future budget cycle.

---

## 4. Independently Derived & Validated New Mathematical Generators (ESF-01 v2)

Following Fable's convergent derivations—and keeping all Fable text strictly out of training data—we independently authored and dual-verified four new exact-rational generators in `src/spiral_ln/evaluation_synthetic_foundry_v2.py` (tested by 14 new tests in `tests/test_evaluation_synthetic_foundry_v2.py`; 67/67 total ESF-01 tests passing):

1. **`cpf_moment`:** Exact Hausdorff moment bounds $[m_2^2/m_1,\; m_2 - (m_1-m_2)^2/(1-m_1)]$ and persistent-blindspot excess $\beta(1-\beta)(1-e)^2$, independently cross-verified by constructing both explicit 2-atom extremal rational distributions and recomputing moments from scratch.
2. **`triad_confound`:** Two-stratum difficulty mixture + optional rater copying, computing true error, 3-rater triad polarity bias, 4-rater tetrads $(\tau_1, \tau_2)$, and 4-body Walsh residual $W_4$, independently cross-verified against exact 64-cell latent-and-report enumeration.
3. **`faw_parity`:** Non-concave fair-tie majority-vote calibration budgeting with parity plateaus ($A_{2k} = A_{2k-1}$), exact global optimum $m^*$, myopic stopping $m_{\text{myopic}}$, and suboptimality gap, independently cross-verified by exact binomial sums vs 1D Pascal DP.
4. **`f2_cover_gap`:** Exact fractional LP cover vs minimum integer cover on $\mathbb{F}_2^k \setminus \{0\}$ hyperplane hypergraphs, independently cross-verified via exact rational Bland-rule simplex with strong-duality certification (`primal == dual` in $\mathbb{Q}$) + bitmask branch-and-bound + analytic theorem check ($2 - 2^{1-k}$ vs $k$) on full $\mathbb{F}_2^k \setminus \{0\}$.

---

## 5. Curriculum Transfer Hypotheses (Unmeasured; Falsifiers Registered)

All transfer statements to DataGoblin, GoblinWorld, and looped transformers remain **pre-experimental hypotheses** (zero model evaluation was run in ESF-01):

1. **Looped-Transformer Reasoning:** Iterated-map golds (matrix powers over $G \le 40$, Bellman DP backups, exact simplex pivots, Pascal vote accumulation, Horn-closure rank) expose an exact required loop depth, enabling held-out depth extrapolation tests (linked to DataGoblin `SRS-002`, `SRS-004`). *Falsifier:* accuracy fails to improve or degrades with extra recurrent passes on held-out depth strata.
2. **Recurrent Memory:** Separating terminal partition width from online Nerode automaton width (`revocation` vs online majority-of-3) and requiring two-timescale state reset (`FAW-03` fresh vs persistent polarity) directly probes carried sufficient statistics vs readout capacity (linked to `SRS-006`, `SRS-052`, `SRS-053`). *Falsifier:* linear probes fail to decode sufficient statistics beyond final readout features.
3. **Research Judgment:** Non-identifiable twin strata (`triad_confound` E1 twins, `cpf_moment` interval-only queries, `f2_cover_gap` dual certificates) reward refusing point claims and requesting the minimal discriminating measurement (e.g., 4th rater or triple-critic arm) instead of hallucinating precision—matching GoblinWorld's exact-regret decision paradigm (`CF-01` exact regret `3931/40000`).
4. **Self-Evaluation:** Because a model's self-critique shares latent blindspot $\Lambda$ with its generator (`cpf_moment` E1), repeated self-checks plateau at $\beta = P(\Lambda = 1)$. Training models to emit calibrated intervals, flag sub-Brier-floor scores as leaks, and distinguish universal vs finite vs empirical evidence directly targets overconfident self-grading. *Falsifier:* model confidence AUROC fails to separate non-identifiable twins from identified instances.
