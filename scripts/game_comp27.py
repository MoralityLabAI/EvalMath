"""Isomorphism-disjoint regret ranker and budgeted lookahead on exact finite posteriors."""
import argparse, hashlib, itertools, json, random, time
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import game_comp25 as old
import game_comp26 as weighted

STRATA=((5,(4,3)),(6,(5,2)),(6,(4,4)),(7,(5,3)))
ARMS=('optimal','gini','terminal','learned','random2','gini2','terminal2','learned2','look2')
PRIORS=('uniform','anchor')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def known(solver,s):
    k=[list(row) for row in solver.ws[0]]
    for (a,x), ys in solver.cells.items():
        values=[y for y,mask in ys.items() if s&mask]
        k[a][x]=values[0] if len(values)==1 else -1
    return k


def invariant(k,o):
    """Necessary invariant for state/action relabeling and binary observation complement."""
    ans=[]
    for flip in (0,1):
        oo=[v^flip for v in o];hist=[]
        for row in k:
            c=[0]*6
            for x,y in enumerate(row):c[3*oo[x]+(2 if y<0 else oo[y])]+=1
            hist.append(tuple(c))
        ans.append((len(o),len(k),sum(oo),tuple(sorted(hist))))
    return min(ans)


def canonical(k,o):
    """Exact orbit representative, allowing state/action permutations and observation complement."""
    n=len(o);best=None
    for flip in (0,1):
        oo=[v^flip for v in o];groups=[[x for x in range(n) if oo[x]==v] for v in (0,1)]
        for z,w in itertools.product(*(itertools.permutations(v) for v in groups)):
            order=z+w;inv={x:i for i,x in enumerate(order)}
            rows=tuple(sorted(tuple(-1 if row[x]<0 else inv[row[x]] for x in order) for row in k))
            key=(n,len(z),rows)
            if best is None or key<best:best=key
    return best


def roots(per=8):
    seen=set();out=[]
    for split,offset in [('dev',2700000),('confirm',2800000)]:
        for si,(n,unknown) in enumerate(STRATA):
            count=0
            for i in range(50000):
                seed=offset+si*50000+i;k,o=old.make_case(n,unknown,seed)
                # Normalize inferred single holes before computing root orbit.
                solver=weighted.Solver(k,o,'uniform',seed)
                if solver.leaf(solver.full):solver.clear();continue
                key=canonical(known(solver,solver.full),o);solver.clear()
                if key in seen:continue
                seen.add(key);out.append(dict(split=split,stratum=si,seed=seed,k=k,o=o));count+=1
                if count==per:break
            assert count==per
    return out


def features(s,sol):
    """Only posterior-support statistics, no optimal value or downstream action labels."""
    mass=sol.mass(s);pr=[F(sol.mass(s&m),mass) for m in sol.labels if s&m]
    prior_imp=1-sum(v*v for v in pr);opts=sol.opts(s);rows=[]
    for a,cs in opts:
        probs=[F(sol.mass(c),mass) for c in cs];terminal=sum((p for c,p in zip(cs,probs) if sol.leaf(c)),F(0))
        gain=prior_imp-sum(sol.impurity(c) for c in cs)/mass;response=1-sum(p*p for p in probs)
        # All features invariant under physical-state/action/label renaming.
        child_labels=[sum(bool(c&m) for m in sol.labels) for c in cs]
        krow=sum(aa[0]==a[0] for aa,_ in opts)
        f=[len(sol.ws[0][0]),len(sol.ws[0]),s.bit_count(),len(pr),float(prior_imp),float(max(pr)),len(opts),krow,len(cs),float(terminal),float(gain),float(response),float(max(probs)),float(min(probs)),max(child_labels),float(sum(p*c for p,c in zip(probs,child_labels))),float(sum(p*c.bit_count() for p,c in zip(probs,cs))/s.bit_count())]
        rows.append((a,cs,f,(terminal,gain,response)))
    return rows


def collect(root):
    records=[]
    for prior in PRIORS:
        sol=weighted.Solver(root['k'],root['o'],prior,root['seed']);sol.dp(sol.full)
        states=set()
        for arm in ('optimal','gini','look2'):
            states.update(int(x['mask'],16) for x in sol.tree(arm) if 'cell' in x)
        # Bound number of states per root/prior without selecting on regret.
        states=sorted(states,key=lambda s:(s!=sol.full,hashlib.sha256(f"{root['seed']}:{s:x}".encode()).digest()))[:24]
        for s in states:
            records.append(dict(seed=root['seed'],prior=prior,mask=hex(s),partial=known(sol,s),observations=root['o'],weights=[sol.w[i] for i in sol.ids(s)],optimal=str(F(sol.dp(s)[0],sol.mass(s))),features=[dict(cell=a,values=f) for a,cs,f,_ in features(s,sol)],actions=sol.actions(s)))
        sol.clear()
    return records


def contamination(dev,confirm):
    buckets=defaultdict(set)
    for r in dev:buckets[invariant(r['partial'],r['observations'])].add(canonical(r['partial'],r['observations']))
    forbidden=set();count=0;tested=0
    for r in confirm:
        sol=weighted.Solver(r['k'],r['o'],'uniform',r['seed']);todo=[sol.full];seen=set()
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if sol.leaf(s):continue
            count+=1;k=known(sol,s);inv=invariant(k,r['o'])
            if inv in buckets:
                tested+=1;key=canonical(k,r['o'])
                if key in buckets[inv]:forbidden.add(key)
            for _,cs in sol.opts(s):todo.extend(cs)
        sol.clear()
    retained=[r for r in dev if canonical(r['partial'],r['observations']) not in forbidden]
    return retained,dict(confirm_reachable_incidences=count,canonical_comparisons=tested,forbidden_orbits=len(forbidden),removed=len(dev)-len(retained))


