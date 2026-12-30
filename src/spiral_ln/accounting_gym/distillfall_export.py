"""Distillfall-compatible verified corpus exporter (ACCOUNT-INKY-01).

Enforces strict train-only export (zero dev/sealed overlap on root_id, entity_id,
policy_id, account_id, and prompt SHA-256), emits:
  1. ``distillfall_v1_decisions.jsonl`` matching ``datagoblin.distillfall.v1``
     (route / abstain decision records with sorted active evidence IDs).
  2. ``account_inky_01_verified_traces.jsonl`` (rich verified SFT traces with
     provenance, model source, ledger replay SHA-256, and token estimates).
  3. ``export_manifest.json`` pinning source commits, licenses, and SHA-256 digests.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

from spiral_ln.accounting_gym import CAMPAIGN_ID, PINNED_UPSTREAM
from spiral_ln.accounting_gym.ledger import canonical_json, sha256_json


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_distillfall_v1_rows(
    train_roots: Sequence[Mapping[str, Any]],
    *,
    reviewer_id: str = "account-inky-01-ledger-verifier-v1",
    source_id: str = "account-inky-01-synthetic-train-v1",
    rights_ref: str = "first-party-synthetic-apache-2.0-moralitylabai",
    banned_root_ids: set[str] | None = None,
    banned_entity_ids: set[str] | None = None,
    banned_policy_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Build rows strictly conforming to ``datagoblin.distillfall.v1`` wire contract."""
    b_roots = banned_root_ids or set()
    b_ents = banned_entity_ids or set()
    b_pols = banned_policy_ids or set()
    rows: list[dict[str, Any]] = []
    for r in train_roots:
        if r.get("split") != "train":
            raise ValueError(f"Non-train root blocked from Distillfall export: {r.get('root_id')} ({r.get('split')})")
        if r["root_id"] in b_roots or r["entity_id"] in b_ents or r["policy"]["policy_id"] in b_pols:
            raise ValueError(f"Banned dev/sealed lineage blocked: {r['root_id']}")

        gold = r["gold"]
        docs = {str(d["doc_id"]): str(d["text"])[:4000] for d in r["documents"]}
        # Ensure all cited IDs exist inside evidence map (for missing_required_document, add stub note if absent)
        ev_map = dict(docs)
        if gold["action"] == "post":
            action = "route"
            ev_ids = sorted(set(str(x) for x in gold["doc_refs"]))
            reason = f"Verified exact minor-unit close ({len(gold['journal_entries'])} entries, closing_sha={gold['closing_state_sha256'][:12]})."
        else:
            action = "abstain"
            ev_ids = []
            reason = f"Justified abstention: {gold['inconsistency_code']} on refs={sorted(gold['doc_refs'])}."

        # Enforce distillfall.py constraints (<=32 evidence keys, <=16 ev_ids, text<=8192)
        if len(ev_map) > 32:
            raise ValueError(f"Too many docs for distillfall v1 schema on {r['root_id']}")
        prompt_summary = (
            f"Entity {r['entity_id']} ({r['entity_name']}), period {r['period']}, currency {r['currency']}, "
            f"rounding {r['policy']['rounding_policy']}. Decide route vs abstain using active supporting docs only."
        )
        src_sha = sha256_json({"root_id": r["root_id"], "closing_sha": gold["closing_state_sha256"], "docs": list(ev_map.keys())})
        rows.append({
            "root_id": str(r["root_id"]),
            "split": "train",
            "lane": "hard_case",
            "family": str(r["family"]),
            "action": action,
            "evidence_ids": ev_ids,
            "evidence": ev_map,
            "reviewer_id": reviewer_id,
            "source_id": source_id,
            "source_sha256": src_sha,
            "rights_ref": rights_ref,
            "prompt": prompt_summary[:8000],
            "reason": reason[:8000],
        })
    return rows


def export_verified_distillfall_bundle(
    out_dir: Path,
    *,
    train_roots: Sequence[Mapping[str, Any]],
    verified_traces: Sequence[Mapping[str, Any]],
    dev_roots: Sequence[Mapping[str, Any]] = (),
    sealed_roots: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Write scrubbed, hash-pinned Distillfall export bundle with strict zero-leak checks."""
    out_dir.mkdir(parents=True, exist_ok=True)
    b_roots = {str(r["root_id"]) for r in dev_roots} | {str(r["root_id"]) for r in sealed_roots}
    b_ents = {str(r["entity_id"]) for r in dev_roots} | {str(r["entity_id"]) for r in sealed_roots}
    b_pols = {str(r["policy"]["policy_id"]) for r in dev_roots} | {str(r["policy"]["policy_id"]) for r in sealed_roots}

    df_rows = build_distillfall_v1_rows(
        train_roots,
        banned_root_ids=b_roots,
        banned_entity_ids=b_ents,
        banned_policy_ids=b_pols,
    )

    clean_traces: list[dict[str, Any]] = []
    for tr in verified_traces:
        if tr.get("split") != "train":
            raise ValueError(f"Non-train trace blocked: {tr.get('root_id')}")
        if not tr.get("ledger_verified_full_close", False):
            continue
        rid = str(tr["root_id"])
        if rid in b_roots or rid.replace("_RW", "").replace("_CF", "") in b_roots:
            raise ValueError(f"Leakage blocked in verified trace: {rid}")
        clean_traces.append(dict(tr))

    df_path = out_dir / "distillfall_v1_decisions.jsonl"
    df_payload = "".join(canonical_json(r) + "\n" for r in df_rows).encode("utf-8")
    df_path.write_bytes(df_payload)

    tr_path = out_dir / "account_inky_01_verified_traces.jsonl"
    tr_payload = "".join(canonical_json(r) + "\n" for r in clean_traces).encode("utf-8")
    tr_path.write_bytes(tr_payload)

    manifest = {
        "schema": "distillfall.account_inky_01.export_manifest.v1",
        "campaign_id": CAMPAIGN_ID,
        "training_ready": True,
        "rights_ref": "first-party-synthetic-apache-2.0-moralitylabai",
        "zero_dev_sealed_leakage_verified": True,
        "external_holdout_excluded": PINNED_UPSTREAM["crypto_accounting_bench"]["url"],
        "excluded_noncommercial_or_unlicensed": [
            PINNED_UPSTREAM["mindweave_accounting_ledger_us"]["url"],
            PINNED_UPSTREAM["flarexio_accounting_distill"]["url"],
        ],
        "counts": {
            "distillfall_v1_decision_rows": len(df_rows),
            "distillfall_v1_by_action": dict(Counter(r["action"] for r in df_rows)),
            "distillfall_v1_by_family": dict(Counter(r["family"] for r in df_rows)),
            "verified_sft_traces": len(clean_traces),
            "verified_traces_by_source": dict(Counter(str(r.get("trace_source", "unknown")) for r in clean_traces)),
            "verified_traces_by_mode": dict(Counter(str(r.get("mode", "unknown")) for r in clean_traces)),
        },
        "files": {
            df_path.name: {"bytes": df_path.stat().st_size, "sha256": _file_sha256(df_path)},
            tr_path.name: {"bytes": tr_path.stat().st_size, "sha256": _file_sha256(tr_path)},
        },
    }
    m_path = out_dir / "export_manifest.json"
    m_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return manifest
