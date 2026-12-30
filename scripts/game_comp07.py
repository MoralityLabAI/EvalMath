"""GAME-COMP-07: matched learned editors on frozen recurrent dynamics."""
import argparse, hashlib, itertools, json, random
from pathlib import Path
import numpy as np
import torch
from torch import nn
import game_comp05 as g

SEEDS=(70711,70712,70713)
EDITOR_STEPS=700
ARMS={'align':(1.,0.,0.),'semantic':(1.,.5,0.),'equivariant':(1.,.5,1.)}

def roots():
    rng=random.Random(70700);edges=list(itertools.combinations(range(g.B),2));seen=set();out={}
    for split,n in [('train',8),('dev',3),('confirm',4)]:
        group=[]
        while len(group)<n:
            e=sorted(rng.sample(edges,9));reached={0}
            for _ in range(g.B):
                for i,j in e:
                    if i in reached or j in reached:reached.update((i,j))
            if len(reached)!=g.B:continue
            c=g.canon(e)
            if c in seen:continue
            seen.add(c);menu=sorted(g.IDS[a] for i,j in e for a in [('xor',i,j),('xor',j,i),('swap',i,j)])
            group.append(dict(id=g.digest(e),edges=e,canonical=c,menu=menu))
        out[split]=group
    assert set().union(*(set(r['menu']) for r in out['train']))==set(range(len(g.A)))
    return out

class Editor(nn.Module):
    def __init__(self):
        super().__init__();self.net=nn.Sequential(nn.Linear(g.WIDTH+g.B,96),nn.Tanh(),nn.Linear(96,g.WIDTH))
    def forward(self,h,delta,radius):
        return h+g.cap(self.net(torch.cat([h,delta.float()],1)),radius)*delta.any(1,keepdim=True)

def batches(m,group,seed):
    rng=np.random.default_rng(seed);menus=np.array([r['menu'] for r in group]);w=menus.shape[1]
    for _ in range(EDITOR_STEPS):
        ids=rng.integers(len(menus),size=g.BATCH);x=g.bits(rng.integers(64,size=g.BATCH));delta=g.bits(rng.integers(1,64,size=g.BATCH));xd=x^delta
        d=int(rng.integers(5));h=m.initial(x);hd=m.initial(xd)
        for _ in range(d):
            a=torch.tensor(menus[ids,rng.integers(w,size=g.BATCH)])
            h=m.advance(h,a);hd=m.advance(hd,a);x=g.physical(x,a);xd=g.physical(xd,a)
        a=torch.tensor(menus[ids,rng.integers(w,size=g.BATCH)]);ad=g.physical(x^xd,a)
        yield h,hd,x^xd,xd,a,ad,m.advance(h,a),m.advance(hd,a),g.physical(xd,a)

def train_editors(m,group,seed,radius):
    m.requires_grad_(False);eds={};opts={};logs={k:[] for k in ARMS}
    for k in ARMS:
        torch.manual_seed(seed+1);eds[k]=Editor();opts[k]=torch.optim.AdamW(eds[k].parameters(),lr=.003)
    for i,batch in enumerate(batches(m,group,seed+2)):
        h,hd,delta,xd,a,ad,ha,hda,xda=batch
        for k,(wa,ws,we) in ARMS.items():
            e=eds[k];opt=opts[k];z=e(h,delta,radius);za=m.advance(z,a);az=e(ha,ad,radius)
            al=(nn.functional.mse_loss(z,hd)+nn.functional.mse_loss(az,hda))/2
            sem=(nn.functional.binary_cross_entropy_with_logits(m.head(z),xd.float())+nn.functional.binary_cross_entropy_with_logits(m.head(az),xda.float()))/2
            eq=nn.functional.mse_loss(za,az)
            loss=wa*al+ws*sem+we*eq
            opt.zero_grad();loss.backward();opt.step()
            if i%100==99:logs[k].append([i+1,float(al.detach()),float(sem.detach()),float(eq.detach())])
    return {k:e.eval() for k,e in eds.items()},logs

def radius_calibration(m,group):
    rng=random.Random(70710);ns=[];x=g.bits(range(64))
    with torch.no_grad():
        for root in group:
            for d in g.DEPTHS:
                w=tuple(rng.choice(root['menu']) for _ in range(d));h=m.word(m.initial(x),w)
                dist=torch.cdist(h,h);ns.extend(dist[~torch.eye(64,dtype=torch.bool)].tolist())
    return 1.5*float(np.median(ns))

