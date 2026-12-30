"""GC36: support-equivalent finalist compression, calibrated initiation, targeted halt labels."""
import argparse, json, hashlib, time, statistics
from collections import Counter, defaultdict
from fractions import Fraction as F
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp35 as g
W,G=g.W,g.G
H=5
PRIORS=g.PRIORS; DENOMS=g.DENOMS
ARMS=('terminal','lazy','compressed','balanced','calibrated','calibrated_halt','free_incumbent')

def screen(p):
    used=set()
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','manifest34.json','manifest35.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));used.update(G.canonical(r['k'],r['o']) for r in rs)
    roots=[];stats={}
    for kind,off,quota in [('ordinary',77000000,24),('diagnostic',78000000,4)]:
        c=Counter();accepted=0
        for i in range(5000):
            status,r=g.g.g.inspect(g.g.g.root(off+i,kind),used);c[status]+=1
            if r is None or (kind=='diagnostic' and status!='positive'):continue
            roots.append(r);accepted+=1
            if accepted==quota:break
        stats[kind]=dict(c);print(kind,accepted,stats[kind],flush=True)
        assert accepted==quota
    g.dump(p/'manifest36.json',dict(roots=roots,screen=stats))

def compress(rs,m):
    # One unit to test unanimous children, and one per signature insertion.
    if len(rs)==1:return rs,0,True
    if rs[0][2]==m:return rs[:1],1,True
    by={}
    for r in rs:
        key=tuple(sorted(r[1]));old=by.get(key)
        if old is None or r[0]<old[0]:by[key]=r
    reps=sorted(by.values(),key=lambda r:(r[3],-r[4],r[0]))
    return reps,1+len(rs),len(reps)==1

# Expanded descendant collection: all states visited by cheap and deep fixed policies,
# plus each informative first-query branch followed by the cheap policy.
def collect(root):
    out=[]
    for prior in PRIORS:
        sol=W.Solver(root['k'],root['o'],prior,root['seed']);meta=g.Meta(sol);s=sol.full;selected=set();todo=[(s,False),(s,True)]
        todo.extend((c,False) for _,cs in sol.opts(s) for c in cs)
        seen=set()
        while todo:
            x,full=todo.pop()
            if (x,full) in seen or sol.leaf(x):continue
            seen.add((x,full));rs,n,f=meta.stage(x)
            if x!=s and len(rs)>1:
                ts=meta.tape(x)
                if len(g.allowed(ts,'incumbent'))>2:selected.add(x)
            a=meta.tape(x)[-1]['cell'] if full else rs[0][0]
            todo.extend((c,full) for c in sol.children(x,a))
        # Focus on halting examples; all positive descendants plus at most four negatives per root/prior.
        positives=[];negatives=[]
        for x in sorted(selected):
            rows=[dict(schedule='incumbent',denom=d,labels=[z for z in meta.labels(x,'incumbent',d) if z['index']>0]) for d in DENOMS]
            if not any(row['labels'] for row in rows):continue
            record=dict(seed=root['seed'],prior=prior,mask=hex(x),partial=G.known(sol,x),observations=root['o'],weights=[sol.w[i] for i in sol.ids(x)],rows=rows)
            (positives if any(F(z['net'])>0 for row in rows for z in row['labels']) else negatives).append(record)
        out.extend(positives+negatives[:4]);meta.close()
    return out

def extra(p,batch):
    # All frozen dev root tasks; independent of new tests and label values.
    roots=g.g.read_train(p);file=p/'extra36.json';state=json.loads(file.read_text()) if file.exists() else dict(done=0,records=[])
    with ProcessPoolExecutor(max_workers=4) as pool:
        for rs in pool.map(collect,roots[state['done']:state['done']+batch]):
            state['done']+=1;state['records'].extend(rs);g.dump(file,state)
    print('extra',state['done'],len(state['records']),flush=True)

