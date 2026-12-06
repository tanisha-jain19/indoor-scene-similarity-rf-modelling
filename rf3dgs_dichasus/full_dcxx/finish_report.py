"""Write a completion report only after all five conditions and inference pass."""
from common import ROOT,atomic_json,digest
import json,subprocess,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime,timezone

split=json.loads((ROOT/'metadata/split.json').read_text());idx=np.load(ROOT/'metadata/index.npz')
assert split['records_audited']==426864
reports={};checks={}
for condition in split['conditions']:
    folder=ROOT/'checkpoints'/condition
    reports[condition]=json.loads((folder/'metrics.json').read_text())
    checks[condition]=json.loads((folder/'inference_check.json').read_text())
    assert checks[condition]['status']=='pass'
    assert reports[condition]['config']['index_sha256']==split['index_sha256']
    assert json.loads((folder/'progress.json').read_text())['state']=='complete'
aggregate={}
for model in ('conditional_gaussians','mean','nearest_position','position_mlp'):
    parts=[r['metrics']['test'][model] for r in reports.values()];n=sum(x['records'] for x in parts)
    mse=sum(x['mse_normalized_db']*x['records'] for x in parts)/n
    aggregate[model]={'test_records':n,'mse_normalized_db':mse,
        'mae_normalized_db':sum(x['mae_normalized_db']*x['records'] for x in parts)/n,
        'psnr_normalized_db':float(-10*np.log10(max(mse,1e-12)))}
summary={'state':'complete','completed_utc':datetime.now(timezone.utc).isoformat(),'recordings_audited':21,
         'raw_records_audited':426864,'finite_records':split['records_finite'],'conditions':split['conditions'],
         'split_counts':split['split_counts'],'aggregate_test':aggregate,'per_condition':reports,'inference_checks':checks,
         'scope':'Full measured dcxx recording coverage with TX-conditioned RF3DGS research adaptation; not unmodified paper reproduction'}
fig,axs=plt.subplots(1,3,figsize=(15,6))
for ax,scene in zip(axs,['empty','north_west_blocker','south_west_blocker']):
    xyz=np.load(ROOT/'metadata'/f'geometry_{scene}.npz')['xyz'];ax.scatter(xyz[:,0],xyz[:,1],s=.5,c='gray',alpha=.3)
    scene_ids=[i for i,c in enumerate(split['conditions']) if c.rsplit('_',1)[0]==scene]
    for s,label,color in [(-1,'guard','silver'),(0,'train','C0'),(1,'validation','C1'),(2,'test','C2')]:
        ids=np.flatnonzero((idx['split']==s)&np.isin(idx['condition'],scene_ids))[::10];p=idx['positions'][ids]
        ax.scatter(p[:,0],p[:,1],s=1,c=color,label=label,alpha=.5)
    ax.set(title=scene,xlabel='Dataset X (m)',ylabel='Dataset Y (m)');ax.set_aspect('equal')
axs[0].legend(markerscale=5);fig.tight_layout();fig.savefig(ROOT/'reports/geometry_and_split.png',dpi=160);plt.close(fig)
fig,axs=plt.subplots(len(split['conditions']),4,figsize=(12,3*len(split['conditions'])))
for row,condition in enumerate(split['conditions']):
    saved=np.load(ROOT/'checkpoints'/condition/'test_predictions.npz');j=len(saved['global_id'])//2;gid=int(saved['global_id'][j])
    cov=next(c for c in split['coverage'] if c['start']<=gid<c['stop'])
    raw=np.load(ROOT/'processed'/f'{cov["recording"]}.npz')['log_power_db'][gid-cov['start']].astype(np.float32)
    ci=split['conditions'].index(condition);truth=(np.clip(raw-np.array(split['reference_db'][ci])[:,None,None],-40,0)+40)/40
    for a in range(2):
        axs[row,2*a].imshow(truth[a],vmin=0,vmax=1);axs[row,2*a].set_title(f'{condition}\nMeasured array {a}')
        axs[row,2*a+1].imshow(saved['conditional_gaussians'][j,a],vmin=0,vmax=1);axs[row,2*a+1].set_title(f'Prediction array {a}')
fig.tight_layout();fig.savefig(ROOT/'reports/heldout_comparison.png',dpi=150);plt.close(fig)
lines=['# Full DICHASUS dcxx experiment',summary['scope'],'',f"Completed UTC: {summary['completed_utc']}",'',
       'Audited all 21 raw recordings (426,864 records). Invalid records, if any, and spatial guard exclusions are recorded explicitly.',
       'Measured 64-tone CBF log-power targets; five separate scene/gain-condition models. Full-band complex CSI is not reconstructed.',
       'Original Blender model supplies frozen Gaussian centers, scales and rotations; learned TX-dependent radiance and static opacity. No RGB pretraining.','',
       '| Model | Test MSE | Test PSNR |','|---|---:|---:|']
for name,m in aggregate.items():lines.append(f"| {name} | {m['mse_normalized_db']:.8f} | {m['psnr_normalized_db']:.3f} |")
lines+=['','## Validation and limits','All five models passed independent checkpoint inference checks. Full training-record traversal is recorded in per-condition progress logs.',
        'Model selection uses validation only; dc41 pilot spatial cells are train-only, with a 0.25 m cross-split guard.',
        'Single seed and known scene/gain configurations. Calibration is best effort; no inter-array coherent fusion, calibrated dBm, or unseen-environment generalization claim.',
        'Raw files were checksum-verified on Colab temporary disk. Processed data, calibration, geometry, code, split, checkpoints and predictions persist on Drive.',
        'A stronger baseline is a valid experimental result; consult the numeric comparison before claiming any improvement.','',
        'Sources: https://github.com/SunLab-UGA/RF-3DGS (332ca7e16525ffc3ac95667b328a64c6bed090e7); https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/; DOI 10.18419/DARUS-3831']
(ROOT/'FULL_RUN_REPORT.md').write_text('\n'.join(lines)+'\n')
(ROOT/'reports/pip_freeze.txt').write_text(subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True))
(ROOT/'reports/official_source_patch.diff').write_text(subprocess.check_output(['git','-C','/content/RF-3DGS','diff'],text=True))
artifacts={str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':digest(p)} for folder in ('code','metadata','checkpoints') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)}
atomic_json(ROOT/'reports/artifact_manifest.json',artifacts)
atomic_json(ROOT/'reports/full_results.json',summary)
print('FULL RUN COMPLETE',json.dumps(aggregate,indent=2),flush=True)
