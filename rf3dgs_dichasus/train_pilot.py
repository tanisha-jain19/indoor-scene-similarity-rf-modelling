"""TX-conditioned dc41 PILOT using the pinned official RF-3DGS rasterizer.

Frozen mesh-sampled centers/scales/rotations; learn Gaussian opacity + TX MLP
colors through override_color. Not original static-SH RF3DGS or visual training.
Targets are measured conventional-beamforming log-power images, not complex CSI.
"""
from pathlib import Path
from types import SimpleNamespace
import json, sys, hashlib, copy, time
import numpy as np
import torch
from torch import nn
from scipy.spatial import cKDTree
import matplotlib.pyplot as plt

ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
OUT=ROOT/'pilot_v1'; OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'code'));sys.path.insert(0,'/content/RF-3DGS')
from conditional_radiance import TxRadiance, render_conditioned
from scene.gaussian_model import GaussianModel
from scene.cameras import Camera
from utils.graphics_utils import BasicPointCloud

torch.manual_seed(42);np.random.seed(42)
target_path=Path('/content/RF3DGS_DICHASUS_runtime/dc41_targets.npz')
if not target_path.exists():
    target_path=ROOT/'processed/dc41_targets.npz'  # legacy pilot layout
data=np.load(target_path)
target=torch.tensor(data['targets'],device='cuda')
positions=torch.tensor(data['positions'],dtype=torch.float32,device='cuda')
split=data['split'];train=np.flatnonzero(split==0);val=np.flatnonzero(split==1);test=np.flatnonzero(split==2)
H,W=target.shape[-2:]
center=positions[train].mean(0);scale=positions[train].std(0).max().clamp_min(1.)
xyz=np.load(ROOT/'processed/scene_init.npz')['xyz']
extent=float(np.linalg.norm(xyz.max(0)-xyz.min(0)))
g=GaussianModel(0)
g.create_from_pcd(BasicPointCloud(xyz,np.full_like(xyz,.5),np.zeros_like(xyz)),extent)
fields=('_xyz','_scaling','_rotation','_opacity','_features_dc','_features_rest')
with torch.no_grad():
    g._scaling.add_(np.log(1.5))
    g._opacity.fill_(float(np.log(.3/.7)))
for key in fields:
    getattr(g,key).requires_grad_(key=='_opacity')
net=TxRadiance(center.detach().cpu(),float(scale),hidden=64,bands=4).cuda()
opt=torch.optim.Adam([{'params':net.parameters(),'lr':.002},{'params':[g._opacity],'lr':.003}])
pipe=SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False)
bg=torch.zeros(3,device='cuda')
cameras=[]
for a in range(2):
    R=data['rotations'][a];loc=data['centers'][a]
    camera=Camera(a,R,-R.T@loc,*data['fov'],torch.zeros(3,H,W),None,f'array_{a}',a)
    assert np.allclose(camera.camera_center.detach().cpu().numpy(),loc,atol=1e-4)
    cameras.append(camera)

config={'steps':3000,'gaussians':len(xyz),'width':W,'height':H,'seed':42,
        'learned':'TX-conditioned MLP radiance and static Gaussian opacity',
        'fixed':'mesh-sampled Gaussian centers, scales and rotations; no densification',
        'scope':'dc41 spatial trajectory pilot, measured CBF images; no full dcxx/complex-CSI/original-paper claim'}
digest=hashlib.sha256(target_path.read_bytes()).hexdigest()
def pred(i,a):
    return render_conditioned(cameras[a],g,pipe,bg,positions[i],net)['render'][0]
def save(path,step,best):
    checkpoint={'net':net.state_dict(),'gaussians':{k:getattr(g,k).detach().clone() for k in fields},
                'optimizer':opt.state_dict(),'step':step,'best':best,'config':config,
                'center':center,'scale':scale,'data_sha256':digest,
                'rng_cpu':torch.get_rng_state(),'rng_cuda':torch.cuda.get_rng_state_all()}
    tmp=Path(str(path)+'.tmp');torch.save(checkpoint,tmp);tmp.replace(path)
