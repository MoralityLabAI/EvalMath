"""HG-HARNESS-04: exact capped acquisition with independent probe erasures."""
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product

ARMS = ('stop', 'passive', 'information', 'myopic', 'bellman')


@dataclass(frozen=True)
class Case:
    # Latent worlds 0..7; a probe returns parity of world & mask, or erasure.
    weights: tuple
    edges: tuple  # (parity mask, projected callback count)
    probes: tuple  # (parity mask, positive integer cost, success probability)
    cap: int


def bit(world, mask):
    return (world & mask).bit_count() % 2


def solve(case):
    if (len(case.weights) != 8 or any(type(w) is not int or w <= 0 for w in case.weights)
        or type(case.cap) is not int or case.cap < 0
        or any(type(m) is not int or not 1 <= m <= 7 or type(v) is not int or v < 0 for m,v in case.edges)
        or any(type(m) is not int or not 1 <= m <= 7 or type(c) is not int or c <= 0
               or not isinstance(p,Q) or not 0 <= p <= 1 for m,c,p in case.probes)):
        raise ValueError('invalid finite case')
    start = (255, (1 << len(case.probes))-1, case.cap)

    @lru_cache(None)
    def mass(s):
        return sum(w for i,w in enumerate(case.weights) if s >> i & 1)

    @lru_cache(None)
    def split(s, m):
        one = sum(1 << i for i in range(8) if s >> i & 1 and bit(i,m))
        return s ^ one, one

    @lru_cache(None)
    def residual(s):
        return sum(v for m,v in case.edges if all(split(s,m)))

    @lru_cache(None)
    def eligible(s, u, b):
        return tuple(j for j,(m,c,p) in enumerate(case.probes)
                     if u >> j & 1 and c <= b and p > 0 and all(split(s,m))) if residual(s) else ()

    @lru_cache(None)
    def outcomes(s,j):
        m,c,p = case.probes[j]
        return tuple((t,q) for t,q in [(s,1-p),*((t,p*Q(mass(t),mass(s))) for t in split(s,m) if t)] if q)

    @lru_cache(None)
    def value(s,u,b):
        # Terminal execution is always allowed; on ties conserve budget.
        best, action = Q(residual(s)), -1
        for j in eligible(s,u,b):
            cost = case.probes[j][1]
            v = cost + sum(p*value(t,u^(1<<j),b-cost)[0] for t,p in outcomes(s,j))
            if v < best:
                best, action = v,j
        return best,action

    @lru_cache(None)
    def choices(arm,s,u,b):
        js = eligible(s,u,b)
        if arm == 'stop' or not js: return (-1,)
        if arm == 'passive': return js
        if arm == 'bellman': return (value(s,u,b)[1],)
        def score(j):
            m,c,p = case.probes[j]
            if arm == 'information':
                a,d = split(s,m)
                return p*Q(mass(a)*mass(d),mass(s)**2*c)
            return Q(residual(s))-c-sum(q*residual(t) for t,q in outcomes(s,j))
        j = max(js,key=lambda k:(score(k),-k))
        return (-1,) if arm == 'myopic' and score(j) <= 0 else (j,)

    @lru_cache(None)
    def replay(arm,s,u,b):
        # Expected acquisition, expected terminal callbacks, maximum path spend.
        # Evaluate the selected policy separately from the optimization value.
        actions = choices(arm,s,u,b)
        paid, rem, peak = Q(0),Q(0),0
        for j in actions:
            if j < 0:
                rem += Q(residual(s),len(actions)); continue
            c = case.probes[j][1]
            for t,p in outcomes(s,j):
                a,r,k = replay(arm,t,u^(1<<j),b-c)
                paid += p*(c+a)/len(actions)
                rem += p*r/len(actions)
                peak = max(peak,c+k)
        assert peak <= b
        return paid,rem,peak

    report = {}
    for arm in ARMS:
        a,r,k = replay(arm,*start)
        report[arm] = {'acquisition':a,'residual':r,'total':a+r,'peak':k,'first':choices(arm,*start)}
    assert report['bellman']['total'] == value(*start)[0]
    return report


def cases(split):
    if split not in ('dev','audit'): raise ValueError('unknown split')
    profiles = (((3,1),), ((1,1),(2,1),(3,1)), ((1,1),(2,4),(3,1)), ((3,4),(4,1)))
    for profile,cap,load,regime,prior in product(range(4), (0,2,4,6) if split=='audit' else (1,3),
          (1,3,8) if split=='audit' else (2,5), range(3), range(2)):
        probs = ((Q(1),)*4,(Q(1,2),)*4,(Q(1),Q(1,2),Q(3,4),Q(1)))[regime]
        probes = tuple((m,c,p) for (m,c),p in zip(((1,1),(2,1),(3,3),(4,1)),probs))
        weights = (1,)*8 if prior==0 else (1,1,2,2,3,3,4,4)
        edges = tuple((m,v*load) for m,v in profiles[profile])
        yield f'{split}/{profile}/{cap}/{load}/{regime}/{prior}',Case(weights,edges,probes,cap)


def census(split):
    return [(name,solve(case)) for name,case in cases(split)]


def plan_input(rows):
    return {'schema_version':1,'experiment_id':'HG-HARNESS-04','independent_unit':'finite parameter cell (shared templates)',
            'alpha':'1/20','scientific_min_effect':'1/20','target_effect':'1/5','measurement_resolution':'0',
            'sham_quantile':'19/20','sham_confidence':'19/20','planned_comparisons':4,'confirm_units_planned':288,
            'pilot_from_development_only':True,'heldout_sealed':False,'units_independent':False,
            'pilot':[{'unit_id':name,'paired_effect':str((r['stop']['total']-r['bellman']['total'])/r['stop']['total']),
                      'sham_effects':['0']} for name,r in rows]}


def summarize(rows):
    return {arm:{'total':str(sum(r[arm]['total'] for _,r in rows)),
                 'acquisition':str(sum(r[arm]['acquisition'] for _,r in rows)),
                 'residual':str(sum(r[arm]['residual'] for _,r in rows)),
                 'worse_than_stop':sum(r[arm]['total']>r['stop']['total'] for _,r in rows),
                 'strictly_worse_than_optimal':sum(r[arm]['total']>r['bellman']['total'] for _,r in rows),
                 'starts_with_stop':sum(r[arm]['first']==(-1,) for _,r in rows)} for arm in ARMS}
