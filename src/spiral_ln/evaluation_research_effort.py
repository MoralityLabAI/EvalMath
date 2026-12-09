"""RESEARCH-EFFORT-01: exact synthetic two-attempt policy replay, no model calls."""
from dataclasses import dataclass
from fractions import Fraction

POLICIES = ('low_low', 'high_high', 'low_high', 'failure_aware')
COST = {'low': 20, 'high': 60, 'repair': 25, 'verify': 5, 'classify': 3, 'audit': 10}
BUDGET = 130
DOMAINS = ('lean', 'mechinterp', 'numerical', 'engineering')
MODES = ('easy', 'hard', 'repairable', 'false_reject', 'false_pass', 'unsolved')


@dataclass(frozen=True)
class Attempt:
    valid: bool  # sealed evaluator truth, never a policy input
    passed: bool  # ordinary verifier decision
    hint: str = 'hard'  # classifier-visible failure evidence
    audit_passed: bool = False  # separate adjudicator, can also be wrong


@dataclass(frozen=True)
class Root:
    root_id: str
    domain: str
    mode: str
    traces: dict  # action history -> Attempt; replay is history-dependent


def fixtures():
    """48 deliberately constructed roots; repetition is not empirical independence."""
    good = Attempt(True, True)
    bad = Attempt(False, False)
    repairable = Attempt(False, False, 'simple')
    rejected = Attempt(True, False, 'invalid_verifier', True)
    false_pass = Attempt(False, True)
    cases = {
        'easy': (good, bad, good, good, good, bad),
        'hard': (bad, good, bad, good, bad, good),
        'repairable': (repairable, bad, bad, bad, good, bad),
        'false_reject': (rejected, good, bad, good, bad, good),
        'false_pass': (false_pass, good, bad, good, bad, good),
        'unsolved': (bad, bad, bad, bad, bad, bad),
    }
    keys = (('low',), ('high',), ('low', 'low'), ('low', 'high'),
            ('low', 'repair'), ('high', 'high'))
    return tuple(Root(f'{d}-{i:02d}', d, m, dict(zip(keys, cases[m])))
                 for d in DOMAINS for i, m in enumerate(MODES * 2))


def replay(root, policy, budget=BUDGET):
    if policy not in POLICIES or type(budget) is not int or budget < 0:
        raise ValueError('invalid policy or budget')
    spent, path, events = 0, [], []
    accepted = None
    action = 'high' if policy == 'high_high' else 'low'
    for turn in range(2):
        charge = COST[action] + COST['verify']
        if spent + charge > budget:
            break
        spent += charge
        path.append(action)
        attempt = root.traces[tuple(path)]
        events.append((action, attempt.passed))
        if attempt.passed:
            accepted = attempt
            break
        if turn == 1:
            break
        if policy == 'failure_aware':
            if spent + COST['classify'] > budget:
                break
            spent += COST['classify']
            events.append(('classify', attempt.hint))
            if attempt.hint == 'invalid_verifier':
                if spent + COST['audit'] <= budget:
                    spent += COST['audit']
                    events.append(('audit', attempt.audit_passed))
                    if attempt.audit_passed:
                        accepted = attempt
                break
            action = 'repair' if attempt.hint == 'simple' else 'high'
        else:
            action = 'low' if policy == 'low_low' else 'high'
    # Truth is inspected only after policy termination; accepted invalid output is a false acceptance.
    return {'root_id': root.root_id, 'policy': policy, 'spent': spent,
            'accepted': accepted is not None, 'valid': accepted is not None and accepted.valid,
            'false_accept': accepted is not None and not accepted.valid,
            'events': events, 'attempts': len(path)}


def summarize(rows):
    n = len(rows)
    if not n or len({r['root_id'] for r in rows}) != n or len({r['policy'] for r in rows}) != 1:
        raise ValueError('one row per root and policy required')
    total = sum(r['spent'] for r in rows)
    valid = sum(r['valid'] for r in rows)
    return {'roots': n, 'valid': valid, 'accepted': sum(r['accepted'] for r in rows),
            'false_accept': sum(r['false_accept'] for r in rows), 'cost': total,
            'valid_per_cost': str(Fraction(valid, total)) if total else None,
            'valid_rate': str(Fraction(valid, n))}
