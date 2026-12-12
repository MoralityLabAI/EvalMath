"""GAME-COMP-03: exact GF(2) latent interchange controls; stdlib only."""
import argparse
import hashlib
import json
import random
from pathlib import Path


def parity(x):
    return x.bit_count() & 1


def encode(rows, x):
    return sum(parity(row & x) << i for i, row in enumerate(rows))


def mix(rows, rng):
    rows = list(rows)
    for _ in range(4 * len(rows)):
        if len(rows) < 2:
            break
        i, j = rng.sample(range(len(rows)), 2)
        rows[i] ^= rows[j]
    rng.shuffle(rows)
    return rows


def dual(rows):
    b = len(rows)
    inv = {encode(rows, x): x for x in range(1 << b)}
    assert len(inv) == 1 << b
    return [inv[1 << j] for j in range(b)]


def readout_masks(rows):
    """Map each recoverable physical query to a latent parity mask."""
    out = {0: 0}
    for i, row in enumerate(rows):
        out.update({v ^ row: m | (1 << i) for v, m in out.items()})
    return out


def run_cell(b, r, seed):
    rng = random.Random(seed)
    # Dense physical coordinate basis. Its prefix is the target space V_h;
    # its suffix represents nuisance variables. Dual vectors change one bit.
    q = mix([1 << j for j in range(b)], rng)
    ds = dual(q)
    assert all(encode(q, d) == 1 << j for j, d in enumerate(ds))
    arms = {'minimal': mix(q[:r], rng), 'full': mix(q, rng),
            'truncated': mix(q[:r-1], rng), 'spurious': mix(q, rng),
            'bypass': mix(q, rng)}
    out = {}
    for arm, rows in arms.items():
        masks = readout_masks(rows)
        recoverable = [v in masks for v in q[:r]]
        head = [masks.get(v, 0) for v in q[:r]]
        if arm == 'spurious':
            head = [masks[v ^ q[r]] for v in q[:r]]
        counts = dict(probe_ok=0, clean_ok=0, clean_total=0, correlated_ok=0,
                      correlated_total=0, target_flips=0, target_total=0,
                      off_target_flips=0, off_target_total=0, nuisance_flips=0,
                      nuisance_total=0, counterfactual_ok=0, counterfactual_total=0,
                      patch_realizability=0, patch_total=0)
        for x in range(1 << b):
            z = encode(rows, x)
            truth = encode(q, x)
            def predict(code):
                # An explicitly unpatched external residual is a bypass control.
                if arm == 'bypass':
                    return truth & ((1 << r)-1)
                return sum(parity(m & code) << i for i, m in enumerate(head))
            y = predict(z)
            clean = r - ((y ^ truth) & ((1 << r)-1)).bit_count()
            counts['clean_ok'] += clean
            counts['clean_total'] += r
            counts['probe_ok'] += sum(parity(masks.get(v, 0) & z) == parity(v & x) for v in q[:r])
            if not (truth >> r & 1):
                counts['correlated_ok'] += clean
                counts['correlated_total'] += r
            for j, delta in enumerate(ds):
                patched = z ^ encode(rows, delta)
                counts['patch_total'] += 1
                counts['patch_realizability'] += int(patched == encode(rows, x ^ delta))
                y2 = predict(patched)
                flips = y ^ y2
                if j < r:
                    counts['target_flips'] += flips >> j & 1
                    counts['target_total'] += 1
                    counts['off_target_flips'] += (flips & ~(1 << j)).bit_count()
                    counts['off_target_total'] += r - 1
                else:
                    counts['nuisance_flips'] += flips.bit_count()
                    counts['nuisance_total'] += r
                actual = truth ^ (1 << j)
                counts['counterfactual_ok'] += r - ((y2 ^ actual) & ((1 << r)-1)).bit_count()
                counts['counterfactual_total'] += r
        n = 1 << b
        assert counts['probe_ok'] * 2 == n * (r + sum(recoverable))
        assert counts['patch_realizability'] == counts['patch_total']
        if arm in ('minimal', 'full'):
            assert counts['clean_ok'] == counts['clean_total']
            assert counts['target_flips'] == counts['target_total']
            assert counts['counterfactual_ok'] == counts['counterfactual_total']
        elif arm == 'truncated':
            assert counts['target_flips'] == n * (r - 1)
            assert counts['clean_ok'] == counts['probe_ok']
        elif arm == 'spurious':
            assert counts['clean_ok'] * 2 == counts['clean_total']
            assert counts['correlated_ok'] == counts['correlated_total']
            assert counts['target_flips'] == counts['target_total']
            assert counts['nuisance_flips'] == n * r
        else:
            assert counts['clean_ok'] == counts['clean_total']
            assert counts['target_flips'] == 0
        assert counts['off_target_flips'] == 0
        if arm != 'spurious':
            assert counts['nuisance_flips'] == 0
        out[arm] = {'latent_bits': len(rows), 'recoverable': sum(recoverable), **counts}
    return {'bits': b, 'rank': r, 'seed': seed, 'basis': q, 'arms': out}


def campaign():
    cells = [run_cell(b, r, 70300 + seed) for b in (5, 7, 9)
             for seed in range(3) for r in (1, b//2, b-1)]
    totals = {}
    for cell in cells:
        for arm, counts in cell['arms'].items():
            agg = totals.setdefault(arm, {})
            for k, v in counts.items():
                if k not in ('latent_bits', 'recoverable'):
                    agg[k] = agg.get(k, 0) + v
    return {'cells': cells, 'totals': totals,
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    result = campaign()
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'cells': len(result['cells']), 'totals': result['totals'],
                      'source_sha256': result['source_sha256']}, indent=2))
