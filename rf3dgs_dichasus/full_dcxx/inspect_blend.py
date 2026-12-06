import bpy, json
from pathlib import Path
output=Path(__file__).parent/'blend_inventory.json'
report={'blender_version':bpy.app.version_string,'collections':[], 'objects':[]}
for c in bpy.data.collections:
    report['collections'].append({'name':c.name,'hide_render':c.hide_render,'hide_viewport':c.hide_viewport,
        'objects':[o.name for o in c.objects],'children':[x.name for x in c.children]})
for o in bpy.data.objects:
    report['objects'].append({'name':o.name,'type':o.type,'collections':[c.name for c in o.users_collection],
        'location':list(o.location),'dimensions':list(o.dimensions),'hide_render':o.hide_render})
output.write_text(json.dumps(report,indent=2))
print('INVENTORY',output)
