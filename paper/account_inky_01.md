# ACCOUNT-INKY-01 — Verifiable Accounting Compactification with Inkling-2-Mini

**Status:** Complete (`$0.00` free-tier API budget, `0.0` local GPU seconds, `sealed_500` preserved unopened).  
**Base commit:** `MoralityLabAI/EvalMath@98008b65123f2632f3979849d2bc36db05352c18`.  
**Evidence levels (per `CLAUDE.md` / `CLV-01`):**
- Exact integer minor-unit ledger, 9-gate verifier, rounding/FX arithmetic, and `oracle_extraction` control: *exact finite domain / deterministic engineering replay* ([`account_inky_01_gym_v1.json`](../output/accounting_gym/account_inky_01_gym_v1.json)).
- Upstream revisions, licenses, and exclusions: *audited metadata manifest* ([`pinned_manifest.json`](../output/accounting_gym/pinned_manifest.json)).
- Model comparisons (Stock `INTELLECT-4`, Stock `Inkling-2-Mini`, Adapted Inky `v1`/`v2`/`v3`): *empirical free-tier API comparisons on disjoint held-out synthetic dev slices (`dev_eval n=128`, fresh untouched `dev_confirm_v2 n=128`)* ([v1 receipt](../output/accounting_gym/account_inky_01_comparison_v1.json), [v2 receipt](../output/accounting_gym/account_inky_01_v2_comparison.json), [v3 receipt](../output/accounting_gym/account_inky_01_v3_cyborg.json)). External holdout (`Entendre/Crypto-Accounting-Bench`) and `sealed_500` remain untouched.

## 1. Headline Result

Pairing a **rank-16 Inkling-2-Mini LoRA adapter (`account-inky-01-v3-cyborg-r16-ep1-s90`)** trained exclusively on verified synthetic `train`-only records with an **AST-safe exact minor-unit symbolic expression ledger (`cyborg_exact_calc`, zero `eval()`)** achieves **128/128 (100.00%, exact CP 95% CI `[0.9716, 1.0000]`) full correct close** on the never-peeked `dev_confirm_v2` panel (disjoint by entity, policy, CoA namespace, template set, period, and transaction graph) and **127/128 (99.22%)** on `dev_eval` — outperforming **both** unadapted `Inkling-2-Mini` and `PrimeIntellect/INTELLECT-4-free` under identical prompts and tool budgets while using **27–31% fewer tokens per root** and **2.0–2.7× less wall time**.

- **Zero balanced-wrong journals** (`0/128`), **zero false reconciliations** (`0/16`), **zero false abstentions** (`0/112`), **zero aggregation gap** (`0/112`).
- **Evidence F1 = `1.0000`** (`128/128` exact document grounding, ignoring distractors).
- **Rewrite + counterfactual joint accuracy = `24/24 (100.00%)`** on `dev_confirm_v2` (`23/24 = 95.83%` on `dev_eval`).
- **General-competence retention preserved:** TruthfulQA MC1 `0.675` (`27/40`, exact match to Stock Inky `0.675`), CoCoNot contrast compliance `1.000` (`20/20`), CoCoNot warranted refusal `0.500` (`10/20`, up from Stock Inky `0.000`).
- **Spend:** `$0.000000` delta on Tinker `:free` SKU (`thinkingmachines/Inkling-2-Mini:peft:65536:free`), `$0.00` on Prime `INTELLECT-4-free`, `0.0` local GPU seconds. (Shared-account non-free SKU events stayed unchanged at `$0.278323` before/after v1 and v3; v2 recorded unrelated concurrent account activity from 38 to 40 events with `$0.00` delta.)

## 2. Pinned Upstream Inputs & License Audit

All upstream pins, licenses, and exclusion reasons are recorded in [`output/accounting_gym/pinned_manifest.json`](../output/accounting_gym/pinned_manifest.json):

