"""CV-02: group-aware development planning; no inferential authorization."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations
import hashlib
import json
import numpy as np
from .evaluation_cv import validate, levels, audit_manifest, FACTORS

ACTIONS = ('ADD_FRESH_ROOTS', 'ADD_FIT_SEEDS', 'RESAMPLE_SPLITS')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def weights(keys, mode='root'):
    keys = validate(keys)
    if mode == 'row':
        return [F(1, len(keys)) for _ in keys]
    if mode == 'root':
        outer = {r for r,s,f in keys}
        mid = defaultdict(set)
        for r,s,f in keys: mid[r].add(s)
        inner = Counter((r,s) for r,s,f in keys)
        return [F(1,len(outer)*len(mid[r])*inner[r,s]) for r,s,f in keys]
    if mode == 'split':
        outer = {s for r,s,f in keys}
        mid = defaultdict(set)
        for r,s,f in keys: mid[s].add(f)
        inner = Counter((s,f) for r,s,f in keys)
        return [F(1,len(outer)*len(mid[s])*inner[s,f]) for r,s,f in keys]
    raise ValueError('unknown estimand')


def coefficients(keys, train, mode='root'):
    """Exact multipliers, with normalized training-incidence random effect."""
    keys = validate(keys); sums = [defaultdict(F) for _ in range(6)]
    for k,w in zip(keys,weights(keys,mode)):
        for bucket,lev in zip(sums,levels(k)): bucket[lev] += w
        for r in train[k[1]]: sums[5][r] += w/len(train[k[1]])
    return [sum((x*x for x in b.values()),F(0)) for b in sums]


def redundancy(split_losses, fraction):
    """D.13–16: equal eligible-pair covariance / mean marginal variance."""
    if not 0 < fraction < 1: raise ValueError('invalid test fraction')
    cov = var = 0.; n = 0
    for a,b in combinations(split_losses,2):
        common = sorted(a.keys() & b.keys())
        if len(common)<2: continue
        x,y = np.asarray([a[i] for i in common],float),np.asarray([b[i] for i in common],float)
        if not np.isfinite([x,y]).all(): raise ValueError('nonfinite loss')
        x -= x.mean(); y -= y.mean()
        cov += float(x@y)/(len(x)-1); var += float(x@x+y@y)/(2*(len(x)-1)); n += 1
    rho = cov/var if var>0 else None
    return {'eligible_pairs':n,'rho':rho,'omega':None if rho is None else fraction*rho}


def gain_ratio(delta):
    """D.10 local approximation from independent outer panels x matched splits."""
    d = np.asarray(delta,float)
    if d.ndim!=2 or min(d.shape)<2 or not np.isfinite(d).all(): raise ValueError('need independent panels and >=2 splits')
    first = float(d[:,0].var(ddof=1)); cv = float(d.mean(axis=1).var(ddof=1))
    return None if cv==0 else first/cv


def crossing(variance_curve, target, test_size):
    """Discrete variance-equivalent crossing on declared outer test sizes."""
    if target<0 or test_size<=0: raise ValueError('invalid variance target')
    for m,v in sorted(variance_curve.items()):
        if m>=test_size and v<=target: return F(m,test_size)
    return None


def grouped_splits(strata, count, seed, fraction=F(1,5)):
    if count<1 or not 0<fraction<1: raise ValueError('invalid split plan')
    rng=np.random.default_rng(seed); groups=defaultdict(list)
    for r,st in sorted(strata.items()): groups[st].append(r)
    out={}
    for s in range(count):
        test=set()
        for roots in groups.values():
            n=round(len(roots)*fraction)
            if not 0<n<len(roots): raise ValueError('stratum too small')
            test.update(str(x) for x in rng.choice(roots,n,replace=False))
        out[str(s)]={'train':sorted(set(strata)-test),'test':sorted(test)}
    return out


def moment_design(keys, train):
    """Pair differences for five crossed factors plus train-overlap covariance.
    Common train-root shocks enter a fit as their mean. Pairs are dependent.
    """
    keys=validate(keys); a,b=np.triu_indices(len(keys),1)
    lv=[levels(k) for k in keys]
    features=np.array([[float(lv[i][j]!=lv[h][j]) for j in range(5)] for i,h in zip(a,b)])
    t=[set(train[k[1]]) for k in keys]
    overlap=np.array([(1/len(t[i])+1/len(t[h]))/2-len(t[i]&t[h])/(len(t[i])*len(t[h])) for i,h in zip(a,b)])
    return np.column_stack([features,overlap]),a,b


class Planner:
    """Small nonnegative least-squares solver; active sets cached, planning only."""
    def __init__(self, keys, train, candidates, mode='root'):
        self.keys=validate(keys); self.mode=mode
        x,self.a,self.b=moment_design(self.keys,train); self.x=x
        self.rank=int(np.linalg.matrix_rank(x)); self.condition=float(np.linalg.cond(x))
        self.base=np.asarray(coefficients(self.keys,train,mode),float)
        self.costs={}; self.diffs={}; self.active=[]
        if self.rank==6:
            for mask in range(1,64):
                cols=[j for j in range(6) if mask&(1<<j)]
                sub=x[:,cols]; self.active.append((cols,np.linalg.pinv(sub)))
        for action,(k,t,cost) in sorted(candidates.items()):
            if action not in ACTIONS or not set(self.keys)<set(validate(k)) or not np.isfinite(cost) or cost<=0: raise ValueError('invalid candidate')
            self.costs[action]=float(cost)
            self.diffs[action]=(self.base-np.asarray(coefficients(k,t,mode),float))/cost

    def fit(self,y):
        if self.rank<6: return None
        y=np.asarray(y,float)
        if y.shape!=(len(self.keys),) or not np.isfinite(y).all(): raise ValueError('invalid effects')
        z=(y[self.a]-y[self.b])**2/2; best=float(z@z); result=np.zeros(6)
        for cols,pinv in self.active:
            v=pinv@z
            if min(v)<-1e-9: continue
            trial=np.zeros(6); trial[cols]=np.maximum(v,0)
            d=z-self.x@trial; error=float(d@d)
            if error<best: best=error; result=trial
        return result

    def ranking(self,v):
        return sorted(((a,float(d@v)) for a,d in self.diffs.items()),key=lambda x:(-x[1],x[0]))

    def decide(self,y,floor=0.):
        y=np.asarray(y,float)
        if y.shape!=(len(self.keys),) or not np.isfinite(y).all(): raise ValueError('invalid effects')
        mean=float(np.asarray(weights(self.keys,self.mode),float)@y)
        if mean<=floor: return {'decision':'REDESIGN_INTERVENTION','mean':mean}
        v=self.fit(y)
        if v is None or not v.any(): return {'decision':'PILOT_ONLY','mean':mean,'reason':'variance_unidentified'}
        ranked=self.ranking(v)
        return {'decision':ranked[0][0] if ranked and ranked[0][1]>0 else 'PILOT_ONLY',
                'mean':mean,'ranked':ranked,'components':v.tolist(),'rank':self.rank,
                'condition':self.condition,'evidence':'EXPLORATORY_ALLOCATION_ONLY'}


def audit_extension(base, train, keys, candidate_train, action, dev, confirm):
    audit_manifest(base,train,dev,confirm); audit_manifest(keys,candidate_train,dev,confirm)
    if not set(base)<set(keys) or any(set(candidate_train[s])!=set(v) for s,v in train.items()): raise ValueError('pilot custody changed')
    roots={r for r,s,f in base}; splits=set(train); fits={(s,f) for r,s,f in base}
    added=set(keys)-set(base)
    if action=='ADD_FRESH_ROOTS':
        ok=all(r not in roots and (s,f) in fits for r,s,f in added)
        ok=ok and all(r not in set().union(*map(set,train.values())) for r,s,f in added)
    elif action=='ADD_FIT_SEEDS': ok=all(r in roots and s in splits and (s,f) not in fits for r,s,f in added)
    elif action=='RESAMPLE_SPLITS': ok=all(r in roots and s not in splits for r,s,f in added)
    else: ok=False
    if not ok: raise ValueError('candidate does not match action')


def preflight_advice(result, spec=None):
    """Separate evidence decision from next compute action; never upgrade gate."""
    reasons=set(result['reasons']); decision=result['decision']
    if decision=='READY_FOR_CONFIRMATION': action=decision
    elif reasons & {'development_pilot_unverified','heldout_unsealed','independence_unverified'}: action='PILOT_ONLY'
    elif reasons & {'target_below_mechanistic_variation_floor','pilot_effect_not_above_mechanistic_variation_floor','zero_variance_pilot_power_uninformative'}: action='REDESIGN_INTERVENTION'
    elif reasons & {'sham_quantile_uncalibrated','too_few_pilot_worlds','confirmation_underpowered'}: action='ADD_FRESH_ROOTS'
    else: action='PILOT_ONLY'
    out={'allocation_decision':action,'development_allocation':None}
    if spec is None or action in ('PILOT_ONLY','REDESIGN_INTERVENTION','READY_FOR_CONFIRMATION'): return out
    try:
        if spec.get('development_only') is not True or spec.get('provenance_verified') is not True or not spec.get('cost_unit'): raise ValueError('missing provenance or cost unit')
        dev,confirm=spec['development_roots'],spec['confirmation_roots']; train=spec['train_by_split']
        if digest({k:sorted(v) for k,v in train.items()})!=spec['training_manifest_sha256']: raise ValueError('training manifest mismatch')
        rows=spec['rows']; keys=validate(tuple(row['key']) for row in rows)
        audit_manifest(keys,train,dev,confirm); candidates={}
        for name,p in spec['candidates'].items():
            k=validate(tuple(x) for x in p['keys']); t=p['train_by_split']
            if digest({s:sorted(v) for s,v in t.items()})!=p['training_manifest_sha256']: raise ValueError('candidate manifest mismatch')
            audit_extension(keys,train,k,t,name,dev,confirm); candidates[name]=(k,t,p['cost'])
        if not candidates: raise ValueError('no candidate plans')
        out['development_allocation']=Planner(keys,train,candidates).decide([row['effect'] for row in rows],result['mechanistic_variation_floor'])
    except (ValueError,KeyError,TypeError,ArithmeticError) as e:
        out['development_allocation']={'decision':'PILOT_ONLY','reason':str(e)}
    return out
