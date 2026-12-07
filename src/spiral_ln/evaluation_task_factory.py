"""TF-01: deterministic task contracts and exact discovery-screen laws."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb
from random import Random

FAMILIES = ('pointer', 'storyworld', 'boolean_repair', 'binary_nullspace')
STAGES = (2, 4, 8, 16)
VALID = frozenset(('pass', 'wrong_answer', 'agent_token_limit', 'agent_time_limit'))
INFRA = frozenset(('sandbox_failure', 'gateway_failure', 'grader_failure', 'not_started'))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


def semantic_id(task):
    """Detect identical unhinted task payloads across nominal roots."""
    return digest({k: task[k] for k in ('family', 'prompt', 'environment', 'grader')})


def audit_split(discovery, confirmation):
    """Reject shared root labels or identical base payloads across generalization splits."""
    for key in (lambda t: t['root'], semantic_id):
        if {key(t) for t in discovery} & {key(t) for t in confirmation}:
            raise ValueError('cross-split overlap')


def generate(family, seed):
    """Synthetic public development fixtures; no protected data or model calls."""
    if family not in FAMILIES or type(seed) is not int or seed < 0:
        raise ValueError('invalid root')
    rng = Random(seed)
    if family == 'pointer':
        chain = rng.sample(range(10, 40), 5)
        env = {'start': chain[0], 'edges': list(map(list, zip(chain, chain[1:]))), 'hops': 4}
        prompt = 'Follow exactly the requested number of edges. Return the final integer.'
    elif family == 'storyworld':
        actors = rng.sample(range(10, 40), 4)
        env = {'initial': actors[0], 'transfers': actors[1:]}
        prompt = 'The item starts with initial owner. Each transfer changes its owner. Return final owner.'
    elif family == 'boolean_repair':
        target = rng.randrange(16, 32)
        bit = rng.randrange(5)
        env = {'observed': target ^ (1 << bit), 'target': target}
        prompt = 'Find the zero-indexed bit to flip to match the target. Return the bit index.'
    else:
        # x0+x1, x1+x2, x2 over GF(2): unique solution, encoded as 0..7.
        x = rng.randrange(8)
        env = {'rows': [[3, ((x & 3).bit_count() % 2)], [6, ((x & 6).bit_count() % 2)], [4, ((x & 4).bit_count() % 2)]]}
        prompt = 'Solve the GF(2) equations (bitmask, parity). Return the integer encoding x.'
    return {'root': f'{family}:{seed}', 'family': family, 'split': 'public_dev',
            'prompt': prompt, 'environment': env, 'grader': 'strict-int-v1', 'hint': ''}


def solutions(task):
    """Exact finite validation, including ambiguous and inconsistent candidates."""
    e, family = task['environment'], task['family']
    if family == 'pointer':
        edges = e['edges']
        if type(e['hops']) is not int or not 0 <= e['hops'] <= 64:
            return []
        if len({a for a, _ in edges}) != len(edges):
            return []
        p = e['start']
        for _ in range(e['hops']):
            nxt = [b for a, b in edges if a == p]
            if len(nxt) != 1:
                return []
            p = nxt[0]
        return [p]
    if family == 'storyworld':
        return [e['transfers'][-1] if e['transfers'] else e['initial']]
    if family == 'boolean_repair':
        if not all(type(e[k]) is int and 0 <= e[k] < 32 for k in ('observed', 'target')):
            return []
        return [i for i in range(5) if e['observed'] ^ (1 << i) == e['target']]
    if family == 'binary_nullspace':
        if not all(type(m) is int and 0 <= m < 8 and type(b) is int and b in (0, 1) for m, b in e['rows']):
            return []
        return [x for x in range(8) if all((x & m).bit_count() % 2 == b for m, b in e['rows'])]
    raise ValueError('unknown family')


def grade(task, answer):
    if task['grader'] != 'strict-int-v1':
        raise ValueError('unknown grader')
    gold = solutions(task)
    return len(gold) == 1 and type(answer) is int and answer == gold[0]


def validate(task):
    gold = solutions(task)
    if len(gold) != 1 or type(gold[0]) is not int:
        raise ValueError('candidate must have one integer solution')
    ref = gold[0]
    controls = [None, 'Use the relevant information to solve the problem.', str(ref), ref + 1, True]
    if not grade(task, ref) or any(grade(task, c) for c in controls):
        raise ValueError('grader control failed')
    return ref


def rescue(task, hint):
    if type(hint) is not str or not hint.strip():
        raise ValueError('nonempty hint required')
    return dict(deepcopy(task), hint=hint)


def summarize(task, harness, model, phase, rows):
    """One terminal verdict per trial; retries preserve trial identity and seed."""
    if phase not in ('discovery', 'confirmation') or not harness or not model:
        raise ValueError('invalid measurement key')
    key = (digest(task), harness, model, phase)
    seen, terminal, next_retry, seeds = set(), {}, {}, {}
    for row in rows:
        if tuple(row['key']) != key or row['outcome'] not in VALID | INFRA:
            raise ValueError('mixed measurement or unknown outcome')
        trial, retry, seed = row['trial'], row['retry'], row['seed']
        if not isinstance(trial, str) or not trial or type(retry) is not int or type(seed) is not int:
            raise ValueError('invalid trial identity')
        if trial in terminal or retry != next_retry.get(trial, 0) or (trial, retry) in seen:
            raise ValueError('duplicate or out-of-order retry')
        if trial in seeds and seed != seeds[trial] or trial not in seeds and seed in seeds.values():
            raise ValueError('changed or reused seed')
        seeds[trial] = seed
        seen.add((trial, retry))
        next_retry[trial] = retry + 1
        if row['outcome'] in VALID:
            terminal[trial] = row['outcome']
    outcomes = Counter(terminal.values())
    return {'n': len(terminal), 'passes': outcomes['pass'], 'infra_attempts': len(seen) - len(terminal),
            'pending_trials': len(seeds) - len(terminal), 'terminal_outcomes': dict(outcomes)}


def decision(n, k):
    """Discovery only: all-pass at 4+, zero at 8+, final mixed-rate gate."""
    if n not in STAGES or type(k) is not int or not 0 <= k <= n:
        raise ValueError('invalid screening stage')
    if n >= 4 and k == n:
        return 'easy_drop'
    if n >= 8 and k == 0:
        return 'audit_zero'
    if n < 16:
        return 'continue'
    return 'retain_pilot' if F(1, 5) <= F(k, n) <= F(4, 5) else 'tail_review'


def screen_law(p):
    """Exact distribution under independent Bernoulli(p) trials; no fitted model."""
    p = F(p)
    if not 0 <= p <= 1:
        raise ValueError('invalid probability')
    states = {0: F(1)}
    out = Counter()
    last = 0
    for n in STAGES:
        step = n - last
        nxt = Counter()
        for k, w in states.items():
            for j in range(step + 1):
                mass = w * comb(step, j) * p**j * (1-p)**(step-j)
                label = decision(n, k+j)
                if label == 'continue':
                    nxt[k+j] += mass
                else:
                    out[(n, label)] += mass
        states, last = nxt, n
    return dict(out)
