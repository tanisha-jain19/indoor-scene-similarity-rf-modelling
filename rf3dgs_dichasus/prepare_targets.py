"""Measured conventional-beamforming targets and spatially separated pilot split.

Array assignments are a FRONT VIEW per the DICHASUS calibration tutorial.
Camera pixels instead look OUTWARD from each array: horizontal axis reverses.
CSI convention follows the official calibration/reference implementation.
No synthetic target replaces a measured record. Synthetic plane waves below
only check the steering implementation, not experimental calibration accuracy.
"""
from pathlib import Path
import json
import hashlib
import numpy as np
import torch
from scipy.spatial import cKDTree
import matplotlib.pyplot as plt

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
RAW, OUT, REPORTS = ROOT/'raw', ROOT/'processed', ROOT/'reports'
WORK = Path('/content/RF3DGS_DICHASUS_runtime'); WORK.mkdir(exist_ok=True)
spec = json.loads((RAW/'spec.json').read_text())
cache = np.load(OUT/'dc41_calibrated_64tones.npz')
positions = cache['positions']
csi = cache['csi']
N = len(positions)
W, H = 64, 32
FX, FY = np.deg2rad(120), np.deg2rad(90)
device = 'cuda' if torch.cuda.is_available() else 'cpu'

# Freeze split before using any spectra to choose parameters or fit models.
# Spatial cells, not randomly interleaved sequential frames; 20 cm guard gap.
cells = np.floor(positions[:,:2]/0.75).astype(int)
unique, inverse = np.unique(cells, axis=0, return_inverse=True)
rng = np.random.default_rng(20261031)
group_split = rng.choice(3, len(unique), p=[.7,.15,.15])
# Previous exploratory calibration inspected first 128 records: train only.
group_split[np.unique(inverse[cache['record_id'] < 128])] = 0
split = group_split[inverse]
train = np.flatnonzero(split == 0)
val = np.flatnonzero(split == 1)
test = np.flatnonzero(split == 2)
gap = .20
train = train[cKDTree(positions[np.r_[val,test],:2]).query(positions[train,:2])[0] >= gap]
val = val[cKDTree(positions[test,:2]).query(positions[val,:2])[0] >= gap]
assert min(map(len,(train,val,test))) >= 30, 'Insufficient separated pilot data'
split[:] = -1
split[train], split[val], split[test] = 0, 1, 2
for a,b in ((train,val),(train,test),(val,test)):
    assert cKDTree(positions[a,:2]).query(positions[b,:2])[0].min() >= gap-1e-9
np.savez(OUT/'dc41_split.npz', split=split, record_id=cache['record_id'], positions=positions)

xx, yy = np.meshgrid((2*(np.arange(W)+.5)/W-1)*np.tan(FX/2),
                     (2*(np.arange(H)+.5)/H-1)*np.tan(FY/2))
