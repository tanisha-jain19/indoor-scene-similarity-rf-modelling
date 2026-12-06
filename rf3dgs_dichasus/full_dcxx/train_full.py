"""Full-record TX-conditioned research adaptation, five scene/gain conditions.

Official RF3DGS rasterizer, measured CBF supervision and original scene geometry.
Every accepted training record and both arrays are visited each epoch. This is
not the paper's unmodified static-TX algorithm, nor complex-CSI reconstruction.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse, copy, hashlib, json, sys, time, gc
from common import ROOT, WORK, inventory, digest, atomic_json
import numpy as np
import torch
from torch import nn
from scipy.spatial import cKDTree
sys.path.insert(0,str(ROOT/'code'));sys.path.insert(0,'/content/RF-3DGS')
from conditional_radiance import TxRadiance, render_conditioned
from scene.gaussian_model import GaussianModel
from scene.cameras import Camera
from utils.graphics_utils import BasicPointCloud

FIELDS=('_xyz','_scaling','_rotation','_opacity','_features_dc','_features_rest')

def load_condition(condition):
    cfg=json.loads((ROOT/'metadata/split.json').read_text())
    assert cfg['records_audited']==426864
    assert digest(ROOT/'metadata/index.npz')==cfg['index_sha256']
    idx=np.load(ROOT/'metadata/index.npz')
    ci=cfg['conditions'].index(condition);global_ids=np.flatnonzero(idx['condition']==ci)
    values=[];collected=[]
    for cov in cfg['coverage']:
        if cov['condition']!=condition:continue
        path=ROOT/'processed'/f'{cov["recording"]}.npz'
        rep=json.loads((ROOT/'reports'/f'{cov["recording"]}_preprocessing.json').read_text())
        assert digest(path)==rep['artifact_sha256']
        with np.load(path) as a:values.append(a['log_power_db'])
        collected.extend(range(cov['start'],cov['stop']))
    assert np.array_equal(collected,global_ids)
    log_power=np.concatenate(values).astype(np.float32);del values
    target=(np.clip(log_power-np.asarray(cfg['reference_db'][ci],np.float32)[None,:,None,None],-40,0)+40)/40
    del log_power
    return cfg,idx,global_ids,target

def create_model(xyz,center,scale,camdata,H,W):
    g=GaussianModel(0)
    extent=float(np.linalg.norm(xyz.max(0)-xyz.min(0)))
    g.create_from_pcd(BasicPointCloud(xyz,np.full_like(xyz,.5),np.zeros_like(xyz)),extent)
    with torch.no_grad():
        g._scaling.add_(np.log(1.5));g._opacity.fill_(float(np.log(.3/.7)))
    for k in FIELDS:getattr(g,k).requires_grad_(k=='_opacity')
    net=TxRadiance(center,float(scale),hidden=64,bands=4).cuda()
    cameras=[]
    for a in range(2):
        R=camdata['rotations'][a];loc=camdata['centers'][a]
        c=Camera(a,R,-R.T@loc,*camdata['fov'],torch.zeros(3,H,W),None,f'array_{a}',a)
        assert np.allclose(c.camera_center.detach().cpu(),loc,atol=1e-4)
        cameras.append(c)
    return g,net,cameras

def metric(p,y,directions):
    delta=p.astype(np.float32)-y.astype(np.float32)
    per_mse=np.mean(delta*delta,axis=(1,2,3));per_mae=np.mean(np.abs(delta),axis=(1,2,3))
    angles=[]
    for a in range(2):
        pd=directions[a,p[:,a].reshape(len(p),-1).argmax(-1)]
        yd=directions[a,y[:,a].reshape(len(y),-1).argmax(-1)]
        angles.append(np.degrees(np.arccos(np.clip((pd*yd).sum(-1),-1,1))))
    return per_mse,per_mae,np.stack(angles,axis=1)

def summarize(parts):
    mse=np.concatenate([x[0] for x in parts]);mae=np.concatenate([x[1] for x in parts]);angle=np.concatenate([x[2] for x in parts])
    m=float(mse.mean())
    return {'records':len(mse),'mse_normalized_db':m,'mae_normalized_db':float(mae.mean()),
            'psnr_normalized_db':float(-10*np.log10(max(m,1e-12))),
            'median_peak_error_deg':float(np.median(angle))}

def run(condition,epochs):
    out=ROOT/'checkpoints'/condition;out.mkdir(exist_ok=True)
    cfg,idx,global_ids,truth=load_condition(condition)
    split=idx['split'][global_ids];train=np.flatnonzero(split==0);val=np.flatnonzero(split==1);test=np.flatnonzero(split==2)
    assert min(map(len,(train,val,test)))>=30
    pos=idx['positions'][global_ids].astype(np.float32)
    center=pos[train].mean(0);scale=float(max(1.,pos[train].std(0).max()))
    scene=condition.rsplit('_',1)[0];geom_path=ROOT/'metadata'/f'geometry_{scene}.npz'
    xyz=np.load(geom_path)['xyz'];cam=np.load(ROOT/'metadata/cameras.npz')
    H,W=truth.shape[-2:];torch.manual_seed(42)
    g,net,cameras=create_model(xyz,center,scale,cam,H,W)
    positions=torch.tensor(pos,device='cuda');target=torch.tensor(truth,device='cuda')
    opt=torch.optim.Adam([{'params':net.parameters(),'lr':.002},{'params':[g._opacity],'lr':.003}])
    pipe=SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False);bg=torch.zeros(3,device='cuda')
    config={'condition':condition,'epochs':epochs,'seed':42,'train_records':len(train),'arrays_per_record':2,
            'gaussians':len(xyz),'width':W,'height':H,'hidden':64,'bands':4,'index_sha256':cfg['index_sha256'],
            'geometry_sha256':digest(geom_path),'source_commit':'332ca7e16525ffc3ac95667b328a64c6bed090e7',
            'learned':'TX MLP radiance and static Gaussian opacity','fixed':'mesh geometry/scales/rotation; no densification',
            'scope':'Known scene/gain conditions, spatially held-out TX positions, measured 64-tone CBF log-power'}
    data_signature=hashlib.sha256(json.dumps({'split':cfg,'config':config},sort_keys=True).encode()).hexdigest()
    def pred(i,a):return render_conditioned(cameras[a],g,pipe,bg,positions[i],net)['render'][0]
    def save(path,step,best):
        ck={'net':net.state_dict(),'gaussians':{k:getattr(g,k).detach().clone() for k in FIELDS},
            'optimizer':opt.state_dict(),'step':step,'best':best,'config':config,'center':center.tolist(),'scale':scale,
            'signature':data_signature,'rng_cpu':torch.get_rng_state(),'rng_cuda':torch.cuda.get_rng_state_all()}
        tmp=path.with_suffix('.tmp');torch.save(ck,tmp);tmp.replace(path)
    def restore(path):
        ck=torch.load(path,map_location='cuda',weights_only=True)
        assert ck['signature']==data_signature and ck['config']==config
        net.load_state_dict(ck['net'])
        with torch.no_grad():
            for k in FIELDS:getattr(g,k).copy_(ck['gaussians'][k])
        opt.load_state_dict(ck['optimizer']);torch.set_rng_state(ck['rng_cpu'].cpu())
        torch.cuda.set_rng_state_all([x.cpu() for x in ck['rng_cuda']])
        return ck['step'],ck['best']
    def update(i):
        opt.zero_grad(set_to_none=True);loss=0.
        for a in range(2):
            part=(pred(i,a)-target[i,a]).square().mean()/2
            assert torch.isfinite(part);part.backward();loss+=float(part.detach())
        for p in list(net.parameters())+[g._opacity]:assert p.grad is not None and torch.isfinite(p.grad).all()
        torch.nn.utils.clip_grad_norm_(list(net.parameters())+[g._opacity],10.)
        opt.step();return loss
    @torch.no_grad()
    def validate(ids):return float(np.mean([float((pred(int(i),a)-target[i,a]).square().mean()) for i in ids for a in range(2)]))
    latest=out/'latest.pt';bestpath=out/'best.pt';step=0;best=float('inf')
    if latest.exists():step,best=restore(latest)
    else:
        probe=out/'integration_initial.pt';save(probe,0,best)
        update(int(train[0]));expected={k:v.detach().clone() for k,v in net.state_dict().items()};opacity=g._opacity.detach().clone()
        restore(probe);update(int(train[0]))
        difference=max([float((net.state_dict()[k]-v).abs().max()) for k,v in expected.items()]+[float((g._opacity-opacity).abs().max())])
        assert difference<1e-5,'Actual CUDA resume update mismatch'
        restore(probe);small=train[np.linspace(0,len(train)-1,8,dtype=int)];before=validate(small)
        for i in range(160):update(int(small[i%len(small)]))
        after=validate(small);assert after<before*.95,'Tiny training integration check failed'
        atomic_json(out/'integration_checks.json',{'resume_next_update_max_abs':difference,'tiny_before_mse':before,'tiny_after_mse':after})
        restore(probe)
    vprobe=val[np.linspace(0,len(val)-1,min(128,len(val)),dtype=int)]
    total=epochs*len(train);start=time.monotonic();losses=[];order=None;active_epoch=-1
    print('TRAIN START',condition,'resume_step',step,'total',total,flush=True)
    for k in range(step,total):
        epoch=k//len(train)
        if epoch!=active_epoch:
            order=np.random.default_rng(42+epoch).permutation(train);active_epoch=epoch
        losses.append(update(int(order[k%len(train)])));step=k+1
        if step%100==0:print('TRAIN',condition,step,'/',total,'mse',float(np.mean(losses[-100:])),'seconds',round(time.monotonic()-start),flush=True)
        if step%2000==0 or step==total:
            score=validate(vprobe)
            if score<best:best=score;save(bestpath,step,best)
            print('VALIDATION',condition,step,score,flush=True)
        if step%500==0 or step==total:
            save(latest,step,best)
            atomic_json(out/'progress.json',{'state':'training' if step<total else 'training_epochs_complete','steps':step,'total_steps':total,
                'complete_epochs':step//len(train),'both_arrays_each_step':True,'latest_checkpoint':str(latest),'evaluation_complete':False})
    restore(bestpath)
    # Position-only MLP baseline, same spatial split and two full training epochs.
    def encode(p):
        x=(p-torch.tensor(center,device='cuda'))/scale;freq=2.**torch.arange(4,device='cuda');ang=torch.pi*x[:,:,None]*freq
        return torch.cat([x,ang.sin().flatten(1),ang.cos().flatten(1)],1)
    features=encode(positions);torch.manual_seed(43)
    mlp=nn.Sequential(nn.Linear(27,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU(),nn.Linear(128,2*H*W),nn.Sigmoid()).cuda()
    mo=torch.optim.Adam(mlp.parameters(),lr=.001);mlp_path=out/'position_mlp.pt'
    if mlp_path.exists():
        ck=torch.load(mlp_path,map_location='cuda',weights_only=True);assert ck['signature']==data_signature;mlp.load_state_dict(ck['state'])
    else:
        baseline_best=float('inf');weights=None
        for ep in range(epochs):
            ids=np.random.default_rng(43+ep).permutation(train)
            for s in range(0,len(ids),32):
                b=ids[s:s+32];mo.zero_grad(set_to_none=True)
                loss=(mlp(features[b]).reshape(-1,2,H,W)-target[b]).square().mean();assert torch.isfinite(loss)
                loss.backward();mo.step()
            with torch.no_grad():score=float((mlp(features[vprobe]).reshape(-1,2,H,W)-target[vprobe]).square().mean())
            if score<baseline_best:baseline_best=score;weights=copy.deepcopy(mlp.state_dict())
            print('MLP EPOCH',condition,ep+1,score,flush=True)
        mlp.load_state_dict(weights);torch.save({'state':weights,'center':center.tolist(),'scale':scale,'signature':data_signature},mlp_path)
    mean=truth[train].mean(0);tree=cKDTree(pos[train,:2]);results={};recording_results={}
    with torch.no_grad():
        for label,ids in [('validation',val),('test',test)]:
            metrics={k:[] for k in ('conditional_gaussians','mean','nearest_position','position_mlp')}
            gs_store=[];mlp_store=[];per_recording={}
            for s in range(0,len(ids),64):
                b=ids[s:s+64];y=truth[b]
                gs=np.stack([np.stack([pred(int(i),a).cpu().numpy() for a in range(2)]) for i in b])
                mp=mlp(features[b]).reshape(-1,2,H,W).cpu().numpy()
                nearest=train[tree.query(pos[b,:2])[1]]
                estimates={'conditional_gaussians':gs,'position_mlp':mp,'nearest_position':truth[nearest],'mean':np.broadcast_to(mean,gs.shape)}
                for key,value in estimates.items():
                    part=metric(value,y,cam['directions']);metrics[key].append(part)
                    for fi in np.unique(idx['file_id'][global_ids[b]]):
                        mask=idx['file_id'][global_ids[b]]==fi
                        per_recording.setdefault(str(int(fi)),{}).setdefault(key,[]).append(tuple(x[mask] for x in part))
                gs_store.append(gs.astype(np.float16));mlp_store.append(mp.astype(np.float16))
                if s%1024==0:print('EVALUATE',condition,label,s,'/',len(ids),flush=True)
            results[label]={k:summarize(v) for k,v in metrics.items()}
            recording_results[label]={fi:{k:summarize(v) for k,v in model.items()} for fi,model in per_recording.items()}
            np.savez_compressed(out/f'{label}_predictions.npz',global_id=global_ids[ids],
                                conditional_gaussians=np.concatenate(gs_store),position_mlp=np.concatenate(mlp_store))
    report={'config':config,'metrics':results,'per_recording':recording_results,'signature':data_signature,
        'selection':'Best Gaussian checkpoint on fixed 128-point validation probe; MLP best validation epoch; test evaluated after selection',
        'all_training_records_visited_per_epoch':True,'limitations':['Known-condition models; no unseen-scene claim',
            'Single seed; frozen geometry and no visual RGB pretraining','64-tone CBF targets, not raw complex CSI',
            'Best-effort per-file phase/time calibration; no coherent fusion between arrays',
            'Receiver gain groups kept separate; no calibrated dBm claim','Input log-power float16 quantization is documented per recording'],
        'environment':{'torch':str(torch.__version__),'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0)}}
    atomic_json(out/'metrics.json',report)
    atomic_json(out/'progress.json',{'state':'complete','steps':total,'total_steps':total,'evaluation_complete':True})
    print('CONDITION COMPLETE',condition,json.dumps(results),flush=True)
    del g,net,mlp,target,positions,truth,features;gc.collect();torch.cuda.empty_cache()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--condition',required=True);p.add_argument('--epochs',type=int,default=2)
    a=p.parse_args();assert a.epochs>0;run(a.condition,a.epochs)