def fit(records):
    X=[];y=[];weights=[];roots=Counter(r['seed'] for r in records)
    for r in records:
        targets={tuple(v['cell']):float(F(v['regret'])) for v in r['actions']}
        for v in r['features']:
            X.append(v['values']);y.append(targets[tuple(v['cell'])]);weights.append(1/(roots[r['seed']]*len(targets)))
    model=ExtraTreesRegressor(n_estimators=32,max_depth=6,min_samples_leaf=4,random_state=27099,n_jobs=1)
    model.fit(X,y,sample_weight=weights);return model


class Policy:
    def __init__(self,sol,arm,model):self.sol=sol;self.arm=arm;self.model=model;self.stats=Counter()
    def pick(self,s):
        sol=self.sol;arm=self.arm;self.stats['decisions']+=1
        if arm=='optimal':return sol.dp(s)[2],[]
        if arm=='gini':self.stats['first_scores']+=len(sol.opts(s));return sol.gini(s),[]
        rows=features(s,sol);self.stats['first_scores']+=len(rows)
        if arm in ('learned','learned2'):
            values=self.model.predict([r[2] for r in rows]);order=sorted(zip(rows,values),key=lambda v:(float(v[1]),v[0][0]));order=[r for r,_ in order]
        elif arm in ('terminal','terminal2'):order=sorted(rows,key=lambda r:(-r[3][0],-r[3][1],-r[3][2],r[0]))
        elif arm=='gini2':order=sorted(rows,key=lambda r:(-r[3][1],-r[3][2],r[0]))
        elif arm=='random2':
            order=rows.copy();random.Random(sol.seed*100000+s).shuffle(order)
        else:assert arm=='look2';order=rows
        if arm in ('learned','terminal'):return order[0][0],[]
        candidates=order if arm=='look2' else order[:2];scores=[]
        for a,cs,_,_ in candidates:
            self.stats['look2_candidates']+=1;nt=[c for c in cs if not sol.leaf(c)];cost=sol.mass(s)+sum(sol.mass(c) for c in nt);risk=F(0)
            for c in nt:
                self.stats['second_scores']+=len(sol.opts(c))
                risk+=sum(sol.impurity(z) for z in sol.children(c,sol.gini(c)))
            scores.append((cost,risk,a))
        return min(scores)[2],[a for a,_,_,_ in candidates]
    def evaluate(self):
        sol=self.sol;rows=[];start=time.process_time()
        def walk(s):
            if sol.leaf(s):rows.append(dict(mask=hex(s),label=sol.parts[next(i for i,m in enumerate(sol.labels) if s&m==s)]));return 0,0
            a,short=self.pick(s);rows.append(dict(mask=hex(s),cell=a,shortlist=short));vs=[walk(c) for c in sol.children(s,a)]
            return sol.mass(s)+sum(v[0] for v in vs),1+max(v[1] for v in vs)
        value,worst=walk(sol.full);elapsed=time.process_time()-start
        return dict(tree=rows,total=value,worst=worst,stats=dict(self.stats),cpu=elapsed)


def evaluate(root,model):
    out={}
    for prior in PRIORS:
        sol=weighted.Solver(root['k'],root['o'],prior,root['seed']);mass=sol.mass(sol.full);opt=sol.dp(sol.full)[0];worst=sol.dp(sol.full)[1];sol.clear();arms={}
        for arm in ARMS:
            sol=weighted.Solver(root['k'],root['o'],prior,root['seed']);v=Policy(sol,arm,model).evaluate();v['mean']=str(F(v['total'],mass));v['regret']=str(F(v['total']-opt,mass));arms[arm]=v;sol.clear()
        out[prior]=dict(mass=mass,opt=opt,worst=worst,arms=arms)
    return dict(root=root,reports=out)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--per',type=int,default=8);a=ap.parse_args();p=a.out;p.mkdir(parents=True,exist_ok=True)
    manifest=roots(a.per);manifest_path=p/'manifest.json';train_path=p/'train.json';receipt_path=p/'receipt.json'
    if manifest_path.exists():assert json.loads(manifest_path.read_text())==json.loads(json.dumps(manifest))
    else:manifest_path.write_text(json.dumps(manifest,separators=(',',':'))+'\n')
    dev=[r for r in manifest if r['split']=='dev'];confirm=[r for r in manifest if r['split']=='confirm']
    if train_path.exists():
        saved=json.loads(train_path.read_text());assert saved['source_sha256']==sha(__file__);retained=saved['records'];split=saved['split_audit']
    else:
        records=[]
        for i,r in enumerate(dev):records.extend(collect(r));print('collect',i+1,len(records),flush=True)
        retained,split=contamination(records,confirm);print('decontamination',split,'retained',len(retained),flush=True)
        train_path.write_text(json.dumps(dict(records=retained,split_audit=split,source_sha256=sha(__file__)),separators=(',',':'))+'\n')
    model=fit(retained);print('fitted',len(retained),flush=True)
    header=dict(source_sha256=sha(__file__),train_sha256=sha(train_path),manifest_sha256=sha(manifest_path))
    if receipt_path.exists():
        data=json.loads(receipt_path.read_text());reports=data.pop('reports');assert data==header and [r['root'] for r in reports]==confirm[:len(reports)]
    else:reports=[]
    for r in confirm[len(reports):]:
        reports.append(evaluate(r,model));tmp=p/'receipt.tmp';tmp.write_text(json.dumps(dict(reports=reports,**header),separators=(',',':'))+'\n');tmp.replace(receipt_path);print('test',len(reports),r['seed'],flush=True)

if __name__=='__main__':main()