def restore(path):
    ck=torch.load(path,map_location='cuda',weights_only=True)
    assert ck['data_sha256']==digest and ck['config']==config
    net.load_state_dict(ck['net'])
    with torch.no_grad():
        for k in fields:getattr(g,k).copy_(ck['gaussians'][k])
    opt.load_state_dict(ck['optimizer'])
    torch.set_rng_state(ck['rng_cpu'].cpu());torch.cuda.set_rng_state_all([s.cpu() for s in ck['rng_cuda']])
    return ck['step'],ck['best']
def update(i,a):
    opt.zero_grad(set_to_none=True)
    loss=(pred(i,a)-target[i,a]).square().mean()
    assert torch.isfinite(loss),'Nonfinite training loss'
    loss.backward()
    for p in list(net.parameters())+[g._opacity]:
        assert p.grad is not None and torch.isfinite(p.grad).all()
    opt.step();return float(loss.detach())
@torch.no_grad()
def validation(indices):
    return float(np.mean([float((pred(int(i),a)-target[i,a]).square().mean()) for i in indices for a in range(2)]))

latest=OUT/'latest.pt';bestpath=OUT/'best.pt'
probe={}
if latest.exists():
    step,best=restore(latest);print('RESUMED COMPLETE TRAINING STATE AT',step,flush=True)