def prepare(root,d,rng):
    qs,eq,p=g.plan(root);prefix=p[d]
    ds=[1<<j for j in range(g.B)]+[(1<<j)|(1<<((j+1)%g.B)) for j in range(g.B)]
    src=np.tile(rng.choice(64,12,replace=False),len(ds));deltas=np.repeat(ds,12)
    donor=src^np.array([g.word(int(v),prefix[::-1]) for v in deltas]);state=np.array([g.word(int(s),prefix) for s in src]);dst=state^deltas
    assert np.array_equal(dst,[g.word(int(s),prefix) for s in donor])
    def truth(xs,queries):
        out=torch.tensor([[(int(s)&v).bit_count()&1 for _,_,v in queries] for s in xs],dtype=torch.bool)
        assert torch.equal(out,torch.tensor([[(g.word(int(s),w)>>i)&1 for w,i,_ in queries] for s in xs],dtype=torch.bool))
        return out
    clean,cf=truth(state,eq),truth(dst,eq);mask=truth(deltas,qs)
    novel=torch.tensor([v not in {u for _,_,u in qs} for _,_,v in eq]);return src,donor,deltas,prefix,qs,eq,clean,cf,mask,novel

def collect(m,editors,group,radius,seed):
    rng=np.random.default_rng(seed);results={};totals={}
    for root in group:
        rr=results.setdefault(root['id'],{})
        for d in g.DEPTHS:
            src,donor,ds,prefix,qs,eq,clean,cf,mask,novel=prepare(root,d,rng)
            h=m.word(m.initial(g.bits(src)),prefix);hd=m.word(m.initial(g.bits(donor)),prefix);delta=g.bits(ds)
            base=m.queries(h,eq)>0;y=m.queries(h,qs)
            gn=g.edit(m,h,qs,torch.where(mask,-y,y),radius,(6,))[6]
            z={k:e(h,delta,radius) for k,e in editors.items()};noise=torch.tensor(rng.normal(size=h.shape),dtype=h.dtype)
            wrong=(delta.roll(1,1));wrong_edit=editors['equivariant'](h,wrong,radius)-h
            arms={'none':h,'whole_donor':hd,'gauss_newton':gn,**z,'random':h+g.match(noise,z['equivariant']-h),'wrong_delta':h+g.match(wrong_edit,z['equivariant']-h)}
            predictions={k:m.queries(v,eq)>0 for k,v in arms.items()}
            # Hybrid starts with a neural readout, then uses exact physical transitions.
            hybrid=(m.head(h)>0).long()^delta;packed=(hybrid*(1<<torch.arange(g.B))).sum(1).tolist()
            predictions['decoded_exact']=torch.tensor([[(int(s)&v).bit_count()&1 for _,_,v in eq] for s in packed],dtype=torch.bool)
            predictions['oracle']=cf;rd=rr.setdefault(str(d),{})
            for k,pred in predictions.items():
                stats=g.count(base,pred,clean,cf,novel)
                stats['patch_norm_sum']=float((arms[k]-h).norm(dim=1).sum()) if k in arms else 0.
                if k in editors:
                    e=editors[k];sse=0.;matches=0;nbits=0;ncases=0
                    for w in sorted(set(w for w,_,_ in eq)):
                        left=m.word(arms[k],w);a=m.word(h,w);ad=g.bits([g.word(int(v),w) for v in ds]);right=e(a,ad,radius)
                        sse+=float(((left-right)**2).sum());matches+=int(((m.head(left)>0)==(m.head(right)>0)).sum());nbits+=len(h)*g.B;ncases+=len(h)
                    stats.update(commute_sse=sse,commute_dims=ncases*g.WIDTH,commute_agree=matches,commute_bits=nbits)
                rd[k]=stats;g.add(totals.setdefault(k,{}),stats)
                for typ,sl in [('single',slice(0,72)),('double',slice(72,144))]:
                    g.add(totals.setdefault(k+'/'+typ,{}),g.count(base[sl],pred[sl],clean[sl],cf[sl],novel))
            assert rd['oracle']['joint_correct']==rd['oracle']['joint_eligible']
    return dict(totals=totals,by_root=results)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seed',type=int,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);groups=roots();m=g.train(a.seed,groups['train']);m.requires_grad_(False);r=radius_calibration(m,groups['train']);print('backbone',a.seed,r,flush=True)
    eds,logs=train_editors(m,groups['train'],a.seed,r);print('editors',a.seed,flush=True)
    with torch.no_grad():
        dev=collect(m,eds,groups['dev'],r,a.seed+1000);conf=collect(m,eds,groups['confirm'],r,a.seed+2000)
    result=dict(seed=a.seed,groups=groups,manifest_sha256=g.digest(groups),radius=r,logs=logs,dev=dev,confirm=conf,steps=EDITOR_STEPS,weights=ARMS,torch=torch.__version__,numpy=np.__version__,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),base_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest())
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print('done',a.seed,flush=True)
if __name__=='__main__':main()
