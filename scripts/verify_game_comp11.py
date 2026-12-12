"""Independent standard-library audit of GAME-COMP-11 discovery traces."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path

N, A = 64, 4
PAIRS = tuple(itertools.combinations(range(N), 2))
ALPHA = Fraction(1, 40)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def interp(known, degree):
    # Independently compute each ANF coefficient as XOR over its subcube.
    supports = [s for s in range(N) if s.bit_count() <= degree]
    result = []
    for a in range(A):
        coeff = {}
        for s in supports:
            v = 0
            for x in range(N):
                if x & s == x:
                    v ^= known[a, x]
            coeff[s] = v
        row = []
        for x in range(N):
            v = 0
            for s in supports:
                if s & x == s:
                    v ^= coeff[s]
            row.append(v)
        result.append(row)
    return result


def inequivalent(t, o):
    # Product-graph fixed point, independent of partition labels.
    d = {(x, y) for x, y in PAIRS if o[x] != o[y]}
    while True:
        new = d | {(x, y) for x, y in PAIRS if any(tuple(sorted((t[a][x], t[a][y]))) in d for a in range(A))}
        if new == d:
            return d
        d = new


def miss(u, m, k):
    if m > u or k > u - m:
        return Fraction(0)
    return Fraction(math.comb(u-m, k), math.comb(u, k))


def check(path):
    receipt = json.loads(path.read_text())
    counts = Counter()
    for root in receipt['roots']:
        t, o, gold = root['table'], root['obs'], root['gold']
        truth = inequivalent(t, o)
        assert truth == {(x, y) for x, y in PAIRS if gold[x] != gold[y]}
        assert all(sorted(row) == list(range(N)) for row in t)
        cache = {}
        def assess(pred):
            key = digest(pred)
            if key not in cache:
                d = inequivalent(pred, o)
                # Number of quotient classes is number of first representatives.
                classes = sum(all((y, x) in d for y in range(x)) for x in range(N))
                cache[key] = dict(table_errors=sum(x != y for a,b in zip(t,pred) for x,y in zip(a,b)), quotient_correct=d == truth,
                                  false_merge_pairs=len(truth-d), false_split_pairs=len(d-truth), predicted_classes=classes, true_classes=len(set(gold)))
            return cache[key]
        for degree in (1,2):
            known = {(a,x):t[a][x] for a in range(A) for x in range(N) if x.bit_count() <= degree}
            c = root['certs'][str(degree)]
            assert c['queries'] == len(known)
            assert all(c[k] == v for k,v in assess(interp(known,degree)).items())
            counts['promise_fits'] += 1
        for r in root['runs']:
            trace = r['trace']; known = {}; pos = 0; accepted = False; pred = None
            def reveal(stop):
                nonlocal pos
                for a,x,y in trace[pos:stop]:
                    assert (a,x) not in known and 0 <= a < A and 0 <= x < N and t[a][x] == y
                    known[a,x] = y
                    counts['oracle_cells'] += 1
                pos = stop
            for i,s in enumerate(r['stages']):
                degree=s['degree']; assert degree==i+1
                old=set(known); reveal(s['fit_end'])
                assert set(known)-old == {(a,x) for a in range(A) for x in range(N) if x.bit_count() <= degree}-old
                pred=interp(known,degree); assert digest(pred)==s['candidate_sha256']
                bad=sum(pred[a][x]!=y for (a,x),y in known.items());u=A*N-len(known)
                assert bad==s['known_mismatches'] and u==s['unknown']
                k=s['planned']; m=1 if r['policy']=='risk1' else 16
                if r['policy']=='naive16': assert k==min(16,u)
                else:
                    assert miss(u,m,k)<=ALPHA and (k==0 or miss(u,m,k-1)>ALPHA)
                    counts['risk_gates']+=1
                val=s['validation']; assert trace[pos:pos+len(val)]==val
                if bad: assert not val and not s['passed']
                else:
                    assert len(val)<=k and all(pred[a][x]==y for a,x,y in val[:-1])
                    if s['passed']: assert len(val)==k and all(pred[a][x]==y for a,x,y in val)
                    else: assert val and pred[val[-1][0]][val[-1][1]]!=val[-1][2]
                reveal(pos+len(val));counts['stages']+=1
                if s['passed']:
                    assert r['selected']==degree and i==len(r['stages'])-1
                    accepted=True;break
            if not accepted:
                assert r['selected']=='full';reveal(len(trace));assert len(known)==A*N
                pred=[[known[a,x] for x in range(N)] for a in range(A)]
            assert pos==len(trace)==r['queries']
            assert all(r[k]==v for k,v in assess(pred).items())
            counts['episodes']+=1
        counts['roots']+=1
    return dict(counts, receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);a=p.parse_args();print(json.dumps(check(a.receipt),indent=2))
