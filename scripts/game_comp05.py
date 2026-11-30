"""GAME-COMP-05: CPU action-conditioned transport, topology-disjoint roots."""
import argparse, hashlib, itertools, json, random
from pathlib import Path
import numpy as np
import torch
from torch import nn

B, WIDTH, STEPS, BATCH = 6, 48, 1800, 128
SEEDS=(70511,70512,70513)
DEPTHS=(0,2,4)
ITERS=(1,3,6)
A=tuple((op,i,j) for op in ('xor','swap') for i in range(B) for j in range(B)
        if i!=j and (op=='xor' or i<j))
IDS={a:i for i,a in enumerate(A)}
OP,I,J=map(torch.tensor,zip(*[(int(op=='swap'),i,j) for op,i,j in A]))

def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def canon(e):return min(tuple(sorted(tuple(sorted((p[i],p[j]))) for i,j in e)) for p in itertools.permutations(range(B)))
def roots():
    rng=random.Random(70500); edges=list(itertools.combinations(range(B),2));seen=set();out={}
    for split,n in [('train',8),('dev',3),('confirm',4)]:
        group=[]
        while len(group)<n:
            e=sorted(rng.sample(edges,8));reached={0}
            for _ in range(B):
                for i,j in e:
                    if i in reached or j in reached:reached.update((i,j))
            if len(reached)!=B:continue
            c=canon(e)
            if c in seen:continue
            seen.add(c);menu=sorted(IDS[a] for i,j in e for a in [('xor',i,j),('xor',j,i),('swap',i,j)])
            group.append({'id':digest(e),'edges':e,'canonical':c,'menu':menu})
        out[split]=group
    assert set().union(*(set(r['menu']) for r in out['train']))==set(range(len(A)))
    return out

def physical(x,a):
    y=x.clone();r=torch.arange(len(x));i=I[a];j=J[a];swap=OP[a].bool();u=x[r,i];v=x[r,j]
    y[r,i]=torch.where(swap,v,u^v);y[r,j]=torch.where(swap,u,v);return y

def step(x,a):
    op,i,j=A[a]
    if op=='xor':return x^(((x>>j)&1)<<i)
    return x^((((x>>i)^(x>>j))&1)*((1<<i)|(1<<j)))
def word(x,w):
    for a in w:x=step(x,a)
    return x
def row(w,i):return sum(((word(1<<j,w)>>i)&1)<<j for j in range(B))
def add_basis(b,v):
    for p in sorted(b,reverse=True):
        if v>>p&1:v^=b[p]
    if not v:return False
    b[v.bit_length()-1]=v;return True

def plan(root):
    rng=random.Random(int(root['id'][:12],16));c=[((a,),i) for a in root['menu'] for i in range(B)];rng.shuffle(c)
    basis={};qs=[]
    for w,i in c:
        v=row(w,i)
        if add_basis(basis,v):qs.append((w,i,v))
    assert len(qs)==B
    ew=[]
    for length in (2,4):
        s=set()
        while len(s)<4:s.add(tuple(rng.choice(root['menu']) for _ in range(length)))
        ew.extend(sorted(s))
    eq=[(w,i,row(w,i)) for w in ew for i in range(B)]
    prefixes={d:tuple(rng.choice(root['menu']) for _ in range(d)) for d in DEPTHS}
    assert not set(w for w,_,_ in qs)&set(w for w,_,_ in eq)
    return qs,eq,prefixes

class Model(nn.Module):
    def __init__(self):
        super().__init__();self.enc=nn.Linear(B,WIDTH);self.cell=nn.GRUCell(len(A),WIDTH);self.head=nn.Linear(WIDTH,B)
    def initial(self,x):return self.enc(x.float()*2-1).tanh()
    def advance(self,h,a):
        if isinstance(a,int):a=torch.full((len(h),),a,dtype=torch.long)
        return self.cell(nn.functional.one_hot(a,len(A)).float(),h)
    def word(self,h,w):
        for a in w:h=self.advance(h,a)
        return h
    def queries(self,h,qs):
        cache={};out=[]
        for w,i,_ in qs:
            if w not in cache:cache[w]=self.head(self.word(h,w))
            out.append(cache[w][:,i])
        return torch.stack(out,1)

