"""HG-HARNESS-07: finite sequential risk ledger with version-bound certificates."""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product

ARMS = ('stop', 'per_use', 'domain_union', 'joint', 'certificate', 'stale')
MODELS = (
    ((Q(1,20), Q(0)), (Q(1,50), Q(1,100))),
    ((Q(1,5), Q(0)), (Q(1,20), Q(1,50))),
    ((Q(0), Q(1,20)), (Q(1,20), Q(1,100))),
)
# A version change is a declared revocation. No return to an older version.
SCHEDULES = (('a0',)*6, ('a0','b0')*3, ('a0',)*3+('a1',)*3,
             ('a0','b0','a1','b0','a1','b1'))


def bound(models, mask, raw, uses, arm):
    n = mask.bit_count()
    if arm == 'per_use':
        return max(raw*(q+p-q*p)+(uses-raw)*p for q,p in models)
    if arm == 'domain_union':
        return max(n*q+uses*p for q,p in models)
    return max(1-(1-q)**n*(1-p)**uses for q,p in models)


def solve(schedule, models, eps, cap, cert_cost, arm):
    """Known schedule; minimize callback + certificate cost, subject to risk cap."""
    if (arm not in ARMS or not models or not isinstance(eps,Q) or not 0 <= eps <= 1
        or type(cap) is not int or cap < 0 or type(cert_cost) is not int or cert_cost <= 0
        or any(not isinstance(v,Q) or not 0 <= v <= 1 for m in models for v in m)):
        raise ValueError('invalid finite model')
    keys = tuple(dict.fromkeys(schedule))
    seen = {}
    for k in schedule:
        if len(k)!=2 or k[0] not in 'ab' or k[1] not in '0123456789':
            raise ValueError('invalid generation key')
        if int(k[1]) < seen.get(k[0], -1):
            raise ValueError('generation rollback')
        seen[k[0]] = int(k[1])
    bits = {k:1<<i for i,k in enumerate(keys)}
    domains = {k:sum(bits[j] for j in keys if j[0]==k[0]) for k in keys}

    @lru_cache(None)
    def dp(i,b,certs,exposed,raw,uses):
        if i == len(schedule): return (0, ())
        k = schedule[i]; bit = bits[k]
        # Old certificates remain in the ledger, but only exact generations are valid.
        valid = bool(certs & (domains[k] if arm=='stale' else bit))
        tail = dp(i+1,b,certs,exposed,raw,uses)
        best = (1+tail[0], ('fallback',)+tail[1])
        options = []
        if arm!='stop' and (valid or arm!='certificate'):
            options.append(('use', 0, certs, exposed if valid else exposed|bit, raw+int(not valid)))
        if arm!='stop' and not valid and b>=cert_cost:
            options.append(('certify',cert_cost,certs|bit,exposed,raw))
        for action,c,newcert,newexp,newraw in options:
            if bound(models,newexp,newraw,uses+1,arm)>eps: continue
            v,actions=dp(i+1,b-c,newcert,newexp,newraw,uses+1)
            if c+v < best[0]: best=(c+v,(action,)+actions)
        return best

    cost, trace=dp(0,cap,0,0,0,0)
    # Replay the selected plan using true generation checks, even for stale arm.
    certs=set(); raw_keys=set(); raw_uses=uses=spent=0
    actual=[]; stale_uses=0
    for key,a in zip(schedule,trace):
        if a=='fallback': continue
        if a=='certify': certs.add(key); spent+=cert_cost
        if key not in certs:
            raw_keys.add(key); raw_uses+=1
            stale_uses+=int(any(k[0]==key[0] for k in certs))
        uses+=1
        actual.append((key,key not in certs))
    assert spent<=cap and cost==spent+trace.count('fallback')
    # Separate direct enumeration of persistent worlds. Conditional on each,
    # integrate independent per-use failures via sequential survival updates.
    risks=[]
    for q,p in models:
        survive=Q(0)
        for flags in product((0,1),repeat=len(keys)):
            world=dict(zip(keys,flags)); mass=Q(1)
            for f in flags: mass*=q if f else 1-q
            for key,unverified in actual:
                mass*=0 if unverified and world[key] else 1-p
            survive+=mass
        risks.append(1-survive)
    assert max(risks)==bound(models,sum(bits[k] for k in raw_keys),raw_uses,uses,'joint')
    return dict(cost=cost,trace=trace,spent=spent,compiled=uses,raw_uses=raw_uses,
                raw_keys=len(raw_keys),stale_uses=stale_uses,risks=tuple(risks),worst=max(risks))


def census(split):
    if split not in ('dev','audit'): raise ValueError(split)
    for s,m,c,e,k in product(range(4),range(3),(0,2,4) if split=='audit' else (1,3),
                            (Q(1,20),Q(1,10),Q(1,5)) if split=='audit' else (Q(0),Q(2,25)),(2,3)):
        schedule=SCHEDULES[s] if split=='audit' else SCHEDULES[s][:-1]
        yield f'{split}/{s}/{m}/{c}/{e}/{k}',e,{a:solve(schedule,MODELS[m],e,c,k,a) for a in ARMS}


def summarize(rows):
    return {a:dict(cost=sum(r[a]['cost'] for _,_,r in rows),compiled=sum(r[a]['compiled'] for _,_,r in rows),
                   spent=sum(r[a]['spent'] for _,_,r in rows),violating_cells=sum(r[a]['worst']>e for _,e,r in rows),
                   stale_uses=sum(r[a]['stale_uses'] for _,_,r in rows)) for a in ARMS}
