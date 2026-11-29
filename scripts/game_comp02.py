"""GAME-COMP-02: horizon quotients, two-stage readout and planning. Stdlib only."""
import argparse
import hashlib
import json
import random
from collections import deque
from pathlib import Path


def parity(x):
    return x.bit_count() & 1


def pull(v, matrix):
    out = 0
    for i, row in enumerate(matrix):
        if v >> i & 1:
            out ^= row
    return out


def apply(matrix, x):
    return sum(parity(row & x) << i for i, row in enumerate(matrix))


def add_basis(basis, v):
    for p in sorted(basis, reverse=True):
        if v >> p & 1:
            v ^= basis[p]
    if not v:
        return False
    basis[v.bit_length() - 1] = v
    return True


def horizon_bases(world):
    """Each independent row retains an executable observation word."""
    basis, witnesses = {}, []
    for i, row in enumerate(world['observe']):
        if add_basis(basis, row):
            witnesses.append((row, i, ()))
    yield list(witnesses)
    while True:
        before = len(witnesses)
        for row, i, word in list(witnesses):
            for a, matrix in enumerate(world['actions']):
                v = pull(row, matrix)
                if add_basis(basis, v):
                    witnesses.append((v, i, (a,) + word))
        if len(witnesses) == before:
            break
        yield list(witnesses)


def observation(world, x, i, word):
    for a in word:
        x = apply(world['actions'][a], x)
    return parity(world['observe'][i] & x)


