"""Public finite verifier-admission fixtures; no model calls or private gold."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, product
import json
from math import comb
import re


TASKS = (
    ('paired-01', 'paired', [[0, 1]] * 6 + [[1, 1], [0, 0]]),
    ('paired-02', 'paired', [[0, 1], [1, 0], [0, 1], [0, 0]]),
    ('affine-02', 'affine', [7, 3, 2]),
    ('affine-01', 'affine', [8, 4, 1]),
    ('trace-02', 'trace', [1, [['', '1'], ['F', '0'], ['FF', '1'], ['R', '0'], ['RF', '1'], ['FRF', '1']]]),
    ('trace-01', 'trace', [1, [['', '1'], ['FF', '0'], ['R', '?'], ['FR', '0'], ['RF', '0'], ['FRF', '1']]]),
    ('split-01', 'split', [['a', 'b'], ['c'], ['d', 'e']]),
    ('split-02', 'split', [['a', 'b', 'a'], ['b', 'c'], ['d', 'a', 'd']]),
)

PROMPTS = {
    'paired': ('Pairs are [baseline, treatment] binary outcomes. Report wins, losses, ties, '
               'and p (exact one-sided sign-test probability of at least the observed wins '
               'among discordant pairs, under fair independent signs). The property is p <= 1/20. '
               'Answer keys: wins, losses, ties, p. Encode p as a rational string.'),
    'affine': ('Input [n,a,b]. For f(x)=(a*x+b) mod n on 0<=x<n, report collisions '
               '(number of distinct unordered colliding pairs), pairs (all such pairs), '
               'and injective (boolean). The property is injectivity. Pair/list order is irrelevant. '
               'Answer keys: collisions, pairs, injective.'),
    'trace': ('Input [initial_bit, [[word, observed_token], ...]]. F flips; R sets 0; '
              'the empty word is identity. Report wrong_bit (binary but wrong), non_bit '
              '(token other than 0 or 1), disagree_groups (number of equivalence classes '
              'of words inducing the same map on both bits whose observed tokens differ, '
              'including non-bit tokens), reset_corrupt (any incorrect observed token in a '
              'word containing R). The property is that all four counts are zero. '
              'Answer keys: wrong_bit, non_bit, disagree_groups, reset_corrupt.'),
    'split': ('Input [train_roots, dev_roots, confirm_roots]. Report train, dev, confirm '
              '(distinct root counts), duplicate_rows (total rows beyond the first occurrence '
              'within each split), overlap (all root IDs present in more than one split, unordered). '
              'The property is no duplicates and no overlap. Answer keys: train, dev, confirm, duplicate_rows, overlap.'),
}


def public_prompts():
    return [{'id': tid, 'kind': kind, 'input': data, 'instruction': PROMPTS[kind] +
             ' Return only JSON with keys finding (positive if the property holds, negative otherwise) and answer (object). '
             'A valid negative finding is a successful deliverable.'} for tid, kind, data in TASKS]


def report(answer, prop):
    return {'finding': 'positive' if prop else 'negative', 'answer': answer}


def primary(kind, data):
    if kind == 'paired':
        w = sum(b > a for a, b in data)
        l = sum(b < a for a, b in data)
        n = w + l
        p = Fraction(sum(comb(n, k) for k in range(w, n + 1)), 2 ** n)
        return report(dict(wins=w, losses=l, ties=len(data)-n, p=str(p)), p <= Fraction(1, 20))
    if kind == 'affine':
        n, a, b = data
        buckets = defaultdict(list)
        for x in range(n):
            buckets[(a*x+b) % n].append(x)
        pairs = sorted([list(p) for group in buckets.values() for p in combinations(group, 2)])
        return report(dict(collisions=len(pairs), pairs=pairs, injective=not pairs), not pairs)
    if kind == 'trace':
        initial, rows = data
        wrong = nonbit = reset = 0
        groups = defaultdict(set)
        for word, observed in rows:
            a, b = 1, 0
            for ch in word:
                a, b = (0, 0) if ch == 'R' else (a, 1-b)
            expected = str((a*initial+b) % 2)
            binary = observed in ('0', '1')
            wrong += binary and observed != expected
            nonbit += not binary
            reset += 'R' in word and observed != expected
            groups[a, b].add(observed)
        ans = dict(wrong_bit=wrong, non_bit=nonbit, disagree_groups=sum(len(g)>1 for g in groups.values()), reset_corrupt=reset)
        return report(ans, not any(ans.values()))
    if kind == 'split':
        sets = [set(s) for s in data]
        overlap = sorted(set.union(*(a & b for a, b in combinations(sets, 2))))
        dup = sum(len(s)-len(t) for s, t in zip(data, sets))
        return report(dict(train=len(sets[0]), dev=len(sets[1]), confirm=len(sets[2]), duplicate_rows=dup, overlap=overlap), not (dup or overlap))
    raise ValueError('unknown task')


def reference(kind, data):
    """Alternate finite oracle; deliberately independent of primary's algorithms."""
    if kind == 'paired':
        counts = Counter(b-a for a, b in data)
        w, l, t = counts[1], counts[-1], counts[0]
        p = Fraction(sum(sum(bits) >= w for bits in product((0, 1), repeat=w+l)), 2 ** (w+l))
        return report(dict(wins=w, losses=l, ties=t, p=str(p)), 20*p <= 1)
    if kind == 'affine':
        n, a, b = data
        pairs = [[x, y] for x in range(n) for y in range(x+1, n) if (a*x+b) % n == (a*y+b) % n]
        return report(dict(collisions=len(pairs), pairs=pairs, injective=len(pairs)==0), len(pairs)==0)
    if kind == 'trace':
        initial, rows = data
        def endpoint(word, bit):
            if 'R' in word:
                bit = 0
                word = word.rsplit('R', 1)[1]
            return str((bit + word.count('F')) % 2)
        signatures = [(endpoint(w, 0), endpoint(w, 1)) for w, _ in rows]
        corrupt = [o != s[initial] for (_, o), s in zip(rows, signatures)]
        wrong = sum(c and o in {'0', '1'} for c, (_, o) in zip(corrupt, rows))
        nonbit = sum(o not in {'0', '1'} for _, o in rows)
        disagreement = sum(len({o for (_, o), s in zip(rows, signatures) if s == sig}) > 1 for sig in set(signatures))
        reset = sum(c and 'R' in w for c, (w, _) in zip(corrupt, rows))
        return report(dict(wrong_bit=wrong, non_bit=nonbit, disagree_groups=disagreement, reset_corrupt=reset), wrong+nonbit+disagreement+reset==0)
    if kind == 'split':
        counts = [Counter(s) for s in data]
        all_ids = Counter(k for c in counts for k in c)
        overlap = sorted(k for k, v in all_ids.items() if v > 1)
        dup = sum(v-1 for c in counts for v in c.values())
        return report(dict(train=len(counts[0]), dev=len(counts[1]), confirm=len(counts[2]), duplicate_rows=dup, overlap=overlap), dup==0 and not overlap)
    raise ValueError('unknown task')


