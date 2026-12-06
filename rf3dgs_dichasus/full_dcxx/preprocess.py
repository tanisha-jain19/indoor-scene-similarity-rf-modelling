"""All records, measured 64-tone CBF targets, bounded RAM and resumable per file.

Store unnormalized log power as float16 to fit the available Drive quota.
Report its actual quantization error. No train/test information is used here.
"""
import argparse, json, time, os
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
from common import ROOT, WORK, digest, atomic_json, publish, download, inventory
import numpy as np
import tensorflow as tf
tf.config.set_visible_devices([], 'GPU')
tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)
import torch
torch.set_num_threads(2)

VERSION='dcxx-cbf64-v1'
W,H=64,32
FX,FY=np.deg2rad([120,90])
TONES=np.arange(0,1024,16)

def cameras_and_steering(spec,device):
    xx,yy=np.meshgrid((2*(np.arange(W)+.5)/W-1)*np.tan(FX/2),
                      (2*(np.arange(H)+.5)/H-1)*np.tan(FY/2))
    freq=spec['frequency']+(TONES-512)*spec['bandwidth']/1024
    steering=[];dirs=[];rotations=[];centers=[]
    for a in spec['antennas']:
        forward=np.asarray(a['direction']);forward=forward/np.linalg.norm(forward)
        right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right)
        up=np.cross(right,forward)
        direction=forward+xx[...,None]*right-yy[...,None]*up
        direction/=np.linalg.norm(direction,axis=-1,keepdims=True)
        direction=direction.reshape(-1,3)
        rows,cols=np.indices((4,8))
        elements=-(cols.ravel()-3.5)[:,None]*a['spacingX']*right
        elements+=(1.5-rows.ravel())[:,None]*a['spacingY']*up
        s=torch.tensor(np.exp(2j*np.pi/299792458*freq[:,None,None]*(elements@direction.T)[None]),
                       dtype=torch.complex64,device=device)
        pixel=(H//2-3)*W+W//2+8
        recovered=torch.einsum('fmp,fm->pf',s.conj(),s[:,:,pixel]).abs().square().mean(-1).argmax().item()
        assert recovered==pixel,'Plane-wave angular-grid check failed'
        steering.append(s.conj().contiguous());dirs.append(direction)
        rotations.append(np.stack([right,-up,forward],axis=1));centers.append(a['location'])
    return steering,dict(directions=np.asarray(dirs),rotations=np.asarray(rotations),centers=np.asarray(centers),
                         fov=np.array([FX,FY]),subcarriers=TONES)

def beamform(h,steering):
    out=[]
    for ai,s in enumerate(steering):
        x=h[:,ai].permute(2,0,1).contiguous() # frequency,batch,antenna
        b=torch.bmm(x,s) # frequency,batch,pixel
        p=b.abs().square().mean(0)/(32**2)
        out.append(p.reshape(-1,H,W))
    return torch.stack(out,dim=1)

def run_one(meta,spec,calibrations,steering):
    name=meta['recording']; dest=ROOT/'processed'/f'{name}.npz'; reportpath=ROOT/'reports'/f'{name}_preprocessing.json'
    if dest.exists() and reportpath.exists():
        old=json.loads(reportpath.read_text())
        if old['version']==VERSION and old['calibration_sha256']==meta['calibration_sha256']:
            assert digest(dest)==old['artifact_sha256'], 'Stored targets corrupted'
            print('RESUME: verified completed',name,flush=True);return old
        raise RuntimeError('Preprocessing configuration changed: use a versioned output folder')
    raw=download(meta)
    offsets=calibrations[meta['calibration_file']]
    import hashlib
    assert hashlib.sha256(json.dumps(offsets,sort_keys=True).encode()).hexdigest()==meta['calibration_sha256']
    correction=np.exp(1j*(np.asarray(offsets['cpo'])[:,None]+np.asarray(offsets['sto'])[:,None]*2*np.pi*TONES/1024)).astype(np.complex64)
    indices=np.asarray([a['assignments'] for a in spec['antennas']]).reshape(2,32)
    assert set(indices.ravel())==set(range(64))
    desc={k:tf.io.FixedLenFeature([],tf.string) for k in ('csi','pos-tachy','snr','cfo')}
    desc.update({k:tf.io.FixedLenFeature([],tf.float32) for k in ('time','gt-interp-age-tachy')})
    def parse(record):
        x=tf.io.parse_single_example(record,desc)
        csi=tf.ensure_shape(tf.io.parse_tensor(x['csi'],tf.float32),(64,1024,2))
        pos=tf.ensure_shape(tf.io.parse_tensor(x['pos-tachy'],tf.float64),(3,))
        snr=tf.ensure_shape(tf.io.parse_tensor(x['snr'],tf.float32),(64,))
        cfo=tf.ensure_shape(tf.io.parse_tensor(x['cfo'],tf.float32),(64,))
        return csi,pos,snr,cfo,x['time'],x['gt-interp-age-tachy']
    ds=tf.data.TFRecordDataset(str(raw)).map(parse,num_parallel_calls=2).batch(32).prefetch(2)
    values=[];positions=[];snrs=[];cfos=[];times=[];ages=[];ids=[];invalid=[];n=0;max_quant=0.;start=time.monotonic()
    device=steering[0].device
    for tensors in ds:
        csi,pos,snr,cfo,t,age=[x.numpy() for x in tensors]
        count=len(pos);rid=np.arange(n,n+count);n+=count
        valid=(np.isfinite(csi).all((1,2,3)) & np.isfinite(pos).all(1)&np.isfinite(snr).all(1)&np.isfinite(cfo).all(1)&np.isfinite(t)&np.isfinite(age))
        invalid.extend(rid[~valid].tolist())
        if not valid.any():continue
        # Same fftshift -> CPO/STO convention as the official calibration example.
        sampled=np.fft.fftshift(csi[valid,:,:,0]+1j*csi[valid,:,:,1],axes=2)[:,:,TONES]*correction
        h=torch.tensor(sampled[:,indices,:],device=device,dtype=torch.complex64)
        with torch.no_grad():power=beamform(h,steering)
        assert torch.isfinite(power).all() and power.min()>=0 and power.max()>0
        db=(10*torch.log10(power.clamp_min(1e-30))).cpu().numpy()
        packed=db.astype(np.float16);assert np.isfinite(packed).all()
        max_quant=max(max_quant,float(np.max(np.abs(packed.astype(np.float32)-db))))
        values.append(packed);positions.append(pos[valid]);snrs.append(snr[valid]);cfos.append(cfo[valid]);times.append(t[valid]);ages.append(age[valid]);ids.append(rid[valid])
        if n%1024==0:print('PREPROCESS',name,n,'/',meta['records'],'seconds',round(time.monotonic()-start),flush=True)
    assert n==meta['records'], f'Full record-count mismatch: {n} != {meta["records"]}'
    assert values,'No finite measurements'
    arrays=dict(log_power_db=np.concatenate(values),positions=np.concatenate(positions),snr=np.concatenate(snrs),
                cfo=np.concatenate(cfos),time=np.concatenate(times),age=np.concatenate(ages),record_id=np.concatenate(ids))
    local=WORK/f'{name}.npz';np.savez_compressed(local,**arrays)
    sha=publish(local,dest)
    report={'version':VERSION,'recording':name,'records_total':n,'records_valid':len(arrays['positions']),
        'invalid_record_ids':invalid,'raw_checksum':meta['checksum'],'calibration_sha256':meta['calibration_sha256'],
        'artifact_sha256':sha,'condition':meta['condition'],'artifact_bytes':dest.stat().st_size,
        'log_power_float16_max_error_db':max_quant,'processing_seconds':time.monotonic()-start,
        'selected_subcarriers':TONES.tolist(),'power':'64-tone per-frequency conventional beamforming, incoherent mean; native receiver units',
        'position_min':arrays['positions'].min(0).tolist(),'position_max':arrays['positions'].max(0).tolist(),
        'age_quantiles_s':np.quantile(arrays['age'],[0,.5,.95,1]).tolist(),
        'raw_retention':'Verified public raw file staged on Colab disk; removed only after processed artifact checksum verification'}
    atomic_json(reportpath,report)
    # Only temporary files created by this script; never delete user Drive files.
    assert raw.parent.resolve()==(WORK/'raw').resolve()
    raw.unlink();local.unlink()
    print('RECORDING COMPLETE',name,n,'records',round(dest.stat().st_size/1e6,1),'MB',flush=True)
    return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only',nargs='*');args=parser.parse_args()
    spec=json.loads((ROOT/'metadata/spec.json').read_text()); manifest=inventory()
    calibration=json.loads((ROOT/'metadata/calibrations.json').read_text())
    assert torch.cuda.is_available(),'Select GPU for full-dataset preprocessing'
    steering,camera=cameras_and_steering(spec,'cuda')
    np.savez(ROOT/'metadata/cameras.npz',**camera)
    # Integration first on previously inspected dc41; every other file still included.
    entries=sorted(manifest['files'],key=lambda x:(x['recording']!='dichasus-dc41',x['recording']))
    if args.only:entries=[x for x in entries if x['recording'] in args.only]
    assert entries
    for meta in entries:run_one(meta,spec,calibration,steering)
    reports=[]
    for m in manifest['files']:
        p=ROOT/'reports'/f'{m["recording"]}_preprocessing.json'
        if p.exists():reports.append(json.loads(p.read_text()))
    summary={'files_complete':len(reports),'files_expected':21,'records_processed':sum(x['records_total'] for x in reports),
             'records_expected':manifest['records_expected'],'training_complete':False}
    atomic_json(ROOT/'reports/preprocessing_summary.json',summary)
    print('PREPROCESSING STATUS',json.dumps(summary),flush=True)

if __name__=='__main__':main()
