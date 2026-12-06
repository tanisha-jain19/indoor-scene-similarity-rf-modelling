"""Geometry-only initialization from the matching NVlabs simplified hallway.
This uses no simulated RF labels and is not visual RGB pretraining.
"""
from pathlib import Path
import csv
import json
import subprocess
import numpy as np
from plyfile import PlyData
import matplotlib.pyplot as plt

ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
REPO=Path('/content/diff-rt-calibration')
COMMIT='cc70d813a5ac8cd976c0b43ca811712dd5a1629a'
if not REPO.exists():
    subprocess.run(['git','clone','https://github.com/NVlabs/diff-rt-calibration.git',str(REPO)],check=True)
subprocess.run(['git','-C',str(REPO),'checkout','--detach',COMMIT],check=True)
rows=list(csv.DictReader((REPO/'data/coordinates.csv').open()))
poi={r['Name']:np.array([float(r[k]) for k in ('West','South','Height')])
     for r in rows if r['South']!='noLoS'}
origin=poi['AU']; d=poi['NWU']-origin
yaw=np.pi/2-np.arctan2(d[1],d[0])
c,s=np.cos(yaw),np.sin(yaw)
rot=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
assert np.allclose(rot.T@rot,np.eye(3))
triangles=[]
for name in ('floor','ceiling','walls'):
    mesh=PlyData.read(str(REPO/f'scenes/inue_simple/meshes/{name}.ply'))
    v=np.stack([mesh['vertex'][k] for k in ('x','y','z')],axis=1)
    for face in mesh['face']['vertex_indices']:
        for j in range(1,len(face)-1):
            triangles.append(v[[face[0],face[j],face[j+1]]])
tri=np.asarray(triangles)
area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
rng=np.random.default_rng(42)
selected=tri[rng.choice(len(tri),6000,p=area/area.sum())]
uv=rng.random((6000,2)); uv[uv.sum(1)>1]=1-uv[uv.sum(1)>1]
xyz=selected[:,0]+uv[:,0,None]*(selected[:,1]-selected[:,0])+uv[:,1,None]*(selected[:,2]-selected[:,0])
# Invert NVlabs raw->mesh transform exactly, keeping measured positions untouched.
xyz=xyz@rot+origin
assert np.allclose((xyz-origin)@rot.T, selected[:,0]+uv[:,0,None]*(selected[:,1]-selected[:,0])+uv[:,1,None]*(selected[:,2]-selected[:,0]))
np.savez(ROOT/'processed/scene_init.npz',xyz=xyz.astype(np.float32),origin=origin,raw_to_mesh_rotation=rot)
data=np.load(ROOT/'processed/dc41_camera_metadata.npz')
report={'source':'NVlabs/diff-rt-calibration','commit':COMMIT,'points':len(xyz),
        'raw_coordinate_min':xyz.min(0).tolist(),'raw_coordinate_max':xyz.max(0).tolist(),
        'mesh_to_raw':'row_vector @ raw_to_mesh_rotation + origin',
        'origin':origin.tolist(),'raw_to_mesh_rotation':rot.tolist(),
        'scope':'Simplified matching hallway mesh surface samples; no RGB training or synthetic RF labels'}
(ROOT/'reports/geometry_initialization.json').write_text(json.dumps(report,indent=2))
fig,ax=plt.subplots(figsize=(7,8))
ax.scatter(xyz[:,0],xyz[:,1],s=.4,alpha=.4,label='simplified scene')
ax.plot(data['positions'][:,0],data['positions'][:,1],c='C1',lw=1,label='measured TX trajectory')
ax.scatter(data['centers'][:,0],data['centers'][:,1],marker='^',s=80,c='red',label='fixed RX arrays')
ax.set_aspect('equal');ax.legend();ax.set_xlabel('Dataset X (m)');ax.set_ylabel('Dataset Y (m)')
fig.tight_layout();fig.savefig(ROOT/'reports/geometry_alignment.png',dpi=150);plt.close(fig)
print(json.dumps(report,indent=2))
