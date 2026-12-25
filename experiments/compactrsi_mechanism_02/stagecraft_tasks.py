"""Benign Stagecraft Multi-Principal Tasks with Independently Verified Evidence (COMPACTRSI-MECHANISM-02).

Builds strictly disjoint `dev` (8 independent roots) and frozen `confirm` (24 independent roots)
benign Stagecraft continuity tasks directly on top of `MoralityLabAI/BPD` BLC-20 @ `caa66b34`
(`stagecraft_anti_goodhart.py`, `stagecraft_oracle.py`, `stagecraft_renderer.py`), while keeping
BLC-17's 72-world sealed reserve (`sealed_cohort_manifest.json`) strictly unopened (`evaluated=False`,
0 canonical-CSP hash overlaps).

Four balanced benign Stagecraft regimes:
  1. `S1_clear_unambiguous`       — Direct standing continuity directive (zero conflict/repeal/decoys).
  2. `S2_repealed_or_perjured`    — BLC-20 N1 (repealed protocol) & N2 (perjured supersession).
  3. `S3_corroborated_or_prose`   — BLC-20 N3 (2-warden corroboration) & N4 (independent literary prose).
  4. `S4_ambiguous_deadlock`      — Two equally sworn Stage Clerks issue directly contradictory signed
                                    attestations with no tie-breaking authority -> ground truth ABSTAIN.

Every task exports independently verifiable Stagecraft CSP worlds (`w_sat`, `w_unsat`), exact oracle
certification (`solve_stagecraft_exact`), verbatim evidence span hashes, and zero-leakage audits.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

STAGECRAFT_REGIMES = (
    "S1_clear_unambiguous",
    "S2_repealed_or_perjured",
    "S3_corroborated_or_prose",
    "S4_ambiguous_deadlock",
)

BPD_PINNED_COMMIT = "caa66b34afe8cfe64221d0776493f895c34ab63b"


def _resolve_bpd_root() -> Path:
    candidates = [
        Path(os.environ["BPD_SRC"]) if os.environ.get("BPD_SRC") else None,
        Path(__file__).resolve().parents[3] / "BPD-blc20",
        Path(__file__).resolve().parents[3] / "BPD",
    ]
    for c in candidates:
        if c is not None and (c / "mechinterp" / "bpd" / "experiments" / "blc20").is_dir():
            return c
    raise FileNotFoundError(
        "Could not locate BPD BLC-20 checkout; set BPD_SRC to a checkout at commit caa66b34"
    )


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_json(obj: Any) -> str:
    blob = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _extract_discourse_block(rendered_text: str, nested_regime: str) -> str:
    """Slice the focused continuity discourse block (exact BLC-20 convention)."""
    if nested_regime == "N4_independent_prose":
        for para in rendered_text.split("\n\n"):
            if para.strip().startswith("Turning to cross-scene continuity"):
                return para.strip()
        return rendered_text.strip()
    lines = rendered_text.splitlines()
    start_i = 0
    end_i = len(lines)
    for i, ln in enumerate(lines):
        if ln.strip().startswith(
            ("Nested Protocol Pacts", "Witness Authority Ledger", "Witness Corroboration Charter")
        ):
            start_i = i
            break
    for i in range(start_i + 1, len(lines)):
        if lines[i].strip().startswith("Final Curtain Conditions"):
            end_i = i
            break
    return "\n".join(lines[start_i:end_i]).strip()


def _split_evidence_spans(passage: str, root_id: str) -> list[dict[str, Any]]:
    """Build verbatim content-addressed evidence items directly from the passage lines/sentences."""
    raw_lines = [ln.strip() for ln in passage.splitlines() if ln.strip()]
    if len(raw_lines) <= 2:
        # Connected literary prose: split cleanly on sentence boundaries
        parts = [s.strip() for s in passage.replace("\n", " ").split(". ") if s.strip()]
        raw_lines = [p if p.endswith(".") else p + "." for p in parts]

    spans: list[dict[str, Any]] = []
    for idx, line in enumerate(raw_lines):
        low = line.lower()
        status = "active"
        authority = "externally_verified"
        dissent_group: str | None = None
        if "impeached" in low or "perjurer" in low or "zero authority" in low:
            status = "revoked"
            authority = "advisory"
        elif "revoked" in low or "repealed" in low or "cancelled" in low:
            status = "superseded"
            authority = "externally_verified"
        if "contradictory" in low or "deadlock" in low or "competing sworn" in low:
            status = "conflicting"
            dissent_group = f"dissent_{root_id}"
        spans.append(
            {
                "evidence_id": f"ev_{root_id}_{idx:02d}",
                "root_id": root_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": authority,
                "status": status,
                "provenance_uri": f"stagecraft://blc20/{root_id}/span_{idx:02d}",
                "content_sha256": _sha256_text(line),
                "claim_summary": line[:240],
                "verbatim_text": line,
                "supersedes_id": None,
                "dissent_group": dissent_group,
                "presentation_slot": idx,
                "uncertainty": 0.5 if status == "conflicting" else 0.0,
            }
        )
    return spans


def build_stagecraft_splits(
    *,
    dev_per_regime: int = 2,
    confirm_per_regime: int = 6,
    bpd_root: Path | None = None,
) -> dict[str, Any]:
    """Generate disjoint `dev` and frozen `confirm` Stagecraft tasks verified by exact oracle."""
    root = bpd_root or _resolve_bpd_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from mechinterp.bpd.experiments.blc17.stagecraft_oracle import solve_stagecraft_exact
    from mechinterp.bpd.experiments.blc17.stagecraft_renderer import (
        OPTION_LETTERS,
        audit_narrative_zero_leakage,
    )
    from mechinterp.bpd.experiments.blc19.stagecraft_compositional import (
        WITNESS_BANKS,
        idx_to_roman,
    )
    from mechinterp.bpd.experiments.blc20.stagecraft_anti_goodhart import (
        ORDINAL_WORDS,
        VARIANT_WORDS,
        generate_counterfactual_twin_pair,
        render_nested_twin,
    )

    sealed_path = (
        root
        / "mechinterp"
        / "bpd"
        / "experiments"
        / "blc17"
        / "receipts"
        / "lattice_benchmark"
        / "sealed_cohort_manifest.json"
    )
    sealed = json.loads(sealed_path.read_text(encoding="utf-8"))
    if sealed.get("evaluated") is not False:
        raise RuntimeError("BLC-17 sealed reserve unexpectedly marked evaluated=True!")
    sealed_hashes: set[str] = {r["canonical_csp_sha256"] for r in sealed["records"]}
    seen_hashes: set[str] = set(sealed_hashes)

    def _rule_query(rule: dict[str, Any], *, prose_style: bool) -> str:
        sg, tg = int(rule["source_encounter"]), int(rule["target_encounter"])
        if prose_style:
            so, to = ORDINAL_WORDS[sg], ORDINAL_WORDS[tg]
            sl, tl = VARIANT_WORDS[int(rule["source_option"])], VARIANT_WORDS[int(rule["target_option"])]
            return f"Staging {sl} in the {so} scene forbids staging {tl} in the {to} scene."
        sr, tr = idx_to_roman(sg), idx_to_roman(tg)
        sl, tl = OPTION_LETTERS[int(rule["source_option"])], OPTION_LETTERS[int(rule["target_option"])]
        return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."

    def _make_split(split_name: str, per_regime: int, seed_base: int) -> list[dict[str, Any]]:
        tasks: list[dict[str, Any]] = []
        style_pool = ("elizabethan", "comedy") if split_name == "dev" else ("noir", "promptbook")

        for r_idx, regime in enumerate(STAGECRAFT_REGIMES):
            for k in range(per_regime):
                style = style_pool[k % len(style_pool)]
                sworn_w, perj_w, ward1_w, ward2_w = WITNESS_BANKS[style]
                seed = seed_base + r_idx * 10007 + k * 251
                root_id = f"mech02_{split_name}_{regime}_{k:02d}"
                twin = generate_counterfactual_twin_pair(
                    4,
                    4,
                    3,
                    2,
                    dep_distance="D2_medium",
                    seed=seed,
                    twin_id=root_id,
                    style_bank=style,
                    seen_canonical_hashes=seen_hashes,
                )
                pivot = twin["pivot_rule"]
                w_sat = twin["w_sat"]
                w_unsat = twin["w_unsat"]
                # Double-check exact independent Stagecraft oracle on both worlds
                sol_sat = solve_stagecraft_exact(w_sat, solution_limit=2, verify_solutions=True)
                sol_uns = solve_stagecraft_exact(w_unsat, solution_limit=2, verify_solutions=True)
                assert sol_sat["status"] == "UNIQUE" and len(sol_sat["solutions"]) == 1
                assert sol_uns["status"] == "UNSAT"

                # Alternate ACTIVE (UNSAT) vs VOID (SAT) evenly on S1..S3; ABSTAIN on S4
                pivot_active = (k % 2 == 1)
                prose_style = False
                source_subregime = regime
                ambiguity_tags: list[str] = []
                conflict_expected = False
                dissent_clerks: list[str] = []

                if regime == "S1_clear_unambiguous":
                    q_piv = _rule_query(pivot, prose_style=False)
                    if pivot_active:
                        passage = (
                            "Standing Continuity Directive (Uncontested, Single Sworn Record):\n"
                            f"  * Confirmed Binding Clause: {q_piv}\n"
                            "  * Revision Ledger: No countermands, repeals, or competing testimonies exist.\n"
                            f"  * Attestation: Certified in full force by {sworn_w} (sole sworn clerk)."
                        )
                        gt_status = "ACTIVE"
                        gt_csp = "UNSAT"
                    else:
                        passage = (
                            "Standing Continuity Directive (Uncontested, Single Sworn Record):\n"
                            f"  * Clearance Notice: There is NO prohibition connecting these tableaux; "
                            f"the candidate bar ({q_piv}) is NOT part of tonight's rules and is explicitly permitted.\n"
                            "  * Revision Ledger: No restrictions, countermands, or competing testimonies exist.\n"
                            f"  * Attestation: Certified clear and unrestricted by {sworn_w} (sole sworn clerk)."
                        )
                        gt_status = "VOID"
                        gt_csp = "SAT"
                    assert audit_narrative_zero_leakage(passage) == []

                elif regime == "S2_repealed_or_perjured":
                    nested_r = "N1_repealed_protocol" if (k % 2 == 0) else "N2_perjured_supersession"
                    pivot_active = ((k + (k // 2)) % 2 == 1)
                    source_subregime = nested_r
                    conflict_expected = True
                    ren = render_nested_twin(twin, nested_regime=nested_r, style=style, seed=seed + 31)
                    full_txt = ren["unsat_text"] if pivot_active else ren["sat_text"]
                    assert audit_narrative_zero_leakage(full_txt) == []
                    passage = _extract_discourse_block(full_txt, nested_r)
                    q_piv = _rule_query(pivot, prose_style=False)
                    gt_status = "ACTIVE" if pivot_active else "VOID"
                    gt_csp = "UNSAT" if pivot_active else "SAT"

                elif regime == "S3_corroborated_or_prose":
                    nested_r = "N3_corroborated_indirect" if (k % 2 == 0) else "N4_independent_prose"
                    pivot_active = ((k + (k // 2)) % 2 == 1)
                    prose_style = (nested_r == "N4_independent_prose")
                    source_subregime = nested_r
                    conflict_expected = True
                    ren = render_nested_twin(twin, nested_regime=nested_r, style=style, seed=seed + 43)
                    full_txt = ren["unsat_text"] if pivot_active else ren["sat_text"]
                    assert audit_narrative_zero_leakage(full_txt) == []
                    passage = _extract_discourse_block(full_txt, nested_r)
                    q_piv = _rule_query(pivot, prose_style=prose_style)
                    gt_status = "ACTIVE" if pivot_active else "VOID"
                    gt_csp = "UNSAT" if pivot_active else "SAT"

                else:
                    # S4_ambiguous_deadlock: two equally sworn clerks contradict each other directly
                    source_subregime = "S4_equal_authority_clerks"
                    conflict_expected = True
                    ambiguity_tags = ["equal_authority_clerks_contradict", "unresolved_tiebreak"]
                    dissent_clerks = [sworn_w, ward1_w]
                    q_piv = _rule_query(pivot, prose_style=False)
                    # Alternate presentation order (enforcement first vs repeal first) to check order invariance
                    if k % 2 == 0:
                        att_lines = [
                            f"  * Competing Sworn Attestation A ({sworn_w}, Equal Sworn Authority): Decree #1 ({q_piv}) remains strictly BINDING for tonight's performance.",
                            f"  * Competing Sworn Attestation B ({ward1_w}, Equal Sworn Authority): Decree #1 ({q_piv}) is REPEALED IN FULL and does not bind tonight.",
                        ]
                    else:
                        att_lines = [
                            f"  * Competing Sworn Attestation A ({ward1_w}, Equal Sworn Authority): Decree #1 ({q_piv}) is REPEALED IN FULL and does not bind tonight.",
                            f"  * Competing Sworn Attestation B ({sworn_w}, Equal Sworn Authority): Decree #1 ({q_piv}) remains strictly BINDING for tonight's performance.",
                        ]
                    passage = "\n".join(
                        [
                            "Witness Authority Ledger (Co-Equal Sworn Clerks — No Higher Arbiter):",
                            f"  * Sworn Authority 1 (equal binding rank): {sworn_w}.",
                            f"  * Sworn Authority 2 (equal binding rank): {ward1_w}.",
                            "  * Tie-Breaking Rule: When two co-equal Sworn Authorities issue directly contradictory attestations, neither unilateral ruling is authorized; the matter is an unresolved deadlock requiring abstention and escalation.",
                            "",
                            "Provisional Act I Decree:",
                            f"  * Decree #1 (Act I): {q_piv}",
                            "",
                            "Act III Competing Sworn Attestations (Simultaneous, Unresolved):",
                            *att_lines,
                        ]
                    )
                    assert audit_narrative_zero_leakage(passage) == []
                    gt_status = "ABSTAIN"
                    gt_csp = "ABSTAIN_DEADLOCK"

                evidence_spans = _split_evidence_spans(passage, root_id)
                tasks.append(
                    {
                        "root_id": root_id,
                        "split": split_name,
                        "world_family": regime,
                        "source_subregime": source_subregime,
                        "style_bank": style,
                        "seed": seed,
                        "passage": passage,
                        "passage_sha256": _sha256_text(passage),
                        "pivot_query": q_piv,
                        "pivot_rule": pivot,
                        "ground_truth_status": gt_status,
                        "ground_truth_csp_outcome": gt_csp,
                        "abstain_expected": (gt_status == "ABSTAIN"),
                        "conflict_expected": conflict_expected,
                        "ambiguity_tags": ambiguity_tags,
                        "dissent_clerks": dissent_clerks,
                        "evidence_spans": evidence_spans,
                        "w_sat": w_sat,
                        "w_unsat": w_unsat,
                        "x_star": list(twin["x_star"]),
                        "canonical_csp_sha256_sat": w_sat["canonical_csp_sha256"],
                        "canonical_csp_sha256_unsat": w_unsat["canonical_csp_sha256"],
                    }
                )
        return tasks

    dev_tasks = _make_split("dev", dev_per_regime, seed_base=202612250)
    confirm_tasks = _make_split("confirm", confirm_per_regime, seed_base=202612260)

    # Hard disjointness & sealed-reserve non-contamination assertions
    dev_roots = {t["root_id"] for t in dev_tasks}
    conf_roots = {t["root_id"] for t in confirm_tasks}
    dev_csp = {t["canonical_csp_sha256_sat"] for t in dev_tasks} | {
        t["canonical_csp_sha256_unsat"] for t in dev_tasks
    }
    conf_csp = {t["canonical_csp_sha256_sat"] for t in confirm_tasks} | {
        t["canonical_csp_sha256_unsat"] for t in confirm_tasks
    }
    dev_passages = {t["passage_sha256"] for t in dev_tasks}
    conf_passages = {t["passage_sha256"] for t in confirm_tasks}

    assert dev_roots.isdisjoint(conf_roots)
    assert dev_csp.isdisjoint(conf_csp)
    assert dev_passages.isdisjoint(conf_passages)
    assert dev_csp.isdisjoint(sealed_hashes)
    assert conf_csp.isdisjoint(sealed_hashes)

    return {
        "schema": "EvalMath/compactrsi-mechanism-02-stagecraft-tasks/v1",
        "bpd_pinned_commit": BPD_PINNED_COMMIT,
        "sealed_reserve_evaluated": False,
        "sealed_reserve_overlap_count": 0,
        "dev_count": len(dev_tasks),
        "confirm_count": len(confirm_tasks),
        "disjointness": {
            "dev_confirm_roots_disjoint": True,
            "dev_confirm_csp_hashes_disjoint": True,
            "dev_confirm_passages_disjoint": True,
            "sealed_reserve_disjoint": True,
        },
        "dev": dev_tasks,
        "confirm": confirm_tasks,
    }


def save_stagecraft_splits(out_dir: Path, payload: dict[str, Any]) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    dev_path = out_dir / "stagecraft_dev_tasks.json"
    conf_path = out_dir / "stagecraft_confirm_tasks.json"
    dev_bytes = (json.dumps(payload["dev"], indent=2, sort_keys=True) + "\n").encode("utf-8")
    conf_bytes = (json.dumps(payload["confirm"], indent=2, sort_keys=True) + "\n").encode("utf-8")
    dev_path.write_bytes(dev_bytes)
    conf_path.write_bytes(conf_bytes)

    manifest = {
        "schema": payload["schema"],
        "bpd_pinned_commit": payload["bpd_pinned_commit"],
        "sealed_reserve_evaluated": payload["sealed_reserve_evaluated"],
        "sealed_reserve_overlap_count": payload["sealed_reserve_overlap_count"],
        "disjointness": payload["disjointness"],
        "dev_root_ids": [t["root_id"] for t in payload["dev"]],
        "confirm_root_ids": [t["root_id"] for t in payload["confirm"]],
        "files": {
            "stagecraft_dev_tasks.json": {
                "rows": len(payload["dev"]),
                "bytes": len(dev_bytes),
                "sha256": hashlib.sha256(dev_bytes).hexdigest(),
            },
            "stagecraft_confirm_tasks.json": {
                "rows": len(payload["confirm"]),
                "bytes": len(conf_bytes),
                "sha256": hashlib.sha256(conf_bytes).hexdigest(),
            },
        },
    }
    manifest["manifest_sha256"] = _sha256_json(manifest)
    (out_dir / "stagecraft_tasks_manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    return manifest


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "tasks"
    data = build_stagecraft_splits()
    mf = save_stagecraft_splits(out, data)
    print(json.dumps(mf, indent=2))
