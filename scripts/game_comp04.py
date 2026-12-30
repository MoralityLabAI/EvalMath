"""CPU recurrent continuation edits with dev-selected iteration budgets."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import torch
from torch import nn
from game_comp03_recurrent import Model, B, WIDTH, STEPS

SEEDS = (70411, 70412, 70413)
ITERS = (1, 3, 6)
DAMPING = .05


def jacobian(model, h, n):
    with torch.enable_grad():
        u = h.detach().requires_grad_(True)
        y = model.future(u, n)
        J = torch.stack([torch.autograd.grad(y[:, i].sum(), u,
                         retain_graph=i+1<n)[0] for i in range(n)], dim=1)
    return y.detach(), J.detach()


def cap(delta, radius):
    return delta * (radius / delta.norm(dim=1, keepdim=True).clamp_min(1e-9)).clamp(max=1)


def nonlinear(model, h, target, radius, n, iterations):
    """Damped Gauss-Newton edit with cumulative trust radius."""
    u = h.clone()
    snapshots = {}
    for i in range(1, max(iterations)+1):
        logits, J = jacobian(model, u, n)
        jj = J @ J.transpose(1,2) + DAMPING * torch.eye(n, dtype=h.dtype)
        step = (J.transpose(1,2) @ torch.linalg.solve(jj, (target-logits).unsqueeze(-1))).squeeze(-1)
        u = h + cap(u + step - h, radius)
        if i in iterations:
            snapshots[i] = u.clone()
    return snapshots


def norm_match(noise, delta):
    return noise * delta.norm(dim=1,keepdim=True) / noise.norm(dim=1,keepdim=True).clamp_min(1e-9)


def pairs(split, j):
    held = set(map(int, split))
    src = np.array([s for s in sorted(held) if s ^ (1<<j) in held], dtype=int)
    return src, src ^ (1<<j)


def metrics(model, h, patched, donor_truth, source_truth, k, manifold):
    base = model.future(h, donor_truth.shape[1]) > 0
    pred = model.future(patched, donor_truth.shape[1]) > 0
    good = pred == donor_truth
    eligible = base[:,k] == source_truth[:,k]
    other = torch.arange(base.shape[1]) != k
    invariance = pred[:,other] == base[:,other]
    other_clean = base[:,other] == source_truth[:,other]
    dist = torch.cdist(patched, manifold, compute_mode='donot_use_mm_for_euclid_dist').min(1).values
    return dict(cases=len(h), target_ok=int(good[:,k].sum()),
                clean_target=int(eligible.sum()),
                target_ok_given_clean=int((good[:,k]&eligible).sum()),
                collateral_same=int(invariance.sum()), collateral_total=int(invariance.numel()),
                collateral_clean=int(other_clean.sum()),
                collateral_preserved_clean=int((invariance & other_clean).sum()),
                joint_given_clean=int((eligible & good[:,k] & invariance.all(1)).sum()),
                patch_norm_sum=float((patched-h).norm(dim=1).sum()),
                manifold_dist_sum=float(dist.sum()))


def collect(model, x, train, split, states, rng, choice=None):
    totals, per_loop = {}, {}
    def record(name, t, m):
        for dest in (totals.setdefault(name,{}), per_loop.setdefault(str(t+1),{}).setdefault(name,{})):
            for k,v in m.items():
                dest[k] = dest.get(k,0)+v
    for t,h in enumerate(states):
        n = B-t
        H = h.numpy().astype(np.float64)
        X = np.column_stack([H[train],np.ones(len(train))])
        coef = np.linalg.solve(X.T@X+1e-3*np.eye(WIDTH+1), X.T@x[train,t:].numpy())
        W = torch.tensor(coef[:-1].T,dtype=h.dtype)
        right = torch.linalg.pinv(W)
        for j in range(t,B):
            src, donor = pairs(split,j)
            tr, td = pairs(train,j)
            if not len(src) or not len(tr):
                continue
            k = j-t
            hs, hd = h[src],h[donor]
            ys, J = jacobian(model, hs, n)
            yd = model.future(hd,n)
            radius = (h[td]-h[tr]).norm(dim=1).median().reshape(1,1)*1.5
            p = ((hd-hs) @ W[k])[:,None] * right[:,k][None,:]
            donor_target = ys.clone(); donor_target[:,k] = yd[:,k]
            reflect = ys.clone(); reflect[:,k] = -ys[:,k]
            arms = {'no_patch':hs, 'whole_donor':hd, 'probe':hs+p,
                    'probe_random':hs+norm_match(torch.tensor(rng.normal(size=p.shape),dtype=h.dtype),p)}
            for kind, target in [('donor',donor_target),('free',reflect)]:
                zz = nonlinear(model,hs,target,radius,n,ITERS if choice is None else (choice[kind],))
                if choice is None:
                    for i,z in zz.items(): arms[f'{kind}_{i}'] = z
                else:
                    z = zz[choice[kind]]; delta = z-hs
                    noise = torch.tensor(rng.normal(size=delta.shape),dtype=h.dtype)
                    null = noise-(torch.linalg.pinv(J)@(J@noise.unsqueeze(-1))).squeeze(-1)
                    arms[kind+'_selected'] = z
                    arms[kind+'_random'] = hs+norm_match(noise,delta)
                    arms[kind+'_null'] = hs+norm_match(null,delta)
            for name,z in arms.items():
                record(name,t,metrics(model,hs,z,x[donor,t:]>0,x[src,t:]>0,k,h))
    return {'arms':totals,'per_loop':per_loop}


def choose(dev):
    return {k:max(ITERS,key=lambda i:(dev['arms'][f'{k}_{i}']['joint_given_clean'],-i)) for k in ('donor','free')}


def run(seed):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    x = torch.tensor([[2*((s>>j)&1)-1 for j in range(B)] for s in range(1<<B)],dtype=torch.float32)
    order = rng.permutation(len(x)); train,dev,confirm=order[:128],order[128:192],order[192:]
    assert len(set(train)&set(dev))==len(set(dev)&set(confirm))==len(set(train)&set(confirm))==0
    model = Model(); opt=torch.optim.AdamW(model.parameters(),lr=.004)
    for _ in range(STEPS):
        idx=rng.choice(train,64,replace=False); opt.zero_grad()
        loss=nn.functional.binary_cross_entropy_with_logits(model(x[idx]),(x[idx]+1)/2)
        loss.backward(); opt.step()
    model.eval()
    with torch.no_grad():
        states=model.states(x)
        d=collect(model,x,train,dev,states,np.random.default_rng(seed+1000))
        choice=choose(d)
        c=collect(model,x,train,confirm,states,np.random.default_rng(seed+2000),choice)
        clean={k:int(((model(x[v])>0)==(x[v]>0)).sum()) for k,v in [('dev',dev),('confirm',confirm)]}
    assert all(m['cases']>0 for m in c['arms'].values())
    assert c['arms']['no_patch']['target_ok_given_clean']==0
    return dict(seed=seed,chosen_iters=choice,clean=clean,dev=d,confirm=c,
                split_sha256=hashlib.sha256(order.astype('<i8').tobytes()).hexdigest())


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    runs=[]
    for s in SEEDS:
        r=run(s);runs.append(r);print('seed',s,'clean',r['clean'],'choice',r['chosen_iters'],flush=True)
    totals={}
    for r in runs:
        for arm,m in r['confirm']['arms'].items():
            t=totals.setdefault(arm,{})
            for k,v in m.items():t[k]=t.get(k,0)+v
    out=dict(runs=runs,confirm_totals=totals,torch=torch.__version__,numpy=np.__version__,
             source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             model_source_sha256=hashlib.sha256(Path(__file__).with_name('game_comp03_recurrent.py').read_bytes()).hexdigest())
    a.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(totals,indent=2))


if __name__=='__main__':main()