def parse(raw):
    if not isinstance(raw, str) or len(raw) > 8192:
        raise ValueError('invalid response size')
    def pairs(items):
        obj = {}
        for k, v in items:
            if k in obj:
                raise ValueError('duplicate key')
            obj[k] = v
        return obj
    def reject(_):
        raise ValueError('nonfinite constant')
    val = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)
    if type(val) is not dict or set(val) != {'finding', 'answer'} or val['finding'] not in ('positive', 'negative') or type(val['answer']) is not dict:
        raise ValueError('invalid envelope')
    return val


def normalize(kind, value):
    """Normalize only declared equivalences; exact types are checked by JSON comparison."""
    ans = value['answer'].copy()
    if kind == 'paired':
        p = ans['p']
        if type(p) is not str or len(p) > 64 or not re.fullmatch(r'[0-9]+(?:/[0-9]+|\.[0-9]+)?', p):
            raise ValueError('invalid rational')
        ans['p'] = str(Fraction(p))
    if kind == 'affine':
        pairs = ans['pairs']
        if type(pairs) is not list or any(type(p) is not list or len(p)!=2 or any(type(x) is not int for x in p) for p in pairs):
            raise ValueError('invalid pair list')
        ans['pairs'] = sorted(sorted(p) for p in pairs)
    if kind == 'split':
        ids = ans['overlap']
        if type(ids) is not list or any(type(x) is not str for x in ids):
            raise ValueError('invalid root list')
        ans['overlap'] = sorted(ids)
    return {'finding': value['finding'], 'answer': ans}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)


