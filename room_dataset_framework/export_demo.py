"""Export basic visual demo artifacts after short training."""
from pathlib import Path
import os, json, subprocess, time
R=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
P=Path('/content/nerfstudio/.pixi/envs/default')
done=json.loads((R/'reports/training_demo_complete.json').read_text())
cfg=Path(done['config'])
assert cfg.is_file()
env=os.environ.copy(); env['PATH']=str(P/'bin')+':'+env['PATH']; env['OMP_NUM_THREADS']='2'
def run(args,name):
    log=R/'reports'/f'{name}_{int(time.time())}.log'
    print('START',name,flush=True)
    with log.open('w') as f:
        p=subprocess.Popen(args,env=env,stdout=f,stderr=subprocess.STDOUT,cwd='/content/nerfstudio')
        last=''
        while p.poll() is None:
            time.sleep(20)
            tail=log.read_text(errors='replace')[-1500:]
            if tail!=last: print(tail,flush=True); last=tail
    print(log.read_text(errors='replace')[-4000:],flush=True)
    assert p.returncode==0, f'{name} failed: {log}'
mesh=R/'visual_mesh'
if not (mesh/'tsdf_mesh.ply').exists():
    run([str(P/'bin/ns-export'),'tsdf','--load-config',str(cfg),'--output-dir',str(mesh),
         '--resolution','128','--batch-size','2','--downscale-factor','2','--texture-method','tsdf'], 'export_tsdf')
assert (mesh/'tsdf_mesh.ply').stat().st_size>100
if not (R/'reports/visual_eval.json').exists():
    run([str(P/'bin/ns-eval'),'--load-config',str(cfg),'--output-path',str(R/'reports/visual_eval.json'),
         '--render-output-path',str(R/'visual_renders')], 'visual_eval')
print('VISUAL EXPORT COMPLETE. Mesh still needs visual review and metric alignment.',flush=True)
