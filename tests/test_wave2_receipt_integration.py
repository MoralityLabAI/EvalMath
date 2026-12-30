"""Original development receipts remain immutable when replayed under preflight v2."""
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/integrations/evalmath-cleanup-wave2-20261230.json"
PREFLIGHT = "skills/evalmath-mechinterp-power/scripts/preflight.py"


def test_wave2_migrated_receipts_retain_historical_evidence_and_gates():
    mapping = json.loads(MANIFEST.read_text())["receipt_migrations"]
    assert len(mapping) == 10
    for entry in mapping.values():
        old = ROOT / entry["historic_path"]
        new = ROOT / entry["current_path"]
        assert old != new
        assert hashlib.sha256(old.read_bytes()).hexdigest() == entry["historic_sha256"]
        assert hashlib.sha256(new.read_bytes()).hexdigest() == entry["current_sha256"]
        a, b = json.loads(old.read_bytes()), json.loads(new.read_bytes())
        assert a["source_sha256"].pop(PREFLIGHT) != b["source_sha256"].pop(PREFLIGHT)
        if "preflight" in a:
            p, q = a.pop("preflight"), b.pop("preflight")
            assert p["decision"] == q["decision"] == "REDESIGN_OR_PILOT_ONLY"
            assert p["reasons"] == q["reasons"]
            assert q["confirmation_authorized"] is False
            assert q["statistical_gate"] == "BLOCKED"
            assert all(q[k] == v for k, v in p.items() if k != "limits")
        assert a == b
