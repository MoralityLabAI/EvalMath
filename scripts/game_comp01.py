"""GAME-COMP-01: finite persistent-world oracle. Python 3.10+, stdlib only."""
import hashlib
import json
from collections import deque
from pathlib import Path


def registers(b, m, parity=False):
    assert 1 <= b <= m
    n = 1 << b
    rows = []
    for s in range(n):
        flips = [s ^ (1 << i) if i < b else s for i in range(m)]
        reads = [(s.bit_count() & 1) if parity else ((s >> i) & 1)
                 for i in range(m)]
        rows.append(tuple(flips + [n if r else n + 1 for r in reads]))
    rows.extend([(-1,) * (2 * m)] * 2)
    return rows, {n}


def counter(b):
    n = 1 << b
    return [(s + 1,) for s in range(n - 1)] + [(-1,)], {n - 1}


def quotient(rows, goals):
    """Coarsest deterministic, partial, action-labelled goal congruence."""
    p = [int(i in goals) for i in range(len(rows))]
    while True:
        ids = {}
        q = [ids.setdefault((p[i], tuple(-1 if t == -1 else p[t] for t in row)),
                            len(ids)) for i, row in enumerate(rows)]
        if q == p:
            return p
        p = q


def distinguishes(rows, goals, u, v):
    """Independent product-graph oracle for inequivalence."""
    seen = {(u, v)}
    todo = deque(seen)
    while todo:
        a, b = todo.popleft()
        if (a in goals) != (b in goals):
            return True
        for x, y in zip(rows[a], rows[b]):
            if (x == -1) != (y == -1):
                return True
            if x != -1 and (x, y) not in seen:
                seen.add((x, y))
                todo.append((x, y))
    return False


def solve(rows, goals, start=0):
    """BFS certificate: shortest action list, or closed reachable set."""
    prev = {start: None}
    todo = deque([start])
    while todo:
        s = todo.popleft()
        if s in goals:
            path = []
            while prev[s] is not None:
                s, a = prev[s]
                path.append(a)
            return {'path': path[::-1]}
        for a, t in enumerate(rows[s]):
            if t != -1 and t not in prev:
                prev[t] = (s, a)
                todo.append(t)
    return {'closed': sorted(prev)}


def verify(rows, goals, start, cert):
    if set(cert) == {'path'}:
        s = start
        for a in cert['path']:
            if not isinstance(a, int) or not 0 <= a < len(rows[s]):
                return False
            s = rows[s][a]
            if s == -1:
                return False
        return s in goals
    if set(cert) == {'closed'}:
        c = set(cert['closed'])
        return (start in c and not c & goals and
                all(0 <= s < len(rows) and all(t == -1 or t in c for t in rows[s])
                    for s in c))
    return False


def campaign():
    out, pair_checks, cert_checks = [], 0, 0
    for family in ('indexed', 'parity', 'counter'):
        for b in range(1, 9 if family == 'counter' else 11):
            rows, goals = (counter(b) if family == 'counter' else
                           registers(b, 12, family == 'parity'))
            p = quotient(rows, goals)
            k = len(set(p))
            expected = (1 << b) if family == 'counter' else (4 if family == 'parity' else (1 << b) + 2)
            assert k == expected
            qr = [None] * k
            qg = {p[s] for s in goals}
            for s, row in enumerate(rows):
                image = tuple(-1 if t == -1 else p[t] for t in row)
                assert qr[p[s]] in (None, image)
                assert (s in goals) == (p[s] in qg)
                qr[p[s]] = image
            for s in range(len(rows)):
                cert = solve(rows, goals, s)
                qc = solve(qr, qg, p[s])
                assert verify(rows, goals, s, cert) and verify(qr, qg, p[s], qc)
                assert ('path' in cert) == ('path' in qc)
                if 'path' in cert:
                    assert len(cert['path']) == len(qc['path'])
                    assert verify(rows, goals, s, qc)
                cert_checks += 1
            if b <= 4:
                for s in range(len(rows)):
                    for t in range(s + 1, len(rows)):
                        assert distinguishes(rows, goals, s, t) == (p[s] != p[t])
                        pair_checks += 1
            c = solve(rows, goals)
            out.append(dict(family=family, bits=b, states=len(rows), classes=k,
                            start_distance=len(c['path'])))
    assert not verify(*registers(2, 12), 0, {'closed': [0]})
    assert not verify(*registers(2, 12), 0, {'path': [12]})
    return dict(cells=out, pair_checks=pair_checks, certificate_pairs=cert_checks,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(campaign(), indent=2))
