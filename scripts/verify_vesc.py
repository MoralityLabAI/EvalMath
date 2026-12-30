"""Regenerate the VESC exact finite receipt using the normal receipt CLI."""
import argparse
import json
from pathlib import Path
from spiral_ln.evaluation_vesc import receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = receipt()
    payload["source_sha256"] = {
        "src/spiral_ln/evaluation_vesc.py": payload["source_sha256"]
    }
    payload["oracle_check_count"] = payload.pop("checks")
    payload["checks"] = {"exact_oracle_assertions_passed": payload["oracle_check_count"] == 26}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