else:
    # Integration check: actual CUDA training update agrees after save/restore.
    save(OUT/'resume_probe.pt',0,float('inf'))
    update(int(train[0]),0)
    expected={k:v.detach().clone() for k,v in net.state_dict().items()}
    expected_opacity=g._opacity.detach().clone()
    restore(OUT/'resume_probe.pt');update(int(train[0]),0)
    difference=max(float((v-expected[k]).abs().max()) for k,v in net.state_dict().items())
    difference=max(difference,float((g._opacity.detach()-expected_opacity).abs().max()))
    assert difference < 1e-5, 'Resume update diverged'
    restore(OUT/'resume_probe.pt')
    small=train[np.linspace(0,len(train)-1,8,dtype=int)]
    before=validation(small)
    for t in range(160):update(int(small[(t//2)%8]),t%2)
    after=validation(small)
    probe={'resume_next_update_max_abs':difference,'tiny_subset_initial_mse':before,'tiny_subset_final_mse':after}
    (OUT/'integration_checks.json').write_text(json.dumps(probe,indent=2))
    print('INTEGRATION CHECKS',json.dumps(probe),flush=True)
    assert after < before*.95,'Tiny-subset optimization did not reduce error enough; investigate before scaling'
    restore(OUT/'resume_probe.pt');step,best=0,float('inf')

vprobe=val[np.linspace(0,len(val)-1,min(32,len(val)),dtype=int)]
start=time.time();losses=[]
for step in range(step+1,config['steps']+1):
    i=int(train[torch.randint(len(train),(1,)).item()]);a=int(torch.randint(2,(1,)).item())
    losses.append(update(i,a))
    if step%100==0:print('STEP',step,'train_mse',float(np.mean(losses[-100:])),'seconds',round(time.time()-start,1),flush=True)
    if step%500==0 or step==config['steps']:
        score=validation(vprobe)
        if score<best:best=score;save(bestpath,step,best)
        save(latest,step,best)
        print('VALIDATION',step,score,'best',best,flush=True)
restore(bestpath)

# Position-only MLP baseline: both array images, same train-only coordinate fit.
def encode(p):
    x=(p-center)/scale;f=2.**torch.arange(4,device='cuda');ang=torch.pi*x[:,:,None]*f
    return torch.cat([x,ang.sin().flatten(1),ang.cos().flatten(1)],1)
torch.manual_seed(43)
mlp=nn.Sequential(nn.Linear(27,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU(),nn.Linear(128,2*H*W),nn.Sigmoid()).cuda()
mo=torch.optim.Adam(mlp.parameters(),lr=.001)
features=encode(positions)
baseline_best=float('inf');baseline_weights=None
for t in range(2000):
    ids=train[torch.randint(len(train),(32,)).numpy()]
    mo.zero_grad();p=mlp(features[ids]).reshape(-1,2,H,W)
    loss=(p-target[ids]).square().mean();loss.backward();mo.step()
    if (t+1)%250==0:
        with torch.no_grad():score=float((mlp(features[val]).reshape(-1,2,H,W)-target[val]).square().mean())
        if score<baseline_best:baseline_best=score;baseline_weights=copy.deepcopy(mlp.state_dict())
mlp.load_state_dict(baseline_weights)
torch.save({'state':baseline_weights,'center':center,'scale':scale},OUT/'position_mlp.pt')

directions=data['directions']
truth=data['targets'];mean=truth[train].mean(0);tree=cKDTree(data['positions'][train,:2])
def metrics(p,y):
    mse=float(np.mean((p-y)**2));mae=float(np.mean(np.abs(p-y)))
    angular=[]
    for a in range(2):
        pd=directions[a,p[:,a].reshape(len(p),-1).argmax(-1)]
        yd=directions[a,y[:,a].reshape(len(y),-1).argmax(-1)]
        angular.extend(np.degrees(np.arccos(np.clip((pd*yd).sum(-1),-1,1))).tolist())
    return {'mse_normalized_db':mse,'mae_normalized_db':mae,
            'psnr_normalized_db':float(-10*np.log10(max(mse,1e-12))),
            'median_peak_error_deg':float(np.median(angular))}
results={}
predictions={}
with torch.no_grad():
    for name,ids in [('validation',val),('test',test)]:
        gs=np.stack([np.stack([pred(int(i),a).cpu().numpy() for a in range(2)]) for i in ids])
        mp=mlp(features[ids]).reshape(-1,2,H,W).cpu().numpy()
        nn_idx=train[tree.query(data['positions'][ids,:2])[1]]
        estimates={'conditional_gaussians':gs,'mean':np.broadcast_to(mean,gs.shape),
                   'nearest_position':truth[nn_idx],'position_mlp':mp}
        results[name]={k:metrics(v,truth[ids]) for k,v in estimates.items()}
        predictions[name]=gs
        np.savez_compressed(OUT/f'{name}_predictions.npz',record_id=data['record_id'][ids],
                            target=truth[ids],**estimates)
report={'config':config,'data_sha256':digest,'metrics':results,
        'model_selection':'best of 500-step checkpoints on fixed validation subset; full test evaluated once',
        'baseline_selection':'position MLP selected using validation; mean and nearest-position fit on train only',
        'limitations':['Only dc41, one short trajectory and two fixed arrays',
                       'Geometry inferred from simplified mesh; no visual RGB pretraining',
                       'Static Gaussian geometry and opacity are representation parameters, not verified RF scattering physics',
                       'Targets are beamformed and clipped log power, not raw complex CSI',
                       'Peak error compares strongest measured beam to prediction, not true multipath AoA',
                       'Single seed; independent-recording and wider-scene evaluation still needed'],
        'environment':{'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0)}}
(OUT/'metrics.json').write_text(json.dumps(report,indent=2))
fig,axs=plt.subplots(3,4,figsize=(12,8))
for r,j in enumerate(np.linspace(0,len(test)-1,3,dtype=int)):
    for a in range(2):
        axs[r,2*a].imshow(truth[test[j],a],vmin=0,vmax=1);axs[r,2*a].set_title(f'Measured array {a}')
        axs[r,2*a+1].imshow(predictions['test'][j,a],vmin=0,vmax=1);axs[r,2*a+1].set_title(f'Predicted array {a}')
fig.tight_layout();fig.savefig(OUT/'heldout_comparison.png',dpi=150);plt.close(fig)
print('PILOT COMPLETE',json.dumps(report,indent=2),flush=True)
