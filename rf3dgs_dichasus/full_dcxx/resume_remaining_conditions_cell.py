from pathlib import Path
import json, subprocess, sys, time
ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
assert ROOT.is_dir()
for p in Path('/proc').iterdir():
 if p.name.isdigit():
  try: cmd=(p/'cmdline').read_bytes()
  except OSError: continue
  assert str(ROOT/'code').encode() not in cmd, 'Existing worker; do not duplicate'
cfg=json.loads((ROOT/'metadata/split.json').read_text())
commands=[['setup_gpu.py']]
for condition in cfg['conditions']:
 p=ROOT/'checkpoints'/condition/'progress.json'
 status=json.loads(p.read_text()) if p.exists() else {}
 if status.get('state')!='complete' or not status.get('evaluation_complete'):
  commands.append(['train_full.py','--condition',condition,'--epochs','2'])
 check=ROOT/'checkpoints'/condition/'inference_check.json'
 if not check.exists() or json.loads(check.read_text()).get('status')!='pass':
  commands.append(['predict_full.py','--condition',condition,'--verify'])
commands.append(['finish_report.py'])
for args in commands:
 print('RESUME STAGE',args,flush=True)
 with (ROOT/'reports/four_conditions_resume.log').open('a') as log:
  log.write('\nSTAGE '+str(args)+'\n');log.flush()
  proc=subprocess.Popen([sys.executable,'-u',str(ROOT/'code'/args[0]),*args[1:]],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  for line in proc.stdout:
   print(line,end='',flush=True);log.write(line);log.flush()
  assert proc.wait()==0, 'Stage failed: '+str(args)
print('ALL FIVE CONDITIONS TRAINED, EVALUATED, INFERENCE CHECKED; REPORT WRITTEN',flush=True)