def train(seed,group):
    torch.manual_seed(seed);rng=np.random.default_rng(seed);m=Model();opt=torch.optim.AdamW(m.parameters(),lr=.003)
    menus=np.array([r['menu'] for r in group]);width=menus.shape[1]
    for s in range(STEPS):
        x=torch.tensor(rng.integers(0,2,(BATCH,B)),dtype=torch.long);ids=rng.integers(len(menus),size=BATCH);h=m.initial(x);y=x
        loss=nn.functional.binary_cross_entropy_with_logits(m.head(h),y.float())
        for _ in range(4):
            a=torch.tensor(menus[ids,rng.integers(width,size=BATCH)]);h=m.advance(h,a);y=physical(y,a)
            loss=loss+nn.functional.binary_cross_entropy_with_logits(m.head(h),y.float())
        opt.zero_grad();(loss/5).backward();opt.step()
    return m.eval()

def bits(x):return torch.tensor([[(int(s)>>i)&1 for i in range(B)] for s in x],dtype=torch.long)
def jac(m,h,qs):
    with torch.enable_grad():
        u=h.detach().requires_grad_(True);y=m.queries(u,qs)
        J=torch.stack([torch.autograd.grad(y[:,i].sum(),u,retain_graph=i+1<len(qs))[0] for i in range(len(qs))],1)
    return y.detach(),J.detach()
def cap(d,r):return d*(r/d.norm(dim=1,keepdim=True).clamp_min(1e-9)).clamp(max=1)
def match(n,d):return n*d.norm(dim=1,keepdim=True)/n.norm(dim=1,keepdim=True).clamp_min(1e-9)
def edit(m,h,qs,target,r,iters):
    u=h.clone();out={}
    for i in range(1,max(iters)+1):
        y,J=jac(m,u,qs);gram=J@J.transpose(1,2)+.05*torch.eye(len(qs))
        d=(J.transpose(1,2)@torch.linalg.solve(gram,(target-y).unsqueeze(-1))).squeeze(-1)
        u=h+cap(u+d-h,r)
        if i in iters:out[i]=u.clone()
    return out

def radii(m,group):
    rng=random.Random(70510);xs=list(range(1<<B));out={}
    with torch.no_grad():
        for d in DEPTHS:
            ns=[]
            for root in group:
                w=tuple(rng.choice(root['menu']) for _ in range(d));h=m.word(m.initial(bits(xs)),w)
                for j in range(B):
                    inv=word(1<<j,w[::-1]);ns.extend((h-h[[s^inv for s in xs]]).norm(dim=1).tolist())
            out[d]=1.5*float(np.median(ns))
    return out

def prepare(root,d,rng):
    qs,eq,p=plan(root);prefix=p[d];src=np.tile(rng.choice(1<<B,12,replace=False),B);js=np.repeat(np.arange(B),12)
    donor=src^np.array([word(1<<int(j),prefix[::-1]) for j in js]);state=np.array([word(int(x),prefix) for x in src]);dst=state^(1<<js)
    assert np.array_equal(dst,[word(int(x),prefix) for x in donor])
    mask=torch.tensor([[(v>>int(j))&1 for _,_,v in qs] for j in js],dtype=torch.bool)
    def truth(xs):return torch.tensor([[(int(x)&v).bit_count()&1 for _,_,v in eq] for x in xs],dtype=torch.bool)
    clean,cf=truth(state),truth(dst);novel=torch.tensor([v not in {q for _,_,q in qs} for _,_,v in eq])
    # Cross-check mask oracle using direct word replay for every query and case.
    for xs,ys in [(state,clean),(dst,cf)]:
        replay=torch.tensor([[(word(int(x),w)>>i)&1 for w,i,_ in eq] for x in xs],dtype=torch.bool)
        assert torch.equal(replay,ys)
    return src,donor,prefix,qs,mask,eq,clean,cf,novel

