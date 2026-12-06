"""Meaningful GPU integration check for the actual official CUDA rasterizer."""
import sys
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch

sys.path.insert(0, '/content/RF-3DGS')
from gaussian_renderer import render
from scene.gaussian_model import GaussianModel
from scene.cameras import Camera
from utils.graphics_utils import BasicPointCloud

xyz = np.array([[-.2,0,2.], [.2,0,2.], [0,.2,2.], [0,-.2,2.]],dtype=np.float32)
g = GaussianModel(0)
g.create_from_pcd(BasicPointCloud(xyz,np.full_like(xyz,.5),np.zeros_like(xyz)),1.)
camera = Camera(0,np.eye(3),np.zeros(3),1.,1.,torch.zeros(3,32,32),None,'smoke',0)
colors = torch.full((4,3),.5,device='cuda',requires_grad=True)
result = render(camera,g,SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False),
                torch.zeros(3,device='cuda'),override_color=colors)
im = result['render']
assert im.shape == (3,32,32) and torch.isfinite(im).all() and im.sum()>0
im.sum().backward()
assert torch.isfinite(colors.grad).all() and colors.grad.abs().sum()>0
report = {'official_renderer_forward_backward': 'PASS','shape':list(im.shape),
          'color_gradient_l1':float(colors.grad.abs().sum()),
          'visible_gaussians':int(result['visibility_filter'].sum()),
          'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0)}
Path('/content/gpu_smoke.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