def model_rows(records,kind):
    out=[]
    for r in records:
        for row in r['rows']:
            if row['schedule']!='incumbent':continue
            for z in row['labels']:
                if (z['index']==0)!=(kind=='entry'):continue
                # exact all-terminal bypass is free of any possible query gain
                if kind=='entry' and z['features'][4]==1:continue
                out.append((r['seed'],z['features']+[int(r['prior']=='anchor'),1/row['denom']],float(F(z['net']))))
    return out

def train_models(records):
    models={};cal={}
    # Partition whole roots by fixed hash, stratified on whether any eligible entry label is positive.
    entries=model_rows(records,'entry');positive={s for s,f,y in entries if y>0};seeds={s for s,f,y in entries};held=set()
    for group in (positive,seeds-positive):
        ordered=sorted(group,key=lambda s:hashlib.sha256(f'36:{s}'.encode()).digest());held.update(ordered[:max(1,len(ordered)//4)])
    for kind in ('entry','halt'):
        rows=model_rows(records,kind);fit=[r for r in rows if r[0] not in held];val=[r for r in rows if r[0] in held];cnt=Counter(s for s,f,y in fit)
        x=np.array([f for s,f,y in fit]);y=np.array([y for s,f,y in fit]);w=np.array([1/cnt[s] for s,f,y in fit]);m=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=36099)
        m.fit(x,np.stack([np.maximum(y,0),np.maximum(-y,0)],1),sample_weight=w);models[kind]=m
        # Root-held-out cost-sensitive selection. Penalize false purchases twice; retain the zero-purchase candidate.
        cntv=Counter(s for s,f,y in val);pred=m.predict([f for s,f,y in val]);grid=[]
        for penalty in (0,0.5,1,2,4,8,None):
            buys=np.zeros(len(val),dtype=bool) if penalty is None else pred[:,0]>(1+penalty)*pred[:,1]
            loss=sum(((max(0,y) if not b else 2*max(0,-y))/cntv[s]) for (s,f,y),b in zip(val,buys))
            utility=sum(y/cntv[s] for (s,f,y),b in zip(val,buys) if b)
            grid.append(dict(penalty=penalty,loss=loss,utility=utility,buys=int(sum(buys)),positives_bought=sum(bool(b and y>0) for (s,f,y),b in zip(val,buys))))
        best=min(range(len(grid)),key=lambda j:(grid[j]['loss'],grid[j]['buys'],j));cal[kind]=dict(fit_rows=len(fit),cal_rows=len(val),fit_positive=int(sum(y>0)),cal_positive=sum(y>0 for s,f,y in val),fit_groups=len(cnt),cal_groups=len(cntv),grid=grid,chosen=grid[best]['penalty'])
    # Balanced comparison uses same fitting groups, no calibration choices.
    fit=[r for r in entries if r[0] not in held];cnt=Counter(s for s,f,y in fit);mass=Counter()
    for s,f,y in fit:mass[y>0]+=1/cnt[s]
    m=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=36099);m.fit([f for s,f,y in fit],[y for s,f,y in fit],sample_weight=[1/(cnt[s]*mass[y>0]) for s,f,y in fit]);models['balanced']=m
    return models,cal,sorted(held)

def predict(model,f,penalty):
    t=model.tree_;i=0;h=1
    while t.children_left[i]>=0:
        h+=2;i=t.children_left[i] if np.float32(f[t.feature[i]])<=t.threshold[i] else t.children_right[i]
    assert h<=H
    v=t.value[i,:,0];return (bool(v[0]>0) if len(v)==1 else bool(penalty is not None and v[0]>(1+penalty)*v[1])),h,list(map(float,v))

def decide(sol,s,prior,d,arm,models,cal,meta):
    rs,n,f=g.g.g.stage(sol,s);base=rs[0][0]
    if arm=='terminal' or len(rs)==1:return base,n,0,[]
    if arm=='free_incumbent':
        q,w,h,i=meta.dp(s,'incumbent',d,True);ts=meta.tape(s);return ts[i]['cell'],n+ts[i]['spent'],0 if i==0 else H*dict(g.allowed(ts,'incumbent'))[i],[]
    if arm=='lazy':a,w,_=g.g.g.lazy(sol,rs);return a,n+w,0,[]
    rr,charge,safe=compress(rs,sol.mass(s));trace=[]
    if safe:return base,n,charge,trace
    if arm=='compressed':a,w,_=g.g.g.lazy(sol,rr);return a,n+w,charge,trace
    if arm in ('forced_full','forced_halt'):buy=True
    else:
        mode='balanced' if arm=='balanced' else 'entry';buy,h,v=predict(models[mode],f+[int(prior=='anchor'),1/d],cal['entry']['chosen']);charge+=H;trace.append([0,buy,h,v])
    if not buy:return base,n,charge,trace
    # Preserve original tape for the incumbent-trained halting model.
    if arm not in ('calibrated_halt','forced_halt'):a,w,_=g.g.g.lazy(sol,rs);return a,n+w,charge,trace
    prev=None
    for i,r in enumerate(g.g.tape(sol,s,prepared=(rs,n,f))):
        if i and not r['done'] and r['cell']!=prev['cell']:
            buy,h,v=predict(models['halt'],r['features']+[int(prior=='anchor'),1/d],cal['halt']['chosen']);charge+=H;trace.append([i,buy,h,v])
            if not buy:break
        prev=r
    return r['cell'],n+r['spent'],charge,trace

def evaluate(task):
    root,models,cal=task;out={}
    for prior in PRIORS:
        reports={}
        for d in DENOMS:
            arms={}
            for arm in ARMS:
                sol=W.Solver(root['k'],root['o'],prior,root['seed']);meta=g.Meta(sol);tree=[];start=time.process_time()
                def walk(s):
                    if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
                    a,w,h,checks=decide(sol,s,prior,d,arm,models,cal,meta);tree.append(dict(mask=hex(s),cell=a,work=w,over=h,checks=checks));M=sol.mass(s);vs=[walk(c) for c in sol.children(s,a)];return M+sum(v[0] for v in vs),M*w+sum(v[1] for v in vs),M*h+sum(v[2] for v in vs)
                pair=walk(sol.full);mass=sol.mass(sol.full);arms[arm]=dict(pair=pair,tree=tree,cpu=time.process_time()-start);meta.close()
            reports[str(d)]=arms
        out[prior]=dict(mass=mass,reports=reports)
    return dict(root=root,reports=out)

def run(p,batch):
    tests=json.loads((p/'manifest36.json').read_text())['roots'];extra=json.loads((p/'extra36.json').read_text());base=json.loads((p/'retained35.json').read_text())['records'];records,split=g.filter_records(base+extra['records'],tests)
    # Remove duplicate labels (existing GC35 halt labels are already available).
    seen=set();clean=[]
    for r in records:
        rows=[]
        for row in r['rows']:
            zs=[]
            for z in row['labels']:
                key=(r['seed'],r['prior'],r['mask'],row['schedule'],row['denom'],z['index'])
                if key not in seen:seen.add(key);zs.append(z)
            if zs:rows.append(dict(row,labels=zs))
        if rows:clean.append(dict(r,rows=rows))
    models,cal,held=train_models(clean);g.dump(p/'fit36.json',dict(calibration=cal,held=held,split=split,records=clean,extra_done=extra['done']));print('fit',len(clean),cal,flush=True)
    file=p/'receipt36.json';out=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in out]==tests[:len(out)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(evaluate,[(r,models,cal) for r in tests[len(out):len(out)+batch]]):out.append(r);g.dump(file,out);print('test',len(out),len(tests),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('step',choices=('screen','extra','run'));a.add_argument('--batch',type=int,default=32);r=a.parse_args();{'screen':lambda:screen(r.directory),'extra':lambda:extra(r.directory,r.batch),'run':lambda:run(r.directory,r.batch)}[r.step]()
