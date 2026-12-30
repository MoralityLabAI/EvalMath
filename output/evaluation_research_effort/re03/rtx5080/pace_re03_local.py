"""Pace only the RE03 client if continuous load approaches the thermal cutoff."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    root = args.out.resolve()
    out_args = {str(args.out), args.out.as_posix(), str(root), root.as_posix()}
    matches = []
    for proc in psutil.process_iter(('name',)):
        if proc.info['name'].lower() != 'python.exe':
            continue
        try:
            argv = proc.cmdline()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if any(Path(arg).name == 'run_re03_local.py' for arg in argv) and '--out' in argv:
            if argv[argv.index('--out') + 1] in out_args:
                matches.append(proc)
    if len(matches) != 1:
        raise RuntimeError('expected one matching experiment supervisor')
    owner = matches[0]

    def current_temperature():
        # Ignore a possibly incomplete final line while the watchdog appends.
        with (root / 'thermal.jsonl').open('rb') as handle:
            handle.seek(max((root / 'thermal.jsonl').stat().st_size - 2048, 0))
            rows = handle.read().split(b'\n')
        return json.loads(rows[-2])['temperature_c']

    with (root / 'cooling.jsonl').open('x', encoding='utf-8', buffering=1) as journal:
        def log(action, temp, phase=None):
            journal.write(json.dumps(dict(action=action, temperature_c=temp, phase=phase,
                                          utc=datetime.now(timezone.utc).isoformat())) + '\n')

        suspended = None
        phase = None
        since = 0
        temp = current_temperature()
        log('enabled', temp)
        try:
            while owner.is_running():
                temp = current_temperature()
                if temp >= 83:
                    break
                if suspended:
                    if temp <= 74 or time.monotonic() - since >= 25:
                        suspended.resume()
                        suspended = None
                        log('resume_client', temp, phase)
                elif temp >= 80:
                    for proc in owner.children():
                        try:
                            argv = proc.cmdline()
                            if '--dry-run' not in argv and any(Path(a).name == 'run_research_effort_03.py' for a in argv):
                                phase = argv[argv.index('--phase') + 1]
                                proc.suspend()
                                suspended = proc
                                since = time.monotonic()
                                log('pause_client', temp, phase)
                                break
                        except psutil.NoSuchProcess:
                            continue
                time.sleep(0.5)
        finally:
            if suspended and suspended.is_running():
                suspended.resume()
                log('resume_client', temp, phase)
            log('finished', temp)


if __name__ == '__main__':
    main()
