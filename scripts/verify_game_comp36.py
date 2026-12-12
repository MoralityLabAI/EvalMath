"""Independent full-score, split, extra-label and policy replay for GC36."""
import argparse,json,statistics,hashlib
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import game_comp36 as m
import verify_game_comp35 as v
import verify_game_comp32 as old
import verify_game_comp27 as orbit

MODELS=CAL=None

def extra_check(task):
    root,records=task;counts=Counter()
    for prior in m.PRIORS:
        a=v.Audit(root,prior);sol=a.sol
        for r in records:
            if r['prior']!=prior:continue
            s=tuple(m.W.Solver.ids(int(r['mask'],16)));assert s!=sol.root and not sol.leaf(s)
            assert r['partial']==orbit.known(sol,s) and r['observations']==root['o'] and r['weights']==[sol.w[i] for i in s]
            ts=a.tape(s);M=sol.mass(s)
            for row in r['rows']:
                d=row['denom'];assert row['schedule']=='incumbent';vs=a.values(s,'incumbent',d,False);labels=[]
                for j,z in enumerate(vs[:-1]):
                    if not z[3]:continue
                    best=min(vs[j+1:],key=lambda q:a.key(q,d));net=F(a.key(z,d)[0]-a.key(best,d)[0],M*d);labels.append((z,best,net))
                assert len(labels)==len(row['labels'])
                for (z,best,net),x in zip(labels,row['labels']):
                    assert x['index']==z[3] and x['stop']==list(z[:3]) and x['cont']==list(best[:3]) and F(x['net'])==net
                    assert np.allclose(x['features'],ts[z[3]]['features'],rtol=0,atol=1e-12)
                    counts['extra_labels']+=1;counts['extra_positive']+=net>0
            counts['extra_records']+=1
        a.close()
    return dict(counts)

def split_check(records,tests,fit):
    buckets=defaultdict(set);bad=set();counts=Counter()
    for r in records:buckets[orbit.inv(r['partial'],r['observations'])].add(orbit.canon(r['partial'],r['observations']))
    for root in tests:
        a=orbit.make_audit(root,'uniform');seen=set();todo=[a.root]
        while todo:
            s=todo.pop()
            if s in seen or a.leaf(s):continue
            seen.add(s);counts['reachable']+=1;k=orbit.known(a,s);i=orbit.inv(k,root['o'])
            if i in buckets:
                counts['comparisons']+=1;key=orbit.canon(k,root['o'])
                if key in buckets[i]:bad.add(key)
            for _,cs in a.options(s):todo.extend(cs)
        a.close()
    kept=[r for r in records if orbit.canon(r['partial'],r['observations']) not in bad];counts['removed']=len(records)-len(kept);counts['bad_orbits']=len(bad);assert dict(counts)==fit['split']
    seen={};output=[];duplicates=0
    for r in kept:
        rows=[]
        for row in r['rows']:
            labels=[]
            for z in row['labels']:
                k=(r['seed'],r['prior'],r['mask'],row['schedule'],row['denom'],z['index'])
                if k in seen:
                    assert seen[k]==z;duplicates+=1;continue
                seen[k]=z;labels.append(z)
            if labels:rows.append(dict(row,labels=labels))
        if rows:output.append(dict(r,rows=rows))
    assert output==fit['records'];return dict(counts,duplicate_labels=duplicates)