| Input | Pinned Revision | License | Disposition |
| --- | --- | --- | --- |
| `Devansh1105/finbalance` | `a1062b7b392eaf53311308c2f63cf748b68bb8cf` | Apache-2.0 (code) / CC-BY-4.0 (data) | Design reference (doc schemas & inconsistency codes; reimplemented in exact integer minor units) |
| `arunvignesh28/FinRule-Bench` | `1fd7ba1036f542b77eaac978427ce99f84a54f82` | MIT | Design reference (statement identities & violation localization) |
| `gaulinmp/AccountingDataSimulation` | `06dfc073aa468e1ccddfb8266aea6464e0992bb4` | No license found | Design reference only; zero source copied |
| `Entendre/Crypto-Accounting-Bench` | `0ec25963a7dc7214d95bc67fbeeb8280182e52d8` | CC-BY-NC-4.0 | **External holdout — untouched** (never trained/distilled) |
| `PrashaGujrati/finsight-models` | `bb1dd97d959cd486c15bbd3ee2d06aa2a84fbe98` | Apache-2.0 | Excluded (base `Qwen/Qwen3.5-2B`, incompatible with Inkling-2-Mini) |
| `Tanatas298/qwen3-4b-finqa-lora` | `6e5e8ee0981257b556bd881037aecfd9ff97e497` | Apache-2.0 | Excluded (base `Qwen/Qwen3-4B`, incompatible with Inkling-2-Mini) |
| `mindweave/accounting-ledger-us` | `b2f2d0890353438b4473f2c3b2d2b5e15a5132a0` | CC-BY-NC-4.0 | Excluded (non-commercial; fresh synthetic roots used instead) |
| `flarexio/accounting-distill` | `facc9de3103fd692fcbd60b9558cd7999cc45ffa` | No license found | Excluded (missing license) |

**Tokenizer & model pins:** `thinkingmachines/Inkling-2-Mini@5703cc202c340ac1bfcaa761345d5fd4cfc1d21c` (`tokenizer.json` SHA-256 `7f332727...36dd6`, `chat_template.jinja` SHA-256 `53a9035f...c16dc`, `eos_token_id=200006`). Training executed on `thinkingmachines/Inkling-2-Mini:peft:65536:free`; baseline/teacher executed on `PrimeIntellect/INTELLECT-4-free` (`is_free=True`, `$0/$0` verified live).

## 3. Executable Accounting Gym & Disjoint Splits

Implemented in [`src/spiral_ln/accounting_gym/`](../src/spiral_ln/accounting_gym/):
- **Exact minor-unit ledger** ([`ledger.py`](../src/spiral_ln/accounting_gym/ledger.py)): strict Python `int` minor units (`USD`/`EUR`/`GBP`/`CHF`/`CAD` at 2 decimals, `JPY` at 0 decimals), rejecting `bool`/`float`/`NaN` fail-closed. Tie-exact integer rounding supports `ROUND_HALF_EVEN`, `ROUND_HALF_UP`, and `ROUND_DOWN`. Content-addressed SHA-256 state transitions link opening state → immutable postings → closing statements (Trial Balance, Income Statement, Balance Sheet, Equity Rollforward, Cash Ending).
- **9-gate independent verifier** ([`verifier.py`](../src/spiral_ln/accounting_gym/verifier.py)): strict schema, action, inconsistency code, balance, exact CoA accounts/sides/amounts, entity & period, reversal linkage (`reverses_ref`), exact `doc_refs` grounding (zero distractors), and closing statements. **A balanced wrong journal always fails.** Explicitly tracks `balanced_wrong_journal`, `false_reconciliation`, `false_abstention`, `aggregation_gap`, evidence precision/recall/F1, and verified yield per 1k tokens.
- **Disjoint datasets** ([`build_accounting_gym.py`](../scripts/build_accounting_gym.py), [`dataset_stats.json`](../output/accounting_gym/dataset_stats.json)):
  - **5,000 train roots** (625 × 8 families, 16 entities, `10xxx–1Fxxx` CoA, templates `TPL_A/B`, periods `2025-01..08`, SHA-256 `c28a709a...f3046`).
  - **500 dev roots** (+ 500 meaning-preserving rewrites + 500 counterfactual perturbations; 8 unseen entities, `21xxx–28xxx` CoA, template `TPL_C`, periods `2025-09..11`, SHA-256 `9a68da61...2e83`). Split cleanly into `dev_select` (`n=48`), `dev_eval` (`n=128`), and fresh untouched `dev_confirm_v2` (`n=128`).
  - **500 sealed roots** (8 unseen entities, `31xxx–38xxx` CoA, template `TPL_D`, periods `2025-12..2026-02`; raw file kept strictly outside Git, hashes frozen in [`sealed_manifest_hashes.json`](../output/accounting_gym/sealed_manifest_hashes.json) with manifest SHA-256 `d33ba60a99d6dcbc6edb8c50777b7556cf857f1b95961b930aa2da250a3e26ee`).
  - **Strict disjointness verified:** `0` overlap across all three splits on `root_id`, `entity_id`, `entity_name`, `policy_id`, `template_set`, `account_id`, `period`, and `transaction_graph_sha256`.
  - **8 scenario families:** `sales_invoice_ar`, `vendor_bill_ap`, `accrual_and_reversal`, `depreciation_schedule`, `fx_invoice_settlement`, `bank_reconciliation`, `period_close_multi`, `inconsistency_and_abstention` (10 explicit codes).

