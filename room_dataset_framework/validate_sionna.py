"""Small physical smoke check independent of the private room geometry."""
from pathlib import Path
import json, numpy as np
from importlib.metadata import version
from sionna.rt import load_scene, PlanarArray, Transmitter, Receiver, PathSolver
import mitsuba as mi
R=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
scene=load_scene()
scene.frequency=3.5e9
scene.tx_array=PlanarArray(num_rows=1,num_cols=1,pattern='iso',polarization='V')
scene.rx_array=PlanarArray(num_rows=1,num_cols=1,pattern='iso',polarization='V')
scene.add(Transmitter(name='tx',position=[0,0,1.2]))
scene.add(Receiver(name='rx',position=[2,0,1.2]))
paths=PathSolver()(scene=scene,max_depth=0,los=True,synthetic_array=True,seed=42)
a,tau=paths.cir(normalize_delays=False,out_type='numpy')
if isinstance(a,(tuple,list)): a=np.asarray(a[0])+1j*np.asarray(a[1])
a=np.asarray(a).reshape(-1); tau=np.asarray(tau).reshape(-1)
valid=(tau>=0)&(np.abs(a)>0); a=a[valid];tau=tau[valid]
expected=20*np.log10((299792458/3.5e9)/(4*np.pi*2))
actual=float(10*np.log10(np.sum(np.abs(a)**2)))
assert len(a)==1 and abs(actual-expected)<.1
assert abs(tau[0]-2/299792458)<1e-10
result={'passed':True,'sionna_rt':version('sionna-rt'),'mitsuba_variant':mi.variant(),
        'distance_m':2,'frequency_hz':3.5e9,'expected_gain_db':float(expected),
        'actual_gain_db':actual,'delay_s':float(tau[0]),'scope':'Free-space software check only, not room validation'}
(R/'reports/sionna_free_space_check.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
