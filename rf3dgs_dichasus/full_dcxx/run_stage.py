"""Run one stage and persist its actual exit status; no keepalive behavior."""
import sys, subprocess, time, json
from common import ROOT, atomic_json

name=sys.argv[1]
assert name.replace('_','').isalnum()
status=ROOT/'reports'/f'{name}_status.json'
atomic_json(status,{'stage':name,'state':'running','started_unix':time.time()})
result=subprocess.run([sys.executable,'-u',*sys.argv[2:]])
atomic_json(status,{'stage':name,'state':'complete' if result.returncode==0 else 'failed',
                    'exit_code':result.returncode,'finished_unix':time.time()})
raise SystemExit(result.returncode)
