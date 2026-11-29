"""GAME-COMP-06: matched consistency training and transport-error census."""
import argparse, gzip, hashlib, itertools, json, random
from pathlib import Path
import numpy as np
import torch
from torch import nn
import game_comp05 as g

SEEDS=(70611,70612,70613)
WEIGHT=.35
STEPS=1800
ITERS=6


def roots():
    rng=random.Random(70600);edges=list(itertools.combinations(range(g.B),2))
    seen={tuple(r['canonical']) for r in g.roots()['confirm']};out={}
    for split,n in [('train',8),('dev',3),('confirm',4)]:
        group=[]
        while len(group)<n:
            e=sorted(rng.sample(edges,8));reached={0}
            for _ in range(g.B):
                for i,j in e:
                    if i in reached or j in reached:reached.update((i,j))
            if len(reached)!=g.B:continue
            c=g.canon(e)
            if c in seen:continue
            seen.add(c);menu=sorted(g.IDS[a] for i,j in e for a in [('xor',i,j),('xor',j,i),('swap',i,j)])
            group.append({'id':g.digest(e),'edges':e,'canonical':c,'menu':menu})
        out[split]=group
    assert set().union(*(set(r['menu']) for r in out['train']))==set(range(len(g.A)))
    return out


def consistency(logits,next_logits,a):
    # Stop-gradient semantic targets from the predecessor's thresholded readout.
    target=g.physical((logits.detach()>0).long(),a)
    return nn.functional.binary_cross_entropy_with_logits(next_logits,target.float())


def train(seed,group,arm):
    torch.manual_seed(seed);rng=np.random.default_rng(seed);m=g.Model();opt=torch.optim.AdamW(m.parameters(),lr=.003)
    menus=np.array([r['menu'] for r in group]);width=menus.shape[1]
    w=WEIGHT if arm=='consistent' else 0.
    for _ in range(STEPS):
        x=torch.tensor(rng.integers(0,2,(g.BATCH,g.B)),dtype=torch.long);ids=rng.integers(len(menus),size=g.BATCH)
        h=m.initial(x);y=x;logits=m.head(h);states=[h]
        loss=nn.functional.binary_cross_entropy_with_logits(logits,y.float());reg=0.
        for _ in range(4):
            a=torch.tensor(menus[ids,rng.integers(width,size=g.BATCH)]);h=m.advance(h,a);y=g.physical(y,a);p=m.head(h)
            loss=loss+nn.functional.binary_cross_entropy_with_logits(p,y.float());reg=reg+consistency(logits,p,a);logits=p;states.append(h)
        # Same extra perturbed branch and forward/backward graph for both arms.
        d=int(rng.integers(0,5));base=states[d];noise=torch.tensor(rng.normal(size=base.shape),dtype=base.dtype)
        h=base+noise/noise.norm(dim=1,keepdim=True).clamp_min(1e-9)*2.0;logits=m.head(h)
        for _ in range(2):
            a=torch.tensor(menus[ids,rng.integers(width,size=g.BATCH)]);h=m.advance(h,a);p=m.head(h)
            reg=reg+consistency(logits,p,a);logits=p
        opt.zero_grad();(loss/5+w*reg/6).backward();opt.step()
    return m.eval()


def coefficients(qs,eq):
    rows=[q[2] for q in qs];table={0:0}
    for i,v in enumerate(rows):table.update({u^v:m|(1<<i) for u,m in table.items()})
    assert len(table)==1<<len(rows)
    span=torch.tensor([v in table for _,_,v in eq]);alpha=torch.tensor([[(table.get(v,0)>>i)&1 for i in range(len(rows))] for _,_,v in eq],dtype=torch.int64)
    for a,(_,_,v),ok in zip(alpha,eq,span):
        if ok:
            z=0
            for i,bit in enumerate(a):
                if bit:z^=rows[i]
            assert z==v
    return span,alpha


def project(b,alpha):return (b.long()@alpha.T%2).bool()


def pack(t):
    return [int(sum(int(v)<<i for i,v in enumerate(row))) for row in t.tolist()]


