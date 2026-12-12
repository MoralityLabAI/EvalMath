"""Costed adaptive shortlist planning and compiled tree inference. CPU only."""
import argparse, ctypes, hashlib, itertools, json, random, subprocess, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeClassifier
import game_comp27 as g

PRICE=F(1,1000)
ARMS=('optimal','gini','terminal','terminal2','look2','pruned','forest1','forest2','adaptive')
MODES=('one','two','four','pruned')
STRATA=(*g.STRATA,(8,(5,4)))
MODEL=GATE=COMPILED=None


def dump(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,separators=(',',':'))+'\n');tmp.replace(path)


def compile_forest(model,out):
    """Export sklearn's float32 feature comparisons and float64 leaf values to C."""
    offset=0;roots=[];nodes=[]
    for est in model.estimators_:
        tr=est.tree_;roots.append(offset)
        for i in range(tr.node_count):
            f=int(tr.feature[i]);l=int(tr.children_left[i]);r=int(tr.children_right[i]);v=float(tr.value[i,0,0]);threshold=float(tr.threshold[i])
            nodes.append('{'+','.join(map(str,[f,l+offset if l>=0 else -1,r+offset if r>=0 else -1]))+','+threshold.hex()+','+v.hex()+'}')
        offset+=tr.node_count
    source='#include <stddef.h>\nstruct Node{int f,l,r;double threshold,value;};\nstatic const struct Node nodes[]={'+','.join(nodes)+'};\nstatic const int roots[]={'+','.join(map(str,roots))+'};\n'
    source+='void score(const float *x, double *y, size_t n, size_t width){for(size_t i=0;i<n;i++){double z=0;for(size_t j=0;j<sizeof(roots)/sizeof(roots[0]);j++){int k=roots[j];while(nodes[k].f>=0){struct Node a=nodes[k];k=x[i*width+a.f]<=a.threshold?a.l:a.r;}z+=nodes[k].value;}y[i]=z/(sizeof(roots)/sizeof(roots[0]));}}\n'
    c=out/'forest.c';so=out/'forest.so';c.write_text(source);subprocess.run(['gcc','-O3','-shared','-fPIC','-o',str(so),str(c)],check=True)
    dll=ctypes.CDLL(str(so.resolve()));fn=dll.score;fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_size_t];fn.restype=None
    def predict(X):
        x=np.ascontiguousarray(X,dtype=np.float32);y=np.empty(len(x),dtype=np.float64);fn(x.ctypes.data,y.ctypes.data,len(x),x.shape[1]);return y
    return predict,len(nodes)


def order_rows(rows):
    scores=COMPILED([r[2] for r in rows]);return [r for r,_ in sorted(zip(rows,scores),key=lambda v:(round(float(v[1]),12),v[0][0]))],scores


def tie_rows(rows):
    t=max(r[3][0] for r in rows);return [r for r in rows if r[3][0]==t]


def gate_features(rows,scores):
    v=sorted(float(x) for x in scores);ts=sorted((float(r[3][0]) for r in rows),reverse=True)
    return [*rows[0][2][:7],len(tie_rows(rows)),ts[0],ts[0]-ts[1],v[0],v[1]-v[0],v[-1]-v[0],max(float(r[3][1]) for r in rows)]


def score_candidate(sol,s,row):
    a,cs,_,_=row;nt=[c for c in cs if not sol.leaf(c)];cost=sol.mass(s)+sum(sol.mass(c) for c in nt);risk=F(0);second=0
    for c in nt:
        second+=len(sol.opts(c));risk+=sum(sol.impurity(z) for z in sol.children(c,sol.gini(c)))
    return (cost,risk,a),second


def evaluate_candidates(sol,s,candidates):
    if len(candidates)==1:return candidates[0][0],0,0
    vals=[score_candidate(sol,s,r) for r in candidates]
    return min(v[0] for v in vals)[2],len(candidates),sum(v[1] for v in vals)


