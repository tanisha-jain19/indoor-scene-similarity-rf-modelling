"""Read-only recovery audit; run after mounting the authorized project Drive."""
from pathlib import Path
import json
import shutil
import subprocess

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
assert ROOT.is_dir(), 'Mount the project Drive first'
reports = sorted((ROOT / 'reports').glob('*_preprocessing.json'))
total = 0
for path in reports:
    report = json.loads(path.read_text())
    total += report['records_total']
print('SAVED AUDIT REPORTS', len(reports), '/21;', total, '/426864 raw records')
print('RECORDINGS', [p.name.removesuffix('_preprocessing.json') for p in reports])
print('ACTIVE PROJECT PROCESSES')
for process in Path('/proc').iterdir():
    if not process.name.isdigit():
        continue
    try:
        command = (process / 'cmdline').read_bytes().replace(b'\0', b' ').decode(errors='replace')
    except (OSError, PermissionError):
        continue
    if str(ROOT / 'code') in command:
        print(process.name, command[:600])
for name in ('full_preprocessing_status.json', 'full_integration_status.json',
             'renderer_build_status.json', 'pipeline_status.json', 'full_results.json',
             'manual_resume_latest.json'):
    path = ROOT / 'reports' / name
    if path.exists():
        print(name, path.read_text()[-4000:])
recent_logs = sorted((ROOT / 'reports').glob('*_full_preprocessing.log'),
                     key=lambda p: p.stat().st_mtime, reverse=True)[:1]
for path in recent_logs:
    with path.open('rb') as stream:
        stream.seek(max(0, path.stat().st_size - 3500))
        print('LATEST TIMESTAMPED LOG', path.name, stream.read().decode(errors='replace'))
for path in sorted((ROOT / 'checkpoints').glob('*/progress.json')):
    print(str(path.relative_to(ROOT)), path.read_text())
for name in ('full_preprocessing.log', 'full_pipeline.log'):
    path = ROOT / 'reports' / name
    if path.exists():
        with path.open('rb') as stream:
            stream.seek(max(0, path.stat().st_size - 3500))
            print(name, stream.read().decode(errors='replace'))
print('DRIVE FREE GiB', round(shutil.disk_usage(ROOT).free / 2**30, 3))
print(subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.used,memory.total',
                               '--format=csv,noheader'], text=True))
print('These report counts are saved markers; preprocessing verifies target hashes before reuse.')
