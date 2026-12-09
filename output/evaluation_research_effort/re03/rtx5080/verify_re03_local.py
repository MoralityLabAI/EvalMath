"""Regenerate or verify the source-hashed RE03 RTX 5080 run receipt offline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from analyze_re03_local import review


SOURCE_COMMIT = '75e56066f6507277ae0cfd3857b92eb148593005'
ADMISSION_COMMIT = 'e98002c292cc89effeb7b8fd3e5563547bc8a8ce'
SOURCES = (
    'AGENTS.md', 'paper/research_effort_03.md', 'scripts/run_research_effort_03.py',
    'skills/evalmath-mechinterp-power/SKILL.md', 'skills/evalmath-mechinterp-power/scripts/preflight.py',
    'src/spiral_ln/evaluation_research_effort.py', 'src/spiral_ln/evaluation_research_effort_02.py',
    'tests/test_evaluation_research_effort.py', 'tests/test_evaluation_research_effort_02.py',
    'tests/test_research_effort_03_runner.py',
)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def render(data):
    return (json.dumps(data, indent=2, sort_keys=True) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='generate analysis.json and receipt.json')
    args = parser.parse_args()
    run = Path(__file__).resolve().parent
    repo = run.parents[3]
    sys.path[:0] = [str(repo / name) for name in ('scripts', 'src')]
    import run_research_effort_03 as runner
    from spiral_ln import evaluation_research_effort_02 as oracle

    source_hashes = {path: sha(repo / path) for path in SOURCES}
    historic = read(run.parent / 'receipt.json')
    assert historic['source_commit'] == SOURCE_COMMIT
    assert source_hashes == historic['source_sha256'], 'registered source drift'
    for path, digest in historic['artifact_sha256'].items():
        assert sha(run.parent / path) == digest, ('historic artifact drift', path)
    plan = {}
    for phase in ('smoke', 'dev'):
        frozen = read(run.parent / phase / 'manifest.json')
        plan[phase] = read(run / f'{phase}-plan' / 'manifest.json')
        for key in ('roots', 'task_bank_sha256', 'seed', 'low', 'high', 'system', 'prompts', 'recheck', 'suffix'):
            assert plan[phase][key] == frozen[key], (phase, key)
        assert plan[phase]['source_sha256'] == {key: source_hashes[key] for key in plan[phase]['source_sha256']}
        if (run / phase / 'manifest.json').is_file():
            assert {**read(run / phase / 'manifest.json'), 'dry_run': True} == plan[phase]

    result = {phase: review(run / phase, runner, oracle) for phase in ('smoke', 'dev')
              if (run / phase / 'journal.jsonl').is_file()}
    for phase, scored in result.items():
        expected = plan[phase]['roots']
        phase_path = run / phase
        if (phase_path / 'metering.json').is_file():
            metering = read(phase_path / 'metering.json')
            assert scored['requests'] == scored['response_count'] == metering['requests'] == len(expected) * 5
            assert scored['total']['n'] == len(expected) and not scored['partial_tasks']
            for key, value in metering['usage'].items():
                assert sum(arm['tokens'][key] for arm in scored['total']['arms'].values()) == value
            assert not scored['response_errors'] and not scored['transport_errors']
            assert metering['requests'] == metering['independent_tokenized_prompt_counts']
            assert metering['verifier_disagreements'] == 0
            assert metering['server_counter_delta'] == dict(prompt_tokens_total=metering['usage']['prompt_tokens'],
                                                            tokens_predicted_total=metering['usage']['completion_tokens'])

    admission = read(run / 'admission.json')
    assert admission['template_sha256'] == sha(run / 'chat_template.jinja')
    assert all(admission['gguf_sha256'] in obj['model_revision'] for obj in plan.values())
    thermal = [json.loads(line) for line in (run / 'thermal.jsonl').read_text().splitlines()]
    thermal_peak = max(sample['temperature_c'] for sample in thermal)
    archive_tests = read(run / 'tests.json')
    assert archive_tests['focused']['exit_code'] == 0 and archive_tests['focused']['passed'] == 26

    preflight = read(run / 'preflight.json')
    assert preflight['statistical_gate'] == 'BLOCKED' and not preflight['confirmation_authorized']
    planner = repo / 'skills/evalmath-mechinterp-power/scripts/preflight.py'
    proc = subprocess.run([sys.executable, str(planner), '--report', '--strict', '--pilot',
                           str(run / 'preflight-input.json')], capture_output=True, text=True, check=False)
    assert proc.returncode == preflight['exit_code'] and not proc.stdout
    assert proc.stderr.strip().splitlines()[-1] == preflight['error']

    if args.write:
        (run / 'analysis.json').write_bytes(render(result))
    else:
        assert (run / 'analysis.json').read_bytes() == render(result)

    relpaths = [p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file()
                and '__pycache__' not in p.parts and p.name != 'receipt.json']
    artifacts = {p: sha(run / p) for p in sorted(relpaths)}
    findings = {phase: dict(bank_sha256=plan[phase]['task_bank_sha256'], planned_tasks=len(plan[phase]['roots']),
                            observed_tasks=data['total']['n'], requests=data['requests'], responses=data['response_count'],
                            verification_completed=(run / phase / 'metering.json').is_file())
                for phase, data in result.items()}
    receipt = dict(schema='EvalMath/research-effort-03-rtx5080/v1', source_commit=SOURCE_COMMIT,
                   historical_admission_commit=ADMISSION_COMMIT, source_sha256=source_hashes,
                   artifact_sha256=artifacts, phases=findings, seed=5080, caps=[512, 1024],
                   gpu_peak_temperature_c=thermal_peak, gpu_peak_used_mib=max(s['used_mib'] for s in thermal),
                   gpu_telemetry_samples=len(thermal), model=admission['checkpoint'],
                   model_revision=admission['publisher_revision'], gguf_sha256=admission['gguf_sha256'],
                   evidence_class='exploratory finite-panel chat trajectories', statistical_gate='BLOCKED',
                   confirmation_authorized=False)
    blob = render(receipt)
    if args.write:
        (run / 'receipt.json').write_bytes(blob)
    else:
        assert (run / 'receipt.json').read_bytes() == blob
    print(f'verified {len(source_hashes)} sources and {len(artifacts)} artifacts')


if __name__ == '__main__':
    main()
