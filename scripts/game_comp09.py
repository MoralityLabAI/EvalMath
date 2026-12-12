"""GAME-COMP-09: unknown binary quotient discovery, CPU only."""
import argparse, hashlib, json, random, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
from torch import nn

B,N,A,STEPS,H=6,64,3,400,4
ARMS=('plain','behavior','narrow','wide','continuous')

def world(r,seed):
    rng=random.Random(seed); rows=[1<<i for i in range(B)]
    for _ in range(48):
        i,j=rng.sample(range(B),2); rows[i]^=rows[j]
    rng.shuffle(rows)
    def enc(x): return sum(((v&x).bit_count()%2)<<i for i,v in enumerate(rows))
    inv={enc(x):x for x in range(N)}; assert len(inv)==N
    def action(y,a):
        z=y
        if a==0:
            for i in range(r): z=(z&~(1<<i))|(((y>>((i+1)%r))&1)<<i)
        elif a==1: z^=(y>>1)&1
        else: z^=(y&1)<<r
        if a!=2 and r+1<B: z^=((y>>r)&1)<<(r+1)
        return z
    T=np.array([[inv[action(enc(x),a)] for x in range(N)] for a in range(A)])
    o=np.array([enc(x)&1 for x in range(N)])
    p=o.tolist(); counts=[len(set(p))]
    while True:
        ids={}; q=[ids.setdefault((p[x],*(p[T[a,x]] for a in range(A))),len(ids)) for x in range(N)]
        if q==p: break
        p=q; counts.append(len(set(p)))
    q=np.array(p); assert len(set(q))==1<<r
    s=np.arange(N); sig=np.zeros(N,dtype=int)
    for i in range(B): sig|=o[s]<<i; s=T[0,s]
    assert np.array_equal(q[:,None]==q[None,:],sig[:,None]==sig[None,:])
    assert all(len(set(t))==N for t in T)
    return T,o,q,sig,counts,rows

class Net(nn.Module):
    def __init__(self,k,cont):
        super().__init__(); self.cont=cont
        self.enc=nn.Sequential(nn.Linear(B,48),nn.Tanh(),nn.Linear(48,k))
        self.trans=nn.Sequential(nn.Linear(k+A,48),nn.Tanh(),nn.Linear(48,k))
        self.out=nn.Sequential(nn.Linear(k,24),nn.Tanh(),nn.Linear(24,1))
    def code(self,z):
        s=z.tanh()
        return s if self.cont else s+(torch.where(s>=0,1.,-1.)-s).detach()
    def E(self,x): return self.code(self.enc(x))
    def T(self,z,a): return self.code(self.trans(torch.cat([z,nn.functional.one_hot(a,A).float()],1)))
    def D(self,z): return self.out(z).squeeze(1)

def fit(job):
    r,seed,arm=job; torch.set_num_threads(1); torch.manual_seed(seed+100); rng=np.random.default_rng(seed+200)
    T,o,q,sig,counts,rows=world(r,seed); t=torch.tensor(T); obs=torch.tensor(o,dtype=torch.float32)
    X=torch.tensor([[2*((x>>i)&1)-1 for i in range(B)] for x in range(N)],dtype=torch.float32)
    k=r-1 if arm=='narrow' else r+1 if arm=='wide' else r
    m=Net(k,arm=='continuous'); opt=torch.optim.AdamW(m.parameters(),lr=.006)
    eq=torch.tensor(sig[:,None]==sig[None,:]); neq=~eq
    for _ in range(STEPS):
        zall=m.E(X); idx=torch.arange(N); z=zall
        loss=nn.functional.binary_cross_entropy_with_logits(m.D(z),obs); align=0.
        for j in range(H):
            a=torch.tensor(rng.integers(A,size=N)); idx=t[a,idx]; z=m.T(z,a)
            loss=loss+nn.functional.binary_cross_entropy_with_logits(m.D(z),obs[idx]); align=align+(z-zall[idx]).square().mean()
        objective=loss/(H+1)+.2*align/H
        if arm in ('behavior','narrow','wide'):
            d=(zall[:,None,:]-zall[None,:,:]).square().mean(-1)/4
            objective=objective+.75*(d[eq].mean()+torch.relu(1./k-d[neq]).mean())
        opt.zero_grad(); objective.backward(); opt.step()
    m.eval()
    with torch.no_grad():
        z=m.E(X); y=(m.D(z)>0).numpy(); pred=[]; closure=[]
        for a in range(A):
            zz=m.T(z,torch.full((N,),a)); pred.append((m.D(zz)>0).numpy()); closure.append((zz==z[t[a]]).all(1).numpy())
        bits=((z>0).long()*(1<<torch.arange(k))).sum(1).numpy()
        same=bits[:,None]==bits[None,:]; truth=q[:,None]==q[None,:]
        bad_obs=int((same&(o[:,None]!=o[None,:])).sum())
        bad_trans=sum(int((same&(bits[T[a]][:,None]!=bits[T[a]][None,:])).sum()) for a in range(A))
        merge=int((same&~truth).sum()); split=int((~same&truth).sum())
        words=np.random.default_rng(seed+300).integers(A,size=(32,32)); hist={str(i):[0,0] for i in (0,1,2,4,8,16,32)}
        for w in words:
            idx=torch.arange(N); zz=z; alive=torch.ones(N,dtype=torch.bool)
            for j in range(33):
                if j: a=int(w[j-1]); idx=t[a,idx]; zz=m.T(zz,torch.full((N,),a))
                correct=(m.D(zz)>0)==obs[idx].bool(); alive&=correct
                if str(j) in hist: hist[str(j)][0]+=int(correct.sum()); hist[str(j)][1]+=int(alive.sum())
        exact=not m.cont and bad_obs==bad_trans==0 and np.all(y==o) and np.all(closure)
        assert not exact or all(v==[2048,2048] for v in hist.values())
        result=dict(rank=r,seed=seed,arm=arm,width=k,classes=int(len(set(bits))),refinement_counts=counts,rows=rows,
                    obs_correct=int((y==o).sum()),one_step_correct=int((np.array(pred)==o[T]).sum()),closure_correct=int(np.sum(closure)),
                    false_merge_pairs=merge,false_split_pairs=split,obs_collision_pairs=bad_obs,transition_collision_pairs=bad_trans,
                    exact=bool(exact),horizons=hist,params=sum(p.numel() for p in m.parameters()))
    print(r,seed,arm,result['classes'],result['exact'],hist['32'],flush=True)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
    jobs=[(r,70900+r*10+i,arm) for r in (2,3,5) for i in (1,2) for arm in ARMS]
    start=time.perf_counter(); results=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for res in pool.map(fit,jobs):
            results.append(res);a.out.write_text(json.dumps(dict(results=results,steps=STEPS,torch=torch.__version__,numpy=np.__version__,elapsed=time.perf_counter()-start,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2)+'\n')
if __name__=='__main__':main()
