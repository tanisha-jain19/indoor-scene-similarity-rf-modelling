"""Explicit dimension-based fallback demo, not video-reconstructed geometry.
Blender --background --python build_basic_room.py -- OUTPUT_DIRECTORY
"""
import bpy, json, sys, math
from pathlib import Path
from mathutils import Vector
from xml.etree.ElementTree import Element, SubElement, ElementTree
R=Path(sys.argv[sys.argv.index('--')+1]);R.mkdir(parents=True,exist_ok=True)
(R/'meshes').mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
L=W=3.9116;H=3.048
# Six planar boundaries. Corners and RF coordinates are in metres, Z-up.
surfaces={
 'floor':[(0,0,0),(L,0,0),(L,W,0),(0,W,0)],
 'ceiling':[(0,0,H),(0,W,H),(L,W,H),(L,0,H)],
 'wall_y0':[(0,0,0),(0,0,H),(L,0,H),(L,0,0)],
 'wall_xL':[(L,0,0),(L,0,H),(L,W,H),(L,W,0)],
 'wall_yW':[(L,W,0),(L,W,H),(0,W,H),(0,W,0)],
 'wall_x0':[(0,W,0),(0,W,H),(0,0,H),(0,0,0)]}
xml=Element('scene',version='2.1.0')
matxml=SubElement(xml,'bsdf',type='itu-radio-material',id='concrete')
SubElement(matxml,'string',name='type',value='concrete')
SubElement(matxml,'float',name='thickness',value='0.1')
mat=bpy.data.materials.new('Approximate_concrete');mat.diffuse_color=(.65,.72,.8,1)
for name,vertices in surfaces.items():
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],[(0,1,2),(0,2,3)]);mesh.update()
 obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);obj.data.materials.append(mat)
 # Tiny ASCII PLY exports exactly the Blender mesh coordinates (no axis conversion).
 text='ply\nformat ascii 1.0\nelement vertex 4\nproperty float x\nproperty float y\nproperty float z\nelement face 2\nproperty list uchar int vertex_indices\nend_header\n'
 text+=''.join(' '.join(map(str,v.co))+'\n' for v in mesh.vertices)
 text+='3 0 1 2\n3 0 2 3\n';(R/'meshes'/f'{name}.ply').write_text(text)
 sh=SubElement(xml,'shape',type='ply',id='mesh-'+name)
 SubElement(sh,'string',name='filename',value=f'meshes/{name}.ply')
 SubElement(sh,'boolean',name='face_normals',value='true');SubElement(sh,'ref',id='concrete',name='bsdf')
ElementTree(xml).write(R/'scene.xml',encoding='utf-8',xml_declaration=True)
tx=[.6,.6,1.5]
rx=[[.35+i*.4,.35+j*.4,1.2] for i in range(9) for j in range(9)]
assert all(0<p[0]<L and 0<p[1]<W and 0<p[2]<H for p in [tx,*rx])
settings={'units':'metres','geometry_reviewed':False,'frequency_hz':3.5e9,'tx_position':tx,'rx_positions':rx,
 'geometry_source':'Dimension-based empty-room proxy created in Blender, NOT reconstructed from video',
 'room_dimensions_m':[L,W,H],'material_assumption':'All six surfaces use approximate ITU concrete; not measured',
 'limitations':['No furniture, door or window openings','Not a calibrated prediction of this real room','Visual reconstruction is a separate partial capture']}
(R/'queries.json').write_text(json.dumps(settings,indent=2))
# Save the complete physical scene. Preview is separately shown as a cutaway.
bpy.ops.wm.save_as_mainfile(filepath=str(R/'basic_room.blend'))
for name in ['ceiling','wall_y0','wall_xL']:bpy.data.objects[name].hide_render=True
def marker(name,pos,r,color):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=r,location=pos)
 ob=bpy.context.object;ob.name=name;m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);ob.data.materials.append(m)
marker('TX',tx,.09,(1,.1,.1))
for i,p in enumerate(rx):marker(f'RX_{i}',p,.025,(.1,.3,1))
bpy.ops.object.camera_add(location=(8,-7,7));cam=bpy.context.object
cam.rotation_euler=(Vector((L/2,W/2,1.2))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.render.filepath=str(R/'room_cutaway.png');bpy.ops.render.render(write_still=True)
print('BASIC ROOM BUILT:6 surfaces,81 receivers; visual review pending')
