"""Estimate camera poses using Nerfstudio's COLMAP image pipeline."""
from pathlib import Path
import os, json, shutil, subprocess, time
ROOT = Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
WORK = Path('/content/room_work')
OUT = WORK/'processed'
SAVED = ROOT/'processed'
if (SAVED/'transforms.json').exists():
    print('Saved camera estimation exists; inspect before recomputing.')
else:
    env = os.environ.copy()
    env['QT_QPA_PLATFORM'] = 'offscreen'
    env['MAX_JOBS'] = '2'
    env['TCNN_CUDA_ARCHITECTURES'] = '75'
    env['NVCC_PREPEND_FLAGS'] = '-allow-unsupported-compiler'
    cmd = ['/root/.pixi/bin/pixi','run','ns-process-data','images',
           '--data',str(ROOT/'input_images'),'--output-dir',str(OUT),
           '--matching-method','sequential','--sfm-tool','colmap',
           '--num-downscales','1','--no-gpu']
    logpath = ROOT/'reports/camera_estimation.log'
    print('Estimating camera positions. Logs:',logpath,flush=True)
    with logpath.open('w') as log:
        p = subprocess.Popen(cmd,cwd='/content/nerfstudio',env=env,stdout=log,stderr=subprocess.STDOUT)
        while p.poll() is None:
            time.sleep(30)
            print(logpath.read_text(errors='replace')[-1200:],flush=True)
    if OUT.exists(): shutil.copytree(OUT,SAVED,dirs_exist_ok=True)
    if p.returncode: raise RuntimeError('Camera estimation failed; see saved log; intermediate results preserved.')
    assert (SAVED/'transforms.json').exists(), 'No registered reconstruction exported'
    data = json.loads((SAVED/'transforms.json').read_text())
    n = len(data['frames'])
    total = json.loads((ROOT/'reports/frame_manifest.json').read_text())['count']
    audit = dict(registered_frames=n,input_frames=total,registered_fraction=n/total,
                 note='Registration count alone does not prove accurate geometry; inspect camera trajectory and point cloud.')
    (ROOT/'reports/camera_audit.json').write_text(json.dumps(audit,indent=2))
    print('CAMERA ESTIMATION COMPLETE',audit,flush=True)

