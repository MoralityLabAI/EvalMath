import importlib.util
from pathlib import Path
import pytest

PATH = Path(__file__).resolve().parents[1] / 'scripts/run_research_effort_03.py'
spec = importlib.util.spec_from_file_location('re03', PATH)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def response(raw, cap=20, finish='stop'):
    return {'choices': [{'message': {'content': raw}, 'finish_reason': finish}],
            'usage': {'prompt_tokens': 10, 'completion_tokens': cap, 'total_tokens': 10+cap}}


def test_banks():
    smoke = r.bank('smoke', 5080)
    dev = r.bank('dev', 5080)
    assert len(smoke) == 8 and len(dev) == 64
    assert dev == r.bank('dev', 5080)
    assert len({(k, r.canonical(d)) for _, k, d in smoke+dev}) == 72
    assert all(sum(k == f for _, k, _ in dev) == 16 for f in r.PROMPTS)
    for _, kind, data in dev:
        assert r.verify(kind, data, r.canonical(r.reference(kind, data)))


def test_shared_prefix_no_feedback_and_deterioration():
    task = r.bank('smoke', 5080)[0]
    _, kind, data = task
    gold = r.canonical(r.reference(kind, data))
    events, payloads = [], []
    def call(payload):
        payloads.append(payload)
        if len(payload['messages']) == 4 and payload['max_tokens'] == 100:
            return response('bad', finish='length')
        return response(gold)
    row = r.run_root(task, model='mock', low=50, high=100, seed=5080, call=call, journal=events.append)
    assert len(payloads) == 5 and len(events) == 10
    assert all(p['messages'][:2] == payloads[0]['messages'] for p in payloads)
    assert all(p['messages'][2]['content'] == gold for p in payloads if len(p['messages']) == 4)
    assert row['arms']['initial']['valid'] and not row['arms']['continue_high']['valid']
    assert row['arms']['fresh_high']['valid']
    assert row['arms']['continue_low_a']['valid'] and row['arms']['continue_low_b']['valid']
    s = r.summarize([row])
    assert s['arms']['continue_high']['valid_to_invalid'] == 1
    assert s['arms']['continue_high']['valid_to_invalid_parse'] == 1
    assert s['arms']['continue_high']['valid_to_invalid_length'] == 1
    assert s['arms']['continue_high']['total_tokens'] == 30
    assert s['same_budget_disagreement'] == 0
    assert s['high_vs_low'] == dict(more_completion_tokens=0, wins=0, losses=1)
    assert s['offline_policies']['forced_high']['valid'] == 0
    assert s['offline_policies']['stop_if_pass_else_high']['total_tokens'] == 30
    followups = [p for p in payloads if len(p['messages']) == 4]
    assert len({p['messages'][-1]['content'] for p in followups}) == 1


def test_meter_fail_closed_and_raw_preserved():
    events = []
    bad = response('bad', cap=101)
    with pytest.raises(ValueError):
        r.run_root(r.bank('smoke', 0)[0], model='mock', low=50, high=100, seed=0,
                   call=lambda _: bad, journal=events.append)
    assert [e['event'] for e in events] == ['request', 'response']
    assert events[-1]['response'] == bad
    del bad['usage']
    with pytest.raises(KeyError):
        r.inspect_response(bad, 200)


@pytest.mark.parametrize('endpoint', ['https://127.0.0.1:80/v1/chat/completions',
    'http://example.com:8080/v1/chat/completions', 'http://localhost:8080/v1/chat/completions',
    'http://127.0.0.1:8080/v1/chat/completions?x=1', 'http://127.0.0.1/v1/chat/completions'])
def test_endpoint_rejected(endpoint):
    with pytest.raises(ValueError):
        r.validate_endpoint(endpoint)


def test_loopback_admitted():
    r.validate_endpoint('http://127.0.0.1:8080/v1/chat/completions')


def test_loopback_http_adapter():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import json
    import threading
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            body = json.dumps(response('ok')).encode()
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        actual = r.local_call(f'http://127.0.0.1:{server.server_port}/v1/chat/completions', {'model': 'mock'})
        thread.join(timeout=5)
    assert actual == response('ok') and seen == [{'model': 'mock'}]
