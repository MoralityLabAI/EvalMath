"""Run one CPU GAR-01 development episode, or export a train trajectory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spiral_ln import evaluation_gar01 as g
from spiral_ln import evaluation_gar01_kernels as k


def write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", choices=k.FAMILIES, default="pathfinding")
    parser.add_argument("--split", choices=("train", "dev"), default="dev")
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--experiments", type=int, default=4)
    parser.add_argument("--policy", choices=g.POLICIES, default="audit_first")
    parser.add_argument("--policy-seed", type=int, default=20261203)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trajectory", type=Path,
                        help="train-only DataGoblin candidate trajectory (JSON)")
    args = parser.parse_args()
    if args.trajectory and args.split != "train":
        parser.error("--trajectory requires --split train")
    task = k.make_task(args.family, args.split, args.index)
    with TemporaryDirectory(prefix="gar01-single-") as temporary:
        ledger = args.ledger or Path(temporary) / "episode.sqlite"
        episode = g.Episode(task, ledger, experiments=args.experiments)
        result = g.run_policy(episode, args.policy, policy_seed=args.policy_seed)
        write(args.output, result)
        if args.trajectory:
            write(args.trajectory, episode.export_training())
    print(json.dumps({"family": result["family"], "policy": args.policy,
                      "success": result["success"], "verified_gain": result["verified_gain"],
                      "experiments": result["budget"]["spent"]["experiment_units"],
                      "receipt_sha256": result["receipt_sha256"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
