"""Finite structural-prior selection with exact sampling-risk gates."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import numpy as np

# In the repository both scripts live in scripts/. Locally, use sibling pilot.
try:
    import game_comp10 as g
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'game_comp10'))
    import game_comp10 as g

B, N, A = 6, 64, 4
ALPHA = Fraction(1, 40)
FAMILIES = ('linear', 'affine', 'quadratic', 'opaque', 'sparse2', 'sparse8')
POLICIES = ('naive16', 'risk16', 'risk1')
REPS = 16


def supports(degree):
    return [x for x in range(N) if x.bit_count() <= degree]


def submasks(x):
    s = x
    while True:
        yield s
        if s == 0:
            break
        s = (s - 1) & x


def fit(oracle, degree):
    """Vector-valued Boolean Möbius interpolation, one cell per query."""
    out = []
    for a in range(A):
        values = {x: oracle.query(a, x) for x in supports(degree)}
        coeff = {}
        for x, v in values.items():
            for s in submasks(x):
                if s != x:
                    v ^= coeff[s]
            coeff[x] = v
        row = []
        for x in range(N):
            v = 0
            for s in submasks(x):
                v ^= coeff.get(s, 0)
            row.append(v)
        assert all(row[x] == v for x, v in values.items())
        out.append(row)
    return np.array(out)


def miss(u, m, k):
    assert 0 <= k <= u and m >= 1
    return Fraction(math.comb(u-m, k), math.comb(u, k)) if m <= u and k <= u-m else Fraction(0)


def validation_size(u, m, alpha=ALPHA):
    return next(k for k in range(u+1) if miss(u, m, k) <= alpha)


def world(rank, seed, family):
    t, o, _ = g.world(rank, seed, family == 'opaque')
    rng = random.Random(seed + 20000)
    if family == 'affine':
        for a in range(A):
            t[a] ^= rng.randrange(1, N)
    elif family == 'quadratic':
        # Compose one action with a reversible nonlinear shear on raw bits.
        i, j, k = rng.sample(range(B), 3)
        permutation = [x ^ ((1 << i) if (x >> j & 1) and (x >> k & 1) else 0) for x in range(N)]
        a = rng.randrange(A)
        t[a] = t[a, permutation]
    elif family.startswith('sparse'):
        # Swap distinct outputs, preserving bijectivity and all degree<=2 fitting points.
        a = rng.randrange(A)
        high = [x for x in range(N) if x.bit_count() > 2]
        for _ in range(int(family[6:]) // 2):
            x, y = rng.sample(high, 2)
            high.remove(x); high.remove(y)
            t[a, x], t[a, y] = t[a, y], t[a, x]
    assert all(len(set(row)) == N for row in t)
    return t, o, g.refine(t, o)


def run(t, policy, seed):
    oracle = g.Oracle(t)
    rng = random.Random(seed)
    stages = []
    for degree in (1, 2):
        pred = fit(oracle, degree)
        known = oracle.k >= 0
        mismatches = int((known & (oracle.k != pred)).sum())
        unknown = [tuple(map(int, cell)) for cell in np.argwhere(~known)]
        u = len(unknown)
        m = {'naive16': 16, 'risk16': 16, 'risk1': 1}[policy]
        k = min(16, u) if policy == 'naive16' else validation_size(u, m)
        s = dict(degree=degree, fit_end=len(oracle.trace), unknown=u, planned=k,
                 known_mismatches=mismatches, validation=[], passed=False,
                 candidate_sha256=g.digest(pred.tolist()))
        stages.append(s)
        if mismatches:
            continue
        # Candidate and planned sample size are fixed before drawing validation cells.
        for a, x in rng.sample(unknown, k):
            y = oracle.query(a, x)
            s['validation'].append([a, x, y])
            if y != pred[a, x]:
                break
        else:
            s['passed'] = True
            return pred, dict(selected=degree, queries=len(oracle.trace), stages=stages, trace=oracle.trace)
    for a, x in np.argwhere(oracle.k < 0):
        oracle.query(int(a), int(x))
    return oracle.k.copy(), dict(selected='full', queries=len(oracle.trace), stages=stages, trace=oracle.trace)


def assess(pred, t, o, truth):
    p = g.refine(pred, o)
    same = p[:, None] == p[None, :]; gold = truth[:, None] == truth[None, :]
    errors = int((pred != t).sum())
    return dict(table_errors=errors, quotient_correct=bool(np.array_equal(same, gold)),
                false_merge_pairs=int((same & ~gold).sum())//2,
                false_split_pairs=int((~same & gold).sum())//2,
                predicted_classes=len(set(p)), true_classes=len(set(truth)))


def campaign():
    roots = []
    for rank in (2, 3, 5):
        for j in range(4):
            seed = 71100 + rank*10 + j
            for family in FAMILIES:
                t, o, truth = world(rank, seed, family)
                # Exact promise controls are assessed independently of risk gates.
                certs = {}
                for degree in (1, 2):
                    oracle = g.Oracle(t); pred = fit(oracle, degree)
                    certs[str(degree)] = dict(queries=len(oracle.trace), **assess(pred, t, o, truth))
                if family in ('linear', 'affine'):
                    assert certs['1']['table_errors'] == 0
                if family == 'quadratic':
                    assert certs['1']['table_errors'] >= 16 and certs['2']['table_errors'] == 0
                if family.startswith('sparse'):
                    assert certs['1']['table_errors'] == certs['2']['table_errors'] == int(family[6:])
                runs = []
                for rep in range(REPS):
                    for policy in POLICIES:
                        pred, record = run(t, policy, seed*100+rep)
                        runs.append(dict(rep=rep, policy=policy, **record, **assess(pred,t,o,truth)))
                roots.append(dict(rank=rank,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=truth.tolist(),certs=certs,runs=runs))
    return dict(roots=roots,reps=REPS,alpha=str(ALPHA),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),base_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest())


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(campaign(),separators=(',',':'))+'\n')


if __name__=='__main__':main()
