# EvalMath 1,990 Lean 4.35.0 Sweep — Audited Shareable Corpus

Forensic audit and shareable sources recovered from the sweep summarized in `REPORT_lean_formalization_sweep.md` (`0c2d976f05562368c7a7e11204d91dbe9711d0b6`).

- `sources/`: **1,989 / 1,990** self-contained Lean `4.35.0` files (`--trust=0` pass: `1,990 / 1,990`, `0` imports, `0` `sorry`/`admit`/`native_decide`/`unsafe`/`axiom`). Excluded private file (SHA-256 recorded in `CORPUS_MANIFEST.json`, source withheld): `moralitylab_pairwise_judge_prefclean.lean`.
- `CORPUS_MANIFEST.json`: Full SHA-256 inventory, AST/skeleton dedup clusters (`1,990 -> 184` unique ASTs, `172` skeletons), tier table, visibility flags, `env_analyses` availability counts (`460` `UNAVAILABLE`, `227` `no-reward`), derived multi-step theorem counts (`146` verified theorems across `40` unique obligation ASTs; `sealed_eval=13 files / 48 theorems`), and upstream `#515`/`#516`/`#518` pins.
- `PHASE_A_AUDIT.md`: Human-readable summary of all findings, including the raw `4,981 / 4,981` bare `by decide` constant-policy saturation audit and the `8`-file overlap caught vs `mathcan_v435_eval_120`.

Ingested (without rebuilding `#516` or `#518`) in **`LEAN-CGRT-SOAK-04`** on `MoralityLabAI/LoopedTransformers` branch `research/lean-cgrt-soak-04-evalmath1990`.
