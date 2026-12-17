"""Run the registered RE03 study with a dedicated llama.cpp server and GPU watchdog."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from decimal import Decimal
from urllib.request import build_opener, ProxyHandler, Request


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def record(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('repo', 'server', 'model', 'checkpoint', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--port', type=int, default=18083)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    sys.path[:0] = [str(repo / 'scripts'), str(repo / 'src')]
    import run_research_effort_03 as runner

    embedded_config = args.checkpoint / 'tokenizer_config.json'
    template = json.loads(embedded_config.read_text(encoding='utf-8'))['chat_template']
    template_file = out / 'chat_template.jinja'
    template_file.write_bytes(template.encode('utf-8'))
    checkpoint_receipt = json.loads((args.checkpoint / '_download_hashes.json').read_text())
    for name, info in checkpoint_receipt.items():
        source = args.checkpoint / name
        if source.stat().st_size != info['bytes'] or sha(source) != info['sha256']:
            raise ValueError(f'checkpoint source mismatch: {name}')
    model = 'Qwen3-4B-Q4_K_M'
    version = subprocess.check_output([str(args.server), '--version'], stderr=subprocess.STDOUT,
                                      text=True).strip()
    model_sha = sha(args.model)
    backend_options = ['--host', '127.0.0.1', '--port', str(args.port), '--alias', model,
                       '--ctx-size', '4096', '--parallel', '1', '--n-gpu-layers', 'all',
                       '--no-context-shift', '--no-cache-prompt', '--cache-ram', '0', '--no-webui',
                       '--no-ui-mcp-proxy', '--metrics', '--jinja', '--reasoning', 'on',
                       '--reasoning-format', 'deepseek', '--reasoning-budget', '-1',
                       '--no-reasoning-preserve', '--top-k', '40', '--top-p', '0.95', '--min-p', '0.05']
    backend = ('llama.cpp ' + version.splitlines()[0] + '; CUDA RTX 5080; Q4_K_M; template SHA-256 '
               + sha(template_file) + '; ctx 4096; 1 slot; all GPU layers; no prompt cache or context shift; '
               'reasoning on, separate DeepSeek-format reasoning, unrestricted within total output cap; '
               'top_k 40, top_p 0.95, min_p 0.05; temperature 0.2 from runner')
    hashes = {name: sha(args.server.with_name(name)) for name in
              ('llama-server.exe', 'llama-server-impl.dll', 'ggml-cuda.dll', 'llama.dll')}
    record(out / 'admission.json', dict(checkpoint='Qwen/Qwen3-4B', publisher_revision=args.revision,
           checkpoint_source_files=checkpoint_receipt, gguf_sha256=model_sha, quantization='Q4_K_M',
           conversion='convert_hf_to_gguf.py --outtype bf16; llama-quantize Q4_K_M 4; build 12686',
           template_sha256=sha(template_file), server_version=version, server_binary_sha256=hashes,
           server_options=backend_options + ['--model', args.model.name, '--chat-template-file', template_file.name],
           python=sys.version, thermal_stop_c=83, thermal_poll_seconds=0.5))

    base = f'http://127.0.0.1:{args.port}'
    opener = build_opener(ProxyHandler({}), runner.NoRedirect())

    def request(path, data=None):
        wire = None if data is None else json.dumps(data).encode()
        req = Request(base + path, data=wire, headers={'Content-Type': 'application/json'})
        with opener.open(req, timeout=(2 if wire is None else 60)) as response:
            raw = response.read()
        return raw.decode() if path == '/metrics' else json.loads(raw)

    def gpu():
        fields = 'temperature.gpu,memory.used,memory.total,utilization.gpu,power.draw'
        raw = subprocess.check_output(['nvidia-smi', '-i', '0', '--query-gpu=' + fields,
                                      '--format=csv,noheader,nounits'], text=True, timeout=3)
        t, used, total, util, watts = [part.strip() for part in raw.strip().split(',')]
        return dict(utc=datetime.now(timezone.utc).isoformat(), temperature_c=int(t),
                    used_mib=int(used), total_mib=int(total), utilization_pct=int(util), power_w=watts)

    gpu_begin = gpu()
    workloads_begin = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory',
                                               '--format=csv'], text=True, timeout=5).splitlines()
    # Public receipts keep process IDs/types without executable paths.
    app_entries = [line.split(',') for line in workloads_begin[1:]]
    record(out / 'gpu_admission.json', dict(snapshot=gpu_begin,
           compute_processes=[dict(pid=item[0].strip(), process=Path(item[1].strip()).name,
                                   vram=item[-1].strip()) for item in app_entries if len(item) >= 3]))
    if gpu_begin['temperature_c'] >= 83 or gpu_begin['total_mib'] - gpu_begin['used_mib'] < 5500:
        raise RuntimeError('live GPU admission rejected')
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind(('127.0.0.1', args.port))

    stop = threading.Event()
    trip = []
    server = None
    env = {k: v for k, v in os.environ.items() if not k.startswith('LLAMA_ARG_')}
    env['PYTHONPATH'] = str(repo / 'src')
    settings = ['--endpoint', base + '/v1/chat/completions', '--model', model, '--model-revision',
                f'{args.revision}; gguf sha256:{model_sha}', '--backend', backend,
                '--seed', '5080', '--low', '512', '--high', '1024', '--gpu-index', '0']

    def watchdog():
        with (out / 'thermal.jsonl').open('x', encoding='utf-8', buffering=1) as telemetry:
            while not stop.is_set():
                try:
                    sample = gpu()
                    telemetry.write(json.dumps(sample) + '\n')
                    if sample['temperature_c'] >= 83:
                        raise RuntimeError('thermal stop at %s C' % sample['temperature_c'])
                except Exception as exc:
                    trip.append(str(exc))
                    if server.poll() is None:
                        server.kill()
                    return
                stop.wait(0.5)

    def run(phase, target, *flags):
        print(f'{phase} {target}', flush=True)
        subprocess.run([sys.executable, str(repo / 'scripts/run_research_effort_03.py'),
                        '--phase', phase, '--out', str(out / target), *settings, *flags],
                       cwd=repo, env=env, check=True)
        if trip:
            raise RuntimeError(trip[0])

    def metrics():
        raw = request('/metrics')
        return {key: int(Decimal(re.search(r'^llamacpp:' + key + r' ([\d.eE+]+)$', raw, re.M).group(1)))
                for key in ('prompt_tokens_total', 'tokens_predicted_total')}

    def prompt_tokens(messages):
        prompt = request('/apply-template', {'messages': messages})['prompt']
        return len(request('/tokenize', {'content': prompt, 'add_special': True,
                                         'parse_special': True})['tokens'])

    def audit(phase, before, after):
        path = out / phase
        manifest = json.loads((path / 'manifest.json').read_text())
        frozen = json.loads((repo / 'output/evaluation_research_effort/re03' / phase / 'manifest.json').read_text())
        plan = json.loads((out / f'{phase}-plan' / 'manifest.json').read_text())
        assert {**manifest, 'dry_run': True} == plan
        for key in ('roots', 'task_bank_sha256', 'seed', 'low', 'high', 'system', 'prompts', 'recheck', 'suffix'):
            assert manifest[key] == frozen[key], key
        events = [json.loads(line) for line in (path / 'journal.jsonl').read_text().splitlines()]
        assert len(events) == 11 * len(manifest['roots'])
        totals = dict(prompt_tokens=0, completion_tokens=0, total_tokens=0)
        rows = []
        for i, (task, kind, data) in enumerate(manifest['roots']):
            assert runner.canonical(runner.reference(kind, data)) == runner.canonical(primary(kind, data))
            batch = events[i * 11:(i + 1) * 11]
            assert all(event['task'] == task for event in batch)
            draft = None
            arm_scores = {}
            root_seed = int(runner.digest(f'5080:{task}')[:8], 16) & 0x7fffffff
            order = list(runner.ARMS)
            runner.random.Random(root_seed).shuffle(order)
            for j, arm in enumerate(('initial', *order)):
                sent, received = batch[2 * j:2 * j + 2]
                assert sent['event'] == 'request' and received['event'] == 'response'
                assert sent['arm'] == received['arm'] == arm
                cap = 1024 if arm in ('continue_high', 'fresh_high') else 512
                seed = (root_seed + (0 if arm == 'initial' else 2 if arm == 'continue_low_b' else 1)) & 0x7fffffff
                expected = runner.messages(kind, data, draft if arm.startswith('continue') else None)
                assert sent['payload'] == dict(model=model, messages=expected, temperature=0.2,
                                               max_tokens=cap, seed=seed, stream=False)
                response = received['response']
                raw, finish, usage = runner.inspect_response(response, cap)
                assert finish in ('stop', 'length') and (finish != 'length' or usage['completion_tokens'] == cap)
                assert usage['prompt_tokens_details']['cached_tokens'] == 0, (task, arm, usage)
                assert usage['prompt_tokens'] == prompt_tokens(expected), (task, arm, usage)
                assert usage['completion_tokens'] == response['timings']['predicted_n']
                if arm == 'initial':
                    draft = raw
                for key in totals:
                    totals[key] += usage[key]
                arm_scores[arm] = {**runner.classify(kind, data, raw, finish), 'usage': usage}
                assert arm_scores[arm]['valid'] == arm_scores[arm]['verifier_accept']
                rows.append(dict(task=task, arm=arm, finish_reason=finish, seconds=received['seconds'], **usage))
            assert batch[-1] == dict(event='adjudicated', task=task, family=kind, arms=arm_scores)
        delta = {key: after[key] - before[key] for key in before}
        assert delta['prompt_tokens_total'] == totals['prompt_tokens'], (delta, totals)
        assert delta['tokens_predicted_total'] == totals['completion_tokens'], (delta, totals)
        assert json.loads((path / 'summary.json').read_text()) == runner.summarize(
            [dict(task=e['task'], family=e['family'], arms=e['arms']) for e in events if e['event'] == 'adjudicated'])
        record(path / 'metering.json', dict(requests=len(rows), usage=totals, independent_tokenized_prompt_counts=len(rows),
               server_counter_delta=delta, verifier_disagreements=0, rows=rows))
        print(f'{phase}: verified {len(rows)} requests and {totals["total_tokens"]} total tokens', flush=True)

    from spiral_ln.evaluation_research_effort_02 import primary
    try:
        run('dev', 'dev-plan', '--dry-run')
        run('smoke', 'smoke-plan', '--dry-run')
        for phase in ('smoke', 'dev'):
            frozen = json.loads((repo / 'output/evaluation_research_effort/re03' / phase / 'manifest.json').read_text())
            plan = json.loads((out / f'{phase}-plan' / 'manifest.json').read_text())
            for key in ('roots', 'task_bank_sha256', 'seed', 'low', 'high', 'system', 'prompts', 'recheck', 'suffix'):
                assert plan[key] == frozen[key], key
        with (out / 'server.log').open('xb') as log:
            server = subprocess.Popen([str(args.server), '--model', str(args.model), '--chat-template-file',
                                       str(template_file), *backend_options], stdout=log, stderr=log, env=env)
            monitor = threading.Thread(target=watchdog, daemon=True)
            monitor.start()
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError(f'inference server exited: {server.returncode}, watchdog={trip}')
                try:
                    if request('/health')['status'] == 'ok':
                        break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError('server did not become healthy')
            models = request('/v1/models')
            assert [item['id'] for item in models['data']] == [model]
            probe = dict(model=model, messages=[{'role': 'user', 'content':
                'Count from 1 to 200, writing each integer followed by a comma. Continue all the way to 200.'}],
                stream=False, temperature=0.2, seed=5080)
            probe_rows = []
            for cap in (16, 16, 32):
                payload = dict(probe, max_tokens=cap)
                reply = runner.local_call(base + '/v1/chat/completions', payload)
                probe_rows.append(dict(payload=payload, response=reply))
                record(out / 'probes.json', probe_rows)
                _, finish, usage = runner.inspect_response(reply, cap)
                assert finish == 'length' and usage['completion_tokens'] == cap
                assert usage['prompt_tokens'] == prompt_tokens(probe['messages'])
                assert reply['timings']['predicted_n'] == cap
            first, again, long = (row['response']['choices'][0]['message'] for row in probe_rows)
            assert first == again
            assert all((long.get(key) or '').startswith(first.get(key) or '') for key in ('content', 'reasoning_content'))
            for phase in ('smoke', 'dev'):
                before = metrics()
                run(phase, phase)
                audit(phase, before, metrics())
    except BaseException as exc:
        record(out / 'execution_failure.json', dict(type=type(exc).__name__, detail=str(exc), watchdog=trip))
        raise
    finally:
        stop.set()
        if server is not None:
            if server.poll() is None:
                server.terminate()
            server.wait(timeout=10)
            monitor.join(timeout=4)


if __name__ == '__main__':
    main()
