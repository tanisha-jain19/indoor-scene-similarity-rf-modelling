from pathlib import Path
import json,subprocess,sys,time,os
ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
assert ROOT.parent.is_dir()
for state_name,script_name in [('preprocess_process.json','preprocess.py'),('pipeline_process.json','continue_pipeline.py')]:
 pfile=ROOT/'reports'/state_name
 if pfile.exists():
  pid=json.loads(pfile.read_text()).get('pid',0);cmd=Path(f'/proc/{pid}/cmdline')
  assert not (cmd.exists() and script_name.encode() in cmd.read_bytes()), 'An existing pipeline is active.'
def resume_stage(name,script):
 print('\nSTAGE START:',name,flush=True)
 logpath=ROOT/'reports'/f'{name}.log'
 with logpath.open('a') as log:
  p=subprocess.Popen([sys.executable,'-u',str(ROOT/'code/run_stage.py'),name,str(ROOT/'code'/script)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
  for line in p.stdout:
   print(line,end='',flush=True);log.write(line);log.flush()
  result=p.wait()
 assert result==0, f'{name} stopped: inspect {logpath}'
 print('STAGE COMPLETE:',name,flush=True)
resume_stage('renderer_build','setup_gpu.py')
resume_stage('full_preprocessing','preprocess.py')
resume_stage('full_integration','test_full_integration.py')
resume_stage('full_pipeline','continue_pipeline.py')
print('FINISHED: inspect FULL_RUN_REPORT.md and reports/full_results.json')
