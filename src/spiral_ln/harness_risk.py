"""HG-HARNESS-05: finite Bayesian acquisition under common-mode tool errors."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product

ARMS = ('stop', 'naive', 'aware', 'aware_no_cert', 'certificate')
WORLDS = tuple(product((0, 1), repeat=2))  # truth, persistent flip
COSTS = (1, 1, 1, 2, 4)  # three shared-source probes, diverse probe, certificate


@dataclass(frozen=True)
class Case:
    prior: Q
    common: Q
    noise: Q
    risk: Q
    traffic: int
    cap: int


def likelihood(case, world, j, z, independent=False):
    x, f = world
    if j == 4:
        return Q(z == x)
    if j == 3:
        return Q(3, 4) if z == x else Q(1, 4)
    if independent:
        e = case.common + case.noise - 2*case.common*case.noise
        return 1-e if z == x else e
    return 1-case.noise if z == (x ^ f) else case.noise


def prior_mass(case, w):
    x, f = w
    return (case.prior if x else 1-case.prior)*(case.common if f else 1-case.common)


def planner(case, arm):
    if arm not in ARMS:
        raise ValueError('unknown arm')
    if not all(isinstance(v, Q) and 0 <= v <= 1 for v in (case.prior, case.common, case.noise, case.risk)) or case.risk >= Q(1,2) or type(case.cap) is not int or case.cap < 0 or type(case.traffic) is not int or case.traffic < 0:
        raise ValueError('invalid case')
    allowed = {'stop': (), 'certificate': (4,), 'aware_no_cert': (0,1,2,3)}.get(arm, tuple(range(5)))

    @lru_cache(None)
    def masses(h):
        v = [prior_mass(case,w) for w in WORLDS]
        for j,z in h:
            v = [a*likelihood(case,w,j,z,arm=='naive') for a,w in zip(v,WORLDS)]
        return tuple(v)

    @lru_cache(None)
    def decide(h):
        v = masses(h); total = sum(v)
        if not total:
            return Q(case.traffic), ('fallback', -1)
        b = case.cap - sum(COSTS[j] for j,_ in h)
        one = sum(a for a,w in zip(v,WORLDS) if w[0])
        guess = int(2*one > total)
        error = min(one,total-one)/total
        if arm != 'stop' and (arm != 'certificate' or any(j==4 for j,_ in h)) and error <= case.risk and case.traffic:
            return Q(0), ('compile',guess)
        best, action = Q(case.traffic), ('fallback',-1)
        used = {j for j,_ in h}
        for j in allowed:
            if j in used or COSTS[j] > b:
                continue
            value = Q(COSTS[j])
            for z in (0,1):
                child = tuple(sorted(h+((j,z),)))
                mass = sum(masses(child))
                if mass:
                    value += mass/total*decide(child)[0]
            if value < best:
                best, action = value, ('probe',j)
        return best,action
    return decide


def replay(case, arm, decide):
    # Independent forward enumeration: true latent-world path weights, not the
    # planner posterior or its Bellman value. Aggregate actual terminal risks.
    leaves = defaultdict(lambda: [Q(0),Q(0)])
    acquisition = Q(0)
    peak = 0
    for w in WORLDS:
        initial = prior_mass(case,w)
        if not initial:
            continue
        def visit(h, mass, spent):
            nonlocal acquisition, peak
            if not mass: return
            assert spent <= case.cap
            peak = max(peak,spent)
            op,j = decide(h)[1]
            if op == 'probe':
                assert j not in {k for k,_ in h}
                acquisition += mass*COSTS[j]
                for z in (0,1):
                    visit(tuple(sorted(h+((j,z),))),mass*likelihood(case,w,j,z),spent+COSTS[j])
            else:
                key = (h,op,j)
                leaves[key][0] += mass
                leaves[key][1] += mass*(op=='compile' and j!=w[0])
        visit((),initial,0)
    assert sum(v[0] for v in leaves.values()) == 1
    compiled = sum((v[0] for k,v in leaves.items() if k[1]=='compile'),Q(0))
    wrong = sum((v[1] for v in leaves.values()),Q(0))
    residual = (1-compiled)*case.traffic
    worst = max((v[1]/v[0] for k,v in leaves.items() if k[1]=='compile'),default=Q(0))
    return {'total':acquisition+residual,'acquisition':acquisition,'residual':residual,
            'compile_mass':compiled,'false_auth':wrong,'conditional_error':wrong/compiled if compiled else Q(0),
            'worst_leaf_error':worst,'violating_mass':sum((v[0] for k,v in leaves.items() if k[1]=='compile' and v[1]/v[0]>case.risk),Q(0)),
            'peak':peak,'first':decide(())[1],'nominal_total':decide(())[0]}


def solve(case):
    return {a: replay(case,a,planner(case,a)) for a in ARMS}


def cases(split):
    if split not in ('dev','audit'): raise ValueError('unknown split')
    for cap,load,q,e,p,r in product((0,3,4,6) if split=='audit' else (2,5),
            (2,8,16) if split=='audit' else (4,12), (Q(0),Q(1,10),Q(1,5)),
            (Q(0),Q(1,10)), (Q(1,2),Q(3,4)), (Q(1,20),Q(1,10))):
        yield f'{split}/{cap}/{load}/{q}/{e}/{p}/{r}', Case(p,q,e,r,load,cap)


def census(split):
    return [(n,c,solve(c)) for n,c in cases(split)]


def summarize(rows):
    return {a: {'total':str(sum(r[a]['total'] for _,_,r in rows)),
                'acquisition':str(sum(r[a]['acquisition'] for _,_,r in rows)),
                'residual':str(sum(r[a]['residual'] for _,_,r in rows)),
                'false_auth_mass_sum':str(sum(r[a]['false_auth'] for _,_,r in rows)),
                'compile_mass_sum':str(sum(r[a]['compile_mass'] for _,_,r in rows)),
                'risk_violations':sum(r[a]['worst_leaf_error']>c.risk for _,c,r in rows),
                'worse_than_stop':sum(r[a]['total']>r['stop']['total'] for _,c,r in rows),
                'max_leaf_error':str(max(r[a]['worst_leaf_error'] for _,_,r in rows))} for a in ARMS}


def plan_input(rows):
    return {'schema_version':1,'experiment_id':'HG-HARNESS-05','independent_unit':'finite parameter cell (shared noise model)',
            'alpha':'1/20','scientific_min_effect':'1/20','target_effect':'1/5','measurement_resolution':'0',
            'sham_quantile':'19/20','sham_confidence':'19/20','planned_comparisons':4,'confirm_units_planned':288,
            'pilot_from_development_only':True,'heldout_sealed':False,'units_independent':False,
            'pilot':[{'unit_id':n,'paired_effect':str((r['stop']['total']-r['aware']['total'])/c.traffic),'sham_effects':['0']} for n,c,r in rows]}
