"""GAME-COMP-08: canonical resets and binary transition learning."""
import argparse, hashlib, itertools, json, random, time
from pathlib import Path
import numpy as np
import torch
from torch import nn
import game_comp05 as g

PREFIX=(0,4,8); H=(0,1,2,4,8,16,32); K=(0,1,2,4,8)
BACKBONE_STEPS=1800; BRIDGE_STEPS=700; BINARY_STEPS=1800


def roots():
    rng=random.Random(70800); edges=list(itertools.combinations(range(g.B),2)); seen=set(); out={}
    for split,n in [('train',8),('dev',3),('confirm',4)]:
        group=[]
        for _ in range(10000):
            if len(group)==n: break
            e=sorted(rng.sample(edges,7)); reached={0}
            for _ in range(g.B):
                for i,j in e:
                    if i in reached or j in reached: reached.update((i,j))
            if len(reached)!=g.B: continue
            c=g.canon(e)
            if c in seen: continue
            seen.add(c); menu=sorted(g.IDS[a] for i,j in e for a in [('xor',i,j),('xor',j,i),('swap',i,j)])
            group.append(dict(id=g.digest(e),edges=e,canonical=c,menu=menu))
        assert len(group)==n; out[split]=group
    assert set().union(*(set(r['menu']) for r in out['train']))==set(range(len(g.A)))
    return out


class Bridge(nn.Module):
    def __init__(self):
        super().__init__(); self.net=nn.Sequential(nn.Linear(g.B,96),nn.Tanh(),nn.Linear(96,g.WIDTH),nn.Tanh())
    def forward(self,x): return self.net(x.float()*2-1)


class Binary(nn.Module):
    def __init__(self):
        super().__init__(); self.net=nn.Sequential(nn.Linear(g.B+len(g.A),128),nn.ReLU(),nn.Linear(128,128),nn.ReLU(),nn.Linear(128,g.B))
    def forward(self,x,a): return self.net(torch.cat([x.float()*2-1,nn.functional.one_hot(a,len(g.A)).float()],1))


def train_aux(m,group,seed,kind):
    torch.manual_seed(seed); rng=np.random.default_rng(seed); enc=Bridge() if kind=='bridge' else Binary()
    opt=torch.optim.AdamW(enc.parameters(),lr=.003); menus=np.array([r['menu'] for r in group]); width=menus.shape[1]
    m.requires_grad_(False)
    for _ in range(BRIDGE_STEPS if kind=='bridge' else BINARY_STEPS):
        x=g.bits(rng.integers(64,size=g.BATCH)); ids=rng.integers(len(menus),size=g.BATCH)
        def action(): return torch.tensor(menus[ids,rng.integers(width,size=g.BATCH)])
        if kind=='bridge':
            h=enc(x); y=x; loss=nn.functional.binary_cross_entropy_with_logits(m.head(h),y.float()); reg=nn.functional.mse_loss(h,m.initial(x))
            for _ in range(4):
                a=action(); h=m.advance(h,a); y=g.physical(y,a)
                loss=loss+nn.functional.binary_cross_entropy_with_logits(m.head(h),y.float())
            loss=loss/5+.1*reg
        else:
            a=action(); loss=nn.functional.binary_cross_entropy_with_logits(enc(x,a),g.physical(x,a).float())
        opt.zero_grad(); loss.backward(); opt.step()
    return enc.eval()


def packed(x): return (x.long()*(1<<torch.arange(g.B))).sum(1).tolist()


