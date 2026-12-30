"""CPU toy recurrent causal readout pilot; requires PyTorch and NumPy."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import torch
from torch import nn

B, WIDTH, STEPS = 8, 24, 700


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = nn.Linear(B, WIDTH)
        self.cell = nn.GRUCell(1, WIDTH)
        self.head = nn.Linear(WIDTH, 1)

    def advance(self, h):
        return self.cell(h.new_zeros((len(h), 1)), h)

    def states(self, x):
        h = self.enc(x).tanh()
        states = [h]
        for _ in range(B-1):
            h = self.advance(h)
            states.append(h)
        return states

    def future(self, h, n):
        ys = []
        for i in range(n):
            ys.append(self.head(h).squeeze(-1))
            if i+1 < n:
                h = self.advance(h)
        return torch.stack(ys, 1)

    def forward(self, x):
        return self.future(self.enc(x).tanh(), B)


def run(seed):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    x = torch.tensor([[2*((s>>j)&1)-1 for j in range(B)] for s in range(1<<B)], dtype=torch.float32)
    order = rng.permutation(len(x))
    train, test = order[:192], order[192:]
    held = set(test.tolist())
    model = Model()
    opt = torch.optim.AdamW(model.parameters(), lr=0.004)
    for step in range(STEPS):
        idx = rng.choice(train, 64, replace=False)
        opt.zero_grad()
        loss = nn.functional.binary_cross_entropy_with_logits(model(x[idx]), (x[idx]+1)/2)
        loss.backward()
        opt.step()
    model.eval()
    with torch.no_grad():
        clean = (model(x[test])>0) == (x[test]>0)
        metrics = {a: dict(target_ok=0, target_total=0, collateral_ok=0,
                           collateral_total=0, target_flip=0, clean_target_ok=0,
                           clean_target_total=0) for a in ('no_patch','whole_donor','probe_patch','random_norm')}
        probes = []
        for t,h in enumerate(model.states(x)):
            # Fit on train states only; independent held-out source/donor pairs.
            H = h.numpy().astype(np.float64)
            X = np.column_stack([H[train], np.ones(len(train))])
            Y = x[train,t:].numpy()
            coef = np.linalg.solve(X.T@X+1e-3*np.eye(WIDTH+1), X.T@Y)
            W, bias = coef[:-1].T, coef[-1]
            pred = H[test]@W.T+bias
            probe_ok = int(((pred>0)==(x[test,t:].numpy()>0)).sum())
            probes.append({'loop':t+1,'correct':probe_ok,'total':int(pred.size)})
            right = np.linalg.pinv(W)
            for j in range(t,B):
                src = np.array([s for s in test if (int(s)^(1<<j)) in held], dtype=int)
                if len(src)==0:
                    continue
                donor = src ^ (1<<j)
                k = j-t
                diff = (H[donor]-H[src])@W[k]
                patch = diff[:,None]*right[:,k][None,:]
                # Random control shares the exact per-example Euclidean norm.
                noise = rng.normal(size=patch.shape)
                noise *= np.linalg.norm(patch,axis=1,keepdims=True)/np.linalg.norm(noise,axis=1,keepdims=True)
                arms = {'no_patch':h[src], 'whole_donor':h[donor],
                        'probe_patch':torch.tensor(H[src]+patch,dtype=h.dtype),
                        'random_norm':torch.tensor(H[src]+noise,dtype=h.dtype)}
                truth = x[donor,t:]>0
                initial = model.future(h[src],B-t)>0
                for arm,z in arms.items():
                    pred = model.future(z,B-t)>0
                    good = pred==truth
                    m = metrics[arm]
                    m['target_ok'] += int(good[:,k].sum())
                    m['target_total'] += len(src)
                    m['target_flip'] += int((pred[:,k]!=initial[:,k]).sum())
                    m['collateral_ok'] += int(good.sum()-good[:,k].sum())
                    m['collateral_total'] += len(src)*(B-t-1)
                    m['clean_target_ok'] += int((initial[:,k]==(x[src,j]>0)).sum())
                    m['clean_target_total'] += len(src)
    assert all(m['target_total']>0 for m in metrics.values())
    return {'seed':seed,'clean_correct':int(clean.sum()),'clean_total':int(clean.numel()),
            'probes':probes,'metrics':metrics}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path)
    args = p.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    runs = [run(seed) for seed in (70311,70312,70313)]
    totals = {}
    for r in runs:
        for arm,m in r['metrics'].items():
            t = totals.setdefault(arm,{})
            for k,v in m.items():
                t[k] = t.get(k,0)+v
    out = {'runs':runs,'totals':totals,'torch':torch.__version__,'numpy':np.__version__,
           'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