def count(base,pred,clean,cf,novel):
    eligible=base==clean;changed=clean!=cf;good=pred==cf;a=eligible&changed;u=eligible&~changed;ev=a.any(1)
    return dict(cases=len(base),clean_correct=int(eligible.sum()),bits=base.numel(),affected_eligible=int(a.sum()),affected_correct=int((good&a).sum()),unaffected_eligible=int(u.sum()),unaffected_correct=int((good&u).sum()),novel_affected_eligible=int((a&novel).sum()),novel_affected_correct=int((a&novel&good).sum()),joint_eligible=int(ev.sum()),joint_correct=int((ev&(good|~eligible).all(1)).sum()),all_correct=int(good.sum()))
def add(dst,src):
    for k,v in src.items():dst[k]=dst.get(k,0)+v

def collect(m,group,r,seed,choice=None):
    out={};rng=np.random.default_rng(seed)
    with torch.no_grad():
        for root in group:
            rr={};out[root['id']]=rr
            for d in DEPTHS:
                src,donor,prefix,qs,mask,eq,clean,cf,novel=prepare(root,d,rng)
                h=m.word(m.initial(bits(src)),prefix);hd=m.word(m.initial(bits(donor)),prefix)
                base=m.queries(h,eq)>0;y,J=jac(m,h,qs);target=torch.where(mask,-y,y)
                snaps=edit(m,h,qs,target,r[d],ITERS if choice is None else (choice,));arms={'no_patch':h,'whole_donor':hd}
                if choice is None:arms.update({f'free_{i}':z for i,z in snaps.items()})
                else:
                    z=snaps[choice];delta=z-h;noise=torch.tensor(rng.normal(size=delta.shape),dtype=h.dtype)
                    null=noise-(torch.linalg.pinv(J)@(J@noise.unsqueeze(-1))).squeeze(-1)
                    wrong=torch.roll(mask,shifts=12,dims=0)
                    w=edit(m,h,qs,torch.where(wrong,-y,y),r[d],(choice,))[choice]
                    arms.update(free=z,random=h+match(noise,delta),null=h+match(null,delta),wrong_target=h+match(w-h,delta))
                rr[str(d)]={}
                for name,z in arms.items():
                    a=count(base,m.queries(z,eq)>0,clean,cf,novel);a['patch_norm_sum']=float((z-h).norm(dim=1).sum());a['objective_sign_correct']=int(((m.queries(z,qs)>0)==(target>0)).sum());a['objective_sign_total']=target.numel();rr[str(d)][name]=a
    return out

def aggregate(out):
    totals={}
    for root in out.values():
        for d in root.values():
            for arm,a in d.items():add(totals.setdefault(arm,{}),a)
    return totals

def choose(dev):
    def score(i):
        vs=[aggregate({'r':r})[f'free_{i}'] for r in dev.values()]
        return sum(v['joint_correct']/max(1,v['joint_eligible']) for v in vs)/len(vs)
    return max(ITERS,key=lambda i:(score(i),-i))
def run(seed,groups):
    m=train(seed,groups['train']);r=radii(m,groups['train']);dev=collect(m,groups['dev'],r,seed+1000);choice=choose(dev)
    confirm=collect(m,groups['confirm'],r,seed+2000,choice)
    return dict(seed=seed,radii=r,choice=choice,dev=dev,confirm=confirm,totals=aggregate(confirm))

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--seeds',type=int,nargs='+',default=SEEDS);a=p.parse_args()
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);groups=roots()
    # Exhaustive one-action agreement between integer and batched simulator.
    xs=list(range(1<<B))
    for i in range(len(A)):
        assert torch.equal(physical(bits(xs),torch.full((len(xs),),i)),bits([step(x,i) for x in xs]))
    out=dict(groups=groups,root_manifest_sha256=digest(groups),runs=[],source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),torch=torch.__version__,numpy=np.__version__)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    for seed in a.seeds:
        r=run(seed,groups);out['runs'].append(r);print(seed,r['choice'],json.dumps(r['totals']),flush=True)
        totals={}
        for rr in out['runs']:
            for arm,v in rr['totals'].items():add(totals.setdefault(arm,{}),v)
        out['totals']=totals;a.out.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