def evaluate(m,bridge,binary,group,seed):
    totals={}; detail={}; timing={}; rng=np.random.default_rng(seed)
    for root in group:
        for p in PREFIX:
            for _ in range(4):
                prefix=tuple(map(int,rng.choice(root['menu'],p))); word=tuple(map(int,rng.choice(root['menu'],32)))
                src=np.arange(64); x=g.bits(src); h=m.word(m.initial(x),prefix)
                true=g.bits([g.word(int(s),prefix) for s in src]); dec=(m.head(h)>0).long()
                ds=np.array([1<<int(j) if i%2==0 else (1<<int(j))|(1<<((int(j)+1)%g.B)) for i,j in enumerate(rng.integers(g.B,size=64))])
                donor=src^np.array([g.word(int(d),prefix[::-1]) for d in ds]); dh=m.word(m.initial(g.bits(donor)),prefix)
                delta=g.bits(ds); truth=torch.cat([true,true^delta]); code=torch.cat([dec,dec^delta])
                assert packed(true^delta)==[g.word(int(s),prefix) for s in donor]
                truths=[truth]
                for a in word: truths.append(g.physical(truths[-1],torch.full((128,),a,dtype=torch.long)))
                assert packed(truths[-1])==[g.word(int(s),word) for s in packed(truth)]
                arms={'continuous_donor':('latent',None,0,torch.cat([h,dh])),'no_edit':('latent',None,0,torch.cat([h,h])),
                      'binary_learned':('binary',None,0,code),'binary_exact':('exact',None,0,code),'oracle':('exact',None,0,truth)}
                for name,enc in [('original',m.initial),('bridge',bridge)]:
                    for k in K: arms[f'{name}_k{k}']=('latent',enc,k,enc(code))
                for arm,(typ,enc,k,state) in arms.items():
                    start=time.perf_counter(); prev=None
                    for t in range(33):
                        if t:
                            a=torch.full((128,),word[t-1],dtype=torch.long)
                            if typ=='latent':
                                state=m.advance(state,a)
                                if k and t%k==0: state=enc((m.head(state)>0).long())
                            elif typ=='binary': state=(binary(state,a)>0).long()
                            else: state=g.physical(state,a)
                        y=(m.head(state)>0).long() if typ=='latent' else state; ok=y==truths[t]; whole=ok.all(1)
                        if t in H:
                            for mode,sl in [('clean',slice(0,64)),('edit',slice(64,128))]:
                                aok=ok[sl]; wok=whole[sl]; values=dict(bits=aok.numel(),correct=int(aok.sum()),cases=len(wok),whole=int(wok.sum()))
                                if enc is not None: values['cycle_bits']=int(((m.head(enc(y[sl]))>0)==y[sl].bool()).sum())
                                if prev is not None: values.update(lost=int((prev[sl]&~wok).sum()),recovered=int((~prev[sl]&wok).sum()))
                                g.add(totals.setdefault(arm,{}).setdefault(mode,{}).setdefault(str(t),{}),values)
                                g.add(detail.setdefault(root['id'],{}).setdefault(str(p),{}).setdefault(arm,{}).setdefault(mode,{}).setdefault(str(t),{}),values)
                        if typ=='exact' and prev is not None: assert torch.equal(prev,whole)
                        prev=whole
                    timing[arm]=timing.get(arm,0.)+time.perf_counter()-start
    return dict(totals=totals,details=detail,seconds_including_scoring=timing)


def select(dev):
    def score(arm):
        scores=[]
        for r in dev['details'].values():
            v=[p[arm][mode][str(t)] for p in r.values() for mode in ('clean','edit') for t in (8,16,32)]
            scores.append(sum(x['whole'] for x in v)/sum(x['cases'] for x in v))
        return sum(scores)/len(scores)
    return {name:max(K,key=lambda k:(score(f'{name}_k{k}'),k==0,k)) for name in ('original','bridge')}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seed',type=int,required=True); ap.add_argument('--out',type=Path,required=True); a=ap.parse_args()
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True); groups=roots(); start=time.perf_counter(); g.STEPS=BACKBONE_STEPS
    m=g.train(a.seed,groups['train']); print('backbone',a.seed,flush=True)
    bridge=train_aux(m,groups['train'],a.seed+1,'bridge'); binary=train_aux(m,groups['train'],a.seed+2,'binary'); print('aux',a.seed,flush=True)
    with torch.no_grad():
        xs=g.bits(range(64)); yy=[]; tt=[]
        for i in range(len(g.A)):
            aa=torch.full((64,),i,dtype=torch.long); yy.append(binary(xs,aa)>0); tt.append(g.physical(xs,aa).bool())
        eq=torch.cat(yy)==torch.cat(tt); census=dict(bits=eq.numel(),correct=int(eq.sum()),states=eq.shape[0],whole=int(eq.all(1).sum()))
        dev=evaluate(m,bridge,binary,groups['dev'],a.seed+1000); choice=select(dev); confirm=evaluate(m,bridge,binary,groups['confirm'],a.seed+2000)
    result=dict(seed=a.seed,groups=groups,manifest_sha256=g.digest(groups),choice=choice,binary_census=census,dev=dev,confirm=confirm,steps=dict(backbone=BACKBONE_STEPS,bridge=BRIDGE_STEPS,binary=BINARY_STEPS),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),base_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest(),torch=torch.__version__,numpy=np.__version__,elapsed_seconds=time.perf_counter()-start)
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(result,indent=2)+'\n'); print('done',a.seed,choice,census,flush=True)


if __name__=='__main__': main()
