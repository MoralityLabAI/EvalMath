"""TOPOS-INDUCT-02: finite macro induction, transport and quotient pilot."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
import argparse
import json

SCHEMA = "topos-induct-02/v1"
VARS = (("a",), ("b",), ("c",))
ATOMS = VARS + (("empty",), ("all",))
OPS = {"not": 1, "and": 2, "or": 2, "xor": 2, "diff": 2}
CAP = 48
TASKS = 16
DEV = 64
TRAIN = 16
SHAMS = 3


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def digest(x):
    return sha256(canonical(x).encode()).hexdigest()


def as_tuple(x):
    if not isinstance(x, (list, tuple)) or not x or not isinstance(x[0], str):
        raise ValueError("expected nonempty expression array")
    return (x[0], *(as_tuple(y) for y in x[1:]))


def eval_expr(e, env, full):
    op = e[0]
    if len(e) == 1:
        return {"empty": 0, "all": full, **env}[op]
    x = eval_expr(e[1], env, full)
    if op == "not":
        return full ^ x
    y = eval_expr(e[2], env, full)
    return {"and": x & y, "or": x | y, "xor": x ^ y, "diff": x & (full ^ y)}[op]


# Bit i corresponds to the assignment (a,b,c) encoded in the binary digits of i.
TRUTH_ENV = {v[0]: sum(1 << i for i in range(8) if i & (1 << j))
             for j, v in enumerate(VARS)}


def signature(e):
    return eval_expr(e, TRUTH_ENV, 255)


def opcount(e):
    return 0 if len(e) == 1 else 1 + sum(opcount(t) for t in e[1:])


def arity(p):
    return len({x[0] for x in leaves(p) if x[0].startswith("p")})


def leaves(e):
    if len(e) == 1:
        yield e
    else:
        for t in e[1:]:
            yield from leaves(t)


def instantiate(p, args):
    if len(p) == 1:
        return args[int(p[0][1:])] if p[0].startswith("p") else p
    return (p[0], *(instantiate(t, args) for t in p[1:]))


def template(parent, child, slot):
    k = 0
    def hole():
        nonlocal k
        p = (f"p{k}",)
        k += 1
        return p
    args = []
    for j in range(OPS[parent]):
        args.append((child, *(hole() for _ in range(OPS[child]))) if j == slot else hole())
    return parent, *args


PATTERNS = tuple(sorted({template(p, q, j) for p in OPS for q in OPS
                         for j in range(OPS[p])}))


def motifs(e):
    """Mine anonymous two-operator fragments; raw expressions only."""
    if len(e) == 1:
        return set()
    out = set()
    for j, t in enumerate(e[1:]):
        if len(t) > 1:
            out.add(template(e[0], t[0], j))
        out |= motifs(t)
    return out


def ranked(counts, limit=3):
    # Each reuse saves one operation; pay two operations plus argument slots once.
    eligible = [p for p, n in counts.items() if arity(p) >= 2 and n > 2 + arity(p)]
    return sorted(eligible, key=lambda p: (-(counts[p] - 2 - arity(p)), p))[:limit]


class MemoryController:
    """Bounded symbolic recurrent state, updated only on verified training programs."""
    def __init__(self, capacity=12):
        self.capacity = capacity
        self.state = Counter()
        self.evictions = 0

    def update(self, verified_expr):
        self.state.update(motifs(verified_expr))
        while len(self.state) > self.capacity:
            victim = min(self.state, key=lambda p: (self.state[p], p))
            del self.state[victim]
            self.evictions += 1

    def library(self):
        return ranked(self.state)


def sham_library(lib, rng):
    chosen = []
    for p in lib:
        options = [q for q in PATTERNS if arity(q) == arity(p) and q not in lib and q not in chosen]
        chosen.append(rng.choice(options))
    return chosen


def compositions(total, n):
    if n == 1:
        yield (total,)
    else:
        for i in range(total + 1):
            for rest in compositions(total - i, n - 1):
                yield (i, *rest)


def compile_library(lib, cap=CAP):
    """Semantic quotient enumeration, macro costs one grammar operation.

    Counts candidate construction attempts separately from unique inspections.
    This is a bounded search fixture, not a total compute-matched comparison.
    """
    if cap < len(ATOMS):
        raise ValueError("cap too small")
    grammar = [(p, arity(p), True) for p in lib] + [(op, n, False) for op, n in OPS.items()]
    first = [(signature(a), a) for a in ATOMS]
    seen = {s for s, _ in first}
    rows = list(first)
    levels = [first]
    attempts = len(first)
    for k in range(1, 5):
        layer = []
        for p, n, is_macro in grammar:
            for sizes in compositions(k - 1, n):
                for args in product(*(levels[i] for i in sizes)):
                    exprs = tuple(e for _, e in args)
                    e = instantiate(p, exprs) if is_macro else (p, *exprs)
                    s = signature(e)
                    attempts += 1
                    if s in seen:
                        continue
                    seen.add(s)
                    item = (s, e)
                    layer.append(item)
                    rows.append(item)
                    if len(rows) >= cap:
                        return rows, attempts
        levels.append(layer)
    return rows, attempts


def from_signature(s, values, full):
    result = 0
    for i in range(8):
        if (s >> i) & 1:
            cell = full
            for j, v in enumerate(values):
                cell &= v if (i >> j) & 1 else full ^ v
            result |= cell
    return result


def query_examples(s, rng, count=2):
    vals = [tuple(rng.randrange(8) for _ in VARS) for _ in range(count)]
    return [(v, from_signature(s, v, 7)) for v in vals]


def infer(candidates, examples):
    for i, (s, e) in enumerate(candidates, 1):
        if all(from_signature(s, v, 7) == y for v, y in examples):
            return s, e, i
    return None, None, len(candidates)


def random_args(p, rng):
    return [rng.choice(VARS) for _ in range(arity(p))]


def world(split, index):
    if split not in ("train", "dev"):
        raise ValueError("no public confirmation generator")
    rng = Random(f"{SCHEMA}:{split}:{index}")
    planted = rng.sample(PATTERNS, 3)
    train = []
    for _ in range(36):
        p = rng.choice(planted if rng.random() < .85 else PATTERNS)
        train.append(instantiate(p, random_args(p, rng)))
    train_sigs = {signature(e) for e in train}
    used = set()
    tasks = []
    for attempt in range(10000):
        if len(tasks) == TASKS:
            break
        # First prefer recurring motif compositions; widen independently of arm success.
        pool = planted if attempt < 150 and rng.random() < .8 else PATTERNS
        outer, inner = rng.choice(pool), rng.choice(pool)
        args = random_args(outer, rng)
        args[rng.randrange(len(args))] = instantiate(inner, random_args(inner, rng))
        e = instantiate(outer, args)
        s = signature(e)
        if s in train_sigs or s in used:
            continue
        used.add(s)
        tasks.append({"expr": e, "truth": s, "examples": query_examples(s, rng),
                      "all_motifs_seen": motifs(e) <= set().union(*(motifs(t) for t in train))})
    if len(tasks) != TASKS:
        raise RuntimeError("insufficient semantically novel tasks")
    return {"id": f"{split}:{index:03d}", "train": train, "tasks": tasks}


def set_interpret(e, env, universe):
    if len(e) == 1:
        return {"empty": frozenset(), "all": universe, **env}[e[0]]
    x = set_interpret(e[1], env, universe)
    if e[0] == "not":
        return universe - x
    y = set_interpret(e[2], env, universe)
    if e[0] == "and":
        return x & y
    if e[0] == "or":
        return x | y
    if e[0] == "xor":
        return x ^ y
    if e[0] == "diff":
        return x - y
    raise ValueError("unknown operator")


def vector_interpret(e, env, n):
    if len(e) == 1:
        return {"empty": (False,) * n, "all": (True,) * n, **env}[e[0]]
    x = vector_interpret(e[1], env, n)
    if e[0] == "not":
        return tuple(not t for t in x)
    y = vector_interpret(e[2], env, n)
    fn = {"and": lambda a,b: a and b, "or": lambda a,b: a or b,
          "xor": lambda a,b: a != b, "diff": lambda a,b: a and not b}[e[0]]
    return tuple(fn(a,b) for a,b in zip(x,y))


def transport_check(e):
    """Independent set/edge-set/Boolean-vector semantics, all eight pointwise rows.

    The operations are pointwise, so these rows suffice for arbitrary finite sizes
    under bijective representation transport. This is not general graph reasoning.
    """
    s = signature(e)
    labels = ("g7", "g2", "g8", "g4", "g1", "g9", "g3", "g5")
    edges = ((0,1),(1,2),(2,3),(0,3),(0,2),(1,3),(3,4),(0,4))
    for universe in (labels, edges):
        env = {v[0]: frozenset(x for i, x in enumerate(universe) if TRUTH_ENV[v[0]] & (1 << i))
               for v in VARS}
        got = set_interpret(e, env, frozenset(universe))
        if got != frozenset(x for i, x in enumerate(universe) if s & (1 << i)):
            return False
    vectors = {v[0]: tuple(bool(TRUTH_ENV[v[0]] & (1 << i)) for i in range(8)) for v in VARS}
    return vector_interpret(e, vectors, 8) == tuple(bool(s & (1 << i)) for i in range(8))


def transitions(state):
    a, b, c = state
    return (7 ^ a, b, c), (a | b, b, c), (c, b, a), (a, b ^ c, c)


def quotient_certificate(s):
    """Coarsest deterministic output-preserving action congruence on 512 states."""
    states = list(product(range(8), repeat=3))
    index = {x: i for i, x in enumerate(states)}
    output = [from_signature(s, x, 7).bit_count() for x in states]
    edges = [tuple(index[y] for y in transitions(x)) for x in states]
    part = output[:]
    def partition(keys):
        ids = {}
        return [ids.setdefault(k, len(ids)) for k in keys]
    part = partition(part)
    rounds = 0
    while True:
        nxt = partition([(output[i], *(part[j] for j in edges[i])) for i in range(len(states))])
        rounds += 1
        if nxt == part:
            break
        part = nxt
    return {"truth": s, "classes": part, "n_classes": len(set(part)), "rounds": rounds}


def verify_quotient(cert):
    classes = cert["classes"]
    states = list(product(range(8), repeat=3))
    if len(classes) != len(states) or any(type(k) is not int or k < 0 for k in classes):
        return False
    if cert["n_classes"] != len(set(classes)):
        return False
    # Verify congruence directly using state tuples and a separate transition expression.
    by_class = {}
    mapping = dict(zip(states, classes))
    for x, k in mapping.items():
        a,b,c = x
        sig = (from_signature(cert["truth"], x, 7).bit_count(),
               mapping[(a ^ 7,b,c)], mapping[(a | b,b,c)],
               mapping[(c,b,a)], mapping[(a,b ^ c,c)])
        if k in by_class and by_class[k] != sig:
            return False
        by_class[k] = sig
    return True


def validate_expr(x, max_ops=24):
    e = as_tuple(x)
    def walk(t, depth):
        if depth > max_ops or (len(t) == 1 and t not in ATOMS):
            raise ValueError("invalid terminal/depth")
        if len(t) > 1:
            if t[0] not in OPS or len(t) != 1 + OPS[t[0]]:
                raise ValueError("invalid operator/arity")
            for c in t[1:]:
                walk(c, depth + 1)
    walk(e, 0)
    if opcount(e) > max_ops:
        raise ValueError("program too large")
    return e


def task_prompt(task, library):
    return {"grammar": OPS, "variables": ["a","b","c","empty","all"],
            "example_encoding": "three-element subsets as bitmasks; 7 is the universe",
            "examples": task["examples"], "library_templates": library,
            "request": "Return JSON {\"expr\": [operator, ...]} with an expanded expression. Use only grammar operators and variables."}


def verify_proposal(task, raw):
    try:
        if len(raw) > 16384:
            return None
        e = validate_expr(json.loads(raw)["expr"])
        s = signature(e)
        if not all(from_signature(s,v,7) == y for v,y in task["examples"]):
            return None
        if s != task["truth"] or not transport_check(e):
            return None
        return e
    except (ValueError, TypeError, KeyError, RecursionError):
        return None


def evaluate(w):
    mem = MemoryController()
    for e in w["train"][:12]:
        assert transport_check(e)
        mem.update(e)
    early = mem.library()
    for e in w["train"][12:]:
        assert transport_check(e)
        mem.update(e)
    lib = mem.library()
    batch = ranked(Counter(p for e in w["train"] for p in motifs(e)))
    rng = Random(w["id"] + ":sham")
    arms = {"fixed": [], "memory12": early, "memory36": lib, "batch36": batch}
    arms.update({f"sham{i}": sham_library(lib, rng) for i in range(SHAMS)})
    compiled = {k: compile_library(v) for k,v in arms.items()}
    rows = []
    for t in w["tasks"]:
        result = {}
        for k, (candidates, attempts) in compiled.items():
            s,e,inspected = infer(candidates,t["examples"])
            exact = s == t["truth"] and e is not None and transport_check(e)
            result[k] = {"exact": int(exact), "inspected": inspected,
                         "candidate_ops": opcount(e) if e is not None else None,
                         "candidate_signature": s}
        rows.append({"truth": t["truth"], "all_motifs_seen": t["all_motifs_seen"], "arms": result})
    q = quotient_certificate(w["tasks"][0]["truth"])
    assert verify_quotient(q)
    return {"id": w["id"], "library": lib, "early_library": early, "batch_library": batch,
            "sham_libraries": {k:v for k,v in arms.items() if k.startswith("sham")},
            "memory_state_entries": len(mem.state), "evictions": mem.evictions,
            "compile_attempts": {k: v[1] for k,v in compiled.items()},
            "rows": rows, "quotient": q}


def train_records(w):
    counts = Counter(p for e in w["train"] for p in motifs(e))
    lib = ranked(counts)
    for i,t in enumerate(w["tasks"]):
        proposal = canonical({"expr": t["expr"]})
        assert verify_proposal(t, proposal) is not None
        yield {"schema": SCHEMA, "split": "train", "root": w["id"], "task": i,
               "prompt": task_prompt(t, lib), "completion": {"expr": t["expr"]},
               "verification": {"exact_truth_table": True, "transport": True,
                                "truth_table": t["truth"]},
               "support_may_be_ambiguous": True}


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    dev = [world("dev", i) for i in range(DEV)]
    train = [world("train", i) for i in range(TRAIN)]
    results = [evaluate(w) for w in dev]
    pilot_rows = []
    summary = Counter()
    novel_motif = Counter()
    n_novel = 0
    for w in results:
        counts = Counter()
        for r in w["rows"]:
            for k,v in r["arms"].items():
                counts[k] += v["exact"]
                summary[k] += v["exact"]
                if not r["all_motifs_seen"]:
                    novel_motif[k] += v["exact"]
            n_novel += not r["all_motifs_seen"]
        pilot_rows.append({"unit_id": w["id"],
            "paired_effect": str(Fraction(counts["memory36"]-counts["fixed"], TASKS)),
            "sham_effects": [str(Fraction(counts[f"sham{i}"]-counts["fixed"], TASKS)) for i in range(SHAMS)]})
    preflight = {"schema_version":1,"experiment_id":SCHEMA,
        "independent_unit":"synthetic world with separate library training stream",
        "alpha":"1/20","scientific_min_effect":"1/20","target_effect":"1/10",
        "measurement_resolution":"0","sham_quantile":"19/20","sham_confidence":"19/20",
        "planned_comparisons":1,"confirm_units_planned":128,
        "pilot_from_development_only":True,"heldout_sealed":False,
        "units_independent":False,"pilot":pilot_rows}
    records = [r for w in train for r in train_records(w)]
    report = {"schema":SCHEMA,"evidence":"finite synthetic development",
              "n_worlds":DEV,"n_tasks":DEV*TASKS,"cap":CAP,"summary":dict(summary),
              "novel_motif_tasks":n_novel,"novel_motif_success":dict(novel_motif),
              "quotient_classes":[w["quotient"]["n_classes"] for w in results],
              "train_records":len(records),"source_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
              "world_hashes":{"train":digest(train),"dev":digest(dev)},"results":results}
    for path,obj in (("receipt.json",report),("preflight_input.json",preflight)):
        (out/path).write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
    (out/"train_verified.jsonl").write_text("".join(canonical(r)+"\n" for r in records))
    print(canonical({k:v for k,v in report.items() if k not in ("results","quotient_classes","world_hashes","source_sha256")}))
    print(canonical({"quotient_min":min(report["quotient_classes"]),
                     "quotient_max":max(report["quotient_classes"]),
                     "quotient_mean":sum(report["quotient_classes"])/DEV}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
