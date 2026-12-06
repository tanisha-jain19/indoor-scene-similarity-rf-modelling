"""Sequential recovery runner with closed progress snapshots and final audit."""
from pathlib import Path
import json
import subprocess
import sys
import time

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
assert (ROOT / 'metadata/manifest.json').is_file(), 'Mount the project Drive first'
for process in Path('/proc').iterdir():
    if not process.name.isdigit():
        continue
    try:
        command = (process / 'cmdline').read_bytes()
    except OSError:
        continue
    assert str(ROOT / 'code').encode() not in command, f'Existing project worker: {process.name}'

RUN = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())


def stage(name, script):
    print('\nSTAGE START:', name, flush=True)
    logpath = ROOT / 'reports' / f'{RUN}_{name}.log'
    tail = []
    last_snapshot = 0

    def snapshot():
        # Record actual stage output. This does not keep Colab alive.
        target = ROOT / 'reports/manual_resume_latest.json'
        temporary = target.with_suffix('.tmp')
        temporary.write_text(json.dumps({
            'run': RUN, 'stage': name, 'pid': worker.pid,
            'updated_unix': time.time(), 'log': str(logpath), 'tail': tail[-50:]
        }, indent=2))
        temporary.replace(target)

    with logpath.open('w') as log:
        worker = subprocess.Popen(
            [sys.executable, '-u', str(ROOT / 'code/run_stage.py'), name, str(script)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in worker.stdout:
            print(line, end='', flush=True)
            log.write(line)
            log.flush()
            tail.append(line.rstrip())
            tail[:] = tail[-50:]
            if time.monotonic() - last_snapshot >= 30:
                snapshot()
                last_snapshot = time.monotonic()
        result = worker.wait()
        snapshot()
    assert result == 0, f'{name} failed: inspect {logpath}'
    print('STAGE COMPLETE:', name, flush=True)


for name, script in [
    ('renderer_build', ROOT / 'code/setup_gpu.py'),
    ('full_preprocessing', ROOT / 'code/preprocess.py'),
    ('full_integration', ROOT / 'code/test_full_integration.py'),
    ('full_pipeline', ROOT / 'code/continue_pipeline.py'),
    ('completion_verification', ROOT / 'verify_completion.py'),
]:
    stage(name, script)
print('FINISHED AND VERIFIED: FULL_RUN_REPORT.md and reports/full_results.json')
