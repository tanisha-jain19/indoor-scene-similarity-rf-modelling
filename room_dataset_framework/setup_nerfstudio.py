# Run in Colab. Keep dependencies on temporary runtime disk; save logs to Drive.
import os, subprocess
from pathlib import Path
ROOT = Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
(ROOT/'reports').mkdir(parents=True, exist_ok=True)
def run_logged(args, name, cwd=None, env=None):
    print('START:', name, flush=True)
    with (ROOT/'reports'/f'{name}.log').open('w') as log:
        p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, cwd=cwd, env=env)
        result = p.wait()
    tail = (ROOT/'reports'/f'{name}.log').read_text(errors='replace')[-6000:]
    print(tail, flush=True)
    if result: raise RuntimeError(f'{name} failed ({result}); inspect saved log')
    print('DONE:', name, flush=True)
run_logged(['bash','-lc','curl -fsSL https://pixi.sh/install.sh | bash'], 'install_pixi')
if not Path('/content/nerfstudio/.git').exists():
    run_logged(['git','clone','--depth','1','https://github.com/nerfstudio-project/nerfstudio.git','/content/nerfstudio'], 'clone_nerfstudio')
run_logged(['git','rev-parse','HEAD'], 'nerfstudio_commit', '/content/nerfstudio')
env = os.environ.copy()
env['MAX_JOBS'] = '2'
env['TCNN_CUDA_ARCHITECTURES'] = '75'
env['NVCC_PREPEND_FLAGS'] = '-allow-unsupported-compiler'
run_logged(['/root/.pixi/bin/pixi','run','post-install'], 'nerfstudio_setup', '/content/nerfstudio', env)
print('NERFSTUDIO ENVIRONMENT READY')