class Audit(v.Audit):
    def full_scores(self,rr):
        sol=self.sol
        return {cell:{c:[sum(sol.impurity(z) for z in zs) for _,zs in sol.options(c)] for c in cs if not sol.leaf(c)} for cell,cs,*_ in rr}
    def reduced(self,s,rr):
        sol=self.sol;M=sol.mass(s);base=rr[0][0]
        if len(rr)==1:return rr,0,True
        if rr[0][2]==1:
            assert all(sol.leaf(c) for r in rr for c in r[1]);self.stats['terminal_bypasses']+=1;return rr[:1],1,True
        # Independent grouping by sets of tuple-valued posterior children.
        groups=defaultdict(list)
        for r in rr:groups[frozenset(r[1])].append(r)
        reps=[min(z,key=lambda r:r[0]) for z in groups.values()];reps.sort(key=lambda r:(-r[3],-r[4],r[0]));cost=1+len(rr)
        self.stats['compression_checks']+=1;self.stats['duplicate_finalists']+=len(rr)-len(reps)
        if len(reps)==1:
            assert all(frozenset(r[1])==frozenset(rr[0][1]) for r in rr);self.stats['equivalent_bypasses']+=1
        return reps,cost,len(reps)==1
    def lazy(self,rr):
        if len(rr)==1:return rr[0][0],0
        sol=self.sol;exact=self.full_scores(rr);best=None;work=0
        for a,cs,*_ in rr:
            work+=1;partial=F(0);scores=exact[a]
            for c in sorted(scores,key=lambda c:(-sol.mass(c),self.mask(c))):
                if best is not None and (partial,a)>=best:
                    assert (sum(min(v) for v in scores.values()),a)>=best;break
                values=scores[c];work+=values.index(0)+1 if 0 in values else len(values);partial+=min(values)
            else:
                item=(partial,a);best=min(best,item) if best is not None else item
        assert best==min((sum(min(v) for v in sc.values()),a) for a,sc in exact.items());return best[1],work
    def predict(self,kind,f,penalty):
        t=MODELS[kind].tree_;i=0;h=1
        while t.children_left[i]>=0:
            h+=2;i=t.children_left[i] if np.float32(f[t.feature[i]])<=t.threshold[i] else t.children_right[i]
        vv=t.value[i,:,0];value=np.asarray(MODELS[kind].predict([f])).reshape(-1);assert np.allclose(value,vv,atol=1e-12,rtol=0);assert h<=m.H
        buy=vv[0]>0 if len(vv)==1 else penalty is not None and vv[0]>(1+penalty)*vv[1];return [bool(buy),h,list(map(float,vv))]
    def decision(self,s,prior,d,arm):
        sol=self.sol;rr,n,f,_=self.u.stage(s);rr=rr[4];base=rr[0][0]
        if arm=='terminal' or len(rr)==1:return base,n,0,[]
        if arm=='free_incumbent':
            q,w,h,i=self.dp(s,'incumbent',d,True);ts=self.tape(s);return ts[i]['cell'],n+ts[i]['spent'],0 if i==0 else m.H*dict(self.schedule(s,'incumbent'))[i],[]
        if arm=='lazy':a,w=self.lazy(rr);return a,n+w,0,[]
        reps,charge,safe=self.reduced(s,rr);checks=[]
        if safe:return base,n,charge,checks
        if arm=='compressed':
            a,w=self.lazy(reps);assert a==self.lazy(rr)[0];return a,n+w,charge,checks
        if arm in ('forced_full','forced_halt'):buy=True
        else:
            kind='balanced' if arm=='balanced' else 'entry';buy,h,values=self.predict(kind,f+[int(prior=='anchor'),1/d],CAL['entry']['chosen']);charge+=m.H;checks.append([0,buy,h,values])
        if not buy:return base,n,charge,checks
        if arm not in ('calibrated_halt','forced_halt'):a,w=self.lazy(rr);return a,n+w,charge,checks
        ts=self.tape(s);i=len(ts)-1
        for j,r in enumerate(ts[1:],1):
            if not r['done'] and r['cell']!=ts[j-1]['cell']:
                buy,h,values=self.predict('halt',r['features']+[int(prior=='anchor'),1/d],CAL['halt']['chosen']);charge+=m.H;checks.append([j,buy,h,values])
                if not buy:i=j;break
        return ts[i]['cell'],n+ts[i]['spent'],charge,checks
    def replay(self,report,prior):
        sol=self.sol;assert report['mass']==sol.mass(sol.root)
        for ds,arms in report['reports'].items():
            d=int(ds)
            for arm,rec in arms.items():
                lookup={tuple(m.W.Solver.ids(int(x['mask'],16))):x for x in rec['tree']};seen=set();assert len(lookup)==len(rec['tree'])
                def walk(s):
                    assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
                    if sol.leaf(s):
                        assert tuple(x['label'])==sol.ps[s[0]];self.stats['leaves']+=1;self.stats['paths']+=len(s);return 0,0,0
                    a,w,h,checks=self.decision(s,prior,d,arm);assert (a,w,h)==(tuple(x['cell']),x['work'],x['over']);assert len(checks)==len(x['checks'])
                    for c,e in zip(checks,x['checks']):assert c[:3]==e[:3] and np.allclose(c[3],e[3],rtol=0,atol=1e-12)
                    self.stats['checks']+=len(checks);self.stats['decisions']+=1;M=sol.mass(s);vs=[walk(c) for c in dict(sol.options(s))[a]];pair=(M+sum(z[0] for z in vs),M*w+sum(z[1] for z in vs),M*h+sum(z[2] for z in vs))
                    if arm=='free_incumbent':assert pair==self.dp(s,'incumbent',d,True)[:3]
                    return pair
                assert list(walk(sol.root))==rec['pair'] and len(seen)==len(lookup);self.stats['trees']+=1
            # Compression can change cell identities only at zero-future-cost or equivalent children.
            assert arms['compressed']['pair'][0]==arms['lazy']['pair'][0]
            self.stats['compression_root_equivalence']+=1

