"""Regenerate every committed receipt and compare it with the committed copy.

Usage:
    python scripts/check_receipts.py            # every receipt except the slow ones
    python scripts/check_receipts.py --all      # also the multigen full sweep and gold calibration (~40 min)
    python scripts/check_receipts.py --only lattice selection_kl

Each verifier writes a JSON receipt recording its checks and the SHA-256 of its source files. A receipt
reproduces when the regenerated JSON equals the committed one after dropping `generated_at_utc`. The
script also checks that every committed receipt's recorded source hashes match the files in this
checkout, and that every check in it is true. Exit status is non-zero if anything fails.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# name: (verifier, committed receipt, extra arguments, slow)
RECEIPTS = {
    "semantic_boundary": ("scripts/verify_evaluation_semantic_boundary.py",
                          "output/evaluation_semantic_boundary/sbc01_v0_1.json", [], False),
    "noninterference": ("scripts/verify_evaluation_noninterference.py",
                        "output/evaluation_noninterference/rht27_v1.json", [], False),
    "contamination_composition": ("scripts/verify_evaluation_contamination_composition.py",
                                  "output/evaluation_contamination_composition/rht28_v1.json", [], False),
    "reward_carryover_count": ("scripts/verify_reward_carryover_count.py",
                               "output/evaluation_reward_carryover_count/rht26_count_v1.json", [], False),
    "rh_compactification": ("scripts/verify_rh_compactification.py",
                            "output/rh_compactification/gym_v2.json", [], False),
    "rh_numerator": ("scripts/verify_rh_numerator.py",
                     "output/rh_numerator/gym_v2.json", [], False),
    "reward_carryover": ("scripts/verify_reward_carryover.py",
                         "output/evaluation_reward_carryover/rht26_v3.json", [], False),
    "ccf04": ("scripts/verify_evaluation_ccf_scope.py",
              "output/evaluation_ccf/ccf04.json", [], False),
    "ccf01c": ("scripts/verify_evaluation_ccf_robust.py",
               "output/evaluation_ccf/ccf01c.json", [], False),
    "ccf01b": ("scripts/verify_evaluation_ccf_weighted.py",
               "output/evaluation_ccf/ccf01b.json", [], False),
    "ccf01": ("scripts/verify_evaluation_ccf.py",
              "output/evaluation_ccf/ccf01.json", [], False),
    "mit09": ("scripts/verify_certified_precision.py",
              "output/evaluation_instrument_transfer/mit09_v0_1.json", [], False),
    "mit07": ("scripts/verify_noisy_instrument_quotient.py",
              "output/evaluation_instrument_transfer/mit07_v0_1.json", [], False),
    "mit01": ("scripts/verify_instrument_transfer.py",
              "output/evaluation_instrument_transfer/mit01_v0_1.json", [], False),
    "mit01b_dev": ("scripts/verify_mit_development.py",
                   "output/evaluation_instrument_transfer/mit01b_dev_v0_1.json", [], False),
    "srg01": ("scripts/verify_storyworld_reasoning.py",
              "output/evaluation_storyworld_reasoning/srg01.json", [], False),
    "nfas01": ("scripts/verify_nfas01.mjs", "output/nfas01.json", [], False),
    "nfas02": ("scripts/verify_nfas02.mjs", "output/nfas02.json", [], False),
    "nfas03": ("scripts/verify_nfas03.mjs", "output/nfas03.json", [], False),
    "nfas04": ("scripts/verify_nfas04.mjs", "output/nfas04.json", [], False),
    "nfas06": ("scripts/verify_nfas06.mjs", "output/nfas06.json", [], False),
    "certificate_efficiency": ("scripts/verify_certificate_efficiency.py",
                               "output/certificate_efficiency/zkl_efficiency_v1.json", [], False),
    "clq01": ("scripts/verify_collatz_quotient.py",
              "output/collatz_quotient/clq01.json", [], False),
    "pdi_transfer": ("scripts/verify_evaluation_pdi_transfer.py", "output/evaluation_pdi/pdi_08.json", [], False),
    "pdi_robust": ("scripts/verify_evaluation_pdi_robust.py", "output/evaluation_pdi/pdi_04_06.json", [], False),
    "pdi_frontier": ("scripts/verify_evaluation_pdi_frontier.py", "output/evaluation_pdi/pdi_03.json", [], False),
    "pdi_noisy": ("scripts/verify_evaluation_pdi_noisy.py", "output/evaluation_pdi/pdi_02.json", [], False),
    "pdi": ("scripts/verify_evaluation_pdi.py", "output/evaluation_pdi/pdi_01.json", [], False),
    "math_loss_envelope": ("scripts/verify_math_loss_envelope.py",
                           "output/evaluation_math_loss_envelope/em_mpt_07_v0_1.json", [], False),
    "math_memory": ("scripts/verify_math_memory.py",
                    "output/evaluation_math_memory/em_mpt_04_06_v0_1.json", [], False),
    "math_controller": ("scripts/verify_math_controller.py",
                        "output/evaluation_math_controller/em_mpt_03_v0_1.json", [], False),
    "math_persistence_cost": ("scripts/verify_math_persistence_cost.py",
                              "output/evaluation_math_persistence_cost/em_mpt_02_v0_1.json", [], False),
    "math_persistence": ("scripts/verify_math_persistence.py",
                         "output/evaluation_math_persistence/em_mpt_01_v0_1.json", [], False),
    "systemic_risk": ("scripts/verify_evaluation_systemic_risk.py",
                      "output/evaluation_systemic_risk/srb01.json", [], False),
    "adg06": ("scripts/verify_archival_lineage.py",
              "output/evaluation_adg/adg_06_compact_integrated_preflight_v2.json", ["--compact"], False),
    "adg05": ("scripts/verify_archival_provenance.py",
              "output/evaluation_adg/adg_05_compact_integrated_preflight_v2.json", ["--compact"], False),
    "cts01": ("scripts/verify_certificate_trajectory.py",
              "output/certificate_trajectory/cts01_v1.json", [], False),
    "hg09_session": ("scripts/verify_hg09_session.py",
                     "output/evaluation_hg09/session_20261117_v5.json", [], False),
    "harness_ledger": ("scripts/verify_harness_ledger.py", "output/harnessgym/hg_harness_07_integrated_preflight_v2.json", [], False),
    "harness_robust": ("scripts/verify_harness_robust.py", "output/harnessgym/hg_harness_06_integrated_preflight_v2.json", [], False),
    "harness_risk": ("scripts/verify_harness_risk.py", "output/harnessgym/hg_harness_05_integrated_preflight_v2.json", [], False),
    "harness_budget": ("scripts/verify_harness_budget.py", "output/harnessgym/hg_harness_04_integrated_preflight_v2.json", [], False),
    "harness_acquire": ("scripts/verify_harness_acquire.py", "output/harnessgym/hg_harness_03_integrated_preflight_v2.json", [], False),
    "harness_native": ("scripts/verify_harness_native.py", "output/harnessgym/hg_harness_02_integrated_preflight_v2.json", [], False),
    "harnessgym": ("scripts/verify_harnessgym.py", "output/harnessgym/hg_harness_01_integrated_preflight_v2.json", [], False),
    "task_factory": ("scripts/verify_evaluation_task_factory.py",
                     "output/evaluation_task_factory/tf01_v1.json", [], False),
    "eet": ("scripts/verify_evaluation_efficacy.py",
            "output/evaluation_efficacy/eet01_03_v0_1.json", [], False),
    "vesc_utility": ("scripts/verify_vesc_utility.py", "output/evaluation_vesc/vesc_14.json", [], False),
    "vesc_columns": ("scripts/verify_vesc_columns.py", "output/evaluation_vesc/vesc_13.json", [], False),
    "vesc_asymmetric": ("scripts/verify_vesc_asymmetric.py", "output/evaluation_vesc/vesc_12.json", [], False),
    "vesc_frontier": ("scripts/verify_vesc_frontier.py", "output/evaluation_vesc/vesc_11.json", [], False),
    "vesc_gym": ("scripts/verify_vesc_gym.py", "output/evaluation_vesc/vesc_10.json", [], False),
    "vesc_endogenous": ("scripts/verify_vesc_endogenous.py", "output/evaluation_vesc/vesc_09.json", [], False),
    "vesc_audit": ("scripts/verify_vesc_audit.py", "output/evaluation_vesc/vesc_audit_06_08b.json", [], False),
    "vesc": ("scripts/verify_vesc.py", "output/evaluation_vesc/vesc_01.json", [], False),
    "gar01": ("scripts/verify_evaluation_gar01.py",
              "output/evaluation_gar01/gar01_dev_v1_integrated_preflight_v2.json", [], False),
    "cv02": ("scripts/verify_evaluation_cv02.py", "output/evaluation_cv/cv02.json", [], False),
    "scouting_value": ("scripts/verify_evaluation_scouting_value.py",
                       "output/evaluation_scouting_value/scout01_dev_v1.json", [], False),
    "hypergames_qwen_preflight": ("scripts/verify_hypergames_qwen_eval.py",
                                  "output/evaluation_hypergames/hg03_qwen_preflight_v1.json", [], False),
    "hypergames_singleplayer": ("scripts/verify_hypergames_single_player.py",
                                "output/evaluation_hypergames/hg02_single_player_v1.json", [], False),
    "hypergames": ("scripts/verify_evaluation_hypergames.py",
                   "output/evaluation_hypergames/hg01.json", [], False),
    "cogentic_ledger": ("scripts/verify_cogentic_ledger.py",
                        "output/cogentic_ledger/cog08_v1.json", [], False),
    "collatz_basin": ("scripts/verify_collatz_basin.py",
                      "output/collatz_basin/col_eval_01.json", [], False),
    "cpf_suite": ("scripts/verify_evaluation_cpf_suite.py",
                  "output/evaluation_cpf/cpf_suite.json", [], False),
    "cpf03": ("scripts/verify_evaluation_cpf03.py",
              "output/evaluation_cpf/cpf_03.json", [], False),
    "cpf02": ("scripts/verify_evaluation_cpf02.py",
              "output/evaluation_cpf/cpf_02.json", [], False),
    "cpf": ("scripts/verify_evaluation_cpf.py",
            "output/evaluation_cpf/cpf_01.json", [], False),
    "frozen_evidence": ("scripts/verify_evaluation_frozen_evidence.py",
                        "output/evaluation_frozen_evidence/fre01_v1.json", [], False),
    "finite_sample": ("scripts/verify_evaluation_finite_sample.py",
                      "output/evaluation_finite_sample/fsi01_v0_1.json", [], False),
    "dcf16_decision": ("scripts/verify_evaluation_dcf16_decision.py",
                       "output/evaluation_dcf16_decision/dcf16_eval_v0_1.json", [], False),
    "bpd": ("scripts/verify_evaluation_bpd.py",
            "output/evaluation_bpd/bpd_01.json", [], False),
    "irc02": ("scripts/verify_interface_relative_compactification.py",
              "output/interface_relative_compactification/irc02_v0_1.json", [], False),
    "openai_eth_fidelity": ("scripts/verify_proof_fidelity_openai_eth.py",
                             "output/proof_fidelity/openai_eth_v0_2.json", [], False),
    "agency_unknown": ("scripts/verify_agency_unknown.py",
                       "output/agency_unknown/unknown_v1.json", [], False),
    "agency_persistence": ("scripts/verify_agency_persistence.py",
                           "output/agency_persistence/persistence_v1.json", [], False),
    "agency_worlds": ("scripts/verify_agency_worlds.py",
                      "output/agency_worlds/agency_v1.json", [], False),
    "ugc_topology": ("scripts/verify_unique_games_topology.py",
                     "output/unique_games_topology/ugc_pt_01.json", [], False),
    "rhc01": ("scripts/verify_reward_hacking_bootstrap.py",
              "output/reward_hacking_bootstrap/rhc01_v0_1.json", [], False),
    "rhc02": ("scripts/verify_reward_hacking_trajectories.py",
              "output/reward_hacking_bootstrap/rhc02_v0_1.json", [], False),
    "rhc03": ("scripts/verify_reward_hacking_prospective.py",
              "output/reward_hacking_bootstrap/rhc03_v0_1.json", [], False),
    "design_calculus": ("scripts/verify_evaluation_design_calculus.py",
                        "output/evaluation_design_calculus/v0_verification.json", [], False),
    "prime_atlas": ("scripts/verify_prime_eval_atlas.py",
                    "output/evaluation_design_calculus/prime_atlas_verification.json", [], False),
    "game_testbed": ("scripts/verify_evaluation_game_testbed.py",
                     "output/evaluation_game_testbed/confirmation_v1_1.json", [], False),
    "game_feedback": ("scripts/verify_evaluation_game_feedback.py",
                      "output/evaluation_game_feedback/feedback_v0_2.json", [], False),
    "rsi_atlas": ("scripts/verify_rsi_claims_atlas.py", "output/rsi_claims_atlas/atlas_verification.json", [], False),
    "signal": ("scripts/verify_evaluation_feedback_signal.py",
               "output/evaluation_feedback_signal/signal_v0_1.json", [], False),
    "lattice": ("scripts/verify_evaluation_feedback_lattice.py",
                "output/evaluation_feedback_lattice/lattice_v0_7.json", [], False),
    "composition": ("scripts/verify_evaluation_feedback_composition.py",
                    "output/evaluation_feedback_composition/composition_v0_1.json", [], False),
    "judge": ("scripts/verify_evaluation_judge_measurement.py",
              "output/evaluation_judge_measurement/judge_v0_1.json", [], False),
    "leak_topology": ("scripts/verify_evaluation_leak_topology.py",
                      "output/evaluation_leak_topology/leak_topology_v0_1.json", [], False),
    "leak_capacity": ("scripts/verify_evaluation_leak_capacity.py",
                      "output/evaluation_leak_capacity/leak_capacity_v0_1.json", [], False),
    "adaptive_disclosure": ("scripts/verify_evaluation_adaptive_disclosure.py",
                            "output/evaluation_adaptive_disclosure/adaptive_disclosure_v0_1.json", [], False),
    "selection_risk": ("scripts/verify_evaluation_selection_risk.py",
                       "output/evaluation_selection_risk/selection_risk_v0_1.json", [], False),
    "ppt_reuse": ("scripts/verify_evaluation_ppt_reuse.py",
                  "output/evaluation_ppt_reuse/ppt_reuse_v0_1.json", [], False),
    "covert_feedback": ("scripts/verify_evaluation_covert_feedback.py",
                        "output/evaluation_covert_feedback/covert_feedback_v0_2.json", [], False),
    "full_filtration": ("scripts/verify_evaluation_full_filtration.py",
                        "output/evaluation_full_filtration/full_filtration_v0_1.json", [], False),
    "dynamic_filtration": ("scripts/verify_evaluation_dynamic_filtration.py",
                           "output/evaluation_dynamic_filtration/dynamic_filtration_v0_2.json", [], False),
    "selection_kl": ("scripts/verify_evaluation_selection_kl.py",
                     "output/evaluation_selection_kl/selection_kl_v0_4.json", [], False),
    "oqp27_fidelity": ("scripts/verify_evaluation_oqp27_fidelity.py",
                     "output/evaluation_oqp27_fidelity/oqp27_v0_1.json", [], False),
    "gold_calibration": ("scripts/verify_evaluation_gold_calibration.py",
                         "output/evaluation_gold_calibration/gold_v0_4.json",
                         ["--sampling-size", "400", "--sampling-size", "742", "--joint-size", "4000",
                          "--coverage-size", "16", "--workers", "4"], True),
    "multigen": ("scripts/verify_evaluation_feedback_multigen.py",
                 "output/evaluation_feedback_multigen/multigen_v0_6.json", ["--full-sweep"], True),
}


def source_hashes(receipt: dict) -> dict:
    for key in ("source_sha256", "sources", "source_hashes"):
        value = receipt.get(key)
        if isinstance(value, dict):
            return value
    return {}


FLOAT_TOLERANCE = 1e-12  # relative; floats in receipts are display values of library functions


def differences(a, b, path="", out=None, limit=8):
    """Paths where two receipts differ. Exact values (strings, integers, fractions written as strings,
    booleans) must match exactly; floats may differ by FLOAT_TOLERANCE relative, because exp, log and
    erfc are not correctly rounded and can differ in the last bit between platforms' math libraries."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                out.append(f"{path}/{key} (present on one side only)")
            else:
                differences(a[key], b[key], f"{path}/{key}", out, limit)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path} (length {len(a)} vs {len(b)})")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                differences(x, y, f"{path}[{i}]", out, limit)
    elif isinstance(a, float) and isinstance(b, float):
        if abs(a - b) > FLOAT_TOLERANCE * max(1.0, abs(a), abs(b)):
            out.append(f"{path} ({a!r} vs {b!r})")
    elif a != b:
        out.append(f"{path} ({str(a)[:80]!r} vs {str(b)[:80]!r})")
    return out


