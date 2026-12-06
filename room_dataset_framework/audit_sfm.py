"""Inspect completed COLMAP models without requiring the Nerfstudio environment."""
from pathlib import Path
import json, struct
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
models = sorted((ROOT/'sfm/sparse').glob('*/images.bin'))
assert models, 'No saved camera model yet'
summary = []
for image_file in models:
    model = image_file.parent
    registered = struct.unpack('<Q', image_file.read_bytes()[:8])[0]
    points_count = struct.unpack('<Q', (model/'points3D.bin').read_bytes()[:8])[0]
    centers = []
    lines = (model/'images.txt').read_text().splitlines()
    rows = [line for line in lines if not line.startswith('#')]
    for line in rows[::2]:
        fields = line.split()
        if not fields:
            continue
        w,x,y,z = map(float,fields[1:5])
        rotation = np.array([[1-2*y*y-2*z*z,2*x*y-2*w*z,2*x*z+2*w*y],
                             [2*x*y+2*w*z,1-2*x*x-2*z*z,2*y*z-2*w*x],
                             [2*x*z-2*w*y,2*y*z+2*w*x,1-2*x*x-2*y*y]])
        centers.append(-rotation.T @ np.array(list(map(float,fields[5:8]))))
    xyz = []
    errors = []
    for line in (model/'points3D.txt').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        fields = line.split()
        xyz.append(list(map(float,fields[1:4])))
        errors.append(float(fields[7]))
    cameras = np.asarray(centers)
    points = np.asarray(xyz)
    assert len(cameras) == registered, (len(cameras),registered)
    assert len(points) == points_count
    assert np.isfinite(cameras).all() and np.isfinite(points).all()
    record = {'component':model.name,'registered_images':registered,
              'input_images':280,'points':points_count,
              'median_reprojection_error_px':float(np.median(errors)),
              'metric_scale_established':False}
    summary.append(record)
    fig = plt.figure(figsize=(8,6))
    ax = fig.add_subplot(projection='3d')
    sample = points[::max(1,len(points)//15000)]
    ax.scatter(*sample.T,s=0.4,alpha=.35,c='gray',label='Sparse scene points')
    ax.scatter(*cameras.T,s=8,c=np.arange(len(cameras)),cmap='viridis',label='Camera centres')
    ax.set_title(f'Component {model.name}: {registered}/280 camera views\nArbitrary scale; not metres')
    ax.legend()
    fig.savefig(ROOT/'reports'/f'sfm_component_{model.name}.png',dpi=150,bbox_inches='tight')
    plt.close(fig)
summary.sort(key=lambda row:row['registered_images'],reverse=True)
(ROOT/'reports/sfm_verified_audit.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
print('Largest component:',summary[0]['component'])
