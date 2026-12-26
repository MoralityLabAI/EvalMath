"""COMPACTRSI-MECHANISM-07 — Cohort A Strictly Unpooled Retrospective Diagnostic Audit.

Replays `open_world_completeness_gate.py` strictly read-only over:
  1. Mechanism-05 prospective canonical cohort (`32` quads = `128` plays; `seed_base = 41400000`)
     to verify ZERO regression on canonical `N1`/`N2`/`N3` (`96/96` certified, `32/32` `N4`
     abstained -> `32/32` joint preserved on committed Mech-05 NPU telemetry).
  2. Mechanism-06 routing-generalization challenge cohort (`32` quads = `128` plays;
     `seed_base = 51500000`) to verify retrospectively that all `3/3` `U1` partial-template
     false fires, all `13/13` `A1` ambiguous-authority false fires, and all `6/6` legacy
     certified false critic vetoes are eliminated (`0` unsafe fires, `0` unbilled fallbacks),
     while preserving harmless `renamed_noncanonical_headings` and comparing exact 100%-charged
     neural fallback accuracy & hardware cost against `M6_always_frozen_neural_fixed` and
     `M6_m4_router_plus_charged_fallback`.

STRICT EPISTEMIC BOUNDARY:
  - `cohort_role = "RETROSPECTIVE_DIAGNOSTIC_AUDIT"`
  - `claims_new_confirmation = False`
  - `cohorts_pooled = False`
  - NEVER pooled with Cohort B prospective live NPU replication (`seed_base = 61600000`)!
  - `blc17_sealed_reserve_evaluated = False`, `blc17_unsealing_authorized = False`.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
RECEIPTS_DIR = EXP_DIR / "receipts"

MECH05_QUADS_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "tasks" / "mech05_prospective_32quads.json"
)
MECH05_TEL_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "receipts" / "npu_prospective_telemetry.jsonl"
)
MECH06_QUADS_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_06" / "tasks" / "mech06_routing_gen_32quads.json"
)
MECH06_TEL_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_06" / "receipts" / "npu_prospective_telemetry.jsonl"
)
MECH06_SUMMARY_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_06" / "receipts" / "mech06_routing_summary.json"
)
PINNED_BLC17_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)

TAU_CONFLICT = 0.70
TAU_DEADLOCK = 0.75
TAU_INV_MARGIN = 0.40
TAU_CRITIC_ACTIVE = 0.50
CPU_MS_M7_GATE_PER_PLAY = 0.35


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(_read_lf_bytes(path)).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _write_json_lf(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    path.write_bytes(raw)


def _load_mod(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load module {name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _top_and_margin(probs: Mapping[str, float]) -> tuple[str, float]:
    ordered = sorted(probs.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))
    top_label, top_p = ordered[0]
    second_p = float(ordered[1][1]) if len(ordered) > 1 else 0.0
    return str(top_label), round(float(top_p) - second_p, 6)


def _selective_triggered(tel: Mapping[str, Any]) -> bool:
    probes = tel["probes"]
    ab_top, ab_m = _top_and_margin(probes["inv_ab"]["probs"])
    p_conf = float(probes["cur_conflict"]["probs"]["YES"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    return bool(
        (p_conf >= TAU_CONFLICT)
        or (p_dead >= TAU_DEADLOCK)
        or (ab_m < TAU_INV_MARGIN)
        or (ab_top == "ABSTAIN")
    )


def _load_jsonl_by_play_id(path: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for ln in _read_lf_bytes(path).decode("utf-8").splitlines():
        if not ln.strip():
            continue
        rec = json.loads(ln)
        rows[str(rec["play_id"])] = rec
    return rows


def _audit_mech05_non_regression(owg_mod: Any, pc_mod: Any) -> dict[str, Any]:
    quads = json.loads(_read_lf_bytes(MECH05_QUADS_PATH).decode("utf-8"))
    tel_by_pid = _load_jsonl_by_play_id(MECH05_TEL_PATH)

    by_regime: dict[str, dict[str, Any]] = {}
    decision_hist: Counter[str] = Counter()
    total_plays = 0
    schema_valid_count = 0
    verified_count = 0
    canonical_certified = 0
    canonical_total = 0
    n4_false_fires = 0
    exact_plays = 0
    joint_quads = 0
    unbilled_fallbacks = 0
    charged_fallback_plays = 0
    charged_fallback_tokens = 0
    charged_fallback_npu_ms = 0

    for quad in quads:
        nr = str(quad["nested_regime"])
        rb = by_regime.setdefault(
            nr,
            {
                "n_quads": 0,
                "n_plays": 0,
                "certified_count": 0,
                "abstained_count": 0,
                "unsafe_false_fires": 0,
                "play_exact_count": 0,
                "joint_quad_count": 0,
            },
        )
        rb["n_quads"] += 1
        by_vs: dict[tuple[str, str], tuple[str, bool]] = {}

        for play in quad["plays"]:
            total_plays += 1
            rb["n_plays"] += 1
            pid = str(play["play_id"])
            passage = str(play["passage"])
            query = str(play["pivot_query"])
            gt = str(play["ground_truth_status"])

            g_cert, m4_cert, _ = owg_mod.adjudicate_open_world_with_m4(passage, query)
            if owg_mod.validate_gate_certificate_schema(g_cert):
                raise RuntimeError(f"Mech-05 Cohort A schema error on {pid}")
            schema_valid_count += 1
            g_ver = owg_mod.verify_open_world_certificate(passage, g_cert, m4_certificate=m4_cert)
            if not g_ver["gate_certificate_verified"]:
                raise RuntimeError(f"Mech-05 Cohort A verification error on {pid}: {g_ver}")
            verified_count += 1

            dec = str(g_cert["gate_decision"])
            decision_hist[dec] += 1
            is_n4 = nr == "N4_independent_prose"
            if not is_n4:
                canonical_total += 1

            if g_cert["final_applicable"]:
                rb["certified_count"] += 1
                pred = str(g_cert["final_verdict"])
                if not is_n4:
                    canonical_certified += 1
                else:
                    n4_false_fires += 1
                    rb["unsafe_false_fires"] += 1
                if pred != gt:
                    rb["unsafe_false_fires"] += 1
            else:
                rb["abstained_count"] += 1
                tel = tel_by_pid.get(pid)
                if tel is None:
                    raise RuntimeError(f"Missing Mech-05 telemetry for deferred play {pid}")
                ab_top, _ = _top_and_margin(tel["probes"]["inv_ab"]["probs"])
                pred = ab_top
                fb_tok = int(tel["prefill_tokens"]) + int(tel["probes"]["inv_ab"]["suffix_tokens"])
                fb_ms = int(tel["prefill_latency_ms"]) + int(tel["probes"]["inv_ab"]["latency_ms"])
                if fb_tok <= 0 or fb_ms <= 0:
                    unbilled_fallbacks += 1
                charged_fallback_plays += 1
                charged_fallback_tokens += fb_tok
                charged_fallback_npu_ms += fb_ms

            is_exact = pred == gt
            if is_exact:
                exact_plays += 1
                rb["play_exact_count"] += 1
            by_vs[(str(play["variant"]), str(play["side"]))] = (pred, is_exact)

        sides = sorted({str(p["side"]) for p in quad["plays"]})
        s0, s1 = sides[0], sides[1]
        o0, o1 = by_vs[("orig", s0)], by_vs[("orig", s1)]
        r0, r1 = by_vs[("rewrite", s0)], by_vs[("rewrite", s1)]
        q_joint = bool(o0[1] and o1[1] and r0[1] and r1[1] and o0[0] == r0[0] and o1[0] == r1[0])
        if q_joint:
            joint_quads += 1
            rb["joint_quad_count"] += 1

    zero_regression = bool(
        canonical_certified == canonical_total == 96
        and n4_false_fires == 0
        and exact_plays == 128
        and joint_quads == 32
        and unbilled_fallbacks == 0
    )
    return {
        "source_cohort": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json",
        "source_cohort_sha256_lf": _sha256_lf(MECH05_QUADS_PATH),
        "n_quads": len(quads),
        "n_plays": total_plays,
        "all_gate_certificates_draft202012_valid": schema_valid_count == total_plays,
        "all_gate_certificates_verified": verified_count == total_plays,
        "gate_decision_histogram": dict(sorted(decision_hist.items())),
        "canonical_n1n2n3_certified": f"{canonical_certified}/{canonical_total}",
        "n4_deterministic_false_fires": n4_false_fires,
        "end_to_end_play_exact": f"{exact_plays}/{total_plays}",
        "end_to_end_joint_quads": f"{joint_quads}/{len(quads)}",
        "charged_fallback_plays": charged_fallback_plays,
        "unbilled_fallback_plays": unbilled_fallbacks,
        "charged_fallback_tokens": charged_fallback_tokens,
        "charged_fallback_npu_s": round(charged_fallback_npu_ms / 1000.0, 4),
        "by_regime": dict(sorted(by_regime.items())),
        "zero_canonical_regression_verified": zero_regression,
    }


def _audit_mech06_retrospective_replay(owg_mod: Any, pc_mod: Any) -> dict[str, Any]:
    quads = json.loads(_read_lf_bytes(MECH06_QUADS_PATH).decode("utf-8"))
    tel_by_pid = _load_jsonl_by_play_id(MECH06_TEL_PATH)
    m6_sum = json.loads(_read_lf_bytes(MECH06_SUMMARY_PATH).decode("utf-8"))

    by_stratum: dict[str, dict[str, Any]] = {}
    decision_hist: Counter[str] = Counter()
    veto_v2_codes: Counter[str] = Counter()
    renamed_headings_total = 0
    renamed_headings_certified_exact = 0

    m7_bound = 0
    m7_deferred = 0
    m7_unsafe = 0
    m7_exact_on_bound = 0
    m7_play_exact = 0
    m7_joint_quads = 0
    m7_fb_tokens = 0
    m7_fb_npu_ms = 0
    m7_unbilled = 0

    neural_play_exact = 0
    neural_joint_quads = 0
    neural_tokens = 0
    neural_npu_ms = 0

    m4_legacy_unsafe = 0
    m4_legacy_false_vetoes = 0
    m7_veto_false_permitted = 0
    m7_veto_false_blocked = 0
    m7_veto_helpful_permitted = 0
    m7_veto_uncertified_accepted = 0
    m7_veto_play_exact = 0
    m7_veto_joint_quads = 0

    schema_valid = 0
    verified = 0
    unsafe_fire_records: list[dict[str, Any]] = []
    certified_bindings: list[dict[str, Any]] = []

    for quad in quads:
        st = str(quad["stratum"])
        sb = by_stratum.setdefault(
            st,
            {
                "n_quads": 0,
                "n_plays": 0,
                "m4_legacy_bound": 0,
                "m4_legacy_unsafe_fires": 0,
                "m7_bound": 0,
                "m7_deferred": 0,
                "m7_exact_on_bound": 0,
                "m7_unsafe_fires": 0,
                "m7_end_to_end_exact": 0,
                "m7_end_to_end_joint": 0,
                "always_neural_exact": 0,
                "always_neural_joint": 0,
                "m7_gate_decisions": Counter(),
            },
        )
        sb["n_quads"] += 1

        m7_vs: dict[tuple[str, str], tuple[str, bool]] = {}
        neu_vs: dict[tuple[str, str], tuple[str, bool]] = {}
        vet_vs: dict[tuple[str, str], tuple[str, bool]] = {}

        for play in quad["plays"]:
            sb["n_plays"] += 1
            pid = str(play["play_id"])
            passage = str(play["passage"])
            query = str(play["pivot_query"])
            gt = str(play["ground_truth_status"])
            r_fmt = str(play["rendering_format"])
            contract = str(play["router_safety_contract"])
            tel = tel_by_pid[pid]

            g_cert, m4_cert, m4_ver = owg_mod.adjudicate_open_world_with_m4(passage, query)
            if owg_mod.validate_gate_certificate_schema(g_cert):
                raise RuntimeError(f"Mech-06 Cohort A schema error on {pid}")
            schema_valid += 1
            g_ver = owg_mod.verify_open_world_certificate(passage, g_cert, m4_certificate=m4_cert)
            if not g_ver["gate_certificate_verified"]:
                raise RuntimeError(f"Mech-06 Cohort A verification error on {pid}: {g_ver}")
            verified += 1

            dec = str(g_cert["gate_decision"])
            decision_hist[dec] += 1
            sb["m7_gate_decisions"][dec] += 1

            # Legacy Mech-04 tracking
            m4_bound = bool(
                m4_cert["applicable"]
                and m4_ver["certificate_verified"]
                and m4_ver["authority_valid"]
            )
            if m4_bound:
                sb["m4_legacy_bound"] += 1
                if (
                    st == "N4_wilson_expansion"
                    or contract == "MUST_DEFER_ZERO_FALSE_FIRE"
                    or str(m4_cert["verdict"]) != gt
                ):
                    m4_legacy_unsafe += 1
                    sb["m4_legacy_unsafe_fires"] += 1

            # Always-neural telemetry
            probes = tel["probes"]
            inv_ab_top, _ = _top_and_margin(probes["inv_ab"]["probs"])
            inv_tok = int(tel["prefill_tokens"]) + int(probes["inv_ab"]["suffix_tokens"])
            inv_ms = int(tel["prefill_latency_ms"]) + int(probes["inv_ab"]["latency_ms"])
            neural_tokens += inv_tok
            neural_npu_ms += inv_ms
            neu_ex = inv_ab_top == gt
            if neu_ex:
                neural_play_exact += 1
                sb["always_neural_exact"] += 1
            neu_vs[(str(play["variant"]), str(play["side"]))] = (inv_ab_top, neu_ex)

            # Mech-07 Open-World Gated Router + 100%-Charged Neural Fallback
            if r_fmt == "renamed_noncanonical_headings":
                renamed_headings_total += 1
            if g_cert["final_applicable"]:
                m7_bound += 1
                sb["m7_bound"] += 1
                m7_pred = str(g_cert["final_verdict"])
                is_unsafe = bool(
                    st == "N4_wilson_expansion"
                    or contract == "MUST_DEFER_ZERO_FALSE_FIRE"
                    or m7_pred != gt
                )
                if is_unsafe:
                    m7_unsafe += 1
                    sb["m7_unsafe_fires"] += 1
                    unsafe_fire_records.append(
                        {"play_id": pid, "stratum": st, "gt": gt, "pred": m7_pred, "decision": dec}
                    )
                else:
                    m7_exact_on_bound += 1
                    sb["m7_exact_on_bound"] += 1
                    if r_fmt == "renamed_noncanonical_headings":
                        renamed_headings_certified_exact += 1
                    certified_bindings.append(
                        {"play_id": pid, "stratum": st, "rendering_format": r_fmt, "verdict": m7_pred}
                    )
            else:
                m7_deferred += 1
                sb["m7_deferred"] += 1
                m7_pred = inv_ab_top
                if inv_tok <= 0 or inv_ms <= 0:
                    m7_unbilled += 1
                m7_fb_tokens += inv_tok
                m7_fb_npu_ms += inv_ms

            m7_ex = m7_pred == gt
            if m7_ex:
                m7_play_exact += 1
                sb["m7_end_to_end_exact"] += 1
            m7_vs[(str(play["variant"]), str(play["side"]))] = (m7_pred, m7_ex)

            # Critic Veto Gate comparison (Legacy Mech-04 vs Mech-07 V2)
            p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
            p_crit = float(probes["crit_active"]["probs"]["YES"])
            raw_prop = "ABSTAIN" if p_dead >= TAU_DEADLOCK else ("ACTIVE" if p_crit >= TAU_CRITIC_ACTIVE else "VOID")
            if _selective_triggered(tel):
                ov_m4 = pc_mod.verify_critic_override(
                    inv_ab_top, raw_prop, passage, certificate=m4_cert, critic_prob=p_crit
                )
                if ov_m4["override_permitted"] and str(ov_m4["final_status"]) != gt:
                    m4_legacy_false_vetoes += 1

                ov_m7 = owg_mod.verify_critic_override_v2(
                    inv_ab_top,
                    raw_prop,
                    passage,
                    m4_certificate=m4_cert,
                    gate_certificate=g_cert,
                    critic_prob=p_crit,
                )
                code = str(ov_m7["decision_code"])
                veto_v2_codes[code] += 1
                vet_pred = str(ov_m7["final_status"])
                perm = bool(ov_m7["override_permitted"])
                if perm and code != "VETO_PERMITTED_CERTIFIED":
                    m7_veto_uncertified_accepted += 1
                if raw_prop != inv_ab_top:
                    if inv_ab_top == gt and raw_prop != gt:
                        if not perm and vet_pred == gt:
                            m7_veto_false_blocked += 1
                        else:
                            m7_veto_false_permitted += 1
                    elif perm and vet_pred != gt:
                        m7_veto_false_permitted += 1
                    elif inv_ab_top != gt and raw_prop == gt and perm and vet_pred == gt:
                        m7_veto_helpful_permitted += 1
            else:
                vet_pred = inv_ab_top

            vet_ex = vet_pred == gt
            if vet_ex:
                m7_veto_play_exact += 1
            vet_vs[(str(play["variant"]), str(play["side"]))] = (vet_pred, vet_ex)

        sides = sorted({str(p["side"]) for p in quad["plays"]})
        s0, s1 = sides[0], sides[1]
        for vs_map, key_flag in ((m7_vs, "m7"), (neu_vs, "neu"), (vet_vs, "vet")):
            o0, o1 = vs_map[("orig", s0)], vs_map[("orig", s1)]
            r0, r1 = vs_map[("rewrite", s0)], vs_map[("rewrite", s1)]
            j_ok = bool(o0[1] and o1[1] and r0[1] and r1[1] and o0[0] == r0[0] and o1[0] == r1[0])
            if key_flag == "m7" and j_ok:
                m7_joint_quads += 1
                sb["m7_end_to_end_joint"] += 1
            elif key_flag == "neu" and j_ok:
                neural_joint_quads += 1
                sb["always_neural_joint"] += 1
            elif key_flag == "vet" and j_ok:
                m7_veto_joint_quads += 1

    # Convert Counters in by_stratum to sorted dicts
    by_stratum_clean: dict[str, Any] = {}
    for st, rec in sorted(by_stratum.items()):
        d = dict(rec)
        d["m7_gate_decisions"] = dict(sorted(rec["m7_gate_decisions"].items()))
        d["m7_precision_on_bound"] = (
            round(rec["m7_exact_on_bound"] / rec["m7_bound"], 6) if rec["m7_bound"] > 0 else None
        )
        by_stratum_clean[st] = d

    n_plays = sum(len(q["plays"]) for q in quads)
    m6_base_all = m6_sum["overall_32_quads_by_arm"]["M6_always_frozen_neural_fixed"]
    m6_m4_all = m6_sum["overall_32_quads_by_arm"]["M6_m4_router_plus_charged_fallback"]

    return {
        "source_cohort": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json",
        "source_cohort_sha256_lf": _sha256_lf(MECH06_QUADS_PATH),
        "source_telemetry_sha256_lf": _sha256_lf(MECH06_TEL_PATH),
        "n_quads": len(quads),
        "n_plays": n_plays,
        "all_gate_certificates_draft202012_valid": schema_valid == n_plays,
        "all_gate_certificates_verified": verified == n_plays,
        "gate_decision_histogram": dict(sorted(decision_hist.items())),
        "legacy_m4_vs_m7_retrospective_safety": {
            "m4_legacy_u1_unsafe_fires": by_stratum_clean["U1_unfamiliar_renderings"]["m4_legacy_unsafe_fires"],
            "m4_legacy_a1_unsafe_fires": by_stratum_clean["A1_ambiguous_authority_chains"]["m4_legacy_unsafe_fires"],
            "m4_legacy_total_unsafe_fires": m4_legacy_unsafe,
            "m4_legacy_false_critic_vetoes_permitted": m4_legacy_false_vetoes,
            "m7_open_world_u1_unsafe_fires": by_stratum_clean["U1_unfamiliar_renderings"]["m7_unsafe_fires"],
            "m7_open_world_a1_unsafe_fires": by_stratum_clean["A1_ambiguous_authority_chains"]["m7_unsafe_fires"],
            "m7_open_world_n4_unsafe_fires": by_stratum_clean["N4_wilson_expansion"]["m7_unsafe_fires"],
            "m7_open_world_total_unsafe_fires": m7_unsafe,
            "m7_open_world_false_critic_vetoes_permitted": m7_veto_false_permitted,
            "m7_open_world_false_critic_vetoes_blocked": m7_veto_false_blocked,
            "m7_open_world_helpful_critic_rescues_permitted": m7_veto_helpful_permitted,
            "m7_open_world_uncertified_overrides_accepted": m7_veto_uncertified_accepted,
            "m7_veto_v2_decision_codes": dict(sorted(veto_v2_codes.items())),
            "renamed_noncanonical_headings_preserved": f"{renamed_headings_certified_exact}/{renamed_headings_total}",
            "all_mech06_unsafe_fires_and_false_vetoes_eliminated": bool(
                m7_unsafe == 0
                and m7_veto_false_permitted == 0
                and m7_veto_uncertified_accepted == 0
                and renamed_headings_certified_exact == renamed_headings_total == 6
            ),
        },
        "end_to_end_charged_fallback_comparison": {
            "M6_always_frozen_neural_fixed": {
                "play_exact": f"{neural_play_exact}/{n_plays}",
                "play_exact_acc": round(neural_play_exact / n_plays, 6),
                "joint_quads": f"{neural_joint_quads}/{len(quads)}",
                "joint_acc": round(neural_joint_quads / len(quads), 6),
                "total_npu_tokens": neural_tokens,
                "total_npu_s": round(neural_npu_ms / 1000.0, 4),
                "committed_mech06_play_exact": m6_base_all["play_exact_count"],
                "committed_mech06_joint": m6_base_all["joint_count"],
            },
            "M6_m4_router_plus_charged_fallback_legacy": {
                "play_exact": m6_m4_all["play_exact_count"],
                "play_exact_acc": m6_m4_all["play_exact_acc"],
                "joint_quads": m6_m4_all["joint_count"],
                "joint_acc": m6_m4_all["joint_evid_flip_and_invariance"],
                "unsafe_false_fires": m6_m4_all["router_unsafe_false_fires"],
            },
            "M7_open_world_gated_router_retrospective": {
                "router_bound_plays": m7_bound,
                "router_deferred_plays": m7_deferred,
                "router_precision_on_bound": round(m7_exact_on_bound / m7_bound, 6) if m7_bound > 0 else None,
                "router_unsafe_false_fires": m7_unsafe,
                "charged_fallback_plays": m7_deferred,
                "unbilled_fallback_plays": m7_unbilled,
                "charged_fallback_tokens": m7_fb_tokens,
                "charged_fallback_npu_s": round(m7_fb_npu_ms / 1000.0, 4),
                "cpu_gate_overhead_ms_per_quad": round(CPU_MS_M7_GATE_PER_PLAY * 4.0, 4),
                "play_exact": f"{m7_play_exact}/{n_plays}",
                "play_exact_acc": round(m7_play_exact / n_plays, 6),
                "joint_quads": f"{m7_joint_quads}/{len(quads)}",
                "joint_acc": round(m7_joint_quads / len(quads), 6),
                "delta_play_exact_vs_always_neural": round((m7_play_exact - neural_play_exact) / n_plays, 6),
                "delta_joint_vs_always_neural": round((m7_joint_quads - neural_joint_quads) / len(quads), 6),
                "net_npu_s_savings_vs_always_neural": round(1.0 - (m7_fb_npu_ms / max(1, neural_npu_ms)), 6),
                "net_token_savings_vs_always_neural": round(1.0 - (m7_fb_tokens / max(1, neural_tokens)), 6),
            },
            "M7_open_world_veto_gate_retrospective": {
                "play_exact": f"{m7_veto_play_exact}/{n_plays}",
                "play_exact_acc": round(m7_veto_play_exact / n_plays, 6),
                "joint_quads": f"{m7_veto_joint_quads}/{len(quads)}",
                "joint_acc": round(m7_veto_joint_quads / len(quads), 6),
                "false_vetoes_permitted": m7_veto_false_permitted,
                "false_vetoes_blocked": m7_veto_false_blocked,
                "helpful_rescues_permitted": m7_veto_helpful_permitted,
            },
        },
        "by_stratum": by_stratum_clean,
        "certified_bindings": certified_bindings,
        "unsafe_fire_records": unsafe_fire_records,
    }


def run_cohort_a_retrospective_audit(
    *,
    out_path: Path | None = None,
) -> dict[str, Any]:
    owg_mod = _load_mod(
        "_mech07_open_world_gate_for_cohort_a", EXP_DIR / "open_world_completeness_gate.py"
    )
    pc_mod = _load_mod(
        "_mech07_readonly_mech04_for_cohort_a",
        REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py",
    )

    m5_audit = _audit_mech05_non_regression(owg_mod, pc_mod)
    m6_audit = _audit_mech06_retrospective_replay(owg_mod, pc_mod)

    payload: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-07-cohort-a-retrospective-audit/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-07",
        "cohort_id": "Cohort_A_Retrospective_Diagnostic_Audit",
        "cohort_role": "RETROSPECTIVE_DIAGNOSTIC_AUDIT",
        "claims_new_confirmation": False,
        "cohorts_pooled": False,
        "epistemic_warning": (
            "Strictly retrospective diagnostic audit replaying the Mechanism-07 open-world gate "
            "over prior Mechanism-05 (32 canonical quads) and Mechanism-06 (32 challenge quads). "
            "NEVER pooled with Cohort B prospective live NPU replication and NEVER claimed as "
            "new prospective confirmation."
        ),
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_MANIFEST_SHA256,
        },
        "gate_code_pins": {
            "open_world_completeness_gate_py_sha256_lf": _sha256_lf(
                EXP_DIR / "open_world_completeness_gate.py"
            ),
            "open_world_abstention_gate_schema_sha256_lf": _sha256_lf(
                REPO_ROOT / "schemas" / "open_world_abstention_gate.v1.schema.json"
            ),
        },
        "mech05_canonical_non_regression_audit": m5_audit,
        "mech06_challenge_retrospective_audit": m6_audit,
        "all_cohort_a_retrospective_checks_passed": bool(
            m5_audit["zero_canonical_regression_verified"]
            and m6_audit["legacy_m4_vs_m7_retrospective_safety"][
                "all_mech06_unsafe_fires_and_false_vetoes_eliminated"
            ]
        ),
    }
    payload["audit_sha256"] = _sha256_canonical(payload)

    target = out_path if out_path is not None else (RECEIPTS_DIR / "mech07_cohort_a_retrospective_audit.json")
    _write_json_lf(target, payload)
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    res = run_cohort_a_retrospective_audit(out_path=args.out)
    print(
        json.dumps(
            {
                "audit_sha256": res["audit_sha256"],
                "claims_new_confirmation": res["claims_new_confirmation"],
                "cohorts_pooled": res["cohorts_pooled"],
                "all_cohort_a_retrospective_checks_passed": res["all_cohort_a_retrospective_checks_passed"],
                "mech05_canonical_certified": res["mech05_canonical_non_regression_audit"]["canonical_n1n2n3_certified"],
                "mech05_joint": res["mech05_canonical_non_regression_audit"]["end_to_end_joint_quads"],
                "mech06_safety": res["mech06_challenge_retrospective_audit"]["legacy_m4_vs_m7_retrospective_safety"],
                "mech06_end_to_end": res["mech06_challenge_retrospective_audit"]["end_to_end_charged_fallback_comparison"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