def train_gate(records,manifest):
    roots={r['seed']:r for r in manifest if r['split']=='dev'};X=[];Y=[];stats=Counter();weights=[];group=Counter(r['seed'] for r in records)
    by=defaultdict(list)
    for r in records:by[r['seed'],r['prior']].append(r)
    for (seed,prior),rs in by.items():
        root=roots[seed];sol=g.weighted.Solver(root['k'],root['o'],prior,seed)
        for r in rs:
            s=int(r['mask'],16);assert not sol.leaf(s);rows=g.features(s,sol);order,scores=order_rows(rows);f=gate_features(rows,scores)
            labels={tuple(a['cell']):F(a['regret']) for a in r['actions']};menu=[order[:1],order[:2],order[:4],tie_rows(rows)];choices=[]
            for i,cs in enumerate(menu):
                a,n,w=evaluate_candidates(sol,s,cs);choices.append((labels[a]+PRICE*(n+w),n+w,i))
            choice=min(choices)[2];X.append(f);Y.append(choice);weights.append(1/group[seed]);stats[MODES[choice]]+=1
        sol.clear()
    gate=DecisionTreeClassifier(max_depth=3,min_samples_leaf=12,random_state=28099);gate.fit(X,Y,sample_weight=weights)
    return gate,dict(stats)


def generate(manifest,train,previous):
    used={g.canonical(r['k'],r['o']) for r in manifest+previous if len(r['o'])<=8};seeds={r['seed'] for r in manifest+previous};buckets=defaultdict(set)
    for r in train:buckets[g.invariant(r['partial'],r['observations'])].add(g.canonical(r['partial'],r['observations']))
    out=[];stats=Counter()
    for si,(n,unknown) in enumerate(STRATA):
        count=0;limit=3 if si<4 else 4
        for i in range(20000):
            seed=38000000+si*100000+i;assert seed not in seeds;k,o=g.old.make_case(n,unknown,seed);stats['attempts']+=1
            sol=g.weighted.Solver(k,o,'uniform',seed);s=sol.full
            if sol.leaf(s):stats['terminal']+=1;sol.clear();continue
            key=g.canonical(g.known(sol,s),o)
            if key in used:stats['root_overlap']+=1;sol.clear();continue
            # State count is invariant; if no matching dimension, all descendants are disjoint.
            todo=[s] if any(v[0]==n and v[1]==len(k) for v in buckets) else [];seen=set();conflict=False
            while todo:
                s=todo.pop()
                if s in seen:continue
                seen.add(s)
                if sol.leaf(s):continue
                kk=g.known(sol,s);inv=g.invariant(kk,o)
                if inv in buckets and g.canonical(kk,o) in buckets[inv]:conflict=True;break
                for _,cs in sol.opts(s):todo.extend(cs)
            sol.clear()
            if conflict:stats['posterior_overlap']+=1;continue
            used.add(key);seeds.add(seed);out.append(dict(seed=seed,split='confirm',stratum=si,k=k,o=o));count+=1
            if count==limit:break
        assert count==limit,(si,count);print('screen',si,dict(stats),flush=True)
    return out,dict(stats)