def annotate(level: str, title: str, message: str) -> None:
    """Under GitHub Actions, also emit an annotation, which the public API shows without a login."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::{level} title={title}::{message.replace(chr(10), ' ')[:900]}", flush=True)


def all_checks_true(receipt: dict):
    checks = receipt.get("checks")
    if isinstance(checks, dict):
        return all(v is True for v in checks.values()), len(checks)
    return receipt.get("all_passed", True) is not False, 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true", help="include the slow receipts")
    parser.add_argument("--only", nargs="*", help="names to check (default: all fast ones)")
    parser.add_argument("--no-regenerate", action="store_true", help="only check hashes and checks of committed receipts")
    args = parser.parse_args()
    names = args.only or [n for n, spec in RECEIPTS.items() if args.all or not spec[3]]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""))
    failures = 0
    for name in names:
        verifier, receipt_path, extra, _ = RECEIPTS[name]
        committed = json.loads((ROOT / receipt_path).read_text(encoding="utf-8"))
        # NFAS exact JavaScript oracles embed rational certificates and compare
        # their complete JSON receipt. Git blob hashes include the byte count.
        if verifier.endswith(".mjs"):
            source = ROOT / verifier
            payload = source.read_bytes()
            digest = hashlib.sha1(b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload).hexdigest()
            hash_ok = committed.get("source_git_blob_sha") == digest
            ok_checks, _ = all_checks_true(committed)
            reproduced = True
            detail = ""
            if not args.no_regenerate and hash_ok and ok_checks:
                try:
                    run = subprocess.run(["node", str(source), "--check"],
                                         cwd=ROOT, env=env, capture_output=True, text=True)
                    reproduced = run.returncode == 0
                    if not reproduced:
                        detail = "; " + run.stderr.strip()[-300:]
                except OSError as exc:
                    reproduced = False
                    detail = "; Node runtime unavailable: " + str(exc)
            ok = hash_ok and ok_checks and reproduced
            line = f"{name:17s} Git blob {'matches' if hash_ok else 'STALE'}"
            if not args.no_regenerate:
                line += "; exact receipt " + ("verified" if ok else "FAILED")
            line += detail
            if not ok:
                annotate("error", f"receipt {name}", line)
            failures += not ok
            print(("ok   " if ok else "FAIL ") + line, flush=True)
            continue
        ok_checks, n_checks = all_checks_true(committed)
        hashes = source_hashes(committed)
        stale = [rel for rel, digest in hashes.items()
                 if not (ROOT / rel).exists() or hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest]
        line = f"{name:17s} checks {n_checks:3d} {'all true' if ok_checks else 'FAILING'}; sources {len(hashes)} " \
               f"{'match' if not stale else 'STALE: ' + ', '.join(stale)}"
        reproduced = None
        if not args.no_regenerate:
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "receipt.json"
                run = subprocess.run([sys.executable, str(ROOT / verifier), *extra, "--output", str(out)],
                                     cwd=ROOT, env=env, capture_output=True, text=True)
                if run.returncode != 0 or not out.exists():
                    reproduced = False
                    line += f"; verifier FAILED (exit {run.returncode}): {run.stderr.strip()[-300:]}"
                else:
                    fresh = json.loads(out.read_text(encoding="utf-8"))
                    a, b = dict(committed), dict(fresh)
                    a.pop("generated_at_utc", None)
                    b.pop("generated_at_utc", None)
                    if a == b:
                        reproduced = True
                        line += "; regenerates identically"
                    else:
                        diff = differences(a, b)
                        reproduced = not diff
                        line += ("; regenerates within float tolerance" if reproduced
                                 else f"; REGENERATED DIFFERS at {diff}")
        ok = ok_checks and not stale and reproduced is not False
        if not ok:
            annotate("error", f"receipt {name}", line)
        failures += not ok
        print(("ok   " if ok else "FAIL ") + line, flush=True)
    annotate("notice" if not failures else "error", "receipts",
             f"{len(names) - failures} of {len(names)} receipts verified")
    print(f"{len(names) - failures} of {len(names)} receipts verified")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
