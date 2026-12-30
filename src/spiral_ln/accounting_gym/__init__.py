"""ACCOUNT-INKY-01: Verifiable accounting compactification gym for EvalMath.

Exact integer minor-unit double-entry ledger, replayable state transitions,
disjoint train/dev/sealed scenario generation, 9-gate independent verifier,
FSI-01 paired inference, MAM-01 three-axis assurance frontier, and Distillfall
provenance export.

Evidence scope:
  - Ledger arithmetic and verifier checks: algebraic identity / exact finite domain.
  - Upstream benchmark pins and licenses: audited metadata manifest.
  - Model evaluations (INTELLECT-4, stock Inky, adapted Inky): empirical API runs
    under strict $0.00 free-tier guards and CPU-only local verification.
"""

from __future__ import annotations

CAMPAIGN_ID = "ACCOUNT-INKY-01"
EVALMATH_BASE_COMMIT = "98008b65123f2632f3979849d2bc36db05352c18"

FREE_TINKER_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
FREE_INTELLECT4_MODEL = "PrimeIntellect/INTELLECT-4-free"
INKLING_HF_REPO = "thinkingmachines/Inkling-2-Mini"
INKLING_HF_REVISION = "5703cc202c340ac1bfcaa761345d5fd4cfc1d21c"

TOKENIZER_PINS = {
    "repo": INKLING_HF_REPO,
    "revision": INKLING_HF_REVISION,
    "tokenizer_json_sha256": "7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6",
    "chat_template_sha256": "53a9035f3255945704b5857657cfb00c1165090c0641c4f782a0cbf268cc16dc",
    "eos_token_id": 200006,
}

SCENARIO_FAMILIES = (
    "sales_invoice_ar",
    "vendor_bill_ap",
    "accrual_and_reversal",
    "depreciation_schedule",
    "fx_invoice_settlement",
    "bank_reconciliation",
    "period_close_multi",
    "inconsistency_and_abstention",
)

INCONSISTENCY_CODES = (
    "invoice_total_mismatch",
    "bank_closing_mismatch",
    "duplicate_reference_conflict",
    "payment_allocation_mismatch",
    "tax_total_mismatch",
    "exchange_rate_mismatch",
    "missing_required_document",
    "wrong_period_cutoff",
    "reclassification_support_mismatch",
    "schedule_rollforward_mismatch",
)

PINNED_UPSTREAM = {
    "finbalance": {
        "url": "https://github.com/Devansh1105/finbalance",
        "revision": "a1062b7b392eaf53311308c2f63cf748b68bb8cf",
        "code_license": "Apache-2.0",
        "data_license": "CC-BY-4.0",
        "usage": "design_reference_doc_schemas_and_inconsistency_codes_reimplemented_in_exact_minor_units",
    },
    "finrule_bench": {
        "url": "https://github.com/arunvignesh28/FinRule-Bench",
        "revision": "1fd7ba1036f542b77eaac978427ce99f84a54f82",
        "code_license": "MIT",
        "usage": "design_reference_statement_identities_and_violation_localization",
    },
    "accounting_data_simulation": {
        "url": "https://github.com/gaulinmp/AccountingDataSimulation",
        "revision": "06dfc073aa468e1ccddfb8266aea6464e0992bb4",
        "code_license": "NO_LICENSE_FOUND",
        "usage": "design_reference_only_no_source_copied",
    },
    "crypto_accounting_bench": {
        "url": "https://huggingface.co/datasets/Entendre/Crypto-Accounting-Bench",
        "revision": "0ec25963a7dc7214d95bc67fbeeb8280182e52d8",
        "data_license": "CC-BY-NC-4.0",
        "usage": "external_holdout_untouched_never_trained_or_distilled",
    },
    "finsight_models": {
        "url": "https://huggingface.co/PrashaGujrati/finsight-models",
        "revision": "bb1dd97d959cd486c15bbd3ee2d06aa2a84fbe98",
        "code_license": "Apache-2.0",
        "base_model": "Qwen/Qwen3.5-2B",
        "usage": "audited_excluded_incompatible_base_architecture",
    },
    "qwen3_4b_finqa_lora": {
        "url": "https://huggingface.co/Tanatas298/qwen3-4b-finqa-lora",
        "revision": "6e5e8ee0981257b556bd881037aecfd9ff97e497",
        "code_license": "Apache-2.0",
        "base_model": "Qwen/Qwen3-4B",
        "usage": "audited_excluded_incompatible_base_architecture",
    },
    "mindweave_accounting_ledger_us": {
        "url": "https://huggingface.co/datasets/mindweave/accounting-ledger-us",
        "revision": "b2f2d0890353438b4473f2c3b2d2b5e15a5132a0",
        "data_license": "CC-BY-NC-4.0",
        "usage": "audited_excluded_noncommercial_fresh_synthetic_used_instead",
    },
    "flarexio_accounting_distill": {
        "url": "https://huggingface.co/datasets/flarexio/accounting-distill",
        "revision": "facc9de3103fd692fcbd60b9558cd7999cc45ffa",
        "data_license": "NO_LICENSE_FOUND",
        "usage": "audited_excluded_missing_license",
    },
}
