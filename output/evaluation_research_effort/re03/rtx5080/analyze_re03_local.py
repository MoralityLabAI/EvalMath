"""Review RE03 journals and reproduce descriptive metrics at the task and family levels."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ARMS = ('initial', 'continue_low_a', 'continue_low_b', 'continue_high', 'fresh_high')
CONTRASTS = [('initial', arm) for arm in ARMS[1:]] + [
    ('continue_low_a', 'continue_low_b'), ('continue_low_a', 'continue_high'),
    ('fresh_high', 'continue_high'),
]
POLICIES = {
    'stop_after_initial': lambda row: ['initial'],
    'fresh_high': lambda row: ['fresh_high'],
    'forced_high': lambda row: ['initial', 'continue_high'],
    'stop_if_pass_else_high': lambda row: ['initial'] if row['initial']['verifier_accept']
        else ['initial', 'continue_high'],
    'stop_if_pass_else_low': lambda row: ['initial'] if row['initial']['verifier_accept']
        else ['initial', 'continue_low_a'],
}


def review(path, runner, oracle):
    manifest = json.loads((path / 'manifest.json').read_text())
    tasks = {task: (family, data) for task, family, data in manifest['roots']}
    events = [json.loads(line) for line in (path / 'journal.jsonl').read_text().splitlines()]
    sent = [event for event in events if event['event'] == 'request']
    requests = {(event['task'], event['arm']): event for event in sent}
    assert len(requests) == len(sent)
    scores = {e['task']: e['arms'] for e in events if e['event'] == 'adjudicated'}
    groups = {root: {} for root in tasks}
    failures = []
    response_errors = []
    for event in events:
        if event['event'] != 'response':
            continue
        task, arm = event['task'], event['arm']
        family, data = tasks[task]
        reply = event['response']
        cap = requests[task, arm]['payload']['max_tokens']
        try:
            raw, finish, usage = runner.inspect_response(reply, cap)
        except (ValueError, TypeError, KeyError) as exc:
            response_errors.append(dict(task=task, arm=arm, error_type=type(exc).__name__, detail=str(exc)))
            continue
        candidate = runner.classify(family, data, raw, finish)
        if task in scores:
            assert {**candidate, 'usage': usage} == scores[task][arm]
        gold = oracle.reference(family, data)
        assert oracle.canonical(gold) == oracle.canonical(oracle.primary(family, data))

        normalized = None
        fields = []
        try:
            parsed = oracle.parse(raw)
        except (ValueError, TypeError, RecursionError):
            syntax = 'invalid_envelope'
        else:
            expected = gold['answer']
            actual = parsed['answer']
            fields = sorted(expected.keys() ^ actual.keys())
            fields.extend(key for key in expected.keys() & actual.keys() if type(actual[key]) is not type(expected[key]))
            try:
                normalized = oracle.normalize(family, parsed)
            except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError, RecursionError):
                syntax = 'invalid_schema'
            else:
                syntax = 'invalid_schema' if fields else 'well_formed'
        if candidate['valid']:
            assert syntax == 'well_formed'
            category = 'valid'
        elif finish == 'length':
            category = 'cap_truncation'
        elif syntax != 'well_formed':
            category = syntax
        else:
            category = 'semantic'
        if category == 'semantic':
            fields = sorted(key for key, val in gold['answer'].items() if normalized['answer'][key] != val)
            if normalized['finding'] != gold['finding']:
                fields.append('finding')
        if not candidate['valid']:
            failures.append(dict(task=task, family=family, arm=arm, category=category,
                                 format=syntax, finish_reason=finish, fields=sorted(fields)))
        reason = reply['choices'][0]['message'].get('reasoning_content') or ''
        groups[task][arm] = dict(**candidate, category=category, format=syntax, usage=usage,
                                 content=raw, reasoning=reason, normalized=normalized)

    ordered_requests = []
    for task, (family, data) in tasks.items():
        seed = int(runner.digest(f'{manifest["seed"]}:{task}')[:8], 16) & 0x7fffffff
        order = list(runner.ARMS)
        runner.random.Random(seed).shuffle(order)
        draft = groups[task].get('initial', {}).get('content')
        for arm in ('initial', *order):
            ordered_requests.append((task, arm))
            if (task, arm) not in requests:
                continue
            cap = manifest['high'] if arm in ('continue_high', 'fresh_high') else manifest['low']
            offset = 0 if arm == 'initial' else 2 if arm == 'continue_low_b' else 1
            expected = runner.messages(family, data, draft if arm.startswith('continue') else None)
            assert requests[task, arm]['payload'] == dict(model=manifest['model'], messages=expected,
                   temperature=0.2, seed=(seed + offset) & 0x7fffffff, max_tokens=cap, stream=False)
    assert list(requests) == ordered_requests[:len(sent)]

    all_rows = [row for row in groups.values() if set(row) == set(ARMS)]
    per_family = {kind: [groups[task] for task, (family, _) in tasks.items()
                         if family == kind and set(groups[task]) == set(ARMS)]
                  for kind in sorted({family for family, _ in tasks.values()})}
    return dict(total=describe(all_rows), families={k: describe(v) for k, v in per_family.items()},
                failures=failures, tasks_planned=len(tasks), requests=len(requests),
                response_count=sum(e['event'] == 'response' for e in events),
                response_errors=response_errors,
                transport_errors=[e for e in events if e['event'] == 'transport_error'],
                partial_tasks=[task for task, row in groups.items()
                               if any((task, arm) in requests for arm in ARMS) and set(row) != set(ARMS)])


def matrix(rows, left, right):
    cells = Counter((row[left]['valid'], row[right]['valid']) for row in rows)
    return {f'{int(a)}{int(b)}': cells[a, b] for a, b in ((True, True), (True, False), (False, True), (False, False))}


def describe(rows):
    by_arm = {}
    for arm in ARMS:
        responses = [row[arm] for row in rows]
        by_arm[arm] = dict(valid=sum(item['valid'] for item in responses),
                           tokens=usage_totals(responses),
                           outcomes=dict(Counter(item['category'] for item in responses)),
                           format_counts=dict(Counter(item['format'] for item in responses)),
                           length_finishes=sum(item['finish_reason'] == 'length' for item in responses),
                           separate_reasoning=sum(bool(item['reasoning']) for item in responses),
                           verifier_disagreements=sum(item['valid'] != item['verifier_accept'] for item in responses),
                           deterioration=dict(Counter(row[arm]['category'] for row in rows
                                                      if row['initial']['valid'] and not row[arm]['valid'])))

    variability = dict(validity_disagree=sum(row['continue_low_a']['valid'] != row['continue_low_b']['valid'] for row in rows),
                       final_text_disagree=sum(row['continue_low_a']['content'] != row['continue_low_b']['content'] for row in rows),
                       reasoning_text_disagree=sum(row['continue_low_a']['reasoning'] != row['continue_low_b']['reasoning'] for row in rows),
                       completion_token_disagree=sum(row['continue_low_a']['usage']['completion_tokens']
                                                     != row['continue_low_b']['usage']['completion_tokens'] for row in rows),
                       parsed_answer_disagree=sum(
                           row['continue_low_a']['format'] == row['continue_low_b']['format'] == 'well_formed'
                           and row['continue_low_a']['normalized'] != row['continue_low_b']['normalized'] for row in rows),
                       both_well_formed=sum(row['continue_low_a']['format'] == row['continue_low_b']['format'] == 'well_formed' for row in rows))
    less, same, more = [], [], []
    differences = []
    for row in rows:
        diff = row['continue_high']['usage']['completion_tokens'] - row['continue_low_a']['usage']['completion_tokens']
        differences.append(diff)
        (more if diff > 0 else less if diff < 0 else same).append(row)
    dose = dict(more=len(more), equal=len(same), less=len(less), extra_tokens=sum(differences),
                low_hits_cap=sum(row['continue_low_a']['finish_reason'] == 'length' for row in rows),
                high_hits_cap=sum(row['continue_high']['finish_reason'] == 'length' for row in rows),
                more_tokens_matrix=matrix(more, 'continue_low_a', 'continue_high'),
                equal_tokens_matrix=matrix(same, 'continue_low_a', 'continue_high'),
                fewer_tokens_matrix=matrix(less, 'continue_low_a', 'continue_high'),
                low_valid_to_high_invalid=dict(Counter(row['continue_high']['category'] for row in rows
                                                   if row['continue_low_a']['valid'] and not row['continue_high']['valid'])))

    policies = {}
    for name, choice in POLICIES.items():
        paths = [[row[arm] for arm in choice(row)] for row in rows]
        tokens = usage_totals([item for path in paths for item in path])
        valid = sum(path[-1]['valid'] for path in paths)
        policies[name] = dict(valid=valid, tokens=tokens, calls=sum(map(len, paths)),
                             valid_per_million_tokens=1_000_000 * valid / tokens['total_tokens'] if rows else None,
                             false_accept=sum(path[-1]['verifier_accept'] and not path[-1]['valid'] for path in paths))
    return dict(n=len(rows), arms=by_arm, paired={f'{a}__{b}': matrix(rows, a, b) for a, b in CONTRASTS},
                dose=dose, variability=variability, policies=policies)


def usage_totals(responses):
    return {field: sum(row['usage'][field] for row in responses)
            for field in ('prompt_tokens', 'completion_tokens', 'total_tokens')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(args.repo.resolve() / directory) for directory in ('scripts', 'src')]
    import run_research_effort_03 as runner
    from spiral_ln import evaluation_research_effort_02 as oracle
    result = {phase: review(args.run / phase, runner, oracle) for phase in ('smoke', 'dev')
              if (args.run / phase / 'journal.jsonl').is_file()}
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