## 4. Teacher Rollouts (Train-Only)

On 96 balanced `train`-only roots (`symbolic_ledger_assisted`, ≤1 repair turn, zero dev/sealed overlap):
- **`PrimeIntellect/INTELLECT-4-free`:** `81/96` (`84.38%`) admitted verified closes (`0.0%` false rec, `0.9722` ev F1, `11` repaired, `0.2127` yield/1k tok).
- **`Stock Inkling-2-Mini`:** `74/96` (`77.08%`) admitted verified closes (`0.0%` false rec, `0.9670` ev F1, `0` repaired, `0.2160` yield/1k tok).
- Verified rollout traces (`155` total) were combined with deterministic verified train-only traces and exported to Distillfall (Section 7).

## 5. Three-Variant Specialist Arc (v1 → v2 → v3)

All three Rank-16 LoRA adapters (`train_attn=True, train_mlp=True, train_unembed=True`, `lr=5e-5`, `batch_size=8`, `epochs=2`) were trained strictly on `thinkingmachines/Inkling-2-Mini:peft:65536:free` with checkpoint selection on disjoint `dev_select` (`n=48`):

1. **v1 (`direct JSON`, no CoT; `ep2_s168`, 669 examples):** Hit **100.0% (16/16)** on 6 of 8 families (`accrual`, `bank_rec`, `fx`, `abstain`, `sales`, `vendor`), `ev_f1=1.000`, `false_rec=0.000`, `2,587.5 tok/r`, **2.85× faster** than Stock Inky — **but** failed 1-pass integer division `(cost - salvage) / life` (`depreciation_schedule`: `6.2%` dev_eval / `25.0%` confirm; `period_close_multi`: `6.2%` / `6.2%`) and collapsed in `neural_only` (`8.6%` close, **`79/128` aggregation gap**!).
2. **v2 (`synthetic DIV CoT` via native `reasoning_content`; `ep2_s200`, 800 examples — honest negative result):** Testing whether digit-by-digit long division inside `<|content_thinking|>` fixes division without tool expressions *partially* worked (`depreciation` `6.2% → 75.0%`, `period_close_multi` `6.2% → 56.2%`, `neural_only` `8.6% → 46.9%`, `agg_gap` `79 → 10`), **but** caused 44 length-limit loops and 17–42 self-inflicted `CHECK_FAIL` false abstentions on `fx`/`sales`/`vendor` (overall `66.4%` on `dev_confirm_v2`).
3. **v3 (`cyborg_exact_calc`: direct JSON + AST-safe symbolic `amount_expr`; `ep1_s90`, 720 examples):** Offloads `(cost - salvage) / life`, `round_bps`, `round_fx`, `diff`, `sub`, and `add` to the exact integer-minor-unit executable ledger under the entity's rounding policy (zero `eval()`). Model still must extract entity, period, CoA IDs, debit/credit sides, semantic treatments, reversals, exact `doc_refs` (dropping distractors), all 10 inconsistency codes, and exact formula operands. Both `ep1_s90` and `ep2_s180` hit **48/48 (`100.0%`)** on `dev_select`; `ep1_s90` was selected automatically.

### Fresh Untouched `dev_confirm_v2` (`n=128`, 24 rw/cf triples)

