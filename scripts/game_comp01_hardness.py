"""Small explicit SAT and NCL fixtures for GAME-COMP-01; no hardness claim from counts."""
import hashlib
import json
from pathlib import Path
from game_comp01 import quotient, solve, verify


def sat_world(n, clauses):
    assert n >= 1 and all(1 <= abs(lit) <= n for c in clauses for lit in c)
    rows, goals = [], set()
    # Heap indexing, depth d represents an assignment of the first d variables.
    for s in range((1 << (n + 1)) - 1):
        d = (s + 1).bit_length() - 1
        if d < n:
            rows.append((2 * s + 1, 2 * s + 2))
        else:
            rows.append((-1, -1))
            assignment = s + 1 - (1 << n)
            if all(any(bool((assignment >> (n - abs(lit))) & 1) == (lit > 0)
                       for lit in c) for c in clauses):
                goals.add(s)
    return rows, goals


def ncl_world(vertices, edges, initial, target_edge):
    """Each edge (u,v,w) points toward v iff its bit is 1. Min inflow 2."""
    assert vertices >= 2 and 0 <= target_edge < len(edges)
    assert all(0 <= u < vertices and 0 <= v < vertices and u != v and w in (1, 2)
               for u, v, w in edges)
    legal = []
    for s in range(1 << len(edges)):
        inflow = [0] * vertices
        for i, (u, v, w) in enumerate(edges):
            inflow[v if (s >> i) & 1 else u] += w
        if min(inflow) >= 2:
            legal.append(s)
    ids = {s: i for i, s in enumerate(legal)}
    assert initial in ids
    rows = [tuple(ids.get(s ^ (1 << i), -1) for i in range(len(edges))) for s in legal]
    goals = {ids[s] for s in legal if (s ^ initial) & (1 << target_edge)}
    return rows, goals, ids[initial]


def campaign():
    fixtures = []
    for name, clauses, expected in [('sat', [(1, 2), (-1, 3), (-2, -3)], True),
                                    ('unsat', [(1,), (-1,)], False)]:
        rows, goals = sat_world(3, clauses)
        fixtures.append((name, rows, goals, 0, expected))
    for name, edges, initial, expected in [
        ('or_parallel', [(0, 1, 2)] * 3, 1, True),
        ('and_locked', [(0, 1, 2), (0, 1, 1), (0, 1, 1)], 1, False)]:
        rows, goals, start = ncl_world(2, edges, initial, 0)
        fixtures.append((name, rows, goals, start, expected))
    out = []
    for name, rows, goals, start, expected in fixtures:
        cert = solve(rows, goals, start)
        assert verify(rows, goals, start, cert)
        assert ('path' in cert) == expected
        p = quotient(rows, goals)
        qr = [None] * len(set(p))
        for s, row in enumerate(rows):
            image = tuple(-1 if t == -1 else p[t] for t in row)
            assert qr[p[s]] in (None, image)
            qr[p[s]] = image
        qg = {p[s] for s in goals}
        qc = solve(qr, qg, p[start])
        assert verify(qr, qg, p[start], qc)
        assert ('path' in qc) == expected
        if expected:
            assert len(qc['path']) == len(cert['path'])
            assert verify(rows, goals, start, qc)
        out.append(dict(name=name, states=len(rows), classes=len(set(p)), certificate=cert,
                        solvable=expected))
    return dict(fixtures=out, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(campaign(), indent=2))
