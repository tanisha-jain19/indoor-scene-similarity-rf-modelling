"""Short Nerfacto demo; save checkpoints directly to project Drive."""
from pathlib import Path
import os, json, shutil, subprocess, time
R=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
P=Path('/content/nerfstudio/.pixi/envs/default')
D=Path('/content/room_processed')
assert (P/'bin/ns-train').exists(), 'Restore environment first'
shutil.copytree(R/'processed',D,dirs_exist_ok=True)
data=json.loads((D/'transforms.json').read_text())
assert len(data['frames'])>=30
assert all((D/f['file_path']).is_file() for f in data['frames'])
env=os.environ.copy()
env.update(CUDA_HOME=str(P),CUDA_PATH=str(P),CC='/usr/bin/gcc-11',CXX='/usr/bin/g++-11',MAX_JOBS='2',OMP_NUM_THREADS='2')
env['PATH']=str(P/'bin')+':'+env['PATH']
out=R/'outputs'
run_dir=out/'myroom_demo'/'nerfacto'/'basic3000'
ckpts=sorted((run_dir/'nerfstudio_models').glob('step-*.ckpt'))
args=[str(P/'bin/ns-train'),'nerfacto','--data',str(D),'--output-dir',str(out),
 '--experiment-name','myroom_demo','--timestamp','basic3000','--vis','tensorboard',
 '--max-num-iterations','3000','--steps-per-save','500',
 '--steps-per-eval-batch','500','--steps-per-eval-image','1000',
 '--steps-per-eval-all-images','3000',
 '--pipeline.datamanager.dataloader-num-workers','2',
 '--pipeline.datamanager.train-num-rays-per-batch','2048',
 '--pipeline.model.eval-num-rays-per-chunk','4096']
if ckpts:
    args+=['--load-dir',str(run_dir/'nerfstudio_models')]
args+=['nerfstudio-data','--downscale-factor','2']
(R/'reports/training_command.json').write_text(json.dumps(args,indent=2))
if not (R/'reports/training_demo_complete.json').exists():
    log=R/'reports'/f'train_demo_{int(time.time())}.log'
    print('TRAINING START: 3000 iterations, checkpoints every 500; log:',log,flush=True)
    with log.open('w') as f:
        proc=subprocess.Popen(args,env=env,stdout=f,stderr=subprocess.STDOUT,cwd='/content/nerfstudio')
        previous=''
        while proc.poll() is None:
            time.sleep(20)
            tail=log.read_text(errors='replace')[-1800:]
            if tail!=previous: print(tail,flush=True); previous=tail
    print(log.read_text(errors='replace')[-6000:],flush=True)
    assert proc.returncode==0, 'Training failed; inspect log, preserve checkpoints'
    ckpts=sorted((run_dir/'nerfstudio_models').glob('step-*.ckpt'))
    assert ckpts and int(ckpts[-1].stem.split('-')[-1])>=2999
    (R/'reports/training_demo_complete.json').write_text(json.dumps({'iterations':3000,'registered_views':len(data['frames']),'config':str(run_dir/'config.yml'),'checkpoint':str(ckpts[-1]),'scope':'Short partial-room visual demonstration, not converged full-room reconstruction'},indent=2))
print('SHORT TRAINING COMPLETE',run_dir/'config.yml',flush=True)
