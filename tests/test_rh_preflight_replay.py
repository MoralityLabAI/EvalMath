from copy import deepcopy

import pytest

from spiral_ln import rh_preflight_replay as replay


def test_historical_and_current_planners_both_block_confirmation():
    obs, pilot, report, paths = replay.verify_preflight()
    assert obs["construction_families"] == 1
    assert pilot["heldout_sealed"] is False
    assert report["confirmation_authorized"] is False
    assert report["statistical_gate"] == "BLOCKED"
    assert len(paths) == 11


@pytest.mark.parametrize("filename,field,value", [
    ("preflight_observations.json", "certificate_replay_calls", 9),
    ("preflight_pilot.json", "heldout_sealed", True),
    ("preflight_report.json", "confirmation_authorized", True),
])
def test_versioned_replay_rejects_modified_current_record(monkeypatch, filename, field, value):
    read = replay.read

    def modified(path):
        result = deepcopy(read(path))
        if path.parent.name == "preflight_v2" and path.name == filename:
            result[field] = value
        return result

    monkeypatch.setattr(replay, "read", modified)
    with pytest.raises(AssertionError):
        replay.verify_preflight()
