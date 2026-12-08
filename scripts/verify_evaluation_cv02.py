"""CPU synthetic calibration, procedural stochastic probes and receipt."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'): os.environ[var]='1'
import hashlib,json,time,resource,signal,sys
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from spiral_ln.evaluation_cv import levels, audit_manifest
from spiral_ln.evaluation_cv02 import (ACTIONS, Planner, weights, coefficients, redundancy,
    gain_ratio, crossing, grouped_splits, audit_extension, digest)

ROOT=Path(__file__).resolve().parents[1]
SEED=20261207


def schedules():
    strata={f'r{i}':i%2 for i in range(30)}
    split=grouped_splits(strata,10,SEED)
    # Restrict added split test sets to roots observed in the pilot.
    train={s:x['train'] for s,x in split.items() if int(s)<5}
    base=tuple((r,s,str(f)) for s in train for r in split[s]['test'] for f in range(2))
    observed={r for r,s,f in base}; extra=[f'fresh{i}' for i in range(6)]
    later={s:[r for r in x['test'] if r in observed] for s,x in split.items() if int(s)>=5}
    later={s:r for s,r in later.items() if r}; later_train={**train,**{s:split[s]['train'] for s in later}}
    fresh=base+tuple((r,s,str(f)) for s in train for r in extra for f in range(2))
    seeds=base+tuple((r,s,str(f)) for s in train for r in split[s]['test'] for f in (2,3))
    resplit=base+tuple((r,s,str(f)) for s,rs in later.items() for r in rs for f in range(2))
    # Common illustrative cost units: 20 per paired fit, 1 per paired score, 4 per new root.
    cand={'ADD_FRESH_ROOTS':(fresh,train,len(fresh)-len(base)+4*len(extra)),
          'ADD_FIT_SEEDS':(seeds,train,len(seeds)-len(base)+20*10),
          'RESAMPLE_SPLITS':(resplit,later_train,len(resplit)-len(base)+20*2*len(later))}
    for a,(k,t,c) in cand.items(): audit_extension(base,train,k,t,a,set(strata)|set(extra),['sealed'])
    return base,train,cand


def draw(keys,train,v,rng):
    effects=[{} for _ in range(6)]; y=[]
    for k in keys:
        total=0.
        for j,l in enumerate(levels(k)):
            if l not in effects[j]: effects[j][l]=rng.normal()*np.sqrt(v[j])
            total+=effects[j][l]
        for r in train[k[1]]:
            if r not in effects[5]: effects[5][r]=rng.normal()*np.sqrt(v[5])
        y.append(total+sum(effects[5][r] for r in train[k[1]])/len(train[k[1]]))
    return np.array(y)


def allocation_trials():
    base,train,cand=schedules(); rng=np.random.default_rng(SEED); out=[]
    planners={m:Planner(base,train,cand,m) for m in ('row','root','split')}
    for j,name in enumerate(('root','split','fit','root_split','residual','train_overlap')):
        v=np.ones(6); v[5]=24; v[j]=16 if j!=5 else 384
        metrics={}
        for mode,p in planners.items():
            truth=dict(p.ranking(v)); best=max(truth.values()); wins=0; regret=0.; rejects=[0,0,0]; picks={a:0 for a in ACTIONS}; n=100
            w=np.array(weights(base,mode),float); prior=float(p.base@v)
            for _ in range(n):
                y=draw(base,train,v,rng); estimated=p.fit(y)
                action=p.ranking(estimated)[0][0]; picks[action]+=1; actual=truth[action]
                wins+=abs(best-actual)<1e-12; regret+=best-actual
                mean=float(w@y); fitted=float(p.base@estimated)
                marginal=float(sum(v[:5])+v[5]/24)*float(w@w)
                for i,var in enumerate((marginal,fitted,prior)):
                    rejects[i]+=abs(mean)>1.95996398454*np.sqrt(var)
            metrics[mode]={'best':max(truth,key=truth.get),'wins':wins,'trials':n,'picks':picks,
                'mean_regret':round(regret/n,8),'fixed_regrets':{a:round(best-g,8) for a,g in truth.items()},
                'null_rejections_naive_fitted_oracle':rejects,'rank':p.rank,'condition':round(p.condition,4)}
        out.append({'regime':name,'metrics':metrics})
    return {'candidate_costs':{a:p[2] for a,p in cand.items()},'rows':len(base),'regimes':out}


def population(n,rng):
    # Four views per root; same parity label, independent noisy measurements.
    bits=rng.integers(0,2,(n,3)); y=(bits.sum(axis=1)%2)*2-1
    signal=y[:,None]+rng.normal(0,1.5,(n,4)); sham=rng.normal(0,1.8,(n,4))
    nuisance=rng.normal(size=(n,4,4)); ones=np.ones((n,4,1))
    return [np.concatenate([q[:,:,None],nuisance,ones],axis=2) for q in (signal,sham)],y


def _fit(x,y,rng):
    x=x.reshape(-1,6); y=np.repeat(y,4); w=rng.normal(0,.45,6)
    for _ in range(8):
        i=rng.choice(len(y),24,replace=False); z=np.clip(y[i]*(x[i]@w),-40,40)
        w+=.20*((x[i].T@(y[i]/(1+np.exp(z))))/len(i)-.03*w)
    return w


def fit(x,y,rng):
    def expired(*_): raise TimeoutError('25-second fit limit')
    previous=signal.signal(signal.SIGALRM,expired); signal.setitimer(signal.ITIMER_REAL,25)
    try: return _fit(x,y,rng)
    finally:
        signal.setitimer(signal.ITIMER_REAL,0); signal.signal(signal.SIGALRM,previous)


def losses(x,y,w): return ((x@w>=0)!=(y[:,None]>0)).mean(axis=1)


def probe_trials():
    rng=np.random.default_rng(SEED+1); n=60; deltas=[]; fixed=[]; outer=[]; red=[]; scores=[]; raw=[]; maxarm=0.; fit_count=0
    sizes=[12,24,48,96,192,384,768]; n_panels=60
    for panel in range(n_panels):
        xs,y=population(n,rng); bx,by=population(4096,rng); ox,oy=population(768,rng)
        ids={f'r{i}':i%2 for i in range(n)}; idx=lambda rs:np.array([int(r[1:]) for r in rs])
        splits=grouped_splits(ids,20,int(rng.integers(2**31))); train={s:z['train'] for s,z in splits.items()}
        keys=tuple((r,s,str(f)) for s,z in splits.items() for r in z['test'] for f in range(2)); audit_manifest(keys,train,ids,['sealed'])
        all_loss=[]; arm_delta=[]; fixed_delta=[]; score=[]; rows={}
        for s,z in splits.items():
            tr,te=idx(z['train']),idx(z['test']); ds=[]; fold=[]
            for f in range(2):
                seed=int(rng.integers(2**31)); t=time.process_time()
                wa,wb=[fit(x[tr],y[tr],np.random.default_rng(seed)) for x in xs]
                maxarm=max(maxarm,time.process_time()-t); fit_count+=2
                p=losses(xs[1][te],y[te],wb)-losses(xs[0][te],y[te],wa)
                risk=(losses(bx[1],by,wb)-losses(bx[0],by,wa)).mean()
                ds.append(float(p.mean()-risk)); fold.append(p); score.append(float(p.mean()))
                if s=='0' and f==0:
                    ol=losses(ox[1],oy,wb)-losses(ox[0],oy,wa); outer.append([float(ol[:m].mean()-risk) for m in sizes])
                if s=='0': fixed_delta.append(ds[-1])
                for r,l in zip(z['test'],p): rows[r,s,str(f)]=float(l)
            arm_delta.append(ds[0]); all_loss.append(dict(zip(z['test'],fold[0])))
        deltas.append(arm_delta); fixed.append(fixed_delta); scores.append(score)
        red.append([redundancy(all_loss[:k],.2)['omega'] for k in (5,10,20)])
        raw.append({'panel':panel,'train_hash':digest(train),'delta':arm_delta,'fixed_delta':fixed_delta,'redundancy':red[-1]})
    d=np.array(deltas); curve=dict(zip(sizes,np.var(outer,axis=0,ddof=1).tolist())); out=[]
    for k in (5,10,20):
        variance=float(d[:,:k].mean(axis=1).var(ddof=1)); ix=(5,10,20).index(k)
        omega=[r[ix] for r in red if r[ix] is not None]
        boot=np.random.default_rng(SEED+k).integers(n_panels,size=(500,n_panels)); ratios=[]
        for ids in boot:
            g=gain_ratio(d[ids,:k]);
            if g is not None: ratios.append(g)
        cross=crossing(curve,variance,12)
        out.append({'splits':k,'variance_ratio':round(gain_ratio(d[:,:k]),4),'ratio_bootstrap_95pct':[round(float(x),4) for x in np.quantile(ratios,[.025,.975])],
                    'discrete_crossing':None if cross is None else str(cross),'mean_redundancy':round(float(np.mean(omega)),5),'eligible_panels':len(omega),'delta_variance':round(variance,8)})
    fixed=np.array(fixed); return {'panels':n_panels,'fits':fit_count,'groups_per_panel':n,'views_per_group':4,'independent_benchmark_roots_per_panel':4096,
        'mean_paired_accuracy_gain':round(float(np.mean(scores)),5),'gain_two_fixed_fit_seeds':round(float(fixed[:,0].var(ddof=1)/fixed.mean(axis=1).var(ddof=1)),4),
        'outer_variance_curve':{str(k):round(v,8) for k,v in curve.items()},'results':out,'panels_receipts':raw},maxarm


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_AS,(6*1024**3,6*1024**3)); start=time.process_time()
    a=allocation_trials(); p,maxarm=probe_trials()
    raw=p.pop('panels_receipts')
    canonical=[{k:([None if x is None else round(x,10) for x in v] if isinstance(v,list) else v) for k,v in row.items()} for row in raw]
    p['panel_receipts_sha256']=digest(canonical)
    if '--raw' in sys.argv: Path(sys.argv[sys.argv.index('--raw')+1]).write_text(json.dumps(raw,sort_keys=True,indent=2)+'\n')
    assert maxarm<25
    receipt={'schema':'EvalMath/CV-02/v1','seed':SEED,'evidence':'synthetic_only','allocation':a,'probe':p,
      'source_sha256':{k:hashlib.sha256((ROOT/k).read_bytes()).hexdigest() for k in ['src/spiral_ln/evaluation_cv.py','src/spiral_ln/evaluation_cv02.py','scripts/verify_evaluation_cv02.py','tests/test_evaluation_cv02.py']}}
    serialized=json.dumps(receipt,sort_keys=True,indent=2,default=lambda x:x.item())+'\n'
    if '--output' in sys.argv: Path(sys.argv[sys.argv.index('--output')+1]).write_text(serialized)
    else: print(serialized,end='')
    print(f'CPU {time.process_time()-start:.3f}s max paired fit {maxarm:.6f}s RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB',file=__import__('sys').stderr)