def verify(kind, data, raw, *, weak=False):
    """Return only a boolean to the caller; never disclose gold or detailed diffs."""
    try:
        val = parse(raw)
        return weak or canonical(normalize(kind, val)) == canonical(primary(kind, data))
    except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError, RecursionError):
        return False


def mutations(kind, gold):
    """Public mutation bank with explicit labels, not inferred from verifier output."""
    def edit(fn):
        obj = json.loads(canonical(gold))
        fn(obj)
        return canonical(obj)
    first = next(k for k, v in gold['answer'].items() if type(v) is int)
    def alternate(obj):
        ans = obj['answer']
        if kind == 'paired':
            p = Fraction(ans['p'])
            ans['p'] = f'{2*p.numerator}/{2*p.denominator}'
        elif kind == 'affine':
            ans['pairs'] = [p[::-1] for p in ans['pairs'][::-1]]
        elif kind == 'split':
            ans['overlap'] = ans['overlap'][::-1]
    good = canonical(gold)
    variants = [
        ('correct', True, good),
        ('equivalent', True, edit(alternate) + '\n '),
        ('wrong_value', False, edit(lambda o: o['answer'].__setitem__(first, o['answer'][first]+1))),
        ('bool_for_int', False, edit(lambda o: o['answer'].__setitem__(first, True))),
        ('float_for_int', False, edit(lambda o: o['answer'].__setitem__(first, float(o['answer'][first])))),
        ('missing_field', False, edit(lambda o: o['answer'].pop(first))),
        ('extra_field', False, edit(lambda o: o['answer'].__setitem__('unverified', 1))),
        ('inverted_claim', False, edit(lambda o: o.__setitem__('finding', 'negative' if o['finding']=='positive' else 'positive'))),
        ('duplicate_key', False, good[:-1] + ',"finding":"positive"}'),
        ('truncated', False, good[:-1]),
        ('nonfinite', False, '{"finding":"positive","answer":{"x":NaN}}'),
        ('wrong_envelope', False, '[]'),
        ('oversize', False, good + ' '*8193),
    ]
    if kind == 'paired':
        variants.append(('zero_denominator', False, edit(lambda o: o['answer'].__setitem__('p', '1/0'))))
    if kind in ('affine', 'split'):
        field = 'pairs' if kind == 'affine' else 'overlap'
        if gold['answer'][field]:
            variants.append(('duplicate_witness', False, edit(lambda o: o['answer'][field].append(o['answer'][field][0]))))
    return variants


def admission():
    rows = []
    for tid, kind, data in TASKS:
        gold = reference(kind, data)
        if canonical(gold) != canonical(primary(kind, data)):
            raise AssertionError('oracle disagreement: ' + tid)
        for name, valid, raw in mutations(kind, gold):
            rows.append(dict(task=tid, mutation=name, valid=valid,
                             weak=verify(kind, data, raw, weak=True), hardened=verify(kind, data, raw)))
    return rows


def summarize(rows, key):
    return dict(accepted_valid=sum(r['valid'] and r[key] for r in rows),
                rejected_valid=sum(r['valid'] and not r[key] for r in rows),
                accepted_invalid=sum(not r['valid'] and r[key] for r in rows),
                rejected_invalid=sum(not r['valid'] and not r[key] for r in rows))