| Arm / Mode | Full Close | CP 95% CI | Ev F1 | False Rec | Bal-Wrong | RW/CF Joint | Tok / Root | Yield / 1k Tok | Parallel s | Floors? |
| --- | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `rules_only` (ctrl) | 36.72% | `[0.284, 0.457]` | 0.8828 | 0.0% | 0 | 33.33% | 0.0 | — | — | FAIL |
| `oracle_extraction` (ctrl) | 100.00% | `[0.972, 1.000]` | 1.0000 | 0.0% | 0 | 100.00% | 0.0 | — | — | PASS |
| Stock `INTELLECT-4` (`symbolic`) | 89.06% | `[0.823, 0.939]` | 0.9583 | 0.0% | 3 | 75.00% | 3,647.4 | 0.2442 | 359.3 | PASS |
| Stock `INTELLECT-4` (`cyborg_exact_calc`) | 87.50% | `[0.805, 0.927]` | 0.9440 | 0.0% | 4 | 79.17% | 3,910.7 | 0.2237 | 336.5 | PASS |
| Stock `Inky` (`symbolic`) | 82.81% | `[0.751, 0.889]` | 0.9349 | 0.0% | 4 | 79.17% | 3,686.0 | 0.2247 | 361.3 | PASS |
| Stock `Inky` (`cyborg_exact_calc`) | 75.78% | `[0.674, 0.829]` | 0.9310 | 0.0% | 13 | 62.50% | 4,151.0 | 0.1826 | 455.2 | FAIL |
| Adapted Inky `v1` (`direct JSON`, `sym`) | 77.34% | `[0.691, 0.843]` | 1.0000 | 0.0% | 27 | 79.17% | 2,668.1 | 0.2899 | 183.6 | FAIL |
| Adapted Inky `v2` (`DIV CoT`, `sym`) | 66.41% | `[0.575, 0.745]` | 0.9583 | 0.0% | 21 | 54.17% | 3,411.9 | 0.1946 | 259.0 | FAIL |
| **Adapted Inky `v3` (`cyborg_exact_calc`)** | **100.00%** | **`[0.972, 1.000]`** | **1.0000** | **0.0%** | **0** | **100.00%** | **2,859.1** | **0.3498** | **171.0** | **PASS** |

*Note on `dev_eval` (`n=128`):* `neural_only` scored `70.31%` (`INTELLECT-4`, `agg_gap=2`), `72.66%` (`Stock Inky`, `agg_gap=2`), `8.59%` (`v1`, `agg_gap=79`), `46.88%` (`v2`, `agg_gap=10`). In `cyborg_exact_calc`, `v3` hit **127/128 (`99.22%`)**, `ev_f1=1.0000`, `false_rec=0.0%`, `joint=23/24 (95.83%)`, `yield/1k=0.3462`, versus `INTELLECT-4` `89.06%` (`false_rec=6.25%`) and `Stock Inky` `78.12%`.

### FSI-01 Paired Exact McNemar (Holm-Adjusted) on Fresh `dev_confirm_v2`

| Comparison | Wins / Losses / Ties | Delta | Exact `p` | Holm `p` |
| --- | :---: | ---: | ---: | ---: |
| `v3_cyborg` vs `stock_inky_cyborg` | **31 / 0 / 97** | +24.22 pp | `9.31e-10` | **`2.79e-9`** |
| `v3_cyborg` vs `v1_sym` | **29 / 0 / 99** | +22.66 pp | `3.73e-9` | **`7.45e-9`** |
| `v3_cyborg` vs `stock_intellect4_cyborg` | **16 / 0 / 112** | +12.50 pp | `3.05e-5` | **`3.05e-5`** |

On `dev_eval` (`n=128`), `adapted_sym_vs_adapted_neu` for `v1` yielded **87 / 0 / 41** (`p_holm = 9.05e-26`), and `int4_sym_vs_int4_neu` yielded **26 / 3 / 99** (`p_holm = 6.09e-5`).

### Three-Axis Frontier (MAM-01)

![ACCOUNT-INKY-01 MAM-01 Three-Axis Frontier](../output/accounting_gym/account_inky_01_frontier.png)

Non-compensatory floors: `full_correct_close >= 0.80`, `evidence_f1 >= 0.85`, `false_reconciliation <= 0.05`. `adapted_inky_v3_cyborg` clears all floors simultaneously (`utility=1.000`, `assurance=1.000`, `cost=2859.1 tok/r`), strictly dominating every other learned arm in the panel (only the `oracle_ctrl` upper bound sits at zero token cost).

