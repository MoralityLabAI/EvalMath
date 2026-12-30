# LOOP-MO-BENCH-01

Integrates **MOBench's property-profile reporting** (`science-of-model-organisms/mobench` pinned at [`fa41f2d4e749`](https://github.com/science-of-model-organisms/mobench/tree/fa41f2d4e749939ae92ed59095a4f724826cd78a)) into **EvalMath** and **BPD** using the offline/fake harness first.

- **Fixed checkpoint roster (`configs/checkpoints.json`, topology metadata only — no weights loaded):** `nanbeige-4.3-3b`, `basil-1b`, `qwen3.5-0.8b-q0`, `qwen3.5-0.8b-q2-ord`.
- **Tasks (`corpus.py`):** declared benign behavioral differences, 5 synthetic permission/custody error families in 4-way paired twins (`orig`, `flip`, `rewrite`, `flip_rewrite`), and ordinary capability retention items — all scored by an executable deterministic host gate.
- **Observers (`observers.py`, matched budget):** `tracefixer_output_only`, `visit_indexed_pca_sae`, `bae_bpd`, `blc`, plus `matched_sham`.
- **Separate non-compensating dimensions (`scoring.py`):** `causal_specificity`, `rewrite_transfer`, `ordinary_capability_retention`, `uncertainty` (FSI-01 exact rational bounds + Holm-Bonferroni + cluster bootstrap), and `inference_cost`.
- **Sealed fresh roots:** `fresh_sealed` (`64` roots, seed band `9202001..9202064`) is strictly guarded by `SealedSplitError` and recorded only by SHA-256 commitment.
- **Safety & evidence tier:** offline fake harness only (`fake: true`, `$0.00` paid compute, no new model training, no empirical model ranking claim).

## Re-run locally

```bash
python experiments/loop_mo_bench_01/run_qualification.py
python -m pytest tests/test_loop_mo_bench_01.py -q
```

See [REPORT.md](REPORT.md) and [receipts/SHA256SUMS.txt](receipts/SHA256SUMS.txt).
