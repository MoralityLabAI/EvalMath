"""CLI runner for ESF-01 v3 storyworld/MAS packs, protocol-flip twins, and Agonist referee demo."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from spiral_ln.evaluation_synthetic_foundry import PROFILES, canonical, score_pack, write_pack
from spiral_ln.evaluation_synthetic_foundry_v3 import (
    V3_FAMILIES,
    generate_protocol_flip_twins,
    generate_v3,
    run_agonist_foundry_demo,
    score_paired_twins,
    solve_v3,
)


def _token_counter():
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    return "tiktoken:cl100k_base", lambda s: len(enc.encode(s))


def cmd_build_corpus(args: argparse.Namespace) -> None:
    tok_name, tok = _token_counter()
    root = args.out
    if root.exists():
        if not args.overwrite:
            raise FileExistsError(root)
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)

    targets = {"discovery": args.discovery_count, "development": args.dev_count}
    seeds = {
        ("baseline", "discovery"): 50101,
        ("baseline", "development"): 50102,
        ("boundary", "discovery"): 50201,
        ("boundary", "development"): 50202,
        ("structural_shift", "discovery"): 50301,
        ("structural_shift", "development"): 50302,
    }
    ids_by_split: dict[str, set[str]] = {"discovery": set(), "development": set()}
    packs: dict[str, dict] = {}
    tot_pi = tot_g = tot_n = 0
    for profile in PROFILES:
        for split in ("discovery", "development"):
            target = targets[split]
            seed = seeds[(profile, split)]
            pub, gold = generate_v3(list(V3_FAMILIES), profile, target, seed, split)
            pdir = root / f"{profile}_{split}"
            meta = write_pack(pdir, pub, gold, seed=seed, split=split, profile=profile)
            for r, g in zip(pub, gold):
                assert solve_v3(r["family"], r["input"]) == g["answer"]
            sc = score_pack(pub, gold, [{"task_id": g["task_id"], "answer": g["answer"]} for g in gold])
            assert sc["correct"] == sc["total"] == len(pub)
            ids_by_split[split].update(r["task_id"] for r in pub)
            t_pi = sum(tok(canonical({"prompt": r["prompt"], "input": r["input"], "requested_fields": r["requested_fields"]})) for r in pub)
            t_g = sum(tok(canonical(g["answer"])) for g in gold)
            tot_pi += t_pi
            tot_g += t_g
            tot_n += len(pub)
            packs[f"{profile}_{split}"] = {
                "path": pdir.as_posix(),
                "profile": profile,
                "split": split,
                "seed": seed,
                "actual_count": len(pub),
                "family_counts": meta["family_counts"],
                "tokens_prompt_input": t_pi,
                "tokens_gold": t_g,
                "tokens_total": t_pi + t_g,
                "tasks_sha256": meta["tasks_sha256"],
                "gold_sha256": meta["gold_sha256"],
            }

    overlap = ids_by_split["discovery"] & ids_by_split["development"]
    assert not overlap

    # Protocol-flip twin suite
    pairs_pub, pairs_gold = generate_protocol_flip_twins(count_per_flip=args.twins_per_flip, seed=20261129)
    twins_dir = root / "protocol_flip_twins"
    twins_dir.mkdir(parents=True, exist_ok=True)
    (twins_dir / "pairs_public.jsonl").write_text(
        "".join(canonical(r) + "\n" for r in pairs_pub), encoding="utf-8"
    )
    (twins_dir / "pairs_gold.jsonl").write_text(
        "".join(canonical(r) + "\n" for r in pairs_gold), encoding="utf-8"
    )
    shallow_preds = {}
    for p, g in zip(pairs_pub, pairs_gold):
        shallow_preds[p["task_a"]["task_id"]] = g["gold_a"]["answer"]
        shallow_preds[p["task_b"]["task_id"]] = g["gold_a"]["answer"]
    shallow_score = score_paired_twins(pairs_pub, pairs_gold, shallow_preds)

    # Agonist Architect-vs-Saboteur demo receipt
    agonist_demo = run_agonist_foundry_demo()
    (root / "agonist_foundry_demo_receipt.json").write_text(
        json.dumps(agonist_demo, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    audit = {
        "schema": "evalmath.esf01.v3_packs_audit.v1",
        "tokenizer": tok_name,
        "teacher_data_included": False,
        "fable_outputs_excluded": True,
        "v3_families": list(V3_FAMILIES),
        "total_tasks": tot_n,
        "unique_discovery_ids": len(ids_by_split["discovery"]),
        "unique_development_ids": len(ids_by_split["development"]),
        "discovery_development_overlap": len(overlap),
        "global_tokens": {"prompt_input": tot_pi, "gold": tot_g, "combined": tot_pi + tot_g, "tasks": tot_n},
        "protocol_flip_twins": {
            "total_pairs": len(pairs_pub),
            "shallow_cue_baseline": shallow_score,
        },
        "agonist_referee_demo": {
            "total_matches": agonist_demo["total_matches"],
            "saboteur_breaks": agonist_demo["saboteur_breaks"],
            "architect_holds": agonist_demo["architect_holds"],
            "llm_judge_used": False,
        },
        "packs": packs,
    }
    audit_path = root.parent / "v3_packs_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_tasks": tot_n,
        "overlap": len(overlap),
        "global_tokens": audit["global_tokens"],
        "protocol_flip_pairs": len(pairs_pub),
        "shallow_paired_acc": shallow_score["paired_accuracy"],
        "agonist_demo": audit["agonist_referee_demo"],
    }, indent=2))


def main() -> None:
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build-corpus")
    b.set_defaults(fn=cmd_build_corpus)
    b.add_argument("--out", type=Path, default=Path("gyms/SyntheticFoundry/corpus/v3_packs"))
    b.add_argument("--discovery-count", type=int, default=24)
    b.add_argument("--dev-count", type=int, default=12)
    b.add_argument("--twins-per-flip", type=int, default=8)
    b.add_argument("--overwrite", action="store_true")
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
