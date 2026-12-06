"""Extract all three scene variants from the official .blend in dataset coordinates.
Run via Blender --background --disable-autoexec ... --python this_script.
"""
import bpy, json, hashlib
from pathlib import Path
import numpy as np

HERE=Path(__file__).parent
spec=json.loads((HERE/'spec.json').read_text())
dg=bpy.context.evaluated_depsgraph_get()

def triangles(collection):
    result=[];names=[]
    for obj in bpy.data.collections[collection].all_objects:
        if obj.type!='MESH':continue
        evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh();mesh.calc_loop_triangles()
        verts=np.array([tuple(evaluated.matrix_world@v.co) for v in mesh.vertices])
        tri=verts[np.array([tuple(t.vertices) for t in mesh.loop_triangles],int)]
        result.extend(tri);names.append(obj.name);evaluated.to_mesh_clear()
    return np.asarray(result),names

def sample(tri,count,seed):
    area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
    tri=tri[area>1e-12];area=area[area>1e-12]
    rng=np.random.default_rng(seed);picked=tri[rng.choice(len(tri),count,p=area/area.sum())]
    uv=rng.random((count,2));uv[uv.sum(1)>1]=1-uv[uv.sum(1)>1]
    xyz=picked[:,0]+uv[:,:1]*(picked[:,1]-picked[:,0])+uv[:,1:]*(picked[:,2]-picked[:,0])
    return xyz.astype(np.float32)

alignment=[]
for objname,a in zip(['antenna-array-north-patches','antenna-array-south-patches'],spec['antennas']):
    obj=bpy.data.objects[objname]
    pts=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices])
    center=(pts.min(0)+pts.max(0))/2
    error=float(np.linalg.norm(center-np.array(a['location'])))
    assert error<.10,(objname,center,error)
    alignment.append({'object':objname,'bounding_box_center':center.tolist(),'spec_center':a['location'],'error_m':error})
base,names=triangles('Environment')
basepoints=sample(base,6000,42)
geometry_report={'source':'https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/3dmodel/inue-all.blend',
    'blend_sha256':hashlib.sha256((HERE/'inue-all.blend').read_bytes()).hexdigest(),
    'blender_version':bpy.app.version_string,'coordinate_transform':'identity: evaluated matrix_world; original dataset frame',
    'array_alignment':alignment,'excluded_collection':'Antenna-Arrays','variants':{},
    'initialization':'Surface samples; frozen Gaussian geometry; no RGB pretraining or physically calibrated material model'}
for scene,collection in [('empty',None),('north_west_blocker','North-West-Blocker-Wall'),('south_west_blocker','South-West-Blocker-Wall')]:
    tri=base;points=basepoints;objects=list(names)
    if collection:
        blocker,blocker_names=triangles(collection);tri=np.concatenate([base,blocker])
        points=np.concatenate([basepoints,sample(blocker,512,43)])
        objects+=blocker_names
    path=HERE/f'geometry_{scene}.npz'
    np.savez_compressed(path,xyz=points,triangles=tri.astype(np.float32))
    geometry_report['variants'][scene]={'objects':objects,'gaussians':len(points),'triangles':len(tri),
        'min':points.min(0).tolist(),'max':points.max(0).tolist(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(HERE/'geometry_report.json').write_text(json.dumps(geometry_report,indent=2))
print(json.dumps(geometry_report,indent=2))
