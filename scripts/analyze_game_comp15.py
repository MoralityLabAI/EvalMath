"""Independent final certificate audit and development-only cost-policy fit."""
import argparse, hashlib, itertools, json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import sklearn
import game_comp15 as g
import game_comp10 as base
import game_comp11 as prior
import verify_game_comp13 as audit

PRICES=(0.,.05,.25,1.)
ORDER=('query','quadratic','prove','finish')

def available(case):return [a for a in ORDER if a in case['runs']]
def costs(case,a):
    r=case['runs'][a]
    return np.array([np.mean([v[k] for v in r]) for k in ('queries','nodes','seconds')])
def audit_data(data):
    counts=Counter(); cached=set(); dev=set();confirm=set()
    for root in data['roots']:
        t,o,p=root['table'],root['obs'],root['gold'];n=len(o);pairs=list(itertools.combinations(range(n),2))
        truth=audit.distinguish(t,o);assert truth=={(x,y) for x,y in pairs if p[x]!=p[y]}
        (dev if root['split']=='dev' else confirm).add(root['seed'])
        for case in root['cases']:
            prefix=case['prefix'];f=case['features'];orc=g.oracle_from(np.array(t),prefix);pred=prior.fit(orc,1)
            assert not len(orc.trace)!=len(prefix) and f==g.features(orc,pred,np.array(o))
            assert set(available(case))==({'query','quadratic','finish','prove'} if f['closed'] else {'query','quadratic','finish'})
            for a in available(case):
                runs=case['runs'][a]; assert len(runs)==data['reps'];assert [r['seed'] for r in runs]==[r['seed'] for r in case['runs']['query']]
                for run in runs:
                    assert run['action']==a and run['queries']==len(run['extension']) and 0<=run['nodes']<=g.CAP
                    trace=prefix+run['extension'];assert len(trace)<=252
                    k=[[-1]*n for _ in t]
                    for i,x,y in trace:
                        assert k[i][x]==-1 and y not in k[i] and t[i][x]==y;k[i][x]=y
                    q=run['partition'];assert truth=={(x,y) for x,y in pairs if q[x]!=q[y]}
                    key=(root['seed'],root['family'],tuple(q),tuple(tuple(row) for row in k))
                    if key not in cached:
                        forced,qo=audit.independent_forced(k,q,o);m=len(qo);target=set(itertools.combinations(range(m),2));assert all(o[x]==qo[q[x]] for x in range(n))
                        d=audit.distinguish(forced,qo)
                        if d==target:counts['forward_unique']+=1
                        else:
                            inv=[[-1]*m for _ in forced]
                            for i,row in enumerate(forced):
                                for x,y in enumerate(row):
                                    if y>=0:inv[i][y]=x
                            d=audit.distinguish(forced+inv,qo)
                            if d==target:counts['inverse_unique']+=1
                            else:
                                found,nodes=audit.coarsening_exists(k,q,d);assert not found
                                counts['coarsening_unique']+=1;counts['audit_nodes']+=nodes
                        cached.add(key)
                    counts['rollouts']+=1;counts['charged_extensions']+=run['queries'];counts['proof_nodes']+=run['nodes']
                    if run['proof_status']:counts['proof_'+run['proof_status']]+=1
            counts['decisions']+=1
        counts['roots']+=1
    assert not dev&confirm
    counts['unique_certificates']=len(cached);return dict(counts)

def samples(data,split):return [(root,c) for root in data['roots'] if root['split']==split for c in root['cases']]
def vector(case,keys):return [case['features'][k] for k in keys]
def fit(train,keys):
    models={}
    for a in ORDER[:-1]:
        data=[c for _,c in train if a in c['runs']]
        # Learn savings relative to the known exhaustive completion cost, plus proof nodes.
        y=[[252-c['features']['queries']-costs(c,a)[0],costs(c,a)[1]] for c in data]
        model=ExtraTreesRegressor(n_estimators=24,max_depth=4,min_samples_leaf=4,random_state=71599,n_jobs=1)
        model.fit([vector(c,keys) for c in data],y);models[a]=model
    return models

