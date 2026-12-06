"""Load the saved pilot checkpoint and predict at a TX position without training.

Example: python predict.py --tx 2.7 2.0 0.93 --output /content/prediction.npz
No --tx: independently reload the first held-out prediction and check agreement.
"""
import argparse
from pathlib import Path
from types import SimpleNamespace
import json,sys
import numpy as np
import torch
from torch import nn
import matplotlib.pyplot as plt

parser=argparse.ArgumentParser()
parser.add_argument('--tx',type=float,nargs=3)
parser.add_argument('--root',default='/content/drive/MyDrive/RF3DGS_DICHASUS')
parser.add_argument('--output')
args=parser.parse_args()
root=Path(args.root)
sys.path.insert(0,str(root/'code'));sys.path.insert(0,'/content/RF-3DGS')
from conditional_radiance import TxRadiance,render_conditioned
from scene.gaussian_model import GaussianModel
from scene.cameras import Camera
ck=torch.load(root/'pilot_v1/best.pt',map_location='cuda',weights_only=True)
data=np.load(root/'processed/dc41_camera_metadata.npz')
net=TxRadiance(ck['center'],ck['scale'],hidden=64,bands=4).cuda()
net.load_state_dict(ck['net']);net.eval()
g=GaussianModel(0)
for k,v in ck['gaussians'].items():setattr(g,k,nn.Parameter(v,requires_grad=False))
g.active_sh_degree=0
H,W=ck['config']['height'],ck['config']['width']
tx=np.asarray(args.tx) if args.tx is not None else data['positions'][np.flatnonzero(data['split']==2)[0]]
assert tx.shape==(3,) and np.isfinite(tx).all()
pipe=SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False)
predictions=[]
with torch.no_grad():
    for a in range(2):
        R=data['rotations'][a];center=data['centers'][a]
        camera=Camera(a,R,-R.T@center,*data['fov'],torch.zeros(3,H,W),None,f'array_{a}',a)
        pred=render_conditioned(camera,g,pipe,torch.zeros(3,device='cuda'),
                                torch.tensor(tx,dtype=torch.float32,device='cuda'),net)['render'][0]
        predictions.append(pred.cpu().numpy())
predictions=np.array(predictions)
check=None
if args.tx is None:
    saved=np.load(root/'pilot_v1/test_predictions.npz')['conditional_gaussians'][0]
    check=float(np.max(np.abs(predictions-saved)))
    assert check<1e-5,'Reloaded prediction differs from evaluated checkpoint'
out=Path(args.output) if args.output else root/'pilot_v1/inference_example.npz'
np.savez(out,tx=tx,normalized_db=predictions,
         clipped_linear_power=10**((predictions*40-40)/10)*data['reference'][:,None,None])
fig,axs=plt.subplots(1,2,figsize=(9,3))
for a in range(2):axs[a].imshow(predictions[a],vmin=0,vmax=1);axs[a].set_title(f'Array {a}: predicted normalized dB')
fig.tight_layout();fig.savefig(out.with_suffix('.png'),dpi=150);plt.close(fig)
report={'tx_position':tx.tolist(),'output':str(out),'checkpoint_step':ck['step'],
        'reload_max_abs_difference':check,'scope':'Only the original two fixed receiver arrays and dc41 pilot; not full CSI'}
(root/'pilot_v1/inference_check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
