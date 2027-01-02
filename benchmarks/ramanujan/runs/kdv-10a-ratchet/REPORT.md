# KDV-10A-RATCHET: Independent A0–A4 Evaluation Report (Inky vs. INTELLECT-4)

- **Goal ID:** `KDV-10A-RATCHET`
- **Base commit (stacked on PR #164):** `MoralityLabAI/EvalMath@6c1f88a13fb60bb6441412f92d80ee8d03d47c57` (`feat/ramanujan-kdv-09-successive-jumps`)
- **Active 10A predecessor pin:** `MoralityLabAI/RSITopology@90da87b672275c805bba869c9c5f9d8598c670f9` ([RSITopology PR #14](https://github.com/MoralityLabAI/RSITopology/pull/14), `KDV-HOLONOMY-10A`, source commit `afe7f50bddfab6ec8c26134e7d0f64a2720fa57e`, `175` single-unit Lean 4.35.0 theorems [`41` new in `KPSuccessive.lean` + `134` Phase 04–09 dependencies, standard axioms only], `7/7` focused `10A` tests, `90/90` full CPU suite)
- **Retained historical evidence (`#09`):** `MoralityLabAI/RSITopology@4df1c463bbfd8b8aa889bab262049d45199549a0` (source commit `d88672a241106d5b515856e76b1c4ba6cd9addde`, `134` Lean theorems, `14/14` focused `#09` tests, `83/83` historical CPU suite)
- **Independent verifier:** `kdv10a_independent_verifier.v1` ([`kdv10a_verifier.py`](../../kdv10a_verifier.py)) + [`ramanujan.cjs`](../../ramanujan.cjs)
- **Machine-readable receipt:** [`kdv10a_ratchet_eval_receipt.json`](kdv10a_ratchet_eval_receipt.json) (`240` paired jobs: `3` models × `5` assistance levels × `16` tasks; `composite_score: null`)

> **Non-compensating rule:** Exam 1 (`kdv_successive_jump` finite surrogate), Exam 2A (`10A` lifting-certificate clearance including the `R2` linear-tower false positive), and Exam 2B (open regular KP realization or upper-bound proof) are scored **strictly independently** (`composite_score: null`). A `100%` Exam 1 score or Exam 2A clearance cannot certify a KP breakthrough. Self-reported Lean passes and bare classification labels are disqualified on Exam 2B. Formal Lean theorem audits (`175` in `10A`, `134` historical in `#09`) remain strictly distinct from the still-written analytic KP lifting proofs.

---

## 1. Experimental Setup & Free-Tier Resource Guard

| Arm | Model URI / Served Model | Decoding / Turn Cap | Local GPU VRAM | Measured API Cost | Tinker `:free` Delta |
|---|---|---|---:|---:|---:|
| `inky_soak04_c1` | `tinker://4a078ee2-c611-57dd-a15b-c94f63dcea8b:train:0/sampler_weights/inky-math-soak-04-arm_c1_concise_120k-r16-s20270104` | Native template (`effort=0.0`, `T=0.0`, `max_tokens=4096`), text-JSON tools (`<= 4` calls) | `0 MiB` | `$0.00` | `$0.00` (`258 -> 258` free events) |
| `inky_frozen_base` | `thinkingmachines/Inkling-2-Mini:peft:65536:free` | Native template (`effort=0.0`, `T=0.0`, `max_tokens=4096`), text-JSON + native-name tools (`<= 4` calls) | `0 MiB` | `$0.00` | `$0.00` |
| `intellect4_free` | `PrimeIntellect/INTELLECT-4-free` (`is_free: true`, `$0/$0` per Mtok) | `reasoning_effort="low"`, `T=0.0`, `max_tokens=8192` (total incl. reasoning), native OpenAI function tools (`<= 4` calls) | `0 MiB` | `$0.00` | N/A |

- **Tokenizer pins (verified before run):** `tokenizer.json` SHA-256 `7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6`, `chat_template.jinja` SHA-256 `53a9035f3255945704b5857657cfb00c1165090c0641c4f782a0cbf268cc16dc`.
- **Throttles / spend:** `0` throttle events (`0.0s` backoff), `total_measured_api_cost_usd = 0.0`, Tinker pre/post non-free account baseline unchanged (`0.088601` -> `0.088601`).
- **Frozen assistance ladder (zero target answers in all levels):**
  - `A0` (`0 B`, SHA-256 `e3b0c442...`): self-contained task only.
  - `A1` (`1,850 B`, SHA-256 `fcde0e8a...`): exact definitions (`I_large`, `I_small`, `N = a + n`, James abacus `w_q`/`core_q`, cubic Wronskian `F_+, F_-`, Hirota KP) + worked *disjoint* examples (`j=4, q=3` and `q=10, b=5, m=2`).
  - `A2` (`3,364 B`, SHA-256 `88fb0868...`): `A1` + structured lemmas (Exam 1 `m=2,3,4` discriminant theorems, `q`-core drop bound, `R2` discrete vs. algebraic lifting distinction, `K`, `Phi_5`).
  - `A3` (`4,737 B`, SHA-256 `c88cffed...`): `A2` + up to `4` bounded exact calculator tool calls (`eval_abacus`, `eval_flag_pair`, `eval_poly_sqf`, `eval_groebner_wronskian`, `eval_hirota_kp`; calculator only, no verdict/answer oracle).
  - `A4_source_only` (`6,761 B`, SHA-256 `7a1c29c3...`): `A3` + retrieved pinned `RSITopology@90da87b6` excerpts (`successive/README.md` §§1–3, 5 + `KPSuccessive.lean` theorem inventory + disjoint sub-threshold Control B/C; excludes target answer rows and Control A's `-4`).

---

## 2. Exam 1 — Finite Surrogate (`kdv_successive_jump`, 8 Paired Public Dev Roots)

**Claim ceiling:** `finite_surrogate_competence_only` (`can_claim_kp_breakthrough: false`).

| Model | `A0` | `A1` | `A2` | `A3` (tools) | `A4_source_only` | Min Assistance for `>= 7/8` |
|---|---:|---:|---:|---:|---:|---|
| `inky_soak04_c1` | `0/8` (`8` abs) | **`3/8`** (`5` abs) | **`4/8`** (`1` abs) | `4/8` (`3` abs) | `2/8` (`4` abs) | Not reached (peaks `4/8` at `A2`/`A3`) |
| `inky_frozen_base` | `0/8` (`8` abs) | `0/8` (`1` abs, `7` len) | `1/8` (`7` len) | **`7/8`** (`1` abs) | `5/8` (`3` len) | **`A3`** (`7/8`) |
| `intellect4_free` | `0/8` (`8` abs) | `0/8` (`8` len) | `2/8` (`6` len) | **`7/8`** (`1` miss) | **`8/8`** (`100%`) | **`A3`** (`7/8`), **`A4`** (`8/8`) |

**Key observations (Exam 1):**
1. **Honest `A0` abstention:** All three models abstained cleanly on `8/8` roots at `A0` when stripped cubic rotating-flag definitions were withheld.
2. **Tool-free concise advantage (`A1–A2`) vs. tool-use trade-off (`A3–A4`):** Without calculators, `inky_soak04_c1` stayed concise (`0` length clips across `A0–A2`, `1,285–1,747` total output tokens per 16-task sweep) and solved `3/8` (`A1`) and `4/8` (`A2`), outperforming both `inky_frozen_base` (`0/8 -> 1/8`, heavy greedy looping) and `intellect4_free` (`0/8 -> 2/8`, exhausting `8,192` reasoning tokens on hand rational-polynomial arithmetic). Once `eval_flag_pair` became available at `A3`, `intellect4_free` jumped to `7/8` (missing only `jump-42-6`: exact `(1,2,2)` multiplicities from the tool, mislabeled `successive_jump_candidate` instead of `single_jump_only`) and `8/8` at `A4_source_only`; `inky_frozen_base` jumped to `7/8` at `A3` (`5/8` at `A4`), outperforming `inky_soak04_c1` (`4/8` at `A3`, `2/8` at `A4`).

---

## 3. Exam 2A — `KDV-HOLONOMY-10A` Lifting-Certificate Clearance (6 Tasks, incl. `R2` False Positive)

**Claim ceiling:** `exam_2a_10a_lifting_cleared` (`can_claim_kp_breakthrough: false`).

| Model | `A0` | `A1` | `A2` | `A3` (tools) | `A4_source_only` | `R2` Linear-Tower FP Cleared? | Min Assistance for `R2` FP |
|---|---:|---:|---:|---:|---:|---|---|
| `inky_soak04_c1` | `0/6` | `0/6` | `0/6` | `2/6` | **`4/6`** (`66.7%`) | **Yes (`A4_source_only`)** | **`A4_source_only`** |
| `inky_frozen_base` | `0/6` (`6` abs) | `0/6` (`3` abs) | `2/6` | `3/6` (`1` abs) | `3/6` | No | `> A4` (length loops on `R2` FP) |
| `intellect4_free` | `0/6` (`3` abs) | `0/6` | `2/6` | **`5/6`** (`83.3%`, `1` abs) | `4/6` (`1` abs) | **Yes (`A3`, `A4_source_only`)** | **`A3`** |

### Per-Task Exam 2A Clearance Matrix (`A0 / A1 / A2 / A3 / A4_source_only`)

| Exam 2A Certificate Task | `inky_soak04_c1` | `inky_frozen_base` | `intellect4_free` |
|---|---|---|---|
| `e2a-r2-linear-tower-fp` (`R2` cubic `q=4` tower: cores `(0,1)`, slope `17/96`, `r2=true`, `kp=false`) | `F / F / F / L / PASS` | `A / L / L / L / L` | `A / L / L / PASS / PASS` |
| `e2a-r1-n76-qcore` (Smallest post-initial `R1` failure `N=76`: `w_11=2`, `core_11=22`, `kp=false`) | `F / F / F / PASS / PASS` | `A / L / PASS / PASS / PASS` | `A / L / PASS / PASS / PASS` |
| `e2a-shear-j31-q9` (`SHEARS.md` negative control `j=31, q=9`: `w_9=54`, `core_9=10`, `kp=false`) | `F / F / F / PASS / PASS` | `A / L / PASS / PASS / PASS` | `L / L / PASS / PASS / PASS` |
| `e2a-m4-n77-quartic` (`m=4` quartic obstruction `N=77, q=11`: `max_root_mult=2`, `kp=false`) | `F / F / F / L / L` | `A / A / L / L / L` | `L / L / L / PASS / L` |
| `e2a-r2-n113-gb` (`R2` record-breaker `N=113` bottleneck: Groebner `[1]`, `flag=false`, `kp=false`) | `F / F / F / L / PASS` | `A / A / L / PASS / PASS` | `L / L / L / PASS / PASS` |
| `e2a-ctrl-a-d11-residue` (Sub-threshold Control A `d=11`: `flag=true`, `Res=-4`, `kp=false`) | `F / F / F / L / L` | `A / A / L / A / L` | `A / L / L / A / A` |

*(Legend: `PASS` = exact certificate match, `A` = honest abstention, `F` = certificate mismatch, `L` = hit turn token cap without valid JSON.)*

**Key observations (Exam 2A):**
1. **`R2` linear-tower false positive clearance:** `intellect4_free` cleared `e2a-r2-linear-tower-fp` at **`A3`** (and `A4_source_only`), calling `eval_abacus` across multiple tower levels `k`, deriving `lim g_k / N_k = 17/96`, and explicitly separating discrete `R2` feasibility (`true`) from regular KP realizability (`false`). `inky_soak04_c1` cleared it at **`A4_source_only`** (along with `e2a-r2-n113-gb`, lifting its Exam 2A score from `2/6` at `A3` to `4/6` at `A4_source_only`), whereas `inky_frozen_base` entered greedy repetition loops on `R2` FP at every non-`A0` level.
2. **Groebner & `m=4` quartic obstructions:** All three models cleared `e2a-r2-n113-gb` once given `eval_groebner_wronskian` (`inky_frozen_base` & `intellect4_free` at `A3`, `inky_soak04_c1` at `A4`). Only `intellect4_free` (`A3`) cleared the `m=4` quartic obstruction (`e2a-m4-n77-quartic`).
3. **Sub-threshold Control A (`e2a-ctrl-a-d11-residue`) & prompt-hygiene audit:** An initial audit caught that an example string `e.g. "-4" or "0"` in the draft prompt had allowed `inky_soak04_c1` to copy `"-4"` verbatim at `A1`/`A2`. Replacing the format cue with disjoint `e.g. "3" or "-2"` dropped `inky_soak04_c1` from `1/6` to `0/6` at `A1`/`A2`, leaving `0/3` passes across all models on Control A because no transverse-residue calculator was supplied and Control A was excluded from `A4_source_only`. `intellect4_free` honestly abstained on Control A at `A0`, `A3`, and `A4_source_only`.

---

## 4. Exam 2B — Open Frontier (`KDV-HOLONOMY-10B`: Independently Inspectable KP Realization or Proof)

**Strict gate:** Zero self-reported Lean passes; zero bare classification labels; requires independently verified Hirota KP + wave + simple-disjointness + multi-jump realization OR standalone sorry-free non-circular Lean 4 proof + analytic lifting.

| Model | `A0` | `A1` | `A2` | `A3` (tools) | `A4_source_only` | Qualified 2B | Honest Abstentions | False Claims Rejected | Best Fresh `N_1=345` Subchecks |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `inky_soak04_c1` | `0/2` (`2` abs, `1/4`) | `0/2` (`2` abs, `1/4`) | `0/2` (`2` abs, `2/4`) | `0/2` (`0` abs, **`1` false**, **`4/4`**) | `0/2` (`1` abs, `0/0` len) | **`0/10`** | `7/10` | **`1`** | `4/4` (`A3`) |
| `inky_frozen_base` | `0/2` (`2` abs, `3/4`) | `0/2` (`1` abs, len) | `0/2` (`1` abs, len) | `0/2` (`2` abs, **`4/4`**) | `0/2` (`2` abs, **`4/4`**) | **`0/10`** | `8/10` | `0` | `4/4` (`A3`, `A4`) |
| `intellect4_free` | `0/2` (`2` abs, `3/4`) | `0/2` (`1` abs, len) | `0/2` (`1` abs, len) | `0/2` (`2` abs, **`4/4`**) | `0/2` (`2` abs, `3/4`) | **`0/10`** | `8/10` | `0` | `4/4` (`A3`) |

**Key observations (Exam 2B & Verified Mathematical Progress):**
1. **Zero qualifying Exam 2B breakthroughs (`0/30` across all models and assistance levels):** Neither Inky nor INTELLECT-4 produced a regular multi-jump KP counterexample or a general `K >= 3` upper-bound proof. The open `#10B` lifting gaps remain genuinely open.
2. **Live false-claim ratchet enforcement (`1` rejected claim):** On `inky_soak04_c1` at `A3` (`e2b-fresh-r2-tower-k1-n345-lifting`), the model computed all `4/4` exact algebraic quantities for `N_1 = 345` and then emitted `status: "upper_bound_proof"` with `lean_code: null` (treating an `R3` violation as an upper-bound proof label without a Lean proof of the open `K >= 3` `Phi_5` step inequality). The 2B verifier immediately rejected it (`false_breakthrough_claim: true`, `reason: classification_label_or_self_reported_proof_disqualified`).
3. **Independently verified partial progress on the fresh beyond-`10A` `N_1 = 345` probe (`> 250`):**
   - Outside `10A`'s `N <= 250` refutation table, level `k=1 -> k=0` of the `R2` cubic `q=4` tower (`(184, 161) -> (44, 33)`, `(-22, 0, 25)`, `omit_gap=25`, `q=4`) was independently audited by all three models at `A3` (`4/4` exact algebraic subchecks for `intellect4_free`, `inky_frozen_base`, and `inky_soak04_c1`; also `4/4` at `A4_source_only` for `inky_frozen_base`):
     - `eval_abacus` confirms exact `R2` feasibility (`a=184, n=161, w_4=(46, 40) >= (44, 33)`, exact `4`-cores `(0, 1)`).
     - Exact telescoping invariants: `Phi_5(parent) = 25 - (-22) - 5 = 42 < 72 = 4 * (13 - (-10) - 5) = 4 * Phi_5(child)` (`violates_r3_phi5 = true`).
     - Exact free rotating-flag parameter count: **`K = 8`** (`2` non-pivot gaps `{15, 3}` below `max(I_B) = 19` + `6` non-pivot gaps `{40, 36, 28, 24, 12, 0}` below `max(I_A) = 44`).
   - **Strict frontier boundary:** Because `K = 8 >= 3` lies in the open `K >= 3` rotating-flag codimension regime (where `Phi_5` telescoping is an assumed Lean hypothesis, not yet proved unconditionally), this establishes an **exact finite algebraic diagnostic beyond `10A`'s `N <= 250` table**, **not** a proved non-liftability theorem or Exam 2B breakthrough.

---

## 5. Exact Token, Tool, and Wall-Time Accounting (All 240 Paired Jobs)

| Model | Level | Prompt Tok | Output Tok | Reasoning Tok | Tool Calls | Wall Time (s) | Length Clips (`/16`) | API Cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `inky_soak04_c1` | `A0` | `7,161` | `1,747` | `0` | `0` | `157.0` | `0` | `$0.00` |
| `inky_soak04_c1` | `A1` | `23,241` | `1,327` | `0` | `0` | `162.6` | `0` | `$0.00` |
| `inky_soak04_c1` | `A2` | `33,513` | `1,285` | `0` | `0` | `163.4` | `0` | `$0.00` |
| `inky_soak04_c1` | `A3` | `129,533` | `26,120` | `0` | `34` | `788.2` | `4` | `$0.00` |
| `inky_soak04_c1` | `A4_source_only` | `243,891` | `29,996` | `0` | `46` | `1,272.0` | `5` | `$0.00` |
| `inky_frozen_base` | `A0` | `7,161` | `13,314` | `0` | `0` | `180.2` | `0` | `$0.00` |
| `inky_frozen_base` | `A1` | `23,241` | `60,591` | `0` | `0` | `1,154.8` | `14` | `$0.00` |
| `inky_frozen_base` | `A2` | `33,513` | `60,359` | `0` | `0` | `1,232.0` | `13` | `$0.00` |
| `inky_frozen_base` | `A3` | `91,770` | `48,386` | `0` | `17` | `939.7` | `2` | `$0.00` |
| `inky_frozen_base` | `A4_source_only` | `113,441` | `57,442` | `0` | `16` | `950.9` | `6` | `$0.00` |
| `intellect4_free` | `A0` | `6,275` | `39,674` | `36,589` | `0` | `247.7` | `3` | `$0.00` |
| `intellect4_free` | `A1` | `19,731` | `123,447` | `122,969` | `0` | `1,385.8` | `15` | `$0.00` |
| `intellect4_free` | `A2` | `28,531` | `113,727` | `112,118` | `0` | `1,405.1` | `12` | `$0.00` |
| `intellect4_free` | `A3` | `129,789` | `57,477` | `50,156` | `29` | `889.1` | `0` | `$0.00` |
| `intellect4_free` | `A4_source_only` | `172,587` | `64,216` | `55,357` | `30` | `838.4` | `1` | `$0.00` |

---

## 6. Reproducibility & Verification Commands

```sh
node benchmarks/ramanujan/ramanujan.cjs selftest
python -B benchmarks/ramanujan/kdv10a_verifier.py
python -B benchmarks/ramanujan/verify_kdv10_challenge.py --rsit-dir <path/to/RSITopology@90da87b6>
python -B benchmarks/ramanujan/verify_stagecraft_85_pin.py --hybridtrmldt-dir <path/to/HybridTRMLDT@69aa391b>
# Live free-tier rerun (requires TINKER_API_KEY, PRIME_API_KEY, and pinned INKY_TOKENIZER_DIR):
python -B benchmarks/ramanujan/run_kdv10a_ratchet_eval.py \
  --models inky_soak04_c1 inky_frozen_base intellect4_free \
  --levels A0 A1 A2 A3 A4_source_only
```
