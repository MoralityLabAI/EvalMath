"""Compile observation-equivalence labels into a verified neural code and transition."""
import argparse, hashlib, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import torch
from torch import nn
import numpy as np
import game_comp09 as g

STEPS=800

def refine(T,o):
    # Reference uses only the raw output/transition table; ignores hidden basis.
    p=o.tolist()
    while True:
        ids={}; q=[ids.setdefault((p[x],*(p[T[a,x]] for a in range(g.A))),len(ids)) for x in range(g.N)]
        if q==p: return np.array(q)
        p=q

def bitvec(xs,k):
    return torch.tensor([[(int(x)>>i)&1 for i in range(k)] for x in xs],dtype=torch.float32)

def masks(bits):
    return (bits.long()*(1<<torch.arange(bits.shape[1]))).sum(1).numpy()

def run(job):
    r,seed=job; torch.set_num_threads(1); torch.manual_seed(seed+500)
    T,o,q,_,counts,_=g.world(r,seed); p=refine(T,o); k=(len(set(p))-1).bit_length(); n=1<<k
    assert k==r and np.array_equal(p[:,None]==p[None,:],q[:,None]==q[None,:])
    # Label IDs are first-occurrence partition indices, not physical semantic coordinates.
    qt=np.full((g.A,n),-1); qo=np.full(n,-1)
    for x in range(g.N):
        c=p[x]; assert qo[c] in (-1,o[x]); qo[c]=o[x]
        for a in range(g.A):
            nxt=p[T[a,x]]; assert qt[a,c] in (-1,nxt); qt[a,c]=nxt
    assert min(qt.flat)>=0 and min(qo)>=0
    X=bitvec(range(g.N),g.B)*2-1; Y=bitvec(p,k)
    Z=bitvec(np.tile(np.arange(n),g.A),k)*2-1; actions=torch.arange(g.A).repeat_interleave(n)
    V=torch.cat([Z,nn.functional.one_hot(actions,g.A).float()],1); W=bitvec(qt.ravel(),k)
    enc=nn.Sequential(nn.Linear(g.B,48),nn.Tanh(),nn.Linear(48,48),nn.Tanh(),nn.Linear(48,k))
    trans=nn.Sequential(nn.Linear(k+g.A,48),nn.Tanh(),nn.Linear(48,k))
    dec=nn.Sequential(nn.Linear(k,24),nn.Tanh(),nn.Linear(24,1)); sem=bitvec(range(n),k)*2-1; y=torch.tensor(qo,dtype=torch.float32)
    opt=torch.optim.AdamW(list(enc.parameters())+list(trans.parameters())+list(dec.parameters()),lr=.006)
    for _ in range(STEPS):
        loss=nn.functional.binary_cross_entropy_with_logits(enc(X),Y)+nn.functional.binary_cross_entropy_with_logits(trans(V),W)+nn.functional.binary_cross_entropy_with_logits(dec(sem).squeeze(1),y)
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        ep=masks(enc(X)>0); tp=masks(trans(V)>0).reshape(g.A,n); dp=(dec(sem).squeeze(1)>0).numpy()
    errors=dict(encoder=int(np.sum(ep!=p)),transition=int(np.sum(tp!=qt)),decoder=int(np.sum(dp!=qo)))
    # Sparse correction tables compiled from exhaustive verification, not hidden labels at runtime.
    er={int(i):int(p[i]) for i in np.flatnonzero(ep!=p)}; tr={(int(a),int(c)):int(qt[a,c]) for a,c in zip(*np.where(tp!=qt))}; dr={int(c):int(qo[c]) for c in np.flatnonzero(dp!=qo)}
    ec=np.array([er.get(i,v) for i,v in enumerate(ep)]); tc=np.array([[tr.get((a,c),v) for c,v in enumerate(row)] for a,row in enumerate(tp)]); dc=np.array([dr.get(c,v) for c,v in enumerate(dp)])
    assert np.array_equal(ec,p) and np.array_equal(tc,qt) and np.array_equal(dc,qo)
    assert np.array_equal(dc[ec],o) and all(np.array_equal(tc[a,ec],ec[T[a]]) for a in range(g.A))
    # Independent word replay, shared with the first campaign's seeded panel.
    words=np.random.default_rng(seed+300).integers(g.A,size=(32,32)); raw=repair=0
    for w in words:
        x=np.arange(g.N); z=ep.copy(); zz=ec.copy(); ok=dp[z]==o[x]; good=dc[zz]==o[x]
        for a in w:
            x=T[a,x]; z=tp[a,z]; zz=tc[a,zz]; ok&=dp[z]==o[x]; good&=dc[zz]==o[x]
        raw+=int(ok.sum()); repair+=int(good.sum())
    assert repair==2048
    result=dict(rank=r,seed=seed,classes=n,horizon_counts=counts,errors=errors,raw_exact=not any(errors.values()),raw_prefix32=raw,repaired_prefix32=repair,correction_entries=sum(errors.values()),quotient_transition_cells=g.A*n,quotient_observation_cells=n,physical_encoder_cells=g.N)
    print(result,flush=True);return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with ProcessPoolExecutor(max_workers=3) as pool: results=list(pool.map(run,[(r,70900+r*10+i) for r in (2,3,5) for i in (1,2)]))
    a.out.write_text(json.dumps(dict(results=results,steps=STEPS,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),base_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest()),indent=2)+'\n')
if __name__=='__main__':main()
