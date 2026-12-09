"""EBM-01: exact finite cue-binding oracle (no neural inference)."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
from math import factorial
import hashlib
import json
from pathlib import Path


def worlds(k):
    """A: object -> cue; B: cue -> location; query fixed object 0."""
    if not 1 <= k <= 5:
        raise ValueError("enumeration supports 1 <= k <= 5")
    p = tuple(permutations(range(k)))
    for a in p:
        for b in p:
            yield a, b


def audit(k):
    """Optimal deterministic accuracy given the complete observation fibre."""
    fibres = {name: defaultdict(Counter) for name in
              ("none", "a_only", "b_only", "both", "query_cue_and_b")}
    total = 0
    for a, b in worlds(k):
        y = b[a[0]]
        for name, obs in (("none", ()), ("a_only", a), ("b_only", b),
                          ("both", (a, b)), ("query_cue_and_b", (a[0], b))):
            fibres[name][obs][y] += 1
        total += 1
    return total, {name: Fraction(sum(max(c.values()) for c in f.values()), total)
                   for name, f in fibres.items()}


def receipt():
    rows = []
    for k in range(1, 6):
        total, result = audit(k)
        expected = {name: Fraction(1, k) for name in ("none", "a_only", "b_only")}
        expected.update(both=Fraction(1), query_cue_and_b=Fraction(1))
        assert total == factorial(k) ** 2
        assert result == expected
        rows.append({"k": k, "worlds": total, "ceilings": {n: str(v) for n, v in result.items()}})
    return {"schema": "ebm-01/v1", "evidence": "finite verified example",
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "rows": rows, "neural_results": None}


if __name__ == "__main__":
    print(json.dumps(receipt(), indent=2, sort_keys=True))
