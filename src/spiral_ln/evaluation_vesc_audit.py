"""VESC-06/08B: exact costed belief control with common-mode and local faults."""
from functools import lru_cache
from fractions import Fraction as F
from itertools import product
import hashlib
import json
from pathlib import Path


# Costs and losses share unit decision utility. No terminal reward feedback.
# Parameter order: local hazard, local reset cost, global replacement cost,
# signal cost, symmetric signal error. Both reset actions are perfect here.
def solve(n, g, l, params, signal=True, global_repair=True):
    p, c, a, d, e = params

    def key(v):
        return (v[0] + v[1], v[1])

    @lru_cache(None)
    def choose(t, g, l):
        if not t:
            return (F(0), F(0), 'end')
        options = []
        for r, s in product(range(2), range(2) if global_repair else (0,)):
            gg, ll = (0 if s else g), (0 if r else l)
            future = dp(t - 1, gg, ll + (1 - ll) * p)
            options.append((1 - (1 - gg) * (1 - ll) + future[0],
                            r*c + s*a + future[1], ('local' if r else '') +
                            ('+source' if s else '') or 'act'))
        return min(options, key=key)

    @lru_cache(None)
    def dp(t, g, l):
        best = choose(t, g, l)
        if not t or not signal:
            return best
        w = g*(1-e) + (1-g)*e
        branches = []
        if w:
            branches.append((w, choose(t, g*(1-e)/w, l)))
        if w < 1:
            branches.append((1-w, choose(t, g*e/(1-w), l)))
        v = (sum(w*b[0] for w,b in branches), d + sum(w*b[1] for w,b in branches), 'diagnose')
        return min((best, v), key=key)

    return dp(n, g, l)


def oracle(n, g, l, params, signal=True, global_repair=True):
    """Independent four-state mass recursion, directly splitting signal branches."""
    p, c, a, d, e = params
    states = tuple(product(range(2), repeat=2))
    prior = tuple((g if x else 1-g)*(l if y else 1-l) for x,y in states)

    def key(v):
        return (v[0] + v[1], v[1])

    @lru_cache(None)
    def after(t, w):
        m = sum(w)
        if not t or not m:
            return F(0), F(0)
        options = []
        for r, s in product(range(2), range(2) if global_repair else (0,)):
            nxt = [F(0)]*4
            loss = F(0)
            for (x,y), mass in zip(states, w):
                xx, yy = (0 if s else x), (0 if r else y)
                loss += mass*bool(xx or yy)
                if yy:
                    nxt[2*xx+1] += mass
                else:
                    nxt[2*xx] += mass*(1-p)
                    nxt[2*xx+1] += mass*p
            u, cost = before(t-1, tuple(nxt))
            options.append((loss+u, (r*c+s*a)*m+cost))
        return min(options, key=key)

    @lru_cache(None)
    def before(t, w):
        best = after(t, w)
        if not t or not signal or not sum(w):
            return best
        parts = [after(t, tuple(mass*((1-e) if obs == x else e)
                                 for (x,y), mass in zip(states,w))) for obs in (0,1)]
        diag = (sum(v[0] for v in parts), d*sum(w)+sum(v[1] for v in parts))
        return min((best, diag), key=key)

    return before(n, prior)


def static_audit(g, weight, replace, diagnostic):
    """One optional perfect test, one replacement, no further action."""
    blind = min(g*weight, replace)
    audited = diagnostic + g*min(weight, replace)
    return blind, min(blind, audited)


def receipt():
    checks = 0
    for n, g, l, e, allow_signal, allow_source in product(
            range(1, 4), (F(0), F(1, 4), F(1, 2)), (F(0), F(1, 3)),
            (F(0), F(1, 5), F(1, 2)), (False, True), (False, True)):
        params = (F(1, 5), F(1, 4), F(1, 2), F(1, 10), e)
        x = solve(n, g, l, params, allow_signal, allow_source)
        y = oracle(n, g, l, params, allow_signal, allow_source)
        assert x[:2] == y
        checks += 1
        if not allow_source:
            assert x[0] >= n*g
            checks += 1
    params = (F(1, 5), F(1, 4), F(1, 2), F(1, 20), F(1, 10))
    panel = []
    for n in (1, 2, 4, 8):
        rows = {}
        for name, sig, src in [('local_only', False, False), ('blind_source', False, True),
                               ('adaptive_signal', True, True)]:
            loss, spend, first = solve(n, F(1, 5), F(0), params, sig, src)
            rows[name] = dict(loss=str(loss), spend=str(spend), total=str(loss+spend), first=first)
        assert F(rows['adaptive_signal']['total']) <= F(rows['blind_source']['total']) <= F(rows['local_only']['total'])
        checks += 1
        panel.append(dict(horizon=n, **rows))
    assert static_audit(F(1,5), F(4), F(1,2), F(1,20)) == (F(1,2), F(3,20))
    checks += 1
    return dict(evidence='synthetic exact finite belief-control model; utility costs, no agent experiment',
                checks=checks, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), panels=panel)


if __name__ == '__main__':
    print(json.dumps(receipt(), indent=2, sort_keys=True))