def run_arm(sol,arm):
    rows=[];counts=Counter();mass=sol.mass(sol.full)
    def walk(s):
        if sol.leaf(s):rows.append(dict(mask=hex(s),label=sol.parts[next(i for i,m in enumerate(sol.labels) if s&m==s)]));return 0,0,0
        w=sol.mass(s);counts['decisions']+=1;mode=None;n=sec=0
        if arm=='optimal':a=sol.dp(s)[2]
        elif arm=='gini':a=sol.gini(s)
        else:
            rr=g.features(s,sol);terminal=sorted(rr,key=lambda r:(-r[3][0],-r[3][1],-r[3][2],r[0]));candidates=[]
            if arm=='terminal':a=terminal[0][0]
            elif arm=='terminal2':candidates=terminal[:2]
            elif arm=='look2':candidates=rr
            elif arm=='pruned':candidates=tie_rows(rr)
            else:
                rank,scores=order_rows(rr)
                if arm=='forest1':a=rank[0][0]
                elif arm=='forest2':candidates=rank[:2]
                else:
                    assert arm=='adaptive';mode=int(GATE.predict([gate_features(rr,scores)])[0]);candidates=[rank[:1],rank[:2],rank[:4],tie_rows(rr)][mode];counts[MODES[mode]]+=1
            if candidates:
                if arm=='look2': # preserve full baseline scores, even on a unique candidate
                    vs=[score_candidate(sol,s,r) for r in candidates];a=min(v[0] for v in vs)[2];n=len(candidates);sec=sum(v[1] for v in vs)
                else:a,n,sec=evaluate_candidates(sol,s,candidates)
        counts['candidates']+=n;counts['second_scores']+=sec;rows.append(dict(mask=hex(s),cell=a,mode=mode,candidates=n,second_scores=sec))
        cs=[walk(c) for c in sol.children(s,a)];return w+sum(v[0] for v in cs),w*(n+sec)+sum(v[1] for v in cs),1+max(v[2] for v in cs)
    start=time.process_time();q,work,worst=walk(sol.full);cpu=time.process_time()-start
    return dict(total=q,work=work,worst=worst,mean=str(F(q,mass)),mean_work=str(F(work,mass)),priced=str(F(q,mass)+PRICE*F(work,mass)),counts=dict(counts),cpu=cpu,tree=rows)


def job(root):
    reports={}
    for prior in g.PRIORS:
        start=time.process_time();sol=g.weighted.Solver(root['k'],root['o'],prior,root['seed']);setup=time.process_time()-start;mass=sol.mass(sol.full);opt=sol.dp(sol.full)[0];worst=sol.dp(sol.full)[1];dp_states=sol.dp.cache_info().currsize;sol.clear();arms={}
        for arm in ARMS:
            sol=g.weighted.Solver(root['k'],root['o'],prior,root['seed']);arms[arm]=run_arm(sol,arm);sol.clear()
        assert arms['optimal']['total']==opt
        assert arms['pruned']['total']==arms['look2']['total'] and [r.get('cell') for r in arms['pruned']['tree']]==[r.get('cell') for r in arms['look2']['tree']]
        reports[prior]=dict(mass=mass,opt=opt,worst=worst,dp_states=dp_states,setup_cpu=setup,arms=arms)
    print('finished',root['seed'],root['stratum'],{p:{a:r['arms'][a]['mean'] for a in ('optimal','pruned','adaptive')} for p,r in reports.items()},flush=True)
    return dict(root=root,reports=reports)


def main(out,workers):
    global MODEL,GATE,COMPILED
    train=json.loads((out/'train.json').read_text())['records'];manifest=json.loads((out/'manifest.json').read_text());previous=[r['root'] for f in ('replication.json','transfer.json') for r in json.loads((out/f).read_text())['reports']]
    MODEL=g.fit(train);COMPILED,nodes=compile_forest(MODEL,out);X=[v['values'] for r in train for v in r['features']];want=MODEL.predict(X);actual=COMPILED(X);err=float(np.max(np.abs(want-actual)));assert err<1e-12
    batch=np.asarray(X,dtype=np.float32);timing={}
    for name,fn in [('sklearn',MODEL.predict),('compiled',COMPILED)]:
        t=time.process_time()
        for _ in range(100):fn(batch)
        timing[name]=time.process_time()-t
    GATE,gate_counts=train_gate(train,manifest);print('compiled',nodes,err,timing,'gate',gate_counts,flush=True)
    roots,screen=generate(manifest,train,previous);dump(out/'test_manifest.json',roots);print('manifest',len(roots),flush=True)
    rows=[];header=dict(price=str(PRICE),nodes=nodes,max_compiler_error=err,compiled_bench=timing,gate_counts=gate_counts,screen=screen,training_sha256=g.sha(out/'train.json'))
    import multiprocessing as mp
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        for row in pool.map(job,roots):rows.append(row);dump(out/'receipt.json',dict(header,reports=rows))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.out,a.workers)