def pick(case,models,keys,price,policy):
    f=case['features'];opts=available(case)
    if policy=='query' or policy=='quadratic' or policy=='finish':return policy
    if policy=='adaptive':return 'quadratic' if f['low_contradictions'] else 'query'
    if policy=='proof_if_closed':return 'prove' if 'prove' in opts else pick(case,models,keys,price,'adaptive')
    if policy=='free_inverse':return 'prove' if 'prove' in opts and f['inverse_fraction']==1 else pick(case,models,keys,price,'adaptive')
    if policy=='hindsight':return min(opts,key=lambda a:(costs(case,a)[0]+price*costs(case,a)[1],ORDER.index(a)))
    if policy=='learned':
        remaining=252-f['queries'];est={'finish':remaining}
        for a in opts:
            if a=='finish':continue
            saving,nodes=models[a].predict([vector(case,keys)])[0]
            est[a]=remaining-np.clip(saving,0,remaining)+price*np.clip(nodes,0,g.CAP)
        return min(opts,key=lambda a:(est[a],ORDER.index(a)))
    raise ValueError(policy)

def metrics(items,models,keys,price):
    result={};policies=('query','quadratic','finish','adaptive','proof_if_closed','free_inverse','learned','hindsight')
    for policy in policies:
        sums=np.zeros(3);regret=0.;choices=Counter();by_root=defaultdict(list);by_family=defaultdict(list);wins=0
        for root,c in items:
            choice=pick(c,models,keys,price,policy);v=costs(c,choice);cost=v[0]+price*v[1]
            best=min(costs(c,a)[0]+price*costs(c,a)[1] for a in available(c));regret+=cost-best;wins+=abs(cost-best)<1e-9;sums+=v;choices[choice]+=1
            by_root[(root['seed'],root['family'])].append(cost);by_family[root['family']].append(cost)
        n=len(items);result[policy]=dict(cases=n,mean_queries=sums[0]/n,mean_nodes=sums[1]/n,mean_seconds=sums[2]/n,mean_cost=(sums[0]+price*sums[1])/n,mean_regret=regret/n,zero_regret=int(wins),choices=dict(choices),root_macro=float(np.mean([np.mean(v) for v in by_root.values()])),family_mean={k:float(np.mean(v)) for k,v in by_family.items()})
    return result

def export_dev(items,out):
    count=0
    with out.open('w') as f:
        for root,c in items:
            # No hidden table or family label in task input; only observed transcript.
            task=dict(kind='metareasoning',observations=root['obs'],known_transitions=c['prefix'],permutation_promise=True,available_actions=available(c),proof_node_cap=g.CAP,features=c['features'])
            target={a:{'rollouts':[{'queries':v['queries'],'proof_nodes':v['nodes'],'certificate_method':v['method']} for v in c['runs'][a]],'mean_queries':float(costs(c,a)[0]),'mean_proof_nodes':float(costs(c,a)[1])} for a in available(c)}
            record=dict(root=base.digest([root['seed'],root['family']]),task=task,target=target,evidence='audited finite continuation cost under fixed rollout policy; no global optimality claim')
            f.write(json.dumps(record,separators=(',',':'))+'\n');count+=1
    return count

def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--export',type=Path,required=True);a=p.parse_args()
    data=json.loads(a.receipt.read_text());assert len(data['roots'])==72
    counts=audit_data(data);print('audit',counts,flush=True)
    train,test=samples(data,'dev'),samples(data,'confirm');keys=list(train[0][1]['features']);models=fit(train,keys)
    result=dict(audit=counts,dev_cases=len(train),confirm_cases=len(test),features=keys,sklearn=sklearn.__version__,results={split:{str(price):metrics(items,models,keys,price) for price in PRICES} for split,items in [('dev',train),('confirm',test)]},export_records=export_dev(train,a.export),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),receipt_sha256=hashlib.sha256(a.receipt.read_bytes()).hexdigest(),export_sha256=hashlib.sha256(a.export.read_bytes()).hexdigest())
    a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:{p:round(v['mean_cost'],3) for p,v in vs.items()} for k,vs in result['results']['confirm'].items()},indent=2))
if __name__=='__main__':main()
