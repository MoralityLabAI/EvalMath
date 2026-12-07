"""HG-HARNESS-03: active argument-binding acquisition, finite native fixture audit."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction as Q
from itertools import combinations, permutations, product
from pathlib import Path
import tempfile

from .harness_native import FAMILIES, FAULTS, digest, fixture, git, induce, run, strict_equal


def hypotheses(rows):
    """Enumerate all typed slot tuples consistent with observed actions."""
    actions = [r['action'] for r in rows]
    if not actions or len({(a[0], len(a)) for a in actions}) != 1:
        return ()
    return tuple(slots for slots in product(sorted(rows[0]['bindings']), repeat=len(actions[0])-1)
                 if all(strict_equal(tuple(r['bindings'][s] for s in slots), r['action'][1:])
                        for r in rows))


def partition_score(space, preview):
    """Exact number of hypothesis pairs separated by the proposed observation."""
    predictions = [tuple(preview[s] for s in h) for h in space]
    return sum(not strict_equal(a, b) for a, b in combinations(predictions, 2))


def retain(space, observed):
    return tuple(h for h in space if strict_equal(tuple(observed['bindings'][s] for s in h), observed['action'][1:]))


def family_pool(repo, family, split):
    seeds = [fixture(repo, family, split, i) for i in range(2)]
    traces = [run(repo, t, 'callback') for t in seeds]
    assert all(t['complete'] for t in traces)
    rows = [t['trace'][-1] for t in traces]
    space = hypotheses(rows)
    assert len(space) == 4
    # Public intervention catalogue: reuse a known immutable blob and vary ONLY
    # the expected result of a synthetic task. Preview uses recorded seed fields.
    task, known = seeds[0], rows[0]['bindings']
    alternate = {'hash': ('0'*64, 'f'*64), 'sum': (-1, -2), 'certificate': (False, False)}[family]
    pool = []
    for i, expected in enumerate([task.expected]*4 + list(alternate)):
        candidate = replace(task, root=f'{split}/{family}/probe/{i}', expected=expected)
        pool.append((candidate, dict(known, expected=expected)))
    # Select before requesting any candidate's callback trace.
    active, acquired, remaining = [], [], space
    unused = list(range(len(pool)))
    while len(remaining) > 1 and unused:
        i = max(unused, key=lambda j: (Q(partition_score(remaining, pool[j][1]), 3), -j))
        score = partition_score(remaining, pool[i][1])
        if score == 0:
            break
        observed = run(repo, pool[i][0], 'callback')
        assert observed['callbacks'] == 3 and observed['trace'][-1]['bindings'] == pool[i][1]
        remaining = retain(remaining, observed['trace'][-1])
        acquired.append(observed)
        active.append({'candidate': i, 'separated_pairs': score, 'remaining': len(remaining), 'callbacks': observed['callbacks']})
        unused.remove(i)
    # Offline passive replay: generate all candidate traces once, reusing the
    # actively acquired trace. Every policy is charged as if it collected its own.
    observed = {x['candidate']: t for x, t in zip(active, acquired)}
    for i in range(len(pool)):
        if i not in observed:
            observed[i] = run(repo, pool[i][0], 'callback')
        assert observed[i]['callbacks'] == 3 and observed[i]['trace'][-1]['bindings'] == pool[i][1]
    costs = Counter()
    for order in permutations(range(len(pool))):
        left, cost = space, 0
        for i in order:
            cost += observed[i]['callbacks']
            left = retain(left, observed[i]['trace'][-1])
            if len(left) == 1:
                break
        assert len(left) == 1
        costs[cost] += 1
    passive = Q(sum(k*v for k,v in costs.items()), sum(costs.values()))
    active_cost = sum(x['callbacks'] for x in active)
    result = {'family': family, 'initial_hypotheses': len(space), 'final_hypotheses': len(remaining),
              'active': active, 'passive_histogram': dict(sorted(costs.items())),
              'passive_mean_callbacks': str(passive), 'active_callbacks': active_cost,
              'offline_native_probe_traces': len(observed), 'seed_callbacks': sum(t['callbacks'] for t in traces)}
    return result, traces, acquired, [observed[i] for i in sorted(observed)]


def plan_input():
    # Development roots share templates; prospective statistical confirmation is
    # explicitly blocked. No protected splits or population inference.
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)/'objects.git'; git(repo, 'init', '--bare', '--object-format=sha1')
        dev = [family_pool(repo, f, 'dev')[0] for f in FAMILIES]
    pilot = []
    for d in dev:
        p = Q(d['passive_mean_callbacks'])
        pilot.append({'unit_id': 'dev/'+d['family'], 'paired_effect': str((p-d['active_callbacks'])/p), 'sham_effects': ['0']})
    return {'schema_version': 1, 'experiment_id': 'HG-HARNESS-03', 'independent_unit': 'template-level finite candidate pool',
            'alpha': '1/20', 'scientific_min_effect': '1/5', 'target_effect': '1/2', 'measurement_resolution': '1/21',
            'sham_quantile': '19/20', 'sham_confidence': '19/20', 'planned_comparisons': 1, 'confirm_units_planned': 3,
            'pilot_from_development_only': True, 'heldout_sealed': False, 'units_independent': False, 'pilot': pilot}


def experiment(include_rows=False):
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)/'objects.git'; git(repo, 'init', '--bare', '--object-format=sha1')
        results = [family_pool(repo, f, 'train') for f in FAMILIES]
        pools = [x[0] for x in results]
        seeds = [t for x in results for t in x[1]]
        acquisitions = [t for x in results for t in x[2]]
        catalog = [t for x in results for t in x[3]]
        positive = induce([r for t in seeds for r in t['trace']])
        active = induce([r for t in seeds+acquisitions for r in t['trace']])
        frozen = sorted(active.items())
        rows = [run(repo, fixture(repo, f, 'audit', i), a, positive if a=='positive' else active, z)
                for f,i,z,a in product(FAMILIES, range(4), FAULTS, ('callback','positive','learned','static'))]
        assert frozen == sorted(active.items())
    totals = {a:{k:sum(r[k] for r in rows if r['arm']==a) for k in ('callbacks','skips','tools','stops','complete','correct')}
              for a in ('callback','positive','learned','static')}
    seed = sum(p['seed_callbacks'] for p in pools)
    acq = sum(p['active_callbacks'] for p in pools)
    passive = sum(Q(p['passive_mean_callbacks']) for p in pools)
    full = totals['callback']['callbacks']-totals['learned']['callbacks']
    extra = totals['positive']['callbacks']-totals['learned']['callbacks']
    # Convolve exact passive permutation distributions; each family order is independent by design.
    joint = Counter({0:1})
    for p in pools:
        nxt = Counter()
        for a,n in joint.items():
            for b,m in p['passive_histogram'].items(): nxt[a+b] += n*m
        joint = nxt
    economics = {'seed_callbacks':seed,'active_acquisition_callbacks':acq,'passive_mean_acquisition_callbacks':str(passive),
                 'passive_total_histogram':dict(sorted(joint.items())), 'mixed_audit_incremental_savings':extra,
                 'mixed_audit_gross_savings':full,'active_net_incremental':extra-acq,'passive_mean_net_incremental':str(extra-passive),
                 'active_net_full':full-seed-acq,'passive_mean_net_full':str(full-seed-passive),
                 'active_clean_break_even_vs_positive':acq,'active_clean_break_even_vs_callback':(seed+acq+1)//2}
    traces = dict(seeds=seeds, acquisitions=acquisitions, catalog=catalog, audit=rows)
    result = {'pools':pools,'positive_graph':sorted(positive.items()),'active_graph':frozen,'totals':totals,'economics':economics,
              'trace_sha256':{k:digest(v) for k,v in traces.items()}}
    if include_rows:
        result['traces'] = traces
    return result
