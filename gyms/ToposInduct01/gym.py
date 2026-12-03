"""TOPOS-INDUCT-01: exact, finite set-language induction development gym."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random

SCHEMA = "topos-induct-01/v1"
ATOMS = (("a",), ("b",), ("empty",), ("all",))
BINARY = ("union", "intersection", "xor", "difference", "larger", "smaller", "equal_size")
BUDGETS = (3, 10, 30)
SEARCH_CAP = 16
TRAIN_N = DEV_N = 64


def bit_eval(expr, a, b, u):
    op = expr[0]
    if len(expr) == 1:
        return {"a": a, "b": b, "empty": 0, "all": u}[op]
    x = bit_eval(expr[1], a, b, u)
    if op == "complement":
        return u ^ x
    y = bit_eval(expr[2], a, b, u)
    if op == "union":
        return x | y
    if op == "intersection":
        return x & y
    if op == "xor":
        return x ^ y
    if op == "difference":
        return x & (u ^ y)
    if op == "larger":
        return x if x.bit_count() >= y.bit_count() else y
    if op == "smaller":
        return x if x.bit_count() <= y.bit_count() else y
    if op == "equal_size":
        return u if x.bit_count() == y.bit_count() else 0
    raise ValueError(op)


def set_eval(expr, a, b, universe):
    """Separate interpreter over actual opaque symbols, not masks."""
    op = expr[0]
    if len(expr) == 1:
        return {"a": a, "b": b, "empty": frozenset(), "all": universe}[op]
    x = set_eval(expr[1], a, b, universe)
    if op == "complement":
        return universe - x
    y = set_eval(expr[2], a, b, universe)
    if op == "union":
        return x.union(y)
    if op == "intersection":
        return x.intersection(y)
    if op == "xor":
        return x.symmetric_difference(y)
    if op == "difference":
        return x.difference(y)
    if op == "larger":
        return sorted((x, y), key=len, reverse=True)[0]
    if op == "smaller":
        return sorted((x, y), key=len)[0]
    if op == "equal_size":
        return universe if len(x) == len(y) else frozenset()
    raise ValueError(op)


def cost(expr):
    return 0 if len(expr) == 1 else 1 + sum(cost(x) for x in expr[1:])


@lru_cache(maxsize=None)
def signature(expr, n):
    return tuple(bit_eval(expr, a, b, (1 << n) - 1)
                 for a, b in product(range(1 << n), repeat=2))


@lru_cache(maxsize=1)
def catalog():
    """Depth by operation count; retain one representative per n=3 signature.

    This restriction makes the finite inference problem identifiable in principle
    at the support size. It excludes expressions that collide at n=3 but differ
    at larger sizes; it is not a universal completeness result.
    """
    levels = [ATOMS]
    for k in (1, 2):
        exprs = [("complement", e) for e in levels[k-1]]
        for i in range(k):
            for op, a, b in product(BINARY, levels[i], levels[k-1-i]):
                exprs.append((op, a, b))
        levels.append(tuple(sorted(set(exprs))))
    seen = set()
    out = []
    for level in levels:
        for expr in level:
            sig = signature(expr, 3)
            if sig not in seen:
                seen.add(sig)
                out.append(expr)
    return tuple(out)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def make_root(split, index):
    if split not in ("train", "dev"):
        raise ValueError("no public confirmation generator")
    rng = Random(f"{SCHEMA}:{split}:{index}")
    c = catalog()
    complex_ids = [i for i, e in enumerate(c) if cost(e) == 2]
    favorites = complex_ids[::max(1, len(complex_ids)//12)][:12]
    pool = favorites if rng.random() < .85 else list(range(len(c)))
    target = rng.choice(pool)
    support = rng.sample(range(64), 64)
    labels = rng.sample([f"glyph_{i:04x}" for i in range(512)], 4)
    return {"id": f"{split}:{index:04d}", "target": target,
            "support": support, "labels": labels}


def version_space(root, indices):
    c = catalog()
    truth = signature(c[root["target"]], 3)
    return [i for i, e in enumerate(c)
            if all(signature(e, 3)[j] == truth[j] for j in indices)]


def fit_library(roots, n_examples=30, cap=12):
    counts = Counter()
    for r in roots:
        candidates = version_space(r, r["support"][:n_examples])
        if len(candidates) == 1:
            counts[candidates[0]] += 1
    return sorted(counts, key=lambda i: (-counts[i], cost(catalog()[i]), i))[:cap]


def order_with(prefix):
    if len(set(prefix)) != len(prefix):
        raise ValueError("duplicate prefix")
    return list(prefix) + [i for i in range(len(catalog())) if i not in prefix]


def sham_library(prefix, seed=0):
    """Same prefix length and AST operation-count multiset; other candidates."""
    rng = Random(f"{SCHEMA}:sham:{seed}")
    available = [i for i in range(len(catalog())) if i not in prefix]
    result = []
    for i in prefix:
        options = [j for j in available if cost(catalog()[j]) == cost(catalog()[i])]
        if not options:
            raise ValueError("insufficient cost-matched sham pool")
        j = rng.choice(options)
        result.append(j)
        available.remove(j)
    return result


def infer(root, indices, order, cap=SEARCH_CAP):
    truth = signature(catalog()[root["target"]], 3)
    for inspected, i in enumerate(order[:cap], 1):
        sig = signature(catalog()[i], 3)
        if all(sig[j] == truth[j] for j in indices):
            return i, inspected
    return None, min(cap, len(order))


def to_set(mask, labels):
    return frozenset(x for i, x in enumerate(labels) if mask & (1 << i))


def to_mask(items, labels):
    if not items <= frozenset(labels):
        raise ValueError("unknown label")
    return sum(1 << i for i, label in enumerate(labels) if label in items)


def verify_transfer(root, candidate):
    """Check exhaustive n=4 semantics on a new universe with opaque labels."""
    if candidate is None:
        return False
    labels = tuple(root["labels"])
    u = frozenset(labels)
    target = catalog()[root["target"]]
    expr = catalog()[candidate]
    for a, b in product(range(16), repeat=2):
        prediction = set_eval(expr, to_set(a, labels), to_set(b, labels), u)
        truth = bit_eval(target, a, b, 15)
        if to_mask(prediction, labels) != truth:
            return False
    return True


def active_support(root, initial, extra):
    """Use version-space partitioning, without target labels for query choice."""
    chosen = list(initial)
    for _ in range(extra):
        space = version_space(root, chosen)
        if len(space) <= 1:
            break
        def quality(j):
            counts = Counter(signature(catalog()[i], 3)[j] for i in space)
            return sum(n*n for n in counts.values()), j
        options = set(range(64)) - set(chosen)
        if not options:
            break
        chosen.append(min(options, key=quality))
    return chosen


def make_training_record(root):
    c = catalog()
    labels = tuple(root["labels"][:3])
    truth = signature(c[root["target"]], 3)
    examples = []
    for j in root["support"][:30]:
        a, b = divmod(j, 8)
        examples.append({"a": sorted(to_set(a, labels)),
                         "b": sorted(to_set(b, labels)),
                         "out": sorted(to_set(truth[j], labels))})
    space = version_space(root, root["support"][:30])
    # Only export uniquely identified, independently checked programs.
    if len(space) != 1 or not verify_transfer(root, space[0]):
        return None
    return {"schema": SCHEMA, "split": "train", "root_id": root["id"],
            "prompt": {"universe": list(labels), "examples": examples,
                       "task": "Infer a set expression using the declared grammar.",
                       "grammar": {"atoms": ["a", "b", "empty", "all"],
                                   "unary": ["complement"], "binary": list(BINARY),
                                   "max_operations": 2}},
            "completion": {"expr": c[space[0]]},
            "verification": {"support_consistent": True,
                             "n4_exhaustive_cases": 256, "passed": True}}


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    train = [make_root("train", i) for i in range(TRAIN_N)]
    dev = [make_root("dev", i) for i in range(DEV_N)]
    library = fit_library(train)
    shams = [sham_library(library, i) for i in range(3)]
    orders = {"fixed": order_with([]), "library": order_with(library)}
    orders.update({f"sham{i}": order_with(s) for i, s in enumerate(shams)})
    rows, pilots, active = [], [], []
    for r in dev:
        for n in BUDGETS:
            indices = r["support"][:n]
            results = {}
            for name, order in orders.items():
                candidate, inspected = infer(r, indices, order)
                results[name] = {"candidate": candidate, "inspected": inspected,
                                 "exact_transfer": int(verify_transfer(r, candidate))}
            rows.append({"root": r["id"], "examples": n, "arms": results})
            if n == 10:
                base = results["fixed"]["exact_transfer"]
                pilots.append({"unit_id": r["id"],
                    "paired_effect": str(results["library"]["exact_transfer"]-base),
                    "sham_effects": [str(results[f"sham{i}"]["exact_transfer"]-base)
                                     for i in range(3)]})
        initial = r["support"][:3]
        chosen = active_support(r, initial, 4)
        control = r["support"][:len(chosen)]
        active.append({"root": r["id"], "queries": len(chosen)-3,
                       "active_unique": int(len(version_space(r, chosen)) == 1),
                       "random_unique": int(len(version_space(r, control)) == 1)})
    pilot = {"schema_version": 1, "experiment_id": SCHEMA,
             "independent_unit": "sampled synthetic generator root conditional on frozen library",
             "alpha": "1/20", "scientific_min_effect": "1/20",
             "target_effect": "1/10", "measurement_resolution": "0",
             "sham_quantile": "19/20", "sham_confidence": "19/20",
             "planned_comparisons": 1, "confirm_units_planned": 128,
             "pilot_from_development_only": True, "heldout_sealed": False,
             "units_independent": False, "pilot": pilots}
    records = [x for r in train if (x := make_training_record(r)) is not None]
    report = {"schema": SCHEMA, "evidence": "finite synthetic development only",
              "n_train_roots": len(train), "n_dev_roots": len(dev),
              "catalog_size": len(catalog()), "candidate_cap": SEARCH_CAP,
              "catalog_sha256": digest(catalog()), "library": library,
              "sham_libraries": shams, "rows": rows, "active": active,
              "n_verified_train_records": len(records),
              "summary": {str(n): {name: sum(row["arms"][name]["exact_transfer"]
                            for row in rows if row["examples"] == n)
                            for name in orders} for n in BUDGETS},
              "source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "split_sha256": {"train": digest(train), "dev": digest(dev)},
              "confirmation": "absent; no protected split generated"}
    (out/"receipt.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    (out/"preflight_input.json").write_text(json.dumps(pilot, indent=2, sort_keys=True)+"\n")
    (out/"train_verified.jsonl").write_text("".join(json.dumps(x)+"\n" for x in records))
    print(json.dumps({"catalog": len(catalog()), "summary": report["summary"],
                      "train_verified": len(records),
                      "active_unique": sum(x["active_unique"] for x in active),
                      "random_unique": sum(x["random_unique"] for x in active)}, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    run(p.parse_args().out)
