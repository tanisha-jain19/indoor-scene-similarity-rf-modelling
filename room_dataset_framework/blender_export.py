"""Run with Blender --background --python blender_export.py -- PROJECT.

Requires a reviewed geometry_alignment.json, never guesses metric scale.
The input mesh and alignment are preserved alongside the editable .blend.
"""
import bpy, bmesh, json, sys
from pathlib import Path
from mathutils import Matrix
from xml.etree.ElementTree import Element, SubElement, ElementTree

R=Path(sys.argv[sys.argv.index('--')+1])
cfg=json.loads((R/'geometry_alignment.json').read_text())
assert cfg['reviewed'] is True and cfg['units']=='metres'
assert cfg['scale_reference_description'].strip()
matrix=Matrix(cfg['mesh_to_metres'])
assert matrix.determinant()>0, 'Alignment must preserve orientation'
RF=R/'rf'; (RF/'meshes').mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1.0
bpy.ops.wm.ply_import(filepath=str(R/'visual_mesh/tsdf_mesh.ply'),forward_axis='Y',up_axis='Z')
obj=bpy.context.object; obj.name='captured_room_mesh'
obj.matrix_world=matrix
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bm=bmesh.new(); bm.from_mesh(obj.data)
if 'crop_min_m' in cfg:
    lo,hi=cfg['crop_min_m'],cfg['crop_max_m']
    outside=[v for v in bm.verts if any(v.co[k]<lo[k] or v.co[k]>hi[k] for k in range(3))]
    bmesh.ops.delete(bm,geom=outside,context='VERTS')
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(obj.data);bm.free()
assert len(obj.data.polygons)>0
material=cfg['approximate_material']
mat=bpy.data.materials.new(material);mat.diffuse_color=(.65,.7,.75,1)
obj.data.materials.clear();obj.data.materials.append(mat)
tri=obj.modifiers.new('Triangulate','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
meshpath=RF/'meshes/captured_room.ply'
bpy.ops.wm.ply_export(filepath=str(meshpath),export_selected_objects=True,forward_axis='Y',up_axis='Z',apply_modifiers=True)
bpy.ops.wm.save_as_mainfile(filepath=str(R/'room_metric.blend'))
scene=Element('scene',version='2.1.0')
bsdf=SubElement(scene,'bsdf',type='itu-radio-material',id=material)
SubElement(bsdf,'string',name='type',value=material)
SubElement(bsdf,'float',name='thickness',value=str(cfg.get('material_thickness_m',.1)))
shape=SubElement(scene,'shape',type='ply',id='mesh-captured_room')
SubElement(shape,'string',name='filename',value='meshes/captured_room.ply')
SubElement(shape,'boolean',name='face_normals',value='true')
SubElement(shape,'ref',id=material,name='bsdf')
ElementTree(scene).write(RF/'scene.xml',encoding='utf-8',xml_declaration=True)
report={'vertices':len(obj.data.vertices),'triangles':len(obj.data.polygons),
        'dimensions_m':list(obj.dimensions),'material':material,
        'material_note':'Approximate uniform class; not measured or automatically identified',
        'alignment':cfg,'blend':'room_metric.blend','scene':'rf/scene.xml'}
(R/'reports/blender_export.json').write_text(json.dumps(report,indent=2))
print('BLENDER EXPORT COMPLETE',json.dumps(report))
