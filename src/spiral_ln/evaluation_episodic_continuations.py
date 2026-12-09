"""EBM-02: finite continuation signatures for cue-bound memory."""
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from math import factorial, prod
from pathlib import Path
import hashlib
import json


def signature(a, b, writes=False):
    """All object queries; optionally each single-cue write to a fresh sentinel."""
    k = len(a)
    now = tuple(b[c] for c in a)
    if not writes:
        return now
    sentinel = -1  # fixed reserved value outside the location alphabet
    return now + tuple(sentinel if c == target else b[c]
                       for target in range(k) for c in a)


def orbit_count(b):
    return factorial(len(b)) // prod(factorial(v) for v in Counter(b).values())


def audit(k, m):
    if not 1 <= k <= 5 or not 1 <= m <= 3:
        raise ValueError("finite audit supports k=1..5, m=1..3")
    perms = tuple(permutations(range(k)))
    joint_now, joint_write = set(), set()
    maps = 0
    for b in product(range(m), repeat=k):
        current = Counter(signature(a, b) for a in perms)
        after = {signature(a, b, True) for a in perms}
        assert len(current) == orbit_count(b)
        assert set(current.values()) == {len(perms) // len(current)}
        assert len(after) == len(perms)
        joint_now.update(current)
        joint_write.update(after)
        maps += 1
    assert len(joint_now) == m ** k
    assert len(joint_write) == factorial(k) * m ** k
    return {"k": k, "m": m, "maps": maps, "worlds": maps * len(perms),
            "joint_current_states": len(joint_now),
            "joint_write_states": len(joint_write),
            "bijective_b_single_cue_full_recall": str(Fraction(1, factorial(k - 1)))}


def receipt():
    rows = [audit(k, m) for k in range(1, 6) for m in range(1, 4)]
    return {"schema": "ebm-02/v1", "evidence": "finite verified example",
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "rows": rows, "neural_results": None}


if __name__ == "__main__":
    print(json.dumps(receipt(), sort_keys=True, indent=2))
