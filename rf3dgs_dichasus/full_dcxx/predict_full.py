"""Independent checkpoint inference; --verify reproduces one saved test prediction."""
import argparse,json
from common import ROOT,atomic_json
from train_full import create_model,FIELDS
from conditional_radiance import render_conditioned
from types import SimpleNamespace
import numpy as np
import torch

def main():
    p=argparse.ArgumentParser();p.add_argument('--condition',required=True);p.add_argument('--tx',nargs=3,type=float);p.add_argument('--verify',action='store_true')
    a=p.parse_args();assert a.verify or a.tx is not None
    out=ROOT/'checkpoints'/a.condition
    ck=torch.load(out/'best.pt',map_location='cuda',weights_only=True);config=ck['config']
    assert config['condition']==a.condition
    cam=np.load(ROOT/'metadata/cameras.npz');scene=a.condition.rsplit('_',1)[0]
    xyz=np.load(ROOT/'metadata'/f'geometry_{scene}.npz')['xyz']
    g,net,cameras=create_model(xyz,ck['center'],ck['scale'],cam,config['height'],config['width'])
    net.load_state_dict(ck['net'])
    with torch.no_grad():
        for key in FIELDS:getattr(g,key).copy_(ck['gaussians'][key])
    expected=None
    if a.verify:
        saved=np.load(out/'test_predictions.npz');gid=int(saved['global_id'][0]);expected=saved['conditional_gaussians'][0].astype(np.float32)
        tx=np.load(ROOT/'metadata/index.npz')['positions'][gid]
    else:tx=np.asarray(a.tx)
    tx=torch.tensor(tx,dtype=torch.float32,device='cuda')
    pipe=SimpleNamespace(convert_SHs_python=False,compute_cov3D_python=False,debug=False)
    with torch.no_grad():prediction=np.stack([render_conditioned(c,g,pipe,torch.zeros(3,device='cuda'),tx,net)['render'][0].cpu().numpy() for c in cameras])
    assert np.isfinite(prediction).all()
    folder=ROOT/'predictions';folder.mkdir(exist_ok=True)
    path=folder/f'{a.condition}_prediction.npz';np.savez_compressed(path,tx=tx.cpu().numpy(),normalized_power=prediction)
    result={'condition':a.condition,'tx':tx.cpu().tolist(),'output':str(path),'scope':'Two original fixed receiver arrays; known condition; normalized CBF log-power'}
    if a.verify:
        error=float(np.abs(prediction-expected).max());assert error<.001,'Independent inference mismatch beyond float16 stored-output rounding'
        result.update({'status':'pass','stored_prediction_max_abs':error,'tolerance':.001,'global_id':gid})
        atomic_json(out/'inference_check.json',result)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