def linear_world(b, family, seed):
    rng = random.Random(seed)
    p = list(range(b))
    rng.shuffle(p)
    active = p[:b-2] if family == 'subspace' else p
    matrix = [1 << i for i in range(b)]
    for i, j in zip(active, active[1:] + active[:1]):
        matrix[i] = 1 << j
    observe = [sum(1 << i for i in active)] if family == 'parity' else [1 << active[0]]
    matrices = [matrix]
    if family == 'branch':
        other = [1 << i for i in range(b)]
        other[active[0]] ^= 1 << active[b//2]
        matrices.append(other)
    return {'bits': b, 'actions': matrices, 'observe': observe}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'))


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def readout_cases(split):
    sizes = (4, 5, 6) if split == 'dev' else (7, 8, 9)
    for b in sizes:
        for family in ('delay', 'parity', 'subspace', 'branch'):
            world = linear_world(b, family, 70200 + b)
            levels = list(horizon_bases(world))
            root = digest(world)
            for h, basis in enumerate(levels):
                for x in range(1 << b):
                    case = digest([root, h, x])
                    # Case identifier stays in harness, never in either model prompt.
                    public = {'id': case, 'root': root, 'world': world, 'horizon': h,
                              'state': x, 'queries': [{'observe': i, 'word': list(w)}
                                                     for _, i, w in basis]}
                    gold = {'id': case, 'rank': len(basis), 'answers': [parity(row & x) for row, _, _ in basis]}
                    yield public, gold


def encode_exact(public):
    world = public['world']
    return ''.join(str(observation(world, public['state'], q['observe'], q['word']))
                   for q in public['queries'])


def encode_coordinate(public, budget):
    return ''.join(str(public['state'] >> i & 1) for i in range(budget))


def decode_coordinate(public, code, query):
    row = public['world']['observe'][query['observe']]
    for a in reversed(query['word']):
        row = pull(row, public['world']['actions'][a])
    # Under uniform hidden coordinates, zero is a Bayes-optimal guess.
    return parity(row & sum(int(v) << i for i, v in enumerate(code)))


def score_readout(gold, answers):
    if not isinstance(answers, list) or len(answers) != len(gold['answers']):
        return 0, len(gold['answers'])
    return sum(type(a) is int and a == b for a, b in zip(answers, gold['answers'])), len(answers)


def stage_a(public, budget):
    """Only the bit string may be carried into a fresh stage B context."""
    return {'world': public['world'], 'horizon': public['horizon'], 'state': public['state'],
            'query_menu': public['queries'], 'budget_bits': budget,
            'instruction': 'Return exactly budget_bits binary digits. A later independent query from the menu must be answered from those digits.'}


def stage_b(public, budget, code, query_index):
    if type(code) is not str or len(code) != budget or set(code) - {'0', '1'}:
        raise ValueError('invalid memory code')
    return {'world': public['world'], 'horizon': public['horizon'], 'query_menu': public['queries'],
            'budget_bits': budget, 'code': code, 'query_index': query_index,
            'instruction': 'Return one integer bit, the observation after the specified actions. No state or prior conversation is available.'}


def sat_cases(n):
    # Cycle of XOR constraints: flip one parity to make the cycle inconsistent.
    for feasible in (True, False):
        clauses = []
        for i in range(1, n + 1):
            j = i % n + 1
            clauses.extend([[-i, j], [i, -j]] if feasible or i != n else [[i, j], [-i, -j]])
        yield {'kind': 'sat', 'bits': n, 'clauses': clauses}


def ncl_cases(n):
    # Weighted ring, then ring plus a chord. Target is deliberately far from slack.
    edges = [[i, (i+1) % n, 2] for i in range(n)]
    yield {'kind': 'ncl', 'vertices': n, 'edges': edges, 'initial': (1 << n)-1, 'target': 0}
    yield {'kind': 'ncl', 'vertices': n, 'edges': edges + [[0, n-1, 2]],
           'initial': (1 << (n+1))-1, 'target': 0}


def ncl_legal(w, s):
    inflow = [0]*w['vertices']
    for i, (u, v, weight) in enumerate(w['edges']):
        inflow[v if s >> i & 1 else u] += weight
    return min(inflow) >= 2


def ncl_neighbors(w, s):
    for a in range(len(w['edges'])):
        t = s ^ (1 << a)
        if ncl_legal(w, t):
            yield a, t


def sat_ok(w, x):
    return all(any(bool(x >> (abs(l)-1) & 1) == (l > 0) for l in c) for c in w['clauses'])


def planning_oracle(w):
    if w['kind'] == 'sat':
        return next(({'assignment': x} for x in range(1 << w['bits']) if sat_ok(w, x)),
                    {'unsat': True})
    start = w['initial']
    todo, paths = deque([start]), {start: []}
    while todo:
        s = todo.popleft()
        if (s ^ start) >> w['target'] & 1:
            return {'path': paths[s]}
        for a, t in ncl_neighbors(w, s):
            if t not in paths:
                paths[t] = paths[s] + [a]
                todo.append(t)
    return {'closed': sorted(paths)}


def verify_plan(w, cert):
    if type(cert) is not dict:
        return False
    if w['kind'] == 'sat':
        if set(cert) == {'assignment'}:
            x = cert['assignment']
            return type(x) is int and 0 <= x < 1 << w['bits'] and sat_ok(w, x)
        # Evaluator recomputes exhaustive truth; model's bare UNSAT is a decision, not a proof.
        return cert == {'unsat': True} and not any(sat_ok(w, x) for x in range(1 << w['bits']))
    start = w['initial']
    if set(cert) == {'path'} and type(cert['path']) is list:
        s = start
        for a in cert['path']:
            if type(a) is not int or not 0 <= a < len(w['edges']):
                return False
            s ^= 1 << a
            if not ncl_legal(w, s):
                return False
        return bool((s ^ start) >> w['target'] & 1)
    if set(cert) == {'closed'} and type(cert['closed']) is list:
        items = cert['closed']
        if any(type(s) is not int or not 0 <= s < 1 << len(w['edges']) for s in items):
            return False
        states = set(items)
        return start in states and all(ncl_legal(w, s) and not ((s ^ start) >> w['target'] & 1)
                                       and all(t in states for _, t in ncl_neighbors(w, s)) for s in states)
    return False


def planning_cases(split):
    for n in ((4, 5, 6) if split == 'dev' else (7, 8, 9)):
        for w in (*sat_cases(n), *ncl_cases(n)):
            root = digest(w)
            yield {'id': root, 'world': w}, {'id': root, 'certificate': planning_oracle(w)}


def audit():
    results, root_sets = {}, []
    for split in ('dev', 'confirm'):
        roots, signatures, ranks, count, bits, coordinate_ok = set(), {}, {}, 0, 0, 0
        for public, gold in readout_cases(split):
            roots.add(public['root'])
            assert encode_exact(public) == ''.join(map(str, gold['answers']))
            a = stage_a(public, gold['rank'])
            code = encode_exact(public)
            for i, q in enumerate(public['queries']):
                d = stage_b(public, len(code), code, i)
                assert 'state' not in d and 'id' not in d and 'root' not in d
                assert code[d['query_index']] == str(gold['answers'][i])
            key = (public['root'], public['horizon'])
            signatures.setdefault(key, set()).add(code)
            ranks[key] = gold['rank']
            c = encode_coordinate(public, gold['rank'])
            ok, total = score_readout(gold, [decode_coordinate(public, c, q) for q in public['queries']])
            coordinate_ok += ok
            bits += total
            count += 1
        for key, values in signatures.items():
            assert len(values) == 1 << ranks[key]
        # Independent literal word expansion on every root for short horizons.
        for b in ((4,5,6) if split == 'dev' else (7,8,9)):
            for f in ('delay','parity','subspace','branch'):
                w = linear_world(b, f, 70200+b)
                levels = list(horizon_bases(w))
                rows = set(w['observe'])
                for h in range(b+1):
                    truth = {tuple(parity(v & x) for v in sorted(rows)) for x in range(1 << b)}
                    assert len(truth) == 1 << len(levels[min(h,len(levels)-1)])
                    rows |= {pull(v,m) for v in rows for m in w['actions']}
        plans = []
        for p, g in planning_cases(split):
            roots.add(p['id'])
            assert verify_plan(p['world'], g['certificate'])
            assert not verify_plan(p['world'], {'path': [True]})
            cert = g['certificate']
            plans.append({'kind': p['world']['kind'], 'certificate_type': next(iter(cert)),
                          'path_length': len(cert['path']) if 'path' in cert else None})
        root_sets.append(roots)
        results[split] = {'roots': len(roots), 'readout_cases': count, 'basis_queries': bits,
                          'coordinate_correct': coordinate_ok, 'horizon_cells': len(ranks), 'planning': plans}
    assert root_sets[0].isdisjoint(root_sets[1])
    return results


def export(out):
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for split in ('dev', 'confirm'):
        for name, gen in [('readout', readout_cases), ('planning', planning_cases)]:
            paths = [out / f'{split}_{name}_{kind}.jsonl' for kind in ('public','gold')]
            with paths[0].open('w') as p, paths[1].open('w') as g:
                for pub, gold in gen(split):
                    p.write(canonical(pub)+'\n')
                    g.write(canonical(gold)+'\n')
            for path in paths:
                hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    receipt = {'audit': audit(), 'exports': hashes,
               'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.out) if args.out else audit(), indent=2))