def decomposition(base,pred,bc,pc,mask,clean,cf,span,alpha,novel):
    e=bc^pc^mask;t=base^pred^clean^cf
    c0=base^project(bc,alpha);c1=pred^project(pc,alpha);ce=c0^c1;be=project(e,alpha)
    assert torch.equal(t[:,span],(ce^be)[:,span])
    eligible=base==clean;affected=clean!=cf;good=pred==cf
    inside=span[None,:].expand_as(base);outside=~inside
    out={'basis_errors':int(e.sum()),'basis_bits':e.numel(),'identity_checks':int(inside.sum()),
         'clean_inconsistent':int((c0&inside).sum()),'edited_inconsistent':int((c1&inside).sum()),
         'continuation_only':int((ce&~be&inside).sum()),'basis_only':int((be&~ce&inside).sum()),
         'cancellation':int((be&ce&inside).sum()),'transport_errors_in_span':int((t&inside).sum())}
    for name,s in [('in',inside),('out',outside),('in_novel',inside&novel),('out_novel',outside&novel)]:
        a=eligible&affected&s;u=eligible&~affected&s
        out.update({name+'_affected_eligible':int(a.sum()),name+'_affected_correct':int((a&good).sum()),
                    name+'_unaffected_eligible':int(u.sum()),name+'_unaffected_correct':int((u&good).sum())})
    assert out['transport_errors_in_span']==out['continuation_only']+out['basis_only']
    return out


def collect(m,group,radii,seed,trace=None):
    totals={};by_root={};rng=np.random.default_rng(seed)
    with torch.no_grad():
        for root in group:
            rr=by_root.setdefault(root['id'],{})
            for d in g.DEPTHS:
                src,donor,prefix,qs,mask,eq,clean,cf,novel=g.prepare(root,d,rng)
                h=m.word(m.initial(g.bits(src)),prefix);hd=m.word(m.initial(g.bits(donor)),prefix)
                base=m.queries(h,eq)>0
                for rank in (3,6):
                    q=qs[:rank];flip=mask[:,:rank];span,alpha=coefficients(q,eq)
                    y,J=g.jac(m,h,q);bc=y>0;target=torch.where(flip,-y,y)
                    z=g.edit(m,h,q,target,radii[d],(ITERS,))[ITERS];delta=z-h
                    noise=torch.tensor(rng.normal(size=delta.shape),dtype=h.dtype)
                    null=noise-(torch.linalg.pinv(J)@(J@noise.unsqueeze(-1))).squeeze(-1)
                    arms={'no_patch':h,'whole_donor':hd,'free':z,'random':h+g.match(noise,delta),'null':h+g.match(null,delta)}
                    for arm,v in arms.items():
                        pc=m.queries(v,q)>0;pred=m.queries(v,eq)>0
                        novel_r=torch.tensor([row not in {x[2] for x in q} for _,_,row in eq])
                        a=g.count(base,pred,clean,cf,novel_r);a.update(decomposition(base,pred,bc,pc,flip,clean,cf,span,alpha,novel_r))
                        a['patch_norm_sum']=float((v-h).norm(dim=1).sum());a['invisible_cases']=int((~flip.any(1)).sum())
                        a['invisible_patch_norm_sum']=float((v-h)[~flip.any(1)].norm(dim=1).sum())
                        key=f'r{rank}/{arm}';g.add(totals.setdefault(key,{}),a);g.add(rr.setdefault(str(d),{}).setdefault(key,{}),a)
                        if trace:
                            record=dict(root=root['id'],depth=d,rank=rank,arm=arm,source=src.tolist(),donor=donor.tolist(),prefix=prefix,
                                        q=q,eq=eq,span=span.tolist(),alpha=alpha.tolist(),clean=pack(clean),cf=pack(cf),base=pack(base),pred=pack(pred),bc=pack(bc),pc=pack(pc),mask=pack(flip))
                            trace.write(json.dumps(record,separators=(',',':'))+'\n')
    return dict(totals=totals,by_root=by_root)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,required=True);ap.add_argument('--arm',choices=['plain','consistent'],required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);group=roots();m=train(a.seed,group['train'],a.arm);r=g.radii(m,group['train']);a.out.parent.mkdir(parents=True,exist_ok=True)
    print('trained',a.seed,a.arm,flush=True)
    dev=collect(m,group['dev'],r,a.seed+1000)
    trace=a.out.with_suffix('.jsonl.gz')
    with gzip.open(trace,'wt') as f:confirm=collect(m,group['confirm'],r,a.seed+2000,f)
    out=dict(seed=a.seed,arm=a.arm,steps=STEPS,weight=WEIGHT if a.arm=='consistent' else 0,iterations=ITERS,radii=r,groups=group,manifest_sha256=g.digest(group),dev=dev,confirm=confirm,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),base_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest(),trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),torch=torch.__version__,numpy=np.__version__)
    a.out.write_text(json.dumps(out,indent=2)+'\n');print('done',a.seed,a.arm,flush=True)
if __name__=='__main__':main()
