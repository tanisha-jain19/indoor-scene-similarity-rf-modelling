"""Generate a small RF dataset from a reviewed metric scene and explicit positions.

Requires rf/scene.xml and rf/queries.json; no automatic geometry substitution.
Run in a separate Sionna RT environment after the Blender geometry review.
"""
from pathlib import Path
import os, json, hashlib, csv
import numpy as np
from sionna.rt import load_scene, PlanarArray, Transmitter, Receiver, PathSolver

ROOT=Path(os.environ.get('ROOM_PROJECT','/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK'))
RF=ROOT/os.environ.get('ROOM_RF_SUBDIR','rf')
settings=json.loads((RF/'queries.json').read_text())
assert settings['units']=='metres' and settings['geometry_reviewed'] is True
frequency=float(settings.get('frequency_hz',3.5e9))
tx=np.asarray(settings['tx_position'],dtype=float)
queries=np.asarray(settings['rx_positions'],dtype=float)
assert tx.shape==(3,) and queries.ndim==2 and queries.shape[1]==3
assert np.isfinite(tx).all() and np.isfinite(queries).all()
assert np.all(np.linalg.norm(queries-tx,axis=1)>.1)
OUT=RF/'dataset'; OUT.mkdir(parents=True,exist_ok=True)
solver=PathSolver()

def make_scene(path):
    scene=load_scene(path,merge_shapes=False)
    scene.frequency=frequency
    scene.tx_array=PlanarArray(num_rows=1,num_cols=1,pattern='iso',polarization='V')
    scene.rx_array=PlanarArray(num_rows=1,num_cols=1,pattern='iso',polarization='V')
    scene.add(Transmitter(name='tx',position=[0,0,1.2]))
    scene.add(Receiver(name='rx',position=[2,0,1.2]))
    return scene

def solve(scene,depth,seed):
    paths=solver(scene=scene,max_depth=depth,samples_per_src=100000,
                 max_num_paths_per_src=100000,synthetic_array=True,los=True,
                 specular_reflection=depth>0,diffuse_reflection=False,
                 refraction=False,diffraction=False,seed=seed)
    a,tau=paths.cir(normalize_delays=False,out_type='numpy')
    if isinstance(a,(tuple,list)): a=np.asarray(a[0])+1j*np.asarray(a[1])
    a=np.asarray(a).reshape(-1);tau=np.asarray(tau).reshape(-1)
    assert a.shape==tau.shape
    assert np.isfinite(a).all() and np.isfinite(tau).all()
    valid=(tau>=0)&(np.abs(a)>0)
    return a[valid],tau[valid]

# Basic physical reference before simulating the private scene.
empty=make_scene(None)
a,tau=solve(empty,0,42)
expected=20*np.log10((299792458/frequency)/(4*np.pi*2))
actual=10*np.log10(np.sum(np.abs(a)**2))
assert len(a)==1 and abs(actual-expected)<.1
assert abs(tau[0]-2/299792458)<1e-10
(OUT/'free_space_check.json').write_text(json.dumps({'passed':True,'expected_gain_db':float(expected),'actual_gain_db':float(actual)},indent=2))

scene=make_scene(str(RF/'scene.xml'))
scene.get('tx').position=tx.tolist()
assets={str(p.relative_to(RF)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [RF/'scene.xml',RF/'queries.json',*sorted((RF/'meshes').glob('*.ply'))]}
manifest={'assets':assets,'frequency_hz':frequency,'labels':'simulated',
          'geometry_source':settings.get('geometry_source','See reviewed alignment record'),
          'limitations':settings.get('limitations',[]),
          'gain_definition':'10log10(sum(abs(path coefficient)^2)), noncoherent, dB, not dBm',
          'effects':['LOS','specular reflections, depth 3'],'query_count':len(queries)}
manifest_path=OUT/'manifest.json'
if manifest_path.exists():
    assert json.loads(manifest_path.read_text())==manifest,'Changed inputs: use a separate output folder'
else: manifest_path.write_text(json.dumps(manifest,indent=2))
rows=[]
for i,rx in enumerate(queries):
    path=OUT/f'link_{i:04d}.npz'
    if not path.exists():
        scene.get('rx').position=rx.tolist()
        a,tau=solve(scene,3,42+i)
        temp=path.with_suffix('.tmp.npz')
        np.savez_compressed(temp,tx=tx,rx=rx,a=a,tau_s=tau)
        temp.replace(path)
    with np.load(path) as saved:
        assert np.allclose(saved['tx'],tx) and np.allclose(saved['rx'],rx)
        a,tau=saved['a'],saved['tau_s']
    power=np.abs(a)**2
    gain=float(10*np.log10(power.sum())) if len(power) and power.sum()>0 else None
    rows.append({'index':i,'rx_x_m':rx[0],'rx_y_m':rx[1],'rx_z_m':rx[2],
                 'path_count':len(a),'gain_db':gain,'has_path':gain is not None})
    if i%10==0:print('RF links:',i+1,'/',len(queries),flush=True)
with (OUT/'summary.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
valid=[row for row in rows if row['has_path']]
assert valid,'No paths found: inspect geometry/positions/materials'
fig,ax=plt.subplots(figsize=(6,5))
plot=ax.scatter([r['rx_x_m'] for r in valid],[r['rx_y_m'] for r in valid],c=[r['gain_db'] for r in valid],s=65,cmap='viridis')
ax.scatter(tx[0],tx[1],marker='*',s=150,c='red',label='TX')
ax.set(xlabel='X (m)',ylabel='Y (m)',title='Simulated noncoherent path gain (dB)',aspect='equal')
ax.legend();fig.colorbar(plot,ax=ax,label='Gain (dB)')
fig.savefig(OUT/'gain_map.png',dpi=160,bbox_inches='tight')
print('RF DATASET COMPLETE',len(rows),'links;',len(valid),'with paths',flush=True)
