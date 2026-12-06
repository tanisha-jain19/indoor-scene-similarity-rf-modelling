"""Run inside the Nerfstudio environment after camera estimation."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import open3d as o3d
ROOT=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
DATA=ROOT/'processed'
t=json.loads((DATA/'transforms.json').read_text())
centers=np.array([np.array(f['transform_matrix'])[:3,3] for f in t['frames']])
ply=DATA/t.get('ply_file_path','sparse_pc.ply')
points=np.empty((0,3))
colors=None
if ply.exists():
    cloud=o3d.io.read_point_cloud(str(ply))
    points=np.asarray(cloud.points)
    colors=np.asarray(cloud.colors)
    if len(points)>15000:
        idx=np.random.default_rng(42).choice(len(points),15000,replace=False)
        points=points[idx]
        colors=colors[idx] if len(colors) else None
fig=plt.figure(figsize=(11,7))
ax=fig.add_subplot(111,projection='3d')
if len(points): ax.scatter(*points.T,c=colors if colors is not None and len(colors) else 'gray',s=0.4,alpha=.5)
ax.scatter(*centers.T,c=np.arange(len(centers)),cmap='plasma',s=10,label='camera locations (time order)')
ax.set_xlabel('X (unscaled)'); ax.set_ylabel('Y (unscaled)'); ax.set_zlabel('Z (unscaled)')
ax.set_title(f'Camera estimation: {len(centers)} registered views; scale not yet calibrated')
ax.legend(); fig.tight_layout()
fig.savefig(ROOT/'reports/camera_points_preview.png',dpi=150)
print('Registered views:',len(centers))
print('Camera extent (unscaled):',np.ptp(centers,axis=0).tolist())
print('Preview saved to reports/camera_points_preview.png')
