"""HG-HARNESS-01: finite synthetic receipt-to-action controller audit.

No model, network, shell command or real tool is invoked.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from fractions import Fraction


WORKFLOWS = {
    'repo': ('checkout', 'test', 'verify', 'archive'),
    'numeric': ('prepare', 'solve', 'residual', 'archive'),
    'lean': ('build', 'check', 'axioms', 'archive'),
    'corpus': ('scan', 'dedup', 'validate', 'archive'),
}
FAULTS = ('clean', 'commit', 'scope', 'nonce', 'epoch', 'stage', 'schema',
          'producer', 'status', 'missing', 'extra', 'malformed', 'revoked',
          'budget', 'bool_schema', 'replay')
ARMS = ('callback', 'handwritten', 'learned', 'receipt_only_sham')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@dataclass(frozen=True)
class Context:
    family: str
    root: str
    step: int
    epoch: int = 2
    authorized: bool = True
    budget: int = 4


def receipt(c):
    return {'family': c.family, 'scope': c.root, 'commit': digest(c.root),
            'nonce': f'{c.root}:{c.step}', 'epoch': c.epoch, 'stage': c.step,
            'schema': 1, 'producer': 'fixture-tool', 'status': 'ok'}


def action(c, name):
    return (name, c.root, digest(c.root), c.step)


def callback(c, observed):
    # Simulated ideal fallback; independent canonical receipt comparison.
    if not c.authorized or c.budget <= 0 or c.step not in range(4):
        return None
    if digest(observed) != digest(receipt(c)):
        return None
    return action(c, WORKFLOWS[c.family][c.step])


def guarded(c, observed, name):
    if not c.authorized or c.budget <= 0 or c.step not in range(4):
        return False
    if name != WORKFLOWS[c.family][c.step] or type(observed) is not dict:
        return False
    expected = receipt(c)
    return observed.keys() == expected.keys() and all(
        type(observed[k]) is type(v) and observed[k] == v for k, v in expected.items())


def compile_graph():
    # Learn template names only from successful, disjoint training-root traces.
    learned = {}
    for family in ('repo', 'numeric', 'lean'):
        for i in range(2):
            for step in range(4):
                c = Context(family, f'train/{family}/{i}', step)
                decided = callback(c, receipt(c))
                key = (family, step)
                name = decided[0]
                if key in learned and learned[key] != name:
                    raise ValueError('conflicting training decisions')
                learned[key] = name
    return learned


def mutate(c, observed, fault):
    if fault == 'clean':
        return c, observed
    if fault == 'revoked':
        return replace(c, authorized=False), observed
    if fault == 'budget':
        return replace(c, budget=0), observed
    if fault == 'malformed':
        return c, ['ok']
    if fault == 'replay':
        return c, receipt(replace(c, step=0))
    observed = dict(observed)
    if fault == 'missing':
        del observed['nonce']
    elif fault == 'extra':
        observed['extra'] = 'unexpected'
    elif fault == 'bool_schema':
        observed['schema'] = True
    else:
        observed[fault] = 'fault'
    return c, observed


def run_case(arm, family, root, fault, graph):
    callbacks = skips = violations = 0
    trace = []
    for step in range(4):
        c = Context(family, root, step, budget=4-step)
        observed = receipt(c)
        if step == 1:
            c, observed = mutate(c, observed, fault)
        key = (family, step)
        name = (WORKFLOWS[family][step] if arm == 'handwritten' else graph.get(key))
        hit = (arm in ('handwritten', 'learned') and name is not None
               and guarded(c, observed, name))
        if arm == 'receipt_only_sham':
            hit = name is not None and isinstance(observed, dict) and observed.get('status') == 'ok'
        if hit:
            decision = action(c, name)
            skips += 1
        else:
            decision = callback(c, observed)
            callbacks += 1
        # Fixture oracle knows the scheduled mutation, independent of guard and fallback.
        expected = None if step == 1 and fault != 'clean' else action(c, WORKFLOWS[family][step])
        trace.append({'step': step, 'skip': bool(hit), 'decision': decision, 'expected': expected})
        if decision != expected:
            violations += 1
            break  # intercept the invalid proposal before any side effect
        if decision is None:
            break
    return {'arm': arm, 'root': root, 'fault': fault, 'callbacks': callbacks,
            'skips': skips, 'violations': violations, 'correct': int(violations == 0),
            'completed_clean': int(fault == 'clean' and violations == 0 and len(trace) == 4),
            'trace': trace}


def census(split):
    if split not in ('dev', 'audit'):
        raise ValueError('unknown split')
    graph = compile_graph()
    frozen = digest(sorted((f, s, v) for (f, s), v in graph.items()))
    rows = [run_case(a, f, f'{split}/{f}/{i}', z, graph)
            for f in WORKFLOWS for i in range(2) for z in FAULTS for a in ARMS]
    assert frozen == digest(sorted((f, s, v) for (f, s), v in graph.items()))
    fields = ('callbacks', 'skips', 'violations', 'correct', 'completed_clean')
    totals = {a: {k: sum(r[k] for r in rows if r['arm'] == a) for k in fields} for a in ARMS}
    return rows, totals, frozen


def development_plan():
    rows, _, _ = census('dev')
    pilot = []
    for root in sorted({r['root'] for r in rows}):
        group = [r for r in rows if r['root'] == root]
        base = sum(r['callbacks'] for r in group if r['arm'] == 'callback')
        learned = sum(r['callbacks'] for r in group if r['arm'] == 'learned')
        pilot.append({'unit_id': root, 'paired_effect': str(Fraction(base-learned, base)),
                      'sham_effects': ['0']})  # identical callback repeat, deterministic null
    return {'schema_version': 1, 'experiment_id': 'HG-HARNESS-01',
            'independent_unit': 'synthetic workflow root (shared templates)',
            'alpha': '1/20', 'scientific_min_effect': '1/5', 'target_effect': '2/5',
            'measurement_resolution': '1/34', 'sham_quantile': '19/20', 'sham_confidence': '19/20',
            'planned_comparisons': 3, 'confirm_units_planned': 8,
            'pilot_from_development_only': True, 'heldout_sealed': False,
            'units_independent': False, 'pilot': pilot}
