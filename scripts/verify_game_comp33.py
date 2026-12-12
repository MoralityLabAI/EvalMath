"""Independent full-score replay of the anytime tape and scalar stop oracle."""
import argparse,json,statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
import game_comp33 as m
import verify_game_comp32 as old
import verify_game_comp31 as v
import verify_game_comp27 as a

class Audit:
    def __init__(self,r):
        self.u=v.Audit(r,'uniform');self.sol=self.u.sol;self.stats=Counter();self.tape=lru_cache(None)(self._tape);self.dp=lru_cache(None)(self._dp)
    @staticmethod
    def mask(s):return sum(1<<i for i in s)
    def _tape(self,s,reverse=False):
        sol=self.sol;rs,n,f,_=self.u.stage(s);rr=rs[4];base=rr[0][0];M=sol.mass(s);spent=0;best=None;out=[];skips=0
        def emit(i,j,partial,count,done):
            cell=base if best is None else best[1];out.append(dict(cell=cell,spent=spent,features=[*f,spent,i,j,count,float(partial/M),-1. if best is None else float(best[0]/M),int(cell!=base),skips],done=done))
        emit(0,0,F(0),0,len(rr)==1)
        if len(rr)==1:return out
        # Independently compute all complete scores before reconstructing partial traces.
        exact={}
        for cell,cs,*_ in rr:
            exact[cell]={c:[sum(sol.impurity(z) for z in zs) for _,zs in sol.options(c)] for c in cs if not sol.leaf(c)}
        for i,(cell,cs,*_) in enumerate(rr):
            scores=exact[cell];order=sorted(scores,key=lambda c:(sol.mass(c) if reverse else -sol.mass(c),self.mask(c)));spent+=1;partial=F(0)
            complete=sum(min(vs) for vs in scores.values())
            if not order:
                best=min(best,(F(0),cell)) if best is not None else (F(0),cell);emit(i+1,0,partial,0,i+1==len(rr));continue
            for j,c in enumerate(order):
                if best is not None and (partial,cell)>=best:
                    assert (complete,cell)>=best;skips+=1;emit(i+1,0,partial,len(order),i+1==len(rr));break
                values=scores[c];spent+=values.index(0)+1 if 0 in values else len(values);partial+=min(values);last=j+1==len(order)
                if last:
                    assert partial==complete;best=min(best,(partial,cell)) if best is not None else (partial,cell)
                emit(i+1 if last else i,j+1,partial,len(order),last and i+1==len(rr))
        assert best==min((sum(min(vs) for vs in scores.values()),cell) for cell,scores in exact.items())
        assert out[-1]['done'] and out[-1]['cell']==best[1];self.stats['exact_tapes']+=1;self.stats['prefix_states']+=len(out);return out
    def stop_values(self,s):
        sol=self.sol;M=sol.mass(s);n=len(sol.options(s));opts=dict(sol.options(s));out=[]
        for r in self.tape(s):
            vs=[self.dp(c) for c in opts[r['cell']]];out.append((M+sum(z[0] for z in vs),M*(n+r['spent'])+sum(z[1] for z in vs)))
        return out
    def _dp(self,s):
        self.stats['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,-1
        return min(((*p,i) for i,p in enumerate(self.stop_values(s))),key=lambda v:(10000*v[0]+v[1],v[1],v[2]))
    def labels(self,row):
        s=self.sol.root;M=self.sol.mass(s);tape=self.tape(s);vals=self.stop_values(s);assert len(row['labels'])==len(tape)-1
        assert tuple(row['optimal'])==self.dp(s)
        def state_check(x,y):
            assert tuple(x['cell'])==y['cell'] and x['spent']==y['spent'] and x['done']==y['done'];assert np.allclose(x['features'],y['features'],rtol=0,atol=1e-12)
        state_check(row['final'],tape[-1])
        for i,r in enumerate(row['labels']):
            assert r['index']==i;state_check(r['state'],tape[i]);assert tuple(r['stop'])==vals[i]
            best=min(((q,w,j) for j,(q,w) in enumerate(vals[i+1:],i+1)),key=lambda z:(10000*z[0]+z[1],z[1],z[2]));assert tuple(r['continue_pair'])==best[:2]
            assert F(r['net'])==F(10000*(vals[i][0]-best[0])+vals[i][1]-best[1],10000*M);self.stats['training_labels']+=1
        assert row['root_gain']==row['labels'][0]['net'];self.stats['training_roots']+=1
    def replay(self,row,models):
        sol=self.sol
        for arm,result in row['arms'].items():
            lookup={tuple(m.g.g.W.Solver.ids(int(x['mask'],16))):x for x in result['tree']};seen=set();assert len(lookup)==len(result['tree'])
            def walk(s):
                assert s in lookup and s not in seen;seen.add(s);r=lookup[s]
                if sol.leaf(s):
                    assert tuple(r['label'])==sol.ps[s[0]] and 'cell' not in r;self.stats['leaves']+=1;self.stats['paths']+=len(s);return 0,0,0
                tape=self.tape(s,arm=='reverse');rs,n,f,_=self.u.stage(s);i=0;over=0;gates=[]
                if arm!='terminal' and len(rs[4])>1:
                    if arm=='oracle':i=self.dp(s)[2]
                    elif arm in ('lazy','reverse'):i=len(tape)-1
                    elif arm=='root_gate':
                        pred,h=m.predict(models[arm],f);over+=h;gates.append([0,pred,h]);i=len(tape)-1 if pred>0 else 0
                    else:
                        for i,x in enumerate(tape):
                            if x['done']:break
                            pred,h=m.predict(models[arm],x['features']);over+=h;gates.append([i,pred,h])
                            if pred<=0:break
                x=tape[i];cell=x['cell'];work=n+x['spent'];assert (tuple(r['cell']),r['work'],r['over'],r['prefix'])==(cell,work,over,i);assert len(r['gates'])==len(gates)
                for p,q in zip(r['gates'],gates):assert p[0]==q[0] and p[2]==q[2] and abs(p[1]-q[1])<1e-12
                self.stats['gate_calls']+=len(gates);self.stats['decisions']+=1;M=sol.mass(s);vs=[walk(z) for z in dict(sol.options(s))[cell]];return M+sum(v[0] for v in vs),M*work+sum(v[1] for v in vs),M*over+sum(v[2] for v in vs)
            pair=walk(sol.root);assert list(pair)==result['pair'] and len(seen)==len(lookup)
            if arm=='oracle':assert pair[:2]==self.dp(sol.root)[:2]
            self.stats['trees']+=1
        signature=lambda arm:[(r['mask'],r.get('cell'),r.get('label')) for r in row['arms'][arm]['tree']]
        assert signature('lazy')==signature('reverse');self.stats['same_trees']+=1
    def close(self):self.tape.cache_clear();self.dp.cache_clear();self.u.close()

def job(task):
    root,train,test,models=task;u=Audit(root);assert len(u.sol.root)==720
    if train:
        u.labels(train)
        # Independently reproduce the frozen GC32 root label too.
        check=old.Audit(root);vals=check.costs(check.sol.root);gain=F(vals[0][0]-vals[1][0]+m.P*(vals[0][1]-vals[1][1]),720);assert gain==F(root['old_gain']);check.close()
    if test:
        u.replay(test,models);check=old.Audit(root);check.root_label(root);check.close()
    stats=dict(u.stats);u.close();return stats

def main(p,workers):
    training=json.loads((p/'train33.json').read_text());roots=m.read_train(p);assert [r['root'] for r in training]==roots
    receipt=json.loads((p/'receipt33.json').read_text());tests=json.loads((p/'manifest33.json').read_text())['roots'];assert [r['root'] for r in receipt]==tests and len(tests)==36
    keys=[a.canon(r['k'],r['o']) for r in roots+tests];assert len(keys)==len(set(keys)) and len({r['seed'] for r in roots+tests})==len(keys)
    for r in roots+tests:assert sorted(sum(x<0 for x in row) for row in r['k'])==[3,5]
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));assert not set(keys[len(roots):])&{a.canon(r['k'],r['o']) for r in rs}
    models=m.fit(training);counts=Counter()
    tasks=[(r['root'],r,None,models) for r in training]+[(r['root'],None,r,models) for r in receipt]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,c in enumerate(pool.map(job,tasks)):
            counts.update(c)
            if i%32==31:print('audited',i+1,dict(counts),flush=True)
    assert counts['trees']==36*len(m.ARMS) and counts['training_labels']==sum(len(r['labels']) for r in training)
    export=p/'verified_anytime_dev.jsonl';export.write_text(''.join(json.dumps(dict(seed=r['root']['seed'],task=dict(partial=r['root']['k'],observations=r['root']['o'],prior='uniform',price=str(m.P),computation_contract='mass-descending lazy finalist tape; shared bundles paid; one prefix decision after each completed response-child score or prune'),target=r['labels']),separators=(',',':'))+'\n' for r in training))
    summary={}
    for kind in ('ordinary','diagnostic'):
        rs=[r for r in receipt if r['root']['kind']==kind];summary[kind]={}
        for arm in m.ARMS:
            q,w,o=map(statistics.mean,zip(*[[F(v,r['mass']) for v in r['arms'][arm]['pair']] for r in rs]));vs=[r['arms'][arm] for r in rs];summary[kind][arm]=dict(q=float(q),work=float(w),over=float(o),cost=float(q+m.P*(w+o)),cpu=sum(v['cpu'] for v in vs),root_purchases=sum(v['tree'][0]['prefix']>0 for v in vs),early_root_stops=sum(0<v['tree'][0]['prefix']<r['arms']['lazy']['tree'][0]['prefix'] for v,r in zip(vs,rs)))
    hashes={x.name:m.g.g.m.sha(x) for x in (p/'verified_screen_dev.jsonl',p/'train33.json',p/'manifest33.json',p/'receipt33.json',export,Path(m.__file__),Path(__file__))};result=dict(counts=dict(counts),distinct_orbits=len(keys),positive_roots=sum(F(r['root_gain'])>0 for r in training),positive_prefixes=sum(F(z['net'])>0 for r in training for z in r['labels']),summary=summary,sha256=hashes);m.g.g.m.dump(p/'audit33.json',result);print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);r=p.parse_args();main(r.directory,r.workers)