def test_check(row):
    root=row['root'];counts=Counter()
    for prior in m.PRIORS:
        a=Audit(root,prior);a.replay(row['reports'][prior],prior);counts.update(a.stats);a.close()
    a=old.Audit(root);a.root_label(root);a.close();return dict(counts)

def summarize(rows):
    result={}
    for kind in ('ordinary','diagnostic'):
        rr=[r['reports'] for r in rows if r['root']['kind']==kind];result[kind]={}
        for prior in m.PRIORS:
            result[kind][prior]={}
            for d in m.DENOMS:
                rs=[r[prior] for r in rr];ar={}
                for arm in rs[0]['reports'][str(d)]:
                    vs=[r['reports'][str(d)][arm] for r in rs];q,w,h=map(statistics.mean,zip(*[[F(z,r['mass']) for z in v['pair']] for r,v in zip(rs,vs)]));ar[arm]=dict(q=float(q),work=float(w),over=float(h),cost=float(q+(w+h)/d),checks=sum(len(x.get('checks',[])) for v in vs for x in v['tree']),purchases=sum(z[1] for v in vs for x in v['tree'] for z in x.get('checks',[]) if z[0]==0),halt_checks=sum(z[0]>0 for v in vs for x in v['tree'] for z in x.get('checks',[])),cpu=sum(v['cpu'] for v in vs))
                result[kind][prior][str(d)]=ar
    return result

def main(p):
    global MODELS,CAL
    sha=m.G.sha;assert sha(p/'retained35.json')=='61700c1783f2e880f3a70e89da4341b920ec9ed537ec1a893c096896f7179be5'
    base=json.loads((p/'retained35.json').read_text())['records'];extra=json.loads((p/'extra36.json').read_text());assert extra['done']==227
    roots=m.g.g.read_train(p);tests=json.loads((p/'manifest36.json').read_text())['roots'];rows=json.loads((p/'receipt36.json').read_text());force=json.loads((p/'forced36.json').read_text());assert tests==[r['root'] for r in rows]==[r['root'] for r in force]
    keys=[orbit.canon(r['k'],r['o']) for r in roots+tests];assert len(set(keys))==len(keys)==255 and len({r['seed'] for r in roots+tests})==255
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','manifest34.json','manifest35.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));assert not set(keys[len(roots):])&{orbit.canon(r['k'],r['o']) for r in rs}
    fit=json.loads((p/'fit36.json').read_text());split=split_check(base+extra['records'],tests,fit);MODELS,CAL,held=m.train_models(fit['records']);assert CAL==fit['calibration'] and held==fit['held'];print('split',split,flush=True)
    by=defaultdict(list)
    for r in extra['records']:by[r['seed']].append(r)
    counts=Counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for c in pool.map(extra_check,[(r,by[r['seed']]) for r in roots if by[r['seed']]]):counts.update(c)
    assert counts['extra_records']==len(extra['records']);print('extra audit',dict(counts),flush=True)
    merged=[]
    for r,z in zip(rows,force):
        for prior in m.PRIORS:
            for d in m.DENOMS:r['reports'][prior]['reports'][str(d)].update(z['reports'][prior]['reports'][str(d)])
        merged.append(r)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i,c in enumerate(pool.map(test_check,merged)):
            counts.update(c)
            if i%4==3:print('verified',i+1,flush=True)
    assert counts['trees']==28*2*2*9
    # Export only fitting and calibration development labels, with explicit group tag.
    file=p/'verified_dev36.jsonl';file.write_text(''.join(json.dumps(dict(r,group='calibration' if r['seed'] in held else 'fit'),separators=(',',':'))+'\n' for r in fit['records']))
    h={x.name:sha(x) for x in (p/'retained35.json',p/'extra36.json',p/'fit36.json',p/'manifest36.json',p/'receipt36.json',p/'forced36.json',file,Path(m.__file__),Path(__file__),p/'force36.py')}
    out=dict(counts=dict(counts),split=split,calibration=CAL,summary=summarize(merged),sha256=h,distinct_root_orbits=len(keys));m.g.dump(p/'audit36.json',out);print('PASS',dict(counts),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);args=a.parse_args();main(args.directory)
