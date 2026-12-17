"""MFL-Lite 01: development-only CPU tied-block feasibility pilot."""
import hashlib
import itertools
import json
import random
from fractions import Fraction
from pathlib import Path

import torch
from torch import nn

N, WIDTH, STEPS, BATCH = 8, 48, 256, 32
DEPTHS = (0, 1, 2, 4)
SEEDS = (11, 29)


def roots():
    bank = list(itertools.permutations(range(N)))
    random.Random(8516).shuffle(bank)
    return bank[:8192], bank[8192:8256]


def example(p, s, d):
    y = s
    for _ in range(d):
        y = p[y]
    return list(p) + [s, N + DEPTHS.index(d)], y


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(N + len(DEPTHS), WIDTH)
        self.pos = nn.Parameter(torch.zeros(N + 2, WIDTH))
        self.blocks = nn.ModuleList(nn.TransformerEncoderLayer(
            WIDTH, 4, 96, dropout=0, batch_first=True, norm_first=True)
            for _ in range(4))
        self.head = nn.Linear(WIDTH, N)
        self.register_buffer('mask', torch.ones(N + 2, N + 2, dtype=torch.bool).triu(1))

    def forward(self, tokens, mode=0):
        x = self.emb(tokens) + self.pos
        for i, block in enumerate(self.blocks):
            x = block(x, src_mask=self.mask)
            if i == 1 and mode:
                y = block(x, src_mask=self.mask)
                if mode == 1:
                    x = y
                else:
                    # One root, all starts per depth. Swap only residuals
                    # across starts within the same depth; equal layer visits.
                    residual = (y - x).reshape(len(DEPTHS), N, N + 2, WIDTH)
                    x = x + residual.roll(mode - 1, dims=1).reshape_as(x)
        return self.head(x[:, -1])


def fit(train, seed, tied):
    torch.manual_seed(seed)
    rng = random.Random(seed)
    model = Model()
    opt = torch.optim.AdamW(model.parameters(), lr=0.001)
    steps = STEPS if tied else STEPS + 3 * STEPS // 16
    visits = 0
    for step in range(steps):
        examples = [example(rng.choice(train), rng.randrange(N), rng.choice(DEPTHS))
                    for _ in range(BATCH)]
        x, y = map(torch.tensor, zip(*examples))
        mode = int(tied and step % 4 != 0)
        opt.zero_grad(set_to_none=True)
        nn.functional.cross_entropy(model(x, mode), y).backward()
        opt.step()
        visits += BATCH * (N + 2) * (4 + mode)
    return model.eval(), visits


@torch.no_grad()
def scores(model, p, modes):
    x, y = map(torch.tensor, zip(*(example(p, s, d) for d in DEPTHS for s in range(N))))
    return [(model(x, mode).argmax(-1) == y).int().reshape(4, N).tolist()
            for mode in modes]


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    train, dev = roots()
    assert len(set(train + dev)) == len(train) + len(dev)
    rows = [{'unit_id': 'dev-' + ''.join(map(str, p)), 'fits': []} for p in dev]
    metadata = []
    for seed in SEEDS:
        tied, tv = fit(train, seed, True)
        flat, fv = fit(train, seed, False)
        assert tv == fv
        metadata.append({'seed': seed, 'layer_token_visits_per_fit': tv,
                         'parameters': sum(p.numel() for p in tied.parameters())})
        for p, row in zip(dev, rows):
            row['fits'].append(dict(zip(('single', 'loop', 'sham1', 'sham3', 'flat'),
                scores(tied, p, (0, 1, 2, 4)) + scores(flat, p, (0,)))))
    def count(fits, arm, depths):
        return sum(sum(f[arm][d]) for f in fits for d in depths)
    den = len(SEEDS) * 2 * N
    pilot_rows = []
    for row in rows:
        f = row['fits']
        base = count(f, 'single', (2, 3))
        pilot_rows.append({'unit_id': row['unit_id'],
            'paired_effect': str(Fraction(count(f, 'loop', (2, 3)) - base, den)),
            'sham_effects': [str(Fraction(count(f, a, (2, 3)) - base, den))
                             for a in ('sham1', 'sham3')]})
    spec = dict(schema_version=1, experiment_id='MFL-LITE-01',
        independent_unit='distinct permutation table, conditional on fixed fits',
        alpha='0.05', scientific_min_effect='0.05', target_effect='0.10',
        measurement_resolution=str(Fraction(1, den)), sham_quantile='0.95',
        sham_confidence='0.95', planned_comparisons=1, confirm_units_planned=128,
        pilot_from_development_only=True, heldout_sealed=False,
        units_independent=False, pilot=pilot_rows)
    # Distinct permutations sampled without replacement; no external audit or
    # sealed confirmation. Do not attest independence or authorize readout.
    report = dict(schema='mfl-lite-pilot/v1', torch_version=torch.__version__,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        fits=metadata, train_roots=len(train), dev_roots=len(dev),
        arms={a: {label: sum(count(r['fits'], a, ds) for r in rows)
                  for label, ds in [('reasoning', (2, 3)), ('retention', (0, 1))]}
              for a in ('single', 'loop', 'sham1', 'sham3', 'flat')},
        outcomes_per_arm_per_slice=len(dev)*den, raw_rows=rows)
    out = Path(__file__).parent
    for name, obj in [('receipt.json', report), ('preflight_input.json', spec)]:
        (out / name).write_text(json.dumps(obj, sort_keys=True, separators=(',', ':')) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'raw_rows'}, indent=2))


if __name__ == '__main__':
    main()
