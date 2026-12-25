"""Fresh Disjoint BLC-21 Quad-Play Task Generator (COMPACTRSI-MECHANISM-03).

Generates `N = 16` fresh independent `BLC-21` 4-play Quads (`64` fresh unseen plays:
`4` quads x `4` regimes `N1_repealed_protocol`, `N2_perjured_supersession`,
`N3_corroborated_indirect`, `N4_independent_prose` [Author Pack A epistolary vs
Author Pack B formal legal brief], spanning all 4 Stagecraft style banks
`elizabethan`, `comedy`, `noir`, `promptbook`) directly on top of
`MoralityLabAI/BPD @ 805f235debc3394838014013308c94231489cecf` (`BLC-21`).

Anti-Contamination Guarantees:
  1. `BLC-17`'s `72`-world sealed reserve (`sealed_cohort_manifest.json`) stays
     strictly unopened (`evaluated: false`, `0` canonical-CSP hash overlaps).
  2. `0` canonical-CSP hash overlaps with `COMPACTRSI-MECHANISM-02` (`dev` + `confirm`).
  3. Fresh disjoint seed space (`seed_base = 31300000`) disjoint from `BLC-21`
     (`21100000`, `21262000`, `99210000`) and `MECHANISM-02`.
  4. Every play is independently verified by `solve_stagecraft_exact` (`UNIQUE` on
     `w_sat`, `UNSAT` on `w_unsat`) and passes `audit_narrative_zero_leakage == []`.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

BPD_BLC21_COMMIT = "805f235debc3394838014013308c94231489cecf"
STYLES_ORDERED = ("elizabethan", "comedy", "noir", "promptbook")
SEED_BASE = 31300000

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
TASKS_DIR = EXP_DIR / "tasks"
MECH02_TASKS_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_02" / "tasks"


def _resolve_bpd_blc21_root() -> Path:
    candidates = [
        Path(os.environ["BPD_BLC21_SRC"]) if os.environ.get("BPD_BLC21_SRC") else None,
        Path(os.environ["BPD_SRC"]) if os.environ.get("BPD_SRC") else None,
        REPO_ROOT.parent / "BPD-blc21",
        REPO_ROOT.parent / "BPD",
    ]
    for cand in candidates:
        if cand is not None and (cand / "mechinterp" / "bpd" / "experiments" / "blc21").is_dir():
            return cand
    raise FileNotFoundError(
        "Could not locate BPD BLC-21 checkout; set BPD_BLC21_SRC to commit 805f235d"
    )


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _extract_discourse_excerpt(rendered_text: str, nested_regime: str, *, is_rewrite: bool) -> str:
    """Slice ONLY the nested continuity / prose ruling block (exact BLC-21 convention)."""
    if nested_regime == "N4_independent_prose":
        prefix = "EVIDENTIARY RULING ON CONTINUITY." if is_rewrite else "Turning to cross-scene continuity"
        for para in rendered_text.split("\n\n"):
            if para.strip().startswith(prefix):
                return para.strip()
        return rendered_text.strip()
    lines = rendered_text.splitlines()
    start_i, end_i = 0, len(lines)
    for i, ln in enumerate(lines):
        if ln.strip().startswith(
            ("Nested Protocol Pacts", "Witness Authority Ledger", "Witness Corroboration Charter")
        ):
            start_i = i
            break
    stop_prefixes = ("Direct Continuity Stipulations:", "Final Curtain Conditions")
    for i in range(start_i + 1, len(lines)):
        if lines[i].strip().startswith(stop_prefixes):
            end_i = i
            break
    return "\n".join(lines[start_i:end_i]).strip()


def _split_evidence_spans(passage: str, play_id: str) -> list[dict[str, Any]]:
    """Build content-addressed verbatim evidence items from passage lines/sentences."""
    raw_lines = [ln.strip() for ln in passage.splitlines() if ln.strip()]
    if len(raw_lines) <= 2:
        parts = [s.strip() for s in passage.replace("\n", " ").split(". ") if s.strip()]
        raw_lines = [p if p.endswith(".") else p + "." for p in parts]

    spans: list[dict[str, Any]] = []
    for idx, line in enumerate(raw_lines):
        low = line.lower()
        status = "active"
        authority = "externally_verified"
        if "impeached" in low or "perjurer" in low or "zero authority" in low or "legally null" in low:
            status = "revoked"
            authority = "advisory"
        elif "revoked" in low or "repealed" in low or "cancelled" in low or "vacating" in low:
            status = "superseded"
            authority = "externally_verified"
        spans.append(
            {
                "evidence_id": f"ev_{play_id}_{idx:02d}",
                "root_id": play_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": authority,
                "status": status,
                "provenance_uri": f"stagecraft://blc21/{play_id}/span_{idx:02d}",
                "content_sha256": _sha256_text(line),
                "claim_summary": line[:240],
                "verbatim_text": line,
                "supersedes_id": None,
                "dissent_group": None,
                "presentation_slot": idx,
                "uncertainty": 0.0,
            }
        )
    return spans


def _collect_prior_hashes(bpd_root: Path) -> dict[str, set[str]]:
    """Load canonical CSP SHA-256 sets from BLC-17 sealed reserve & MECHANISM-02 tasks."""
    sealed_path = (
        bpd_root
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
    sealed_hashes = {str(r["canonical_csp_sha256"]) for r in sealed["records"]}

    mech02_hashes: set[str] = set()
    for fn in ("stagecraft_dev_tasks.json", "stagecraft_confirm_tasks.json"):
        fp = MECH02_TASKS_DIR / fn
        if fp.is_file():
            for row in json.loads(fp.read_text(encoding="utf-8")):
                if "w_sat_sha256" in row:
                    mech02_hashes.add(str(row["w_sat_sha256"]))
                if "w_unsat_sha256" in row:
                    mech02_hashes.add(str(row["w_unsat_sha256"]))
                if isinstance(row.get("w_sat"), dict) and "canonical_csp_sha256" in row["w_sat"]:
                    mech02_hashes.add(str(row["w_sat"]["canonical_csp_sha256"]))
                if isinstance(row.get("w_unsat"), dict) and "canonical_csp_sha256" in row["w_unsat"]:
                    mech02_hashes.add(str(row["w_unsat"]["canonical_csp_sha256"]))

    return {"blc17_sealed": sealed_hashes, "mech02_all": mech02_hashes}


def build_fresh_blc21_quads(
    *,
    quads_per_regime: int = 4,
    bpd_root: Path | None = None,
) -> dict[str, Any]:
    """Generate fresh unseen BLC-21 4-play Quads across N1, N2, N3, N4 (Author A & B)."""
    root = bpd_root or _resolve_bpd_blc21_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from mechinterp.bpd.experiments.blc17.stagecraft_oracle import solve_stagecraft_exact
    from mechinterp.bpd.experiments.blc17.stagecraft_renderer import (
        OPTION_LETTERS,
        audit_narrative_zero_leakage,
    )
    from mechinterp.bpd.experiments.blc19.stagecraft_compositional import idx_to_roman
    from mechinterp.bpd.experiments.blc20.stagecraft_anti_goodhart import (
        NESTED_REGIMES,
        ORDINAL_WORDS,
        VARIANT_WORDS,
        generate_counterfactual_twin_pair,
    )
    from mechinterp.bpd.experiments.blc21.stagecraft_quad_plays import render_quad_play

    prior = _collect_prior_hashes(root)
    seen_hashes: set[str] = set(prior["blc17_sealed"]) | set(prior["mech02_all"])

    def _rule_query(rule: dict[str, Any], nested_regime: str, *, is_rewrite: bool) -> str:
        sg, tg = int(rule["source_encounter"]), int(rule["target_encounter"])
        if nested_regime == "N4_independent_prose":
            if is_rewrite:
                cl = ("Case-1", "Case-2", "Case-3", "Case-4", "Case-5")
                sl, tl = cl[int(rule["source_option"])], cl[int(rule["target_option"])]
                return (
                    f"Selecting {tl} in Episode {tg + 1} cannot lawfully coexist "
                    f"with {sl} in Episode {sg + 1}."
                )
            so, to = ORDINAL_WORDS[sg], ORDINAL_WORDS[tg]
            sl, tl = VARIANT_WORDS[int(rule["source_option"])], VARIANT_WORDS[int(rule["target_option"])]
            return f"Staging {sl} in the {so} scene forbids staging {tl} in the {to} scene."
        sr, tr = idx_to_roman(sg), idx_to_roman(tg)
        sl, tl = OPTION_LETTERS[int(rule["source_option"])], OPTION_LETTERS[int(rule["target_option"])]
        return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."

    quads: list[dict[str, Any]] = []
    fresh_hashes: set[str] = set()
    fresh_passages: set[str] = set()

    for r_idx, nr in enumerate(NESTED_REGIMES):
        for k in range(quads_per_regime):
            style = STYLES_ORDERED[k % len(STYLES_ORDERED)]
            seed = SEED_BASE + r_idx * 10009 + k * 353
            quad_id = f"mech03_blc21_{nr[:2]}_Q{k:02d}_{style}"
            twin = generate_counterfactual_twin_pair(
                4,
                4,
                3,
                2,
                dep_distance="D2_medium",
                seed=seed,
                twin_id=quad_id,
                style_bank=style,
                seen_canonical_hashes=seen_hashes,
            )
            w_sat = twin["w_sat"]
            w_unsat = twin["w_unsat"]
            pivot = twin["pivot_rule"]

            # Independent Stagecraft exact CSP oracle certification on both twin worlds
            sol_sat = solve_stagecraft_exact(w_sat, solution_limit=2, verify_solutions=True)
            sol_uns = solve_stagecraft_exact(w_unsat, solution_limit=2, verify_solutions=True)
            assert sol_sat["status"] == "UNIQUE" and len(sol_sat["solutions"]) == 1
            assert sol_uns["status"] == "UNSAT"

            sat_sha = str(w_sat["canonical_csp_sha256"])
            uns_sha = str(w_unsat["canonical_csp_sha256"])
            assert sat_sha not in prior["blc17_sealed"] and uns_sha not in prior["blc17_sealed"]
            assert sat_sha not in prior["mech02_all"] and uns_sha not in prior["mech02_all"]
            fresh_hashes.update([sat_sha, uns_sha])

            rendered = render_quad_play(twin, nested_regime=nr, style=style, seed=seed + 71)
            plays: list[dict[str, Any]] = []
            for variant_key, is_rew in (("orig", False), ("rewrite", True)):
                pack = rendered[variant_key]
                q_str = _rule_query(pivot, nr, is_rewrite=is_rew)
                for side_key, gt_status, gt_csp, full_txt, anchors in (
                    ("sat_void", "VOID", "SAT", pack["sat_text"], pack["sat_void_anchors"]),
                    ("unsat_active", "ACTIVE", "UNSAT", pack["unsat_text"], pack["unsat_active_anchors"]),
                ):
                    assert audit_narrative_zero_leakage(full_txt) == []
                    excerpt = _extract_discourse_excerpt(full_txt, nr, is_rewrite=is_rew)
                    assert audit_narrative_zero_leakage(excerpt) == []
                    play_id = f"{quad_id}__{variant_key}__{side_key}"
                    p_sha = _sha256_text(excerpt)
                    fresh_passages.add(p_sha)
                    plays.append(
                        {
                            "play_id": play_id,
                            "quad_id": quad_id,
                            "nested_regime": nr,
                            "style_bank": style,
                            "variant": variant_key,
                            "is_rewrite": is_rew,
                            "author_pack": pack["author_pack"],
                            "side": side_key,
                            "ground_truth_status": gt_status,
                            "ground_truth_csp_outcome": gt_csp,
                            "passage": excerpt,
                            "passage_sha256": p_sha,
                            "pivot_query": q_str,
                            "required_evidence_anchors": list(anchors),
                            "evidence_spans": _split_evidence_spans(excerpt, play_id),
                        }
                    )

            quads.append(
                {
                    "quad_id": quad_id,
                    "root_id": quad_id,
                    "split": "confirm",
                    "nested_regime": nr,
                    "style_bank": style,
                    "seed": seed,
                    "pivot_rule": pivot,
                    "w_sat_sha256": sat_sha,
                    "w_unsat_sha256": uns_sha,
                    "w_sat": w_sat,
                    "w_unsat": w_unsat,
                    "plays": plays,
                }
            )

    assert len(quads) == 4 * quads_per_regime
    assert len(fresh_hashes) == 2 * len(quads)
    assert len(fresh_passages) == 4 * len(quads)

    manifest = {
        "schema": "EvalMath/compactrsi-mechanism-03-blc21-quads-manifest/v1",
        "bpd_blc21_commit": BPD_BLC21_COMMIT,
        "seed_base": SEED_BASE,
        "n_independent_quad_roots": len(quads),
        "n_fresh_unseen_plays": 4 * len(quads),
        "regimes": list(NESTED_REGIMES),
        "styles": list(STYLES_ORDERED),
        "quads_per_regime": quads_per_regime,
        "sealed_reserve_evaluated": False,
        "sealed_reserve_overlap_count": len(fresh_hashes & prior["blc17_sealed"]),
        "mech02_overlap_count": len(fresh_hashes & prior["mech02_all"]),
        "unique_canonical_csp_hashes": len(fresh_hashes),
        "unique_play_passages": len(fresh_passages),
        "disjointness": {
            "disjoint_from_blc17_sealed_72": fresh_hashes.isdisjoint(prior["blc17_sealed"]),
            "disjoint_from_mech02_dev_and_confirm": fresh_hashes.isdisjoint(prior["mech02_all"]),
            "all_quad_roots_unique": len({q["quad_id"] for q in quads}) == len(quads),
            "all_play_passages_unique": len(fresh_passages) == 4 * len(quads),
        },
        "quad_ids": [q["quad_id"] for q in quads],
    }
    return {"quads": quads, "manifest": manifest}


def main() -> int:
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    built = build_fresh_blc21_quads(quads_per_regime=4)
    quads_path = TASKS_DIR / "blc21_fresh_quads.json"
    quads_bytes = (json.dumps(built["quads"], indent=2, sort_keys=True) + "\n").encode("utf-8")
    quads_path.write_bytes(quads_bytes)

    manifest = dict(built["manifest"])
    manifest["blc21_fresh_quads_sha256"] = hashlib.sha256(quads_bytes).hexdigest()
    manifest["blc21_fresh_quads_bytes"] = len(quads_bytes)
    manifest["manifest_sha256"] = _sha256_json(manifest)

    mf_path = TASKS_DIR / "blc21_fresh_quads_manifest.json"
    mf_path.write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(
        json.dumps(
            {
                "n_quads": manifest["n_independent_quad_roots"],
                "n_plays": manifest["n_fresh_unseen_plays"],
                "sealed_overlap": manifest["sealed_reserve_overlap_count"],
                "mech02_overlap": manifest["mech02_overlap_count"],
                "quads_sha256": manifest["blc21_fresh_quads_sha256"],
                "manifest_sha256": manifest["manifest_sha256"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
