"""EBM-04B: bounded version logs, with chronological cutoff queries."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from .evaluation_episodic_storyworld import root, oracle

POLICIES = ('fifo', 'latest', 'change_fifo', 'current_first', 'anchor_checkpoint')
BUDGETS = (32, 64, 128)
NOVELTY = (1, 4, 16)


def read(records, key, cutoff=None):
    for k, v, t in reversed(records):
        if k == key and (cutoff is None or t <= cutoff):
            return v
    return None


def insert(records, rec, policy, cap):
    key, value, time = rec
    if policy in ('change_fifo', 'current_first') and read(records, key) == value:
        return  # retain original version start, not the no-op timestamp
    if policy == 'latest':
        records[:] = [r for r in records if r[0] != key]
    records.append(rec)
    if len(records) > cap:
        victim = 0
        if policy == 'current_first':
            latest = {r[0]: i for i, r in enumerate(records)}
            victim = next((i for i, r in enumerate(records) if latest[r[0]] != i), 0)
        records.pop(victim)


def events(scope, bindings, hist):
    return [((scope, 'bind', o), c) for o, c in bindings] + [((scope, 'loc', c), r) for c, r in hist]


def answers(records, scope, query, writes=(), cutoff=None):
    overrides = dict(writes)
    result = []
    for obj in query:
        cue = read(records, (scope, 'bind', obj), cutoff)
        result.append(overrides[cue] if cue in overrides else read(records, (scope, 'loc', cue), cutoff))
    return result


def workload(i, side, novelty):
    objects, twins, hist, branches = root(i)
    query = sorted(objects)
    a = twins[side]
    stream = events('target', a, hist)
    cutoff = 2 * len(query) - 1
    target = [oracle(a, hist, w, query) for w in branches]
    past = oracle(a, hist[:len(query)], [], query)
    for j in range(16):
        _, distractors, moves, _ = root(1000 + 16*i + j)
        stream.extend(events('d'+str(j % novelty), distractors[0], moves))
    return [(k, v, t) for t, (k, v) in enumerate(stream)], query, branches, cutoff, target, past


def run():
    rows = []
    lossless = []
    for novelty in NOVELTY:
        for i in range(64):
            for side in range(2):
                stream, query, branches, cutoff, target, past = workload(i, side, novelty)
                compact = []
                for rec in stream:
                    insert(compact, rec, 'change_fifo', len(stream))
                # Independent replay at every event: compare complete state after each prefix.
                state, reconstructed = {}, {}
                retained = {r[2]: r for r in compact}
                for key, value, time in stream:
                    state[key] = value
                    if time in retained:
                        k, v, _ = retained[time]
                        reconstructed[k] = v
                    assert state == reconstructed
                lossless.append((novelty, len(stream), len(compact)))
                latest = {key: value for key, value, _ in stream}
                for cap in BUDGETS:
                    for policy in POLICIES:
                        mem = []
                        checkpoint = []
                        for rec in stream:
                            effective = 'current_first' if policy == 'anchor_checkpoint' else policy
                            insert(mem, rec, effective, cap - len(checkpoint))
                            if policy == 'anchor_checkpoint' and rec[2] == cutoff:
                                checkpoint = list(mem)
                                assert len(checkpoint) == 2 * len(query)
                                while len(mem) + len(checkpoint) > cap:
                                    mem.pop(0)
                            assert len(mem) + len(checkpoint) <= cap
                        observed = [answers(mem, 'target', query, w) for w in branches]
                        historical = answers(checkpoint if policy == 'anchor_checkpoint' else mem, 'target', query, cutoff=cutoff)
                        all_correct = sum(read(mem, key) == value for key, value in latest.items())
                        if policy in ('current_first', 'anchor_checkpoint') and len(latest) <= cap - len(checkpoint):
                            assert all_correct == len(latest)
                        rows.append(dict(novelty=novelty, root=i, side=side, cap=cap, policy=policy,
                                         full=int(observed == target), historical=int(historical == past),
                                         live_correct=all_correct, live_total=len(latest), slots=len(mem)+len(checkpoint)))
    return rows, lossless


def receipt():
    rows, lossless = run()
    summary = []
    for n in NOVELTY:
        for c in BUDGETS:
            for p in POLICIES:
                g = [r for r in rows if (r['novelty'], r['cap'], r['policy']) == (n,c,p)]
                summary.append(dict(novelty=n, cap=c, policy=p, streams=len(g),
                    full=sum(r['full'] for r in g), historical=sum(r['historical'] for r in g),
                    live=str(Fraction(sum(r['live_correct'] for r in g),sum(r['live_total'] for r in g))),
                    mean_slots=str(Fraction(sum(r['slots'] for r in g),len(g)))))
    savings = [dict(novelty=n, raw=sum(a for x,a,b in lossless if x==n),
                    changed=sum(b for x,a,b in lossless if x==n)) for n in NOVELTY]
    return dict(schema='ebm-04b/v1', evidence='synthetic mechanism result',
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                rows=len(rows), development_groups=64, lossless_streams=len(lossless), savings=savings,
                summary=summary, confirmation_generated=False, neural_results=None,
                raw_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(receipt(), sort_keys=True, indent=2))
