"""EBM-03: development-only controlled-language episodic worlds."""
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def root(index):
    rng = random.Random(202612090300 + index)
    k = 4 + index % 4
    objects = [f'person{i}' for i in range(k)]
    cues = [f'key{i}' for i in range(k)]
    rooms = [f'room{i}' for i in range(3)]
    rng.shuffle(objects)
    rng.shuffle(cues)
    rng.shuffle(rooms)
    a = list(zip(objects, cues))
    twin = a.copy()
    twin[0], twin[1] = (objects[0], cues[1]), (objects[1], cues[0])
    b = {c: rng.choice(rooms) for c in cues}
    b[cues[0]] = b[cues[1]] = rooms[0]
    history = [(c, rng.choice(rooms)) for c in rng.sample(cues, k)]
    history += [(c, b[c]) for c in rng.sample(cues, k)]
    branches = [[], [(cues[0], rooms[1])],
                [(cues[2], next(r for r in rooms if r != b[cues[2]]))],
                [(cues[0], rooms[1]), (cues[0], rooms[0])]]
    return objects, (a, twin), history, branches


def oracle(bindings, history, writes, objects):
    owners = dict(bindings)
    locations = dict(history + writes)
    return [locations[owners[o]] for o in objects]


def render(bindings, history, writes, objects, variant):
    rows = [f'Bind {o} to {c}.' for o, c in bindings]
    moves = [f'At {i}: move {c} to {r}.' for i, (c, r) in enumerate(history + writes)]
    if variant:
        rows.reverse()
        moves.reverse()
    return '\n'.join(['Each person owns one key. Higher times supersede lower times.',
                      *rows, *moves, 'Query: ' + ', '.join(objects),
                      'Return a JSON array of room names in query order.'])


def parse_oracle(prompt):
    binds = dict(re.findall(r'^Bind (person\d+) to (key\d+)\.$', prompt, re.M))
    moves = [(int(t), c, r) for t, c, r in re.findall(r'^At (\d+): move (key\d+) to (room\d+)\.$', prompt, re.M)]
    query = re.search(r'^Query: (.+)$', prompt, re.M).group(1).split(', ')
    return [max((t, r) for t, c, r in moves if c == binds[o])[1] for o in query]


def build():
    public, gold = [], []
    changes = Counter()
    for i in range(64):
        objects, twins, history, branches = root(i)
        query = sorted(objects)
        answers = [[oracle(a, history, w, query) for w in branches] for a in twins]
        assert answers[0][0] == answers[1][0]
        assert answers[0][1] != answers[1][1]
        assert answers[0][2] == answers[1][2]
        for side, a in enumerate(twins):
            assert answers[side][0] == answers[side][3]
            for branch, w in enumerate(branches):
                changes[branch] += sum(x != y for x, y in zip(answers[side][0], answers[side][branch]))
                for variant in range(2):
                    prompt = render(a, history, w, query, variant)
                    case = digest(['ebm03-dev', i, side, branch, variant])
                    public.append({'id': case, 'root': f'dev-{i:03}', 'prompt': prompt})
                    gold.append({'id': case, 'side': side, 'branch': branch, 'variant': variant,
                                 'answer': answers[side][branch]})
                    assert parse_oracle(prompt) == answers[side][branch]
    assert len({p['id'] for p in public}) == len(public)
    assert len({p['prompt'] for p in public}) == len(public)
    return public, gold, dict(changes)


def receipt(public, gold, changes):
    return {'schema': 'ebm-03/v1', 'evidence': 'synthetic mechanism result',
            'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'development_groups': len({p['root'] for p in public}),
            'cases': len(public), 'answer_positions': sum(len(g['answer']) for g in gold),
            'paired_collision_groups': 64, 'parsed_oracle_agreements': len(gold),
            'changed_positions_per_branch_before_rendering': changes,
            'public_sha256_canonical': digest(public), 'gold_sha256_canonical': digest(gold),
            'confirmation_generated': False, 'neural_results': None}


def main(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    public, gold, changes = build()
    for name, data in [('development_prompts', public), ('development_gold', gold),
                       ('ebm03', receipt(public, gold, changes))]:
        (destination / (name + '.json')).write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    import sys
    main(sys.argv[1])
