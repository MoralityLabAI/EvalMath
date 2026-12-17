"""Local-only RE03 agent continuation diagnostic; no tools or verifier feedback to the model."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from spiral_ln.evaluation_research_effort_02 import (
    TASKS, PROMPTS, canonical, normalize, parse, reference, verify,
)

ROOT = Path(__file__).resolve().parents[1]
ARMS = ('continue_low_a', 'continue_low_b', 'continue_high', 'fresh_high')
SYSTEM = 'Solve the supplied finite research task. Return only the requested JSON object. A negative finding can be correct.'
RECHECK = 'Recheck your preceding answer independently against the original task. Return the complete JSON answer again; keep or change it as warranted.'
SUFFIX = ' Return only JSON with keys finding (positive if the property holds, negative otherwise) and answer (object).'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def bank(phase, seed):
    if phase == 'smoke':
        return list(TASKS)
    if phase != 'dev':
        raise ValueError('unknown phase')
    rng = random.Random(seed)
    used = {(k, canonical(d)) for _, k, d in TASKS}
    rows = []
    words = ['', 'F', 'FF', 'R', 'RF', 'FR', 'FRF', 'RFF', 'RR', 'FFR', 'FRRF', 'FFRF']
    for kind in PROMPTS:
        while sum(k == kind for _, k, _ in rows) < 16:
            if kind == 'paired':
                data = [[rng.randrange(2), rng.randrange(2)] for _ in range(rng.randrange(8, 13))]
            elif kind == 'affine':
                n = rng.randrange(5, 13)
                data = [n, rng.randrange(1, n), rng.randrange(n)]
            elif kind == 'trace':
                bit = rng.randrange(2)
                observed = []
                for w in rng.sample(words, 8):
                    b = bit
                    for op in w:
                        b = 0 if op == 'R' else 1 - b
                    token = rng.choice(['0', '1', '?']) if rng.random() < 0.18 else str(b)
                    observed.append([w, token])
                data = [bit, observed]
            else:
                if rng.random() < 0.4:
                    ids = rng.sample(list('abcdefgh'), 8)
                    data = [ids[:3], ids[3:5], ids[5:]]
                else:
                    data = [[rng.choice('abcdefgh') for _ in range(rng.randrange(2, 6))] for _ in range(3)]
            key = kind, canonical(data)
            if key in used:
                continue
            used.add(key)
            rows.append((f'dev-{kind}-{sum(k == kind for _, k, _ in rows):02d}', kind, data))
    rng.shuffle(rows)
    return rows


def messages(kind, data, draft=None):
    msg = [{'role': 'system', 'content': SYSTEM},
           {'role': 'user', 'content': PROMPTS[kind] + SUFFIX + '\nInput: ' + canonical(data)}]
    if draft is not None:
        msg += [{'role': 'assistant', 'content': draft}, {'role': 'user', 'content': RECHECK}]
    return msg


def validate_endpoint(endpoint):
    u = urlsplit(endpoint)
    if (u.scheme != 'http' or u.hostname != '127.0.0.1' or u.port is None or
        u.username is not None or u.password is not None or u.path != '/v1/chat/completions' or
        u.query or u.fragment):
        raise ValueError('use http://127.0.0.1:PORT/v1/chat/completions only')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def local_call(endpoint, payload):
    validate_endpoint(endpoint)
    req = Request(endpoint, data=canonical(payload).encode(), headers={'Content-Type': 'application/json'})
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=300) as resp:
        data = resp.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError('oversized server response')
    return json.loads(data)


def gpu_guard(index):
    if index is None:
        return None
    out = subprocess.check_output(['nvidia-smi', '-i', str(index), '--query-gpu=temperature.gpu,memory.used,memory.total',
                                   '--format=csv,noheader,nounits'], text=True, timeout=10)
    temp, used, total = map(int, out.strip().split(','))
    if temp >= 83:
        raise RuntimeError(f'GPU admission stop: {temp} C')
    return {'temperature_c': temp, 'memory_used_mib': used, 'memory_total_mib': total}


def inspect_response(response, cap):
    choices = response['choices']
    if len(choices) != 1:
        raise ValueError('expected one choice')
    choice = choices[0]
    content = choice['message']['content']
    usage = response['usage']
    p, c, total = (usage[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
    if any(type(x) is not int or x < 0 for x in (p, c, total)) or p + c != total or c > cap:
        raise ValueError('missing or inconsistent metering / output cap exceeded')
    if type(content) is not str or choice['message'].get('tool_calls'):
        raise ValueError('expected text-only candidate')
    return content, choice['finish_reason'], usage


def adjudicate(kind, data, raw):
    try:
        obj = normalize(kind, parse(raw))
        return canonical(obj) == canonical(reference(kind, data))
    except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError, RecursionError):
        return False


def classify(kind, data, raw, finish):
    try:
        parse(raw)
        envelope = True
    except (ValueError, TypeError, RecursionError):
        envelope = False
    return {'valid': adjudicate(kind, data, raw), 'verifier_accept': verify(kind, data, raw),
            'envelope': envelope, 'finish_reason': finish}


def run_root(task, *, model, low, high, seed, call, journal, guard=lambda: None):
    tid, kind, data = task
    rseed = int(digest(f'{seed}:{tid}')[:8], 16) & 0x7fffffff
    rng = random.Random(rseed)
    branches = list(ARMS)
    rng.shuffle(branches)
    results = {}
    draft = None
    for arm in ('initial', *branches):
        cap = high if arm in ('continue_high', 'fresh_high') else low
        context = messages(kind, data, draft if arm.startswith('continue') else None)
        # A/high/fresh share the same requested sampling seed; B is a same-budget resample.
        arm_seed = (rseed + (2 if arm == 'continue_low_b' else 1 if arm != 'initial' else 0)) & 0x7fffffff
        payload = dict(model=model, messages=context, temperature=0.2, seed=arm_seed,
                       max_tokens=cap, stream=False)
        journal(dict(event='request', task=tid, arm=arm, payload=payload, gpu=guard()))
        t = time.monotonic()
        try:
            resp = call(payload)
        except Exception as exc:
            journal(dict(event='transport_error', task=tid, arm=arm, error=type(exc).__name__))
            raise
        journal(dict(event='response', task=tid, arm=arm, seconds=time.monotonic()-t, response=resp))
        raw, finish, usage = inspect_response(resp, cap)
        if arm == 'initial':
            draft = raw
        results[arm] = dict(raw=raw, finish=finish, usage=usage)
    # Adjudicate only after all five calls; no gold or verifier signal in generation.
    scored = {a: {**classify(kind, data, v['raw'], v['finish']), 'usage': v['usage']} for a, v in results.items()}
    return dict(task=tid, family=kind, arms=scored)


def summarize(rows):
    out = {'completed_roots': len(rows), 'families': sorted({r['family'] for r in rows}), 'arms': {}}
    for arm in ('initial', *ARMS):
        vals = [r['arms'][arm] for r in rows]
        initial_good = [r['arms'][arm] for r in rows if r['arms']['initial']['valid']]
        initial_bad = [r['arms'][arm] for r in rows if not r['arms']['initial']['valid']]
        out['arms'][arm] = dict(valid=sum(v['valid'] for v in vals),
            verifier_disagree=sum(v['valid'] != v['verifier_accept'] for v in vals),
            valid_to_invalid=sum(not v['valid'] for v in initial_good), initial_valid=len(initial_good),
            valid_to_invalid_parse=sum(not v['valid'] and not v['envelope'] for v in initial_good),
            valid_to_invalid_length=sum(not v['valid'] and v['finish_reason']=='length' for v in initial_good),
            valid_to_invalid_semantic=sum(not v['valid'] and v['envelope'] and v['finish_reason'] != 'length' for v in initial_good),
            length_finishes=sum(v['finish_reason']=='length' for v in vals),
            invalid_to_valid=sum(v['valid'] for v in initial_bad), initial_invalid=len(initial_bad),
            total_tokens=sum(v['usage']['total_tokens'] for v in vals),
            completion_tokens=sum(v['usage']['completion_tokens'] for v in vals))
    out['same_budget_disagreement'] = sum(r['arms']['continue_low_a']['valid'] != r['arms']['continue_low_b']['valid'] for r in rows)
    out['high_vs_low'] = dict(
        more_completion_tokens=sum(r['arms']['continue_high']['usage']['completion_tokens'] > r['arms']['continue_low_a']['usage']['completion_tokens'] for r in rows),
        wins=sum(r['arms']['continue_high']['valid'] and not r['arms']['continue_low_a']['valid'] for r in rows),
        losses=sum(not r['arms']['continue_high']['valid'] and r['arms']['continue_low_a']['valid'] for r in rows))
    # Offline policy accounting uses observed calls only; branches received no verification feedback.
    policies = {'stop_after_initial': lambda a: ['initial'], 'fresh_high': lambda a: ['fresh_high'],
                'forced_high': lambda a: ['initial', 'continue_high'],
                'stop_if_pass_else_high': lambda a: ['initial'] if a['initial']['verifier_accept'] else ['initial', 'continue_high'],
                'stop_if_pass_else_low': lambda a: ['initial'] if a['initial']['verifier_accept'] else ['initial', 'continue_low_a']}
    out['offline_policies'] = {}
    for name, select in policies.items():
        paths = [[r['arms'][arm] for arm in select(r['arms'])] for r in rows]
        valid = sum(path[-1]['valid'] for path in paths)
        tokens = sum(v['usage']['total_tokens'] for path in paths for v in path)
        out['offline_policies'][name] = dict(valid=valid, total_tokens=tokens,
            valid_per_million_tokens=valid*1_000_000/tokens if tokens else None,
            false_accept=sum(path[-1]['verifier_accept'] and not path[-1]['valid'] for path in paths))
    out['evidence'] = 'development diagnostic only; four shared task families; no confirmation authorization'
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=['smoke', 'dev'], required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--endpoint', default='http://127.0.0.1:8080/v1/chat/completions')
    p.add_argument('--model', required=True)
    p.add_argument('--model-revision', required=True, help='local checkpoint digest or pinned revision')
    p.add_argument('--backend', required=True, help='server version, quantization, template and settings')
    p.add_argument('--seed', type=int, default=5080)
    p.add_argument('--low', type=int, default=512)
    p.add_argument('--high', type=int, default=1024)
    p.add_argument('--gpu-index', type=int)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    validate_endpoint(a.endpoint)
    if not 1 <= a.low < a.high <= 2048:
        p.error('require 1 <= low < high <= 2048')
    tasks = bank(a.phase, a.seed)
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(schema='EvalMath/research-effort-03/v1', phase=a.phase, seed=a.seed, model=a.model,
        model_revision=a.model_revision, backend=a.backend, low=a.low, high=a.high, endpoint=a.endpoint,
        roots=tasks, task_bank_sha256=digest(canonical(tasks)), system=SYSTEM, recheck=RECHECK,
        prompts=PROMPTS, suffix=SUFFIX, python=sys.version, gpu_index=a.gpu_index, dry_run=a.dry_run,
        source_sha256={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
                       ('scripts/run_research_effort_03.py', 'src/spiral_ln/evaluation_research_effort_02.py')},
        max_completion_tokens=len(tasks)*(3*a.low+2*a.high), statistical_gate='BLOCKED')
    (a.out/'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n')
    if a.dry_run:
        print(f'{len(tasks)} roots; maximum {manifest["max_completion_tokens"]} completion tokens; no calls')
        return
    rows = []
    with (a.out/'journal.jsonl').open('x') as log:
        def journal(obj):
            log.write(canonical(obj)+'\n')
            log.flush()
        for task in tasks:
            row = run_root(task, model=a.model, low=a.low, high=a.high, seed=a.seed,
                           call=lambda payload: local_call(a.endpoint, payload), journal=journal,
                           guard=lambda: gpu_guard(a.gpu_index))
            rows.append(row)
            journal(dict(event='adjudicated', **row))
            (a.out/'summary.partial.json').write_text(json.dumps(summarize(rows), indent=2, sort_keys=True)+'\n')
    (a.out/'summary.json').write_text(json.dumps(summarize(rows), indent=2, sort_keys=True)+'\n')
    print(a.out/'summary.json')


if __name__ == '__main__':
    main()
