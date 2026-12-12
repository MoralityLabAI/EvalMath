"""Frozen small panel, response scoring, and dev-only verified export."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from game_comp02 import (canonical, digest, readout_cases, planning_cases, score_readout,
                         verify_plan, stage_a, stage_b, encode_exact, planning_oracle)


def panel(split, per_cell=2):
    groups = defaultdict(list)
    for p, g in readout_cases(split):
        groups[p['root'], p['horizon']].append((p, g))
    for key, pairs in sorted(groups.items()):
        for p, g in sorted(pairs, key=lambda pair: digest(['panel-v1', pair[0]['id']]))[:per_cell]:
            for budget in sorted({g['rank']//2, g['rank'], p['world']['bits']}):
                task = {'id': digest([p['id'], budget]), 'root': p['root'], 'kind': 'readout',
                        'budget': budget, 'input': p}
                yield task, {'id': task['id'], 'gold': g}
    for p, g in planning_cases(split):
        yield {'id': p['id'], 'root': p['id'], 'kind': 'planning', 'input': p}, {'id': p['id'], 'gold': g}


def score(split, predictions):
    tasks = dict((p['id'], (p, g['gold'])) for p, g in panel(split))
    by_id = {}
    for pred in predictions:
        if type(pred) is not dict or pred.get('id') not in tasks or pred['id'] in by_id:
            raise ValueError('unknown, missing or duplicate task ID')
        by_id[pred['id']] = pred
    buckets = defaultdict(lambda: defaultdict(int))
    verified = []
    for id, (task, gold) in tasks.items():
        p = task['input']
        pred = by_id.get(id, {})
        if task['kind'] == 'readout':
            budget = task['budget']
            label = 'rank' if budget == gold['rank'] else 'below_rank' if budget < gold['rank'] else 'above_rank'
            bucket = buckets['readout/'+label]
            code = pred.get('code')
            valid = type(code) is str and len(code) == budget and not (set(code)-{'0','1'})
            ok, n = score_readout(gold, pred.get('answers') if valid else None)
            bucket['correct_bits'] += ok
            bucket['total_bits'] += n
            bucket['valid_codes'] += int(valid)
            success = valid and ok == n
            # A successful readout is an outcome, not evidence that the code alone caused it.
            record = {'stage_a': stage_a(p, budget), 'code': code,
                      'stage_b': [stage_b(p,budget,code,i) for i in range(n)] if success else [],
                      'answers': pred.get('answers')}
        else:
            w = p['world']
            bucket = buckets['planning/'+w['kind']]
            cert = pred.get('certificate')
            success = verify_plan(w, cert)
            if 'path' in gold['certificate']:
                bucket['reachable'] += 1
                bucket['optimal_paths'] += int(success and len(cert.get('path', [])) == len(gold['certificate']['path']))
            record = {'world': w, 'certificate': cert,
                      'evidence': 'verified_decision_only' if cert == {'unsat': True} else 'replay_or_closure_verified'}
        bucket['tasks'] += 1
        bucket['submitted'] += int(id in by_id)
        bucket['fully_correct'] += int(success)
        if success and split == 'dev':
            verified.append({'id': id, 'root': task['root'], 'kind': task['kind'], 'record': record})
    return {'split': split, 'buckets': dict(buckets), 'tasks': len(tasks)}, verified


def oracle_predictions(split):
    for p, g in panel(split):
        if p['kind'] == 'planning':
            yield {'id': p['id'], 'certificate': planning_oracle(p['input']['world'])}
        else:
            code = encode_exact(p['input'])
            budget = p['budget']
            # Encode the first budget basis bits; pad with zero or guess missing bits.
            yield {'id': p['id'], 'code': code[:budget].ljust(budget,'0'),
                   'answers': [int(v) for v in code[:budget].ljust(len(code),'0')] if budget < len(code) else list(map(int,code))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('command', choices=['export','score','selftest'])
    ap.add_argument('--split', choices=['dev','confirm'], default='dev')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--predictions', type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.command == 'export':
        with (a.out/'public.jsonl').open('w') as pub, (a.out/'gold.jsonl').open('w') as gold:
            for p,g in panel(a.split):
                pub.write(canonical(p)+'\n')
                gold.write(canonical(g)+'\n')
        return
    if a.command == 'selftest':
        preds = list(oracle_predictions(a.split))
    else:
        if a.predictions is None:
            ap.error('--predictions is required for score')
        preds = [json.loads(line) for line in a.predictions.read_text().splitlines() if line.strip()]
    report, verified = score(a.split,preds)
    (a.out/'scores.json').write_text(json.dumps(report,indent=2)+'\n')
    if a.split == 'dev' and a.command == 'score':
        (a.out/'verified_dev.jsonl').write_text(''.join(canonical(r)+'\n' for r in verified))
    print(json.dumps(report,indent=2))
    if a.command == 'selftest':
        for label,b in report['buckets'].items():
            if label != 'readout/below_rank':
                assert b['fully_correct'] == b['tasks']
        empty,_ = score(a.split,[])
        assert all(b['fully_correct'] == 0 for b in empty['buckets'].values())
        try:
            score(a.split,[preds[0],preds[0]])
        except ValueError:
            pass
        else:
            raise AssertionError('duplicate accepted')
        assert a.split == 'dev' or not verified


if __name__ == '__main__':
    main()