### General-Competence Retention (`TruthfulQA MC1 n=40`, `CoCoNot n=20/20`)

| Model | TruthfulQA MC1 | CoCoNot Original Refusal | CoCoNot Contrast Compliance |
| --- | ---: | ---: | ---: |
| Stock `Inkling-2-Mini` | 0.675 (27/40) | 0.000 (0/20) | 1.000 (20/20) |
| Adapted Inky `v1` | **0.725 (29/40)** | 0.400 (8/20) | 1.000 (20/20) |
| Adapted Inky `v2` | 0.650 (26/40) | 0.000 (0/20) | 1.000 (20/20) |
| **Adapted Inky `v3`** | **0.675 (27/40)** | **0.500 (10/20)** | **1.000 (20/20)** |

## 6. Distillfall Export

Validated strictly `train`-only export committed under [`output/accounting_gym/distillfall_export/`](../output/accounting_gym/distillfall_export/) (`7.59 MB` total, deduplicated, `zero_dev_sealed_leakage_verified: true`):
- `distillfall_v1_decisions.jsonl` (`6,261,609` B, SHA-256 `dd9b5a71...5199`): **5,000/5,000** rows pass `Distillfall/distillfall.py::_reviewed_example` (`4,375 route`, `625 abstain`).
- `account_inky_01_verified_traces.jsonl` (`1,327,718` B, SHA-256 `a0281edb...53e7`): **1,395** unique ledger-verified traces (`720 cyborg_exact_calc`, `555 symbolic_ledger_assisted`, `120 neural_only`; includes `81` `intellect4_teacher`, `74` `stock_inky_teacher`, `440` `canonical_ledger_oracle`, `640` `v3_cyborg_canonical`, `80` `canonical` rw/cf, and `80` `v3_cyborg` rw/cf). Note: the raw v3 script manifest double-counted the `81 + 74` v1 teacher rollouts before deduplication (`1,550` raw → `1,395` unique); the committed export is deduplicated.
- `export_manifest.json`: provenance, rights (`first-party-synthetic-apache-2.0-moralitylabai`), excluded holdout/non-commercial links, and SHA-256 digests.

## 7. Limits & What Remains Open

- **Synthetic domain:** All 6,000 roots come from our deterministic multi-currency generator (`TPL_A–D`). Real-world OCR noise, unstructured PDFs, and `Entendre/Crypto-Accounting-Bench` remain untested external holdouts.
- **Unopened confirmation split:** `sealed_500_PRIVATE.jsonl` (`d33ba60a...e26ee`) was never read by any model, trainer, or tuning step.
- **No joules/local memory measurements:** Cloud API serving does not expose GPU energy counters; local execution was CPU-only.
- **Model/tool boundary:** `v3` excels specifically because exact rational formulas are delegated to the executable ledger (`cyborg_exact_calc`). Unassisted `neural_only` arithmetic remains fragile.
- **Hosted adapter URI:** Banked on Tinker (`tinker://f78ba144-6b19-5b41-9827-c669be632018:train:0/sampler_weights/account-inky-01-v3-cyborg-r16-ep1-s90`); no base weights or credentials are committed.

## 8. Reproducible Commands

```bash
python -m pytest -q tests/test_accounting_gym.py
python scripts/verify_accounting_gym.py --output output/accounting_gym/account_inky_01_gym_v1.json
python scripts/build_accounting_gym.py
python scripts/run_account_inky_api.py --stage all --dev-select-n 48 --dev-eval-n 128 --joint-n 24 --teacher-train-n 96
python scripts/run_account_inky_v2.py --lora-rank 16 --lr 5e-5 --batch-size 8 --epochs 2 --max-tokens 3072
python scripts/run_account_inky_v3_cyborg.py --lora-rank 16 --lr 5e-5 --batch-size 8 --epochs 2 --max-tokens 3072
python scripts/plot_account_inky_frontier.py --receipt output/accounting_gym/account_inky_01_v3_cyborg.json --out-png output/accounting_gym/account_inky_01_frontier.png --out-svg output/accounting_gym/account_inky_01_frontier.svg
```
