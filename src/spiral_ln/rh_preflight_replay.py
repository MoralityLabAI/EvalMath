"""Authenticate the RH instrument's historical planner, then separately requalify current planning.

Historical inputs and receipts remain unchanged. The archived planner is for
reproduction only; the live preflight stays authoritative and cannot approve
confirmation from this single public training family.
"""
from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "gyms/RHCompactification"
ARCHIVE = ROOT / "research/rh_pl01/historical_preflight_82"
SKILL = "skills/evalmath-mechinterp-power/SKILL.md"
PLANNER = "skills/evalmath-mechinterp-power/scripts/preflight.py"
OLD_SOURCES = {SKILL: ARCHIVE / "SKILL.md", PLANNER: ARCHIVE / "preflight.py"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def replay_planner(path, pilot):
    spec = importlib.util.spec_from_file_location("rh_preflight_replay", path)
    assert spec is not None and spec.loader is not None
    planner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(planner)
    return planner.preflight(pilot)


def verify_preflight():
    old, new = BASE, BASE / "preflight_v2"
    names = ("preflight_observations.json", "preflight_pilot.json", "preflight_report.json")
    historic_obs, historic_pilot, historic_report = (read(old / name) for name in names)
    current_obs, current_pilot, current_report = (read(new / name) for name in names)
    assert historic_pilot == current_pilot
    assert {k: v for k, v in historic_obs.items() if k != "source_sha256"} == {
        k: v for k, v in current_obs.items() if k != "source_sha256"
    }
    assert set(historic_obs["source_sha256"]) == set(current_obs["source_sha256"])
    for path, digest in historic_obs["source_sha256"].items():
        historic_path = OLD_SOURCES.get(path, ROOT / path)
        assert sha256(historic_path.read_bytes()).hexdigest() == digest, path
        assert sha256((ROOT / path).read_bytes()).hexdigest() == current_obs["source_sha256"][path], path
        if path not in OLD_SOURCES:
            assert digest == current_obs["source_sha256"][path], path
    assert replay_planner(OLD_SOURCES[PLANNER], historic_pilot) == historic_report
    assert replay_planner(ROOT / PLANNER, current_pilot) == current_report
    # Negative decision and all historic numerical/gate fields are preserved.
    # Only the descriptive limits text and newly introduced fail-closed fields differ.
    assert all(current_report[k] == v for k, v in historic_report.items() if k != "limits")
    assert current_report["decision"] == "REDESIGN_OR_PILOT_ONLY"
    assert current_report["pilot_worlds"] == 1
    assert current_report["confirmation_authorized"] is False
    assert current_report["statistical_gate"] == "BLOCKED"
    assert current_pilot["heldout_sealed"] is False and current_pilot["units_independent"] is False
    paths = {str(Path(__file__).resolve().relative_to(ROOT)), SKILL, PLANNER}
    paths.update(str(p.relative_to(ROOT)) for p in OLD_SOURCES.values())
    paths.update(str((d / name).relative_to(ROOT)) for d in (old, new) for name in names)
    return current_obs, current_pilot, current_report, paths
