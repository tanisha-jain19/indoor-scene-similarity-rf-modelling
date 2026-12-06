"""Actual renderer/backprop and checkpoint checks on already-observed dc41 only."""
from common import ROOT, atomic_json
from train_full import create_model,FIELDS
from conditional_radiance import render_conditioned
from types import SimpleNamespace
import numpy as np
import torch
import json,time

torch.manual_seed(42)
data=np.load(ROOT/'processed/dichasus-dc41.npz');cam=np.load(ROOT/'metadata/cameras.npz')
p=data['positions'][:8].astype(np.float32);db=data['log_power_db'][:8].astype(np.float32)
ref=np.quantile(db,.999,axis=(0,2,3));target=torch.tensor((np.clip(db-ref[None,:,None,None],-40,0)+40)/40,device='cuda',dtype=torch.float32)
xyz=np.load(ROOT/'metadata/geometry_empty.npz')['xyz'];center=p.mean(0);scale=float(max(1,p.std(0).max()))
g,net,cameras=create_model(xyz,center,scale,cam,32,64)
opt=torch.optim.Adam([{'params':net.parameters(),'lr':.002},{'params':[g._opacity],'lr':.003}])
pipe=SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False);bg=torch.zeros(3,device='cuda')
def pred(i,a):return render_conditioned(cameras[a],g,pipe,bg,torch.tensor(p[i],device='cuda'),net)['render'][0]
def update(i):
    opt.zero_grad(set_to_none=True)
    for a in range(2):
        loss=(pred(i,a)-target[i,a]).square().mean()/2
        assert torch.isfinite(loss);loss.backward()
    for param in list(net.parameters())+[g._opacity]:assert param.grad is not None and torch.isfinite(param.grad).all()
    torch.nn.utils.clip_grad_norm_(list(net.parameters())+[g._opacity],10.);opt.step()
@torch.no_grad()
def score():return float(np.mean([float((pred(i,a)-target[i,a]).square().mean()) for i in range(8) for a in range(2)]))
path=ROOT/'checkpoints/full_integration_initial.pt'
torch.save({'net':net.state_dict(),'gaussians':{k:getattr(g,k).detach().clone() for k in FIELDS},'optimizer':opt.state_dict()},path)
def restore():
    ck=torch.load(path,map_location='cuda',weights_only=True);net.load_state_dict(ck['net']);opt.load_state_dict(ck['optimizer'])
    with torch.no_grad():
        for k in FIELDS:getattr(g,k).copy_(ck['gaussians'][k])
update(0);expected={k:v.detach().clone() for k,v in net.state_dict().items()};opacity=g._opacity.detach().clone()
restore();update(0)
diff=max([float((v-expected[k]).abs().max()) for k,v in net.state_dict().items()]+[float((g._opacity-opacity).abs().max())])
assert diff<1e-5
restore();before=score();t=time.monotonic()
for k in range(160):update(k%8)
elapsed=time.monotonic()-t;after=score();assert after<before*.95
result={'status':'pass','data_scope':'first 8 previously-observed dc41 positions; integration check only',
        'before_mse':before,'after_mse':after,'resume_next_update_max_abs':diff,'two_array_updates_per_second':160/elapsed,
        'geometry':'official full Blender empty hallway, 6000 surface points','gpu':torch.cuda.get_device_name(0)}
atomic_json(ROOT/'reports/full_integration.json',result);print(json.dumps(result,indent=2))
