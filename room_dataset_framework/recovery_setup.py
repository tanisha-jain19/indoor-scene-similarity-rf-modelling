# Recovery setup: use the project's locked environment, explicit CUDA path and compiler.
import os, subprocess, time, shutil, hashlib, json
from pathlib import Path
ROOT=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
assert ROOT.is_dir(), 'Mount Drive first'
def run_step(args,name,cwd=None,env=None):
    logpath=ROOT/'reports'/f'{name}.log'
    print('START',name,flush=True)
    with logpath.open('w') as log:
        p=subprocess.Popen(args,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
        last_tail = None
        while p.poll() is None:
            time.sleep(20)
            tail = logpath.read_text(errors='replace')[-1000:]
            if tail != last_tail:
                print(name,'working; log tail:',tail,flush=True)
                last_tail = tail
    print(logpath.read_text(errors='replace')[-5000:],flush=True)
    assert p.returncode==0, f'{name} failed; full log: {logpath}'
    print('DONE',name,flush=True)
run_step(['bash','-lc','PIXI_NO_TELEMETRY=1 curl -fsSL https://pixi.sh/install.sh -o /tmp/install-pixi.sh && PIXI_NO_TELEMETRY=1 bash /tmp/install-pixi.sh'],'recovery_pixi')
if not Path('/content/nerfstudio/.git').exists():
    run_step(['git','clone','https://github.com/nerfstudio-project/nerfstudio.git','/content/nerfstudio'],'recovery_clone')
run_step(['git','checkout','50e0e3c70c775e89333256213363badbf074f29d'],'recovery_pin','/content/nerfstudio')
run_step(['bash','-lc','apt-get update -qq && apt-get install -y gcc-11 g++-11 ffmpeg libgl1'],'recovery_compiler')
run_step(['/root/.pixi/bin/pixi','install'],'recovery_environment','/content/nerfstudio')
prefix='/content/nerfstudio/.pixi/envs/default'
env=os.environ.copy()
env.update(CUDA_HOME=prefix,CUDA_PATH=prefix,CC='/usr/bin/gcc-11',CXX='/usr/bin/g++-11',CUDAHOSTCXX='/usr/bin/g++-11',MAX_JOBS='2',TCNN_CUDA_ARCHITECTURES='75')
env['PATH']=prefix+'/bin:'+env['PATH']
run_step([prefix+'/bin/python','-c','import torch; print(torch.__version__,torch.version.cuda,torch.cuda.is_available()); from torch.utils.cpp_extension import CUDA_HOME; print(CUDA_HOME)'],'recovery_cuda_check',env=env)
wheel_dir=ROOT/'cache'/'torch222_cu118_sm75'
wheel_dir.mkdir(parents=True,exist_ok=True)
wheels=list(wheel_dir.glob('tinycudann-2.0-cp310-cp310-linux_x86_64.whl'))
package=str(wheels[0]) if wheels else 'git+https://github.com/NVlabs/tiny-cuda-nn.git@3daa6e5b8b8e0fa17971a1a20acfbb3754494b38#subdirectory=bindings/torch'
run_step([prefix+'/bin/python','-m','pip','install','-v','--no-build-isolation',package],'recovery_tcnn',env=env)
for wheel in Path('/root/.cache/pip/wheels').rglob('tinycudann-2.0-cp310-cp310-linux_x86_64.whl'):
    dest=wheel_dir/wheel.name
    shutil.copy2(wheel,dest)
    (wheel_dir/'manifest.json').write_text(json.dumps({'file':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'torch':'2.2.2','cuda':'11.8','gpu_arch':'75'},indent=2))
    print('Saved compiled wheel to Drive:',dest,flush=True)
run_step([prefix+'/bin/python','-c','import tinycudann,nerfstudio; print("NERFSTUDIO READY")'],'recovery_verify',env=env)

