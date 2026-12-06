from pathlib import Path
import json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def clean_room_mesh(source, out):
    """Conservative first pass on the project's VCGLIB TSDF export, in its original units."""
    out.mkdir(exist_ok=True, parents=True)
    with source.open('rb') as stream:
        header = []
        while True:
            line = stream.readline().decode('ascii').strip()
            if not line:
                raise ValueError('Incomplete PLY header')
            if line == 'end_header':
                break
            header.append(line)
        count = lambda label: int(next(s for s in header if s.startswith('element '+label+' ')).split()[-1])
        assert 'format binary_little_endian 1.0' in header
        vertices = np.fromfile(stream, dtype=[('xyz','<f8',(3,)),('rgba','u1',(4,)),('quality','<f8')], count=count('vertex'))
        records = np.fromfile(stream, dtype=[('count','u1'),('idx','<i4',(3,))], count=count('face'))
    assert len(records)==count('face') and np.all(records['count']==3)
    xyz = vertices['xyz']
    faces = records['idx'].copy()
    assert np.isfinite(xyz).all() and faces.min()>=0 and faces.max()<len(xyz)
    triangles = xyz[faces]
    normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    lengths = np.linalg.norm(normals,axis=1)
    normals /= np.maximum(lengths[:,None],1e-14)
    centers = triangles.mean(axis=1)
    _, near = cKDTree(centers).query(centers,k=24,workers=2)
    # Keep locally coherent surfaces and remove triangles at the clipping boundary.
    coherence = np.zeros(len(faces))
    for i in range(near.shape[1]):
        coherence += np.abs(np.einsum('ij,ij->i',normals,normals[near[:,i]]))
    edge_margin = (xyz.max(axis=0)-xyz.min(axis=0))*.01
    interior = ((xyz>xyz.min(axis=0)+edge_margin)&(xyz<xyz.max(axis=0)-edge_margin)).all(axis=1)
    faces = faces[(lengths>1e-12)&(coherence/24>.90)&interior[faces].all(axis=1)]
    a,b,c = faces.T
    graph = coo_matrix((np.ones(2*len(a),dtype=bool),(np.r_[a,b],np.r_[b,c])),shape=(len(xyz),len(xyz)))
    _, labels = connected_components(graph,directed=False)
    sizes = np.bincount(labels[a])
    faces = faces[sizes[labels[a]]>=150]
    used, mapped = np.unique(faces,return_inverse=True)
    mapped = mapped.reshape(-1,3)
    with (out/'captured_clean_unscaled.ply').open('wb') as stream:
        stream.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty double x\nproperty double y\nproperty double z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nelement face %d\nproperty list uchar int vertex_indices\nend_header\n'%(len(used),len(mapped))).encode())
        v=np.empty(len(used),dtype=[('xyz','<f8',(3,)),('rgb','u1',(3,))])
        v['xyz']=xyz[used]; v['rgb']=vertices['rgba'][used,:3]; v.tofile(stream)
        f=np.empty(len(mapped),dtype=records.dtype); f['count']=3; f['idx']=mapped; f.tofile(stream)
    result = dict(input_faces=len(records), retained_faces=len(faces), retained_components=int((sizes>=150).sum()), largest_component_faces=int(sizes.max()), metric_scale_verified=False)
    (out/'cleanup.json').write_text(json.dumps(result,indent=2))
    print(result)

if __name__=='__main__':
    import sys
    clean_room_mesh(Path(sys.argv[1]),Path(sys.argv[2]))