frequencies = spec['frequency'] + (cache['subcarriers']-512)*spec['bandwidth']/1024
power = np.empty((N,2,H,W), np.float32)
directions_all, rotations, centers = [], [], []
diagnostics = []
for ai, array in enumerate(spec['antennas']):
    forward = np.array(array['direction'],float); forward /= np.linalg.norm(forward)
    right = np.cross(forward,[0.,0.,1.]); right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    R = np.stack([right,-up,forward],axis=1)  # camera-to-world
    center = np.array(array['location'])
    directions = forward + xx[...,None]*right - yy[...,None]*up
    directions /= np.linalg.norm(directions,axis=-1,keepdims=True)
    directions = directions.reshape(-1,3)
    rows, cols = np.indices((4,8))
    # Front-view column right is camera left. Rows go down.
    elements = -(cols.ravel()-3.5)[:,None]*array['spacingX']*right
    elements += (1.5-rows.ravel())[:,None]*array['spacingY']*up
    steering = np.exp(2j*np.pi/299792458*frequencies[:,None,None]*(elements@directions.T)[None])
    steering = torch.tensor(steering,dtype=torch.complex64,device=device)
    # Known grid-direction plane wave must peak at its originating pixel.
    check_pixel = (H//2-3)*W + W//2+8
    plane = steering[:,:,check_pixel].T
    recovered = torch.einsum('fmp,mf->pf',steering.conj(),plane).abs().square().mean(-1).argmax().item()
    assert recovered == check_pixel, 'Array steering convention self-check failed'
    for start in range(0,N,32):
        h = torch.tensor(csi[start:start+32,ai],device=device)
        beam = torch.einsum('fmp,bmf->bpf',steering.conj(),h)
        p = beam.abs().square().mean(-1)/(32**2)
        power[start:start+32,ai] = p.reshape(-1,H,W).cpu().numpy()
    # Diagnostic only on reserved TRAIN points; strongest path need not be LoS.
    diag_idx = train[::max(1,len(train)//150)]
    expected = positions[diag_idx]-center
    expected /= np.linalg.norm(expected,axis=-1,keepdims=True)
    predicted = directions[power[diag_idx,ai].reshape(len(diag_idx),-1).argmax(-1)]
    err = np.degrees(np.arccos(np.clip((expected*predicted).sum(-1),-1,1)))
    diagnostics.append({'array':ai,'train_samples':len(diag_idx),
                        'strongest_peak_to_tx_angle_quantiles_deg':np.quantile(err,[.1,.5,.9]).tolist(),
                        'meaning':'Diagnostic only; multipath, beamwidth and calibration affect this angle.'})
    directions_all.append(directions); rotations.append(R); centers.append(center)
    print('Measured beamforming complete for array',ai,flush=True)

assert np.isfinite(power).all() and power.min() >= 0 and power.max()>0
# Absolute reference across records, fitted ONLY on training data, per array.
# Retain linear power separately. Normalized dB target is clipped [-40,0] dB.
reference = np.quantile(power[train],.999,axis=(0,2,3)).astype(np.float32)
db = 10*np.log10(np.maximum(power,1e-30)/reference[None,:,None,None])
target = ((np.clip(db,-40,0)+40)/40).astype(np.float32)
np.savez_compressed(WORK/'dc41_targets.npz', linear_power=power, targets=target,
                    reference=reference,positions=positions,split=split,
                    directions=np.array(directions_all), rotations=np.array(rotations),
                    centers=np.array(centers), fov=np.array([FX,FY]),record_id=cache['record_id'])
np.savez_compressed(OUT/'dc41_camera_metadata.npz',reference=reference,
                    positions=positions,split=split,directions=np.array(directions_all),
                    rotations=np.array(rotations),centers=np.array(centers),
                    fov=np.array([FX,FY]),record_id=cache['record_id'])
report = {'status':'measured pilot targets ready','records':N,'shape':list(target.shape),
          'split_counts':{name:int((split==i).sum()) for i,name in [(-1,'guard_excluded'),(0,'train'),(1,'validation'),(2,'test')]},
          'spatial_cell_m':.75,'minimum_cross_split_xy_distance_m':gap,
          'split_seed':20261031,'train_reference_power':reference.tolist(),
          'normalization':'10log10(P/train_99.9_percentile), clipped [-40,0] dB, mapped to [0,1]',
          'target':'64-tone frequency-dependent conventional beamforming, 32 antennas per array, incoherent frequency mean',
          'representation':'64x32 pinhole direction grid, 120deg x90deg; sampled grid exceeds physical angular resolution',
          'storage':'Large regenerable targets on Colab local disk; compact inference metadata on Drive',
          'assignment_reference':'https://dichasus.inue.uni-stuttgart.de/tutorials/tutorial/calibration/',
          'coordinate_convention':'front-view assignments: columns along -camera_right; rows along -camera_up',
          'assumptions':['plane-wave narrow-aperture model per subcarrier','array roll inferred from world vertical and boresight',
                         'only forward hemisphere; planar-array front/back ambiguity remains','no inter-array coherent fusion',
                         'dc41 trajectory pilot only; no full dcxx or complex-CSI recovery claim'],
          'diagnostics':diagnostics}
(REPORTS/'target_definition.json').write_text(json.dumps(report,indent=2))
fig,axs=plt.subplots(1,3,figsize=(13,4))
for i,name,color in ((-1,'guard','lightgray'),(0,'train','C0'),(1,'validation','C1'),(2,'test','C2')):
    axs[0].scatter(positions[split==i,0],positions[split==i,1],s=3,label=name,c=color)
axs[0].set_aspect('equal'); axs[0].legend(); axs[0].set_title('Spatial split in dataset coordinates')
for ai in range(2):
    axs[ai+1].imshow(target[train[0],ai],vmin=0,vmax=1); axs[ai+1].set_title(f'Measured spectrum: array {ai}')
fig.tight_layout(); fig.savefig(REPORTS/'targets_and_split.png',dpi=150);plt.close(fig)
print(json.dumps(report,indent=2))
