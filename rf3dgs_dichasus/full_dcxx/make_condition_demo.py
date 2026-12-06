"""Package one completed condition as a clearly scoped demonstrator."""
from pathlib import Path
import json, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
condition=sys.argv[1]
assert condition in json.loads((ROOT/'metadata/split.json').read_text())['conditions']
folder=ROOT/'checkpoints'/condition
progress=json.loads((folder/'progress.json').read_text())
check=json.loads((folder/'inference_check.json').read_text())
assert progress['state']=='complete' and check['status']=='pass'
metrics=json.loads((folder/'metrics.json').read_text())
cfg=json.loads((ROOT/'metadata/split.json').read_text())
index=np.load(ROOT/'metadata/index.npz')
saved=np.load(folder/'test_predictions.npz')
ids=saved['global_id']; chosen=np.linspace(0,len(ids)-1,4,dtype=int)
gids=ids[chosen]; predictions=saved['conditional_gaussians'][chosen].astype(np.float32)
assert np.all(index['split'][gids]==2)
truth=np.empty_like(predictions)
ci=cfg['conditions'].index(condition)
for cov in cfg['coverage']:
    mask=(gids>=cov['start'])&(gids<cov['stop'])
    if not mask.any(): continue
    with np.load(ROOT/'processed'/f"{cov['recording']}.npz") as data:
        raw=data['log_power_db'][gids[mask]-cov['start']].astype(np.float32)
    truth[mask]=(np.clip(raw-np.asarray(cfg['reference_db'][ci])[None,:,None,None],-40,0)+40)/40
dest=ROOT/'condition_demos'/condition; dest.mkdir(parents=True,exist_ok=True)
fig,axes=plt.subplots(4,4,figsize=(14,10),layout='constrained')
for row,gid in enumerate(gids):
    for array in range(2):
        for kind,values in enumerate((truth,predictions)):
            ax=axes[row,array*2+kind]
            im=ax.imshow(values[row,array],vmin=0,vmax=1,cmap='viridis',origin='lower',aspect='auto')
            ax.set_title(f"Array {array+1} | {'Measured' if kind==0 else 'Predicted'}")
            ax.set_xlabel('Azimuth bin'); ax.set_ylabel('Elevation bin')
    pos=index['positions'][gid]
    axes[row,0].set_ylabel(f'TX ({pos[0]:.1f}, {pos[1]:.1f}, {pos[2]:.1f}) m\nElevation bin')
fig.colorbar(im,ax=axes,label='Normalized CBF log-power (0–1)',shrink=.7)
fig.suptitle('DICHASUS dcxx: TX-conditioned RF3DGS adaptation\nFour evenly selected held-out examples; '+condition)
fig.savefig(dest/'measured_vs_predicted.png',dpi=160); plt.close(fig)
test=metrics['metrics']['test']
result={'scope':'Per-condition demonstration in the five-condition experiment',
        'condition':condition,'training':progress,'test_metrics':test,'inference':check,
        'illustrated_global_ids':gids.tolist(),'selection':'Four evenly spaced test entries; not selected by prediction quality',
        'all_dataset_preprocessed':426864}
(dest/'demo_results.json').write_text(json.dumps(result,indent=2))
lines=['# Basic DICHASUS RF3DGS demonstration','',
'Official RF3DGS renderer with a TX-conditioned adaptation for two fixed receiver arrays.',
f'All 21 recordings (426,864 raw records) were preprocessed. This page reports {condition}.',
'Input: transmitter XYZ in metres. Output: two 32×64 normalized directional power maps.',
'Targets use 64 selected CSI tones; this is not full-band complex CSI or unmodified paper reproduction.',
'','## Held-out test results','', '| Model | MSE | MAE | PSNR |','|---|---:|---:|---:|']
for name,m in test.items(): lines.append(f"| {name} | {m['mse_normalized_db']:.6f} | {m['mae_normalized_db']:.6f} | {m['psnr_normalized_db']:.2f} |")
lines += ['',f"Test records: {test['conditional_gaussians']['records']}. Checkpoint reload/inference: {check['status']}.",
'Errors refer to normalized log-power; they are not calibrated dBm errors.',
'','![Measured and predicted](measured_vs_predicted.png)','',
'Single seed, fixed geometry, known-condition evaluation. Further optimisation is deferred.',
'No superiority claim is made; use the baseline results above to interpret performance.']
(dest/'DEMO_REPORT.md').write_text('\n'.join(lines))
print(json.dumps(result,indent=2)); print('BASIC DEMO ARTIFACTS READY:',dest)
