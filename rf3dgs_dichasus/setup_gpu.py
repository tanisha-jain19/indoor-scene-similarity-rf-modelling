"""Colab GPU setup. Preserve official sources and capture build diagnostics."""
import os
from pathlib import Path
import subprocess
import sys
import json
import torch

REPO = Path('/content/RF-3DGS')
COMMIT = '332ca7e16525ffc3ac95667b328a64c6bed090e7'
print('Python:', sys.version, 'PyTorch:', torch.__version__, 'CUDA:', torch.version.cuda)
assert torch.cuda.is_available(), 'CUDA GPU required; select T4 runtime'
print('GPU:', torch.cuda.get_device_name(0))
print(subprocess.check_output(['nvcc', '--version'], text=True))
if not REPO.exists():
    subprocess.run(['git', 'clone', 'https://github.com/SunLab-UGA/RF-3DGS.git', str(REPO)], check=True)
subprocess.run(['git', '-C', str(REPO), 'checkout', '--detach', COMMIT], check=True)
# CUDA 13 no longer supplies integer types through incidental header includes.
# Confirmed compiler errors: std::uintptr_t, uint32_t and uint64_t undefined.
header = REPO/'submodules/diff-gaussian-rasterization/cuda_rasterizer/rasterizer_impl.h'
source = header.read_text()
if '#include <cstdint>' not in source:
    header.write_text('#include <cstdint>\n' + source)
subprocess.run([sys.executable, '-m', 'pip', 'install', 'ninja', 'plyfile'], check=True)
os.environ['MAX_JOBS'] = '1'
os.environ['TORCH_CUDA_ARCH_LIST'] = '.'.join(map(str, torch.cuda.get_device_capability(0)))
for module in ['diff-gaussian-rasterization', 'simple-knn']:
    log = Path('/content') / (module + '_build.log')
    with log.open('w') as f:
        result = subprocess.run([sys.executable, '-m', 'pip', 'install', '-v', '--no-build-isolation',
                                 str(REPO/'submodules'/module)], stdout=f, stderr=subprocess.STDOUT)
    print(module, 'return code:', result.returncode)
    print(log.read_text()[-6000:])
    if result.returncode:
        raise RuntimeError(f'Build failed; inspect {log} before applying any patch')
sys.path.insert(0, str(REPO))
import diff_gaussian_rasterization
from simple_knn._C import distCUDA2
probe = distCUDA2(torch.randn(16, 3, device='cuda'))
assert torch.isfinite(probe).all()
print('CUDA EXTENSIONS BUILT AND KNN KERNEL EXECUTED')
