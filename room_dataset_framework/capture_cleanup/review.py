"""Blender import and three review views, without inventing metric scale."""
import bpy, sys, json
from pathlib import Path
from mathutils import Vector
R=Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.ply_import(filepath=str(R/'captured_clean_unscaled.ply'),forward_axis='Y',up_axis='Z')
obj=bpy.context.object;obj.name='Nerfstudio_partial_capture_unscaled'
coords=[v.co for v in obj.data.vertices]
assert coords and len(obj.data.polygons)>0
lo=Vector([min(v[i] for v in coords) for i in range(3)])
hi=Vector([max(v[i] for v in coords) for i in range(3)])
center=(lo+hi)/2;size=max(hi-lo)
bpy.ops.wm.save_as_mainfile(filepath=str(R/'captured_visual_unscaled.blend'))
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='VERTEX'
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
for i,direction in enumerate([(1,-1,.8),(-1,-1,.8),(0,0,1.6)]):
 cam.location=center+Vector(direction)*size*1.4
 cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(R/f'capture_review_{i}.png');bpy.ops.render.render(write_still=True)
report={'vertices':len(obj.data.vertices),'triangles':len(obj.data.polygons),'min':list(lo),'max':list(hi),
        'units':'Nerfstudio normalized coordinates; metric alignment NOT established'}
(R/'mesh_review.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

