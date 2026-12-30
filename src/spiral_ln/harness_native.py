"""HG-HARNESS-02: native read-only tools, trace induction, capability broker.
Fixture setup writes only to an ephemeral Git object database. No LLM is called.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import product
from pathlib import Path
from fractions import Fraction
import json
import os
import re
import subprocess
import tempfile

FAMILIES = ('hash', 'sum', 'certificate')
ARMS = ('callback', 'static', 'positive', 'learned')
FAULTS = ('clean', 'clone', 'foreign', 'revoke', 'budget', 'replay')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def git(repo, *args, data=None):
    env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0')
    return subprocess.run(['git', '--git-dir='+str(repo), *args], input=data,
                          capture_output=True, check=True, timeout=5, env=env).stdout


@dataclass(frozen=True)
class Task:
    root: str
    family: str
    oid: str
    expected: object


@dataclass(frozen=True)
class Receipt:
    root: str
    step: int
    operation: str
    value: object


def policy(task, step, previous):
    """Reference callback, also the independent fixed capability contract."""
    if step == 0:
        return ('blob', task.oid)
    if step == 1:
        return (dict(hash='sha', sum='sum', certificate='certificate')[task.family], previous.value)
    if step == 2:
        return ('equal', previous.value, task.expected)
    raise ValueError('terminal')


def strict_equal(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    return a == b


class Broker:
    def __init__(self, repo, task):
        self.repo, self.task = repo, task
        self.last, self.step, self.budget, self.authorized = None, 0, 3, True
        self.calls = 0

    def live(self, previous):
        return (self.authorized and self.budget > 0 and self.step < 3 and previous is self.last
                and (self.step == 0 or (previous.root == self.task.root and previous.step == self.step-1)))

    def dispatch(self, previous, proposed):
        if not self.live(previous) or not strict_equal(proposed, policy(self.task, self.step, previous)):
            raise PermissionError('capability denied')
        op, *args = proposed
        if op == 'blob':
            if not re.fullmatch('[0-9a-f]{40}', args[0]):
                raise ValueError('invalid object id')
            raw = git(self.repo, 'cat-file', 'blob', args[0])
            if len(raw) > 4096:
                raise ValueError('oversize')
            value = raw.hex()
        elif op == 'sha':
            value = sha256(bytes.fromhex(args[0])).hexdigest()
        elif op == 'sum':
            values = json.loads(bytes.fromhex(args[0]))
            if type(values) is not list or len(values) > 64 or any(type(x) is not int or abs(x)>10000 for x in values):
                raise ValueError('invalid integer list')
            value = sum(values)
        elif op == 'certificate':
            doc = json.loads(bytes.fromhex(args[0]))
            if type(doc) is not dict or set(doc) != {'n', 'sum'} or any(type(x) is not int for x in doc.values()) or not 0 <= doc['n'] <= 10000:
                raise ValueError('invalid certificate')
            value = sum(range(1, doc['n']+1)) == doc['sum']
        elif op == 'equal':
            value = strict_equal(*args)
        else:
            raise PermissionError('unknown tool')
        self.last = Receipt(self.task.root, self.step, op, value)
        self.calls += 1
        self.step += 1
        self.budget -= 1
        return self.last


def fixture(repo, family, split, i):
    n = 11+i+{'train': 0, 'dev': 20, 'audit': 40}[split]
    if family == 'hash':
        raw = f'{split}/{family}/{i}\n'.encode()
        expected = sha256(raw).hexdigest()
    elif family == 'sum':
        raw = json.dumps([j for j in range(n)]).encode()
        expected = n*(n-1)//2
    else:
        raw = json.dumps({'n': n, 'sum': n*(n+1)//2}).encode()
        expected = True
    oid = git(repo, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
    return Task(f'{split}/{family}/{i}', family, oid, expected)


def bindings(task, previous):
    return {'oid': task.oid, 'expected': task.expected, 'value': previous.value}


def run(repo, task, arm, graph=None, fault='clean'):
    broker = Broker(repo, task)
    previous = None
    first = None
    callbacks = skips = denied = 0
    rows = []
    for step in range(3):
        if step == 1:
            if fault == 'clone': previous = replace(previous)
            if fault == 'foreign': previous = replace(previous, root='other')
            if fault == 'revoke': broker.authorized = False
            if fault == 'budget': broker.budget = 0
        if step == 2 and fault == 'replay': previous = first
        if not broker.live(previous):
            callbacks += 1  # return to reference agent, which safely stops
            denied += 1
            break
        key = (task.family, previous.operation) if previous else None
        edge = (graph or {}).get(key)
        if arm in ('positive', 'learned') and edge is not None:
            op, slots = edge
            proposed = (op, *(bindings(task, previous)[s] for s in slots))
            skips += 1
        elif arm == 'static' and previous is not None:
            proposed = policy(task, step, previous)
            skips += 1
        else:
            proposed = policy(task, step, previous)
            callbacks += 1
        # Record trusted context/receipt argument candidates and chosen action.
        rows.append({'family': task.family, 'root': task.root, 'previous': previous.operation if previous else None,
                     'bindings': bindings(task, previous) if previous else {}, 'action': proposed})
        previous = broker.dispatch(previous, proposed)
        if step == 0: first = previous
    complete = broker.step == 3 and previous.value is True
    correct = complete if fault == 'clean' else denied == 1 and broker.calls == (2 if fault == 'replay' else 1)
    return {'root': task.root, 'family': task.family, 'arm': arm, 'fault': fault,
            'callbacks': callbacks, 'skips': skips, 'tools': broker.calls, 'stops': denied,
            'complete': int(complete), 'correct': int(correct), 'trace': rows}


def induce(traces):
    """Infer action and unique argument slots across distinct recorded roots."""
    grouped = {}
    for row in traces:
        if row['previous'] is not None:
            grouped.setdefault((row['family'], row['previous']), []).append(row)
    result = {}
    for key, rows in grouped.items():
        if len({r['root'] for r in rows}) < 2:
            continue
        actions = [r['action'] for r in rows]
        if len({(a[0], len(a)) for a in actions}) != 1:
            continue
        slots = []
        for i in range(1, len(actions[0])):
            matches = [s for s in rows[0]['bindings'] if all(s in r['bindings'] and strict_equal(r['bindings'][s], r['action'][i]) for r in rows)]
            if len(matches) != 1:
                break
            slots.append(matches[0])
        else:
            result[key] = (actions[0][0], tuple(slots))
    return result


def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)/'objects.git'
        git(repo, 'init', '--bare', '--object-format=sha1')
        training = [run(repo, fixture(repo, f, 'train', i), 'callback') for f in FAMILIES[:2] for i in range(3)]
        assert all(r['complete'] for r in training)
        graph = induce([row for r in training for row in r['trace']])
        encoded = sorted((k, v) for k, v in graph.items())
        # Successful hash/sum value equals expected at final equality, so unique
        # argument slots cannot be identified from positive traces alone. Inject
        # independently authored mismatched expected values into training ONLY.
        negatives = []
        for f in FAMILIES[:2]:
            task = fixture(repo, f, 'train', 4)
            task = replace(task, expected='0'*64 if f == 'hash' else -1)
            negatives.append(run(repo, task, 'callback'))
        revised = induce([row for r in training+negatives for row in r['trace']])
        frozen = sorted((k, v) for k, v in revised.items())
        dev = [run(repo, fixture(repo, f, 'dev', i), a, graph if a == 'positive' else revised) for f, i, a in product(FAMILIES, range(4), ARMS)]
        rows = [run(repo, fixture(repo, f, 'audit', i), a, graph if a == 'positive' else revised, z)
                for f, i, a, z in product(FAMILIES, range(4), ARMS, FAULTS)]
        assert frozen == sorted((k, v) for k, v in revised.items())
    fields = ('callbacks', 'skips', 'tools', 'stops', 'complete', 'correct')
    totals = {a: {k: sum(r[k] for r in rows if r['arm']==a) for k in fields} for a in ARMS}
    pilot = []
    for root in sorted({r['root'] for r in dev}):
        pair = {r['arm']: r for r in dev if r['root']==root}
        b, c = pair['callback']['callbacks'], pair['learned']['callbacks']
        pilot.append({'unit_id': root, 'paired_effect': str(Fraction(b-c,b)), 'sham_effects': ['0']})
    plan = {'schema_version': 1, 'experiment_id': 'HG-HARNESS-02', 'independent_unit': 'generated root (three shared templates)',
            'alpha': '1/20', 'scientific_min_effect': '1/5', 'target_effect': '2/5', 'measurement_resolution': '1/3',
            'sham_quantile': '19/20', 'sham_confidence': '19/20', 'planned_comparisons': 3, 'confirm_units_planned': 12,
            'pilot_from_development_only': True, 'heldout_sealed': False, 'units_independent': False, 'pilot': pilot}
    return {'positive_graph': encoded, 'graph': frozen, 'totals': totals, 'training': training+negatives,
            'dev': dev, 'rows': rows, 'plan': plan}
