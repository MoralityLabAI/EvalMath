"""EBM-04C: exact offline archive allocation with certified version intervals."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import hashlib
import json
import random
from .evaluation_episodic_storyworld import root

PROFILES = {'uniform': (1, 1, 1), 'early': (8, 2, 1), 'recent': (1, 2, 8)}
BUDGETS = (0, 4, 8, 12, 16)
POLICIES = ('recency', 'checkpoint', 'point_greedy', 'inverse_opt', 'interval_opt')


def fixture(i):
    objects, twins, history, _ = root(i)
    k = len(objects)
    a = dict(twins[0])
    cues = [a[o] for o in sorted(objects)]
    rng = random.Random(202612090430 + i)
    snapshots = [dict(history[:k]), dict(history[k:])]
    snapshots += [{c: rng.choice(('room0', 'room1', 'room2')) for c in cues} for _ in range(2)]
    records, chains, current = [], [], []
    requirements = [[0] * k for _ in range(3)]
    for j, c in enumerate(cues):
        values = [s[c] for s in snapshots]
        start = 3
        while start > 0 and values[start - 1] == values[3]:
            start -= 1
        current.append((j, start, 3, values[3]))
        chain = []
        end = start - 1
        while end >= 0:
            start = end
            while start > 0 and values[start - 1] == values[end]:
                start -= 1
            bit = 1 << len(records)
            records.append((j, start, end, values[end]))
            chain.append(bit)
            for e in range(start, end + 1):
                requirements[e][j] = bit
            end = start - 1
        chains.append(tuple(chain))  # most recent historical interval first
    truth = [[s[c] for c in cues] for s in snapshots]
    return records, chains, current, requirements, truth


def unions(requirements):
    return [sum(set(row)) for row in requirements]  # distinct nonzero powers of two


def query_bank(requirements, profile):
    k = len(requirements[0])
    points = [(bit, w) for row, w in zip(requirements, profile) for bit in row]
    joint = list(zip(unions(requirements), (k * w for w in profile)))
    return points, joint


def score(mask, points, joint):
    return sum(w for need, w in points + joint if need & mask == need)


def ranked_bits(n, points):
    weights = {1 << j: 0 for j in range(n)}
    for bit, w in points:
        if bit:
            weights[bit] += w
    return weights, sorted(weights, key=lambda b: (-weights[b], b))


def subset_unions(joint):
    masks = {0}
    for need, _ in joint:
        masks |= {m | need for m in masks}
    return sorted(masks)


def interval_opt(n, budget, points, joint):
    _, order = ranked_bits(n, points)
    best = 0
    for required in subset_unions(joint):
        if required.bit_count() > budget:
            continue
        candidate = required
        for bit in order:
            if candidate.bit_count() == budget:
                break
            candidate |= bit
        if score(candidate, points, joint) > score(best, points, joint):
            best = candidate
    return best


def inverse_opt(chains, budget, points, joint):
    """Exactly optimize prefix-constrained inverse logs by joint enumeration + DP."""
    weights, _ = ranked_bits(sum(map(len, chains)), points)
    best = 0
    for required in subset_unions(joint):
        dp = {0: (0, 0)}  # cost -> (point weight, selected mask)
        for chain in chains:
            prefixes = [0]
            for bit in chain:
                prefixes.append(prefixes[-1] | bit)
            chain_mask = prefixes[-1]
            nxt = {}
            for cost, (value, selected) in dp.items():
                for length, prefix in enumerate(prefixes):
                    if cost + length > budget or required & chain_mask & prefix != required & chain_mask:
                        continue
                    item = (value + sum(weights[b] for b in chain[:length]), selected | prefix)
                    if cost + length not in nxt or item > nxt[cost + length]:
                        nxt[cost + length] = item
            dp = nxt
        for _, candidate in dp.values():
            if score(candidate, points, joint) > score(best, points, joint):
                best = candidate
    return best


def masks_for(records, chains, budget, points, joint):
    n = len(records)
    recency = sum(1 << j for j in sorted(range(n), key=lambda j: (-records[j][2], j))[:budget])
    checkpoints = [m for m in subset_unions(joint) if m.bit_count() <= budget]
    checkpoint = max(checkpoints, key=lambda m: (score(m, points, joint), -m))
    _, ranked = ranked_bits(n, points)
    return (recency, checkpoint, sum(ranked[:budget]), inverse_opt(chains, budget, points, joint),
            interval_opt(n, budget, points, joint))


def verify_decoder(mask, records, current, requirements, truth):
    archive = current + [r for j, r in enumerate(records) if mask & (1 << j)]
    for epoch, row in enumerate(requirements):
        for j, bit in enumerate(row):
            values = [v for key, lo, hi, v in archive if key == j and lo <= epoch <= hi]
            assert values == ([truth[epoch][j]] if bit & mask == bit else [])


def brute(n, budget, points, joint, chains=None):
    prefixes = None if chains is None else [{sum(c[:i]) for i in range(len(c) + 1)} for c in chains]
    return max(score(m, points, joint) for m in range(1 << n) if m.bit_count() <= budget
               and (chains is None or all(m & sum(c) in p for c, p in zip(chains, prefixes))))


def run():
    rows, checks = [], 0
    for i in range(64):
        records, chains, current, req, truth = fixture(i)
        n = len(records)
        for profile, weights in PROFILES.items():
            points, joint = query_bank(req, weights)
            total = score((1 << n) - 1, points, joint)
            for budget in BUDGETS:
                masks = masks_for(records, chains, budget, points, joint)
                vals = [score(m, points, joint) for m in masks]
                assert all(m.bit_count() <= budget for m in masks)
                assert vals[-1] >= max(vals[:-1]) and vals[-2] >= vals[0]
                if i < 4:  # independent enumeration across the four size strata, capped below
                    if n <= 14:
                        assert vals[-1] == brute(n, budget, points, joint)
                        assert vals[-2] == brute(n, budget, points, joint, chains)
                        checks += 2
                for mask in masks:
                    verify_decoder(mask, records, current, req, truth)
                rows.append([i, profile, budget, n, total, vals, list(masks)])
    return rows, checks


def receipt():
    rows, checks = run()
    summary = []
    for p in PROFILES:
        for b in BUDGETS:
            group = [r for r in rows if r[1:3] == [p, b]]
            means = [sum((Fraction(r[5][j], r[4]) for r in group), Fraction()) / len(group)
                     for j in range(len(POLICIES))]
            summary.append([p, b, *map(str, means)])
    raw = json.dumps(rows, separators=(',', ':')).encode()
    return dict(schema='ebm-04c/v1', source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                upstream='7290f861c62b24b437b092d2cf1f46f74ffa534d',
                development_roots=64, profiles=PROFILES, budgets=BUDGETS, policies=POLICIES,
                root_profile_budget_rows=len(rows), archive_evaluations=len(rows)*len(POLICIES),
                brute_force_checks=checks, raw_sha256=hashlib.sha256(raw).hexdigest(), summary=summary,
                neural_results=None, confirmation_generated=False)


if __name__ == '__main__':
    print(json.dumps(receipt(), sort_keys=True, indent=2))
