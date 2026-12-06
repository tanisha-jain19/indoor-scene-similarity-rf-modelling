"""Reuse the existing COLMAP solution; do not repeat feature matching."""
from pathlib import Path
import json, os, shutil, subprocess, time
ROOT=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
audit=json.loads((ROOT/'reports/sfm_verified_audit.json').read_text())
best=max(audit,key=lambda row:row['registered_images'])
assert best['registered_images']>=30, 'Review sparse reconstruction before proceeding'
model=ROOT/'sfm/sparse'/best['component']
OUT=Path('/content/room_processed')
prefix=Path('/content/nerfstudio/.pixi/envs/default')
env=os.environ.copy()
env['PATH']=str(prefix/'bin')+':'+env['PATH']
env['CUDA_HOME']=str(prefix)
env['QT_QPA_PLATFORM']='offscreen'
cmd=[str(prefix/'bin/ns-process-data'),'images','--data',str(ROOT/'input_images'),
     '--output-dir',str(OUT),'--skip-colmap','--colmap-model-path',str(model),
     '--num-downscales','1','--no-gpu']
log=ROOT/'reports/convert_sfm.log'
with log.open('w') as f:
    proc=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
    previous=''
    while proc.poll() is None:
        time.sleep(20)
        tail=log.read_text(errors='replace')[-1500:]
        if tail!=previous: print(tail,flush=True); previous=tail
assert proc.returncode==0,log.read_text(errors='replace')[-4000:]
data=json.loads((OUT/'transforms.json').read_text())
assert len(data['frames'])==best['registered_images']
assert all((OUT/frame['file_path']).is_file() for frame in data['frames'])
shutil.copytree(OUT,ROOT/'processed',dirs_exist_ok=True)
print('NERFSTUDIO DATA READY:',len(data['frames']),'views; camera matching reused.',flush=True)
print('Camera/point-cloud visual inspection still required before training.')
