"""EBM-04: bounded symbolic retention, inspired by reuse/append, not its reproduction."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from .evaluation_episodic_storyworld import root, oracle

POLICIES = ('direct', 'fifo', 'coalesce', 'append_reference')
HORIZONS = (0, 1, 4, 16)
BUDGETS = (16, 32, 64)


class Memory:
    def __init__(self, policy, capacity):
        if policy not in POLICIES or capacity < 1:
            raise ValueError('invalid memory')
        self.policy, self.capacity = policy, capacity
        self.records = [None] * capacity if policy == 'direct' else []

    def write(self, key, value, time):
        rec = (key, value, time)
        if self.policy == 'direct':
            slot = int.from_bytes(hashlib.sha256(repr(key).encode()).digest()[:8], 'big') % self.capacity
            self.records[slot] = rec
            return
        if self.policy == 'coalesce':
            self.records = [r for r in self.records if r[0] != key]
        self.records.append(rec)
        if self.policy != 'append_reference':
            self.records = self.records[-self.capacity:]

    def read(self, key, cutoff=None):
        matches = [r for r in self.records if r is not None and r[0] == key
                   and (cutoff is None or r[2] <= cutoff)]
        return max(matches, key=lambda r: r[2])[1] if matches else None

    def occupancy(self):
        return sum(r is not None for r in self.records)


def events(scope, bindings, history):
    return [((scope, 'bind', o), c) for o, c in bindings] + [((scope, 'loc', c), r) for c, r in history]


def predict(memory, query, writes=(), cutoff=None):
    override = dict(writes)
    answers = []
    for obj in query:
        cue = memory.read(('target', 'bind', obj), cutoff)
        answers.append(override[cue] if cue in override else memory.read(('target', 'loc', cue), cutoff))
    return answers


def run():
    rows = []
    for policy in POLICIES:
        for cap in ((64,) if policy == 'append_reference' else BUDGETS):
            for i in range(64):
                objects, twins, hist, branches = root(i)
                query = sorted(objects)
                k = len(query)
                for side, bindings in enumerate(twins):
                    memory = Memory(policy, cap)
                    t = 0
                    def feed(seq):
                        nonlocal t
                        for key, value in seq:
                            memory.write(key, value, t)
                            t += 1
                    feed(events('target', bindings, hist))
                    cutoff = 2*k-1
                    for j in range(17):
                        if j in HORIZONS:
                            expected = [oracle(bindings, hist, w, query) for w in branches]
                            observed = [predict(memory, query, w) for w in branches]
                            past = oracle(bindings, hist[:k], [], query)
                            past_pred = predict(memory, query, cutoff=cutoff)
                            rows.append(dict(policy=policy, cap=None if policy == 'append_reference' else cap,
                                             root=i, side=side, horizon=j, occupancy=memory.occupancy(),
                                             current=int(observed[0] == expected[0]),
                                             full=int(observed == expected),
                                             historical=int(past_pred == past),
                                             positions=sum(x == y for a,b in zip(observed,expected) for x,y in zip(a,b)),
                                             total=4*k))
                            assert policy == 'append_reference' or memory.occupancy() <= cap
                            if policy == 'append_reference':
                                assert observed == expected and past_pred == past
                        if j < 16:
                            _, distractors, moves, _ = root(1000 + 16*i + j)
                            feed(events('d'+str(j%4), distractors[0], moves))
    return rows


def receipt():
    rows = run()
    summary = []
    for policy in POLICIES:
        for cap in ((None,) if policy == 'append_reference' else BUDGETS):
            for horizon in HORIZONS:
                group = [r for r in rows if (r['policy'],r['cap'],r['horizon']) == (policy,cap,horizon)]
                summary.append(dict(policy=policy, cap=cap, horizon=horizon, worlds=len(group),
                                    **{key: str(Fraction(sum(r[key] for r in group), len(group)))
                                       for key in ('current','full','historical','occupancy')},
                                    positions=str(Fraction(sum(r['positions'] for r in group),sum(r['total'] for r in group)))))
    return dict(schema='ebm-04/v1', evidence='synthetic mechanism result',
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                upstream='9da9a33acae63df2cad5f71d03424562abc82329',
                development_groups=64, rows=len(rows), summary=summary,
                raw_rows_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                neural_results=None, confirmation_generated=False)


if __name__ == '__main__':
    print(json.dumps(receipt(),sort_keys=True,indent=2))
