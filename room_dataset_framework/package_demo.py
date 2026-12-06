"""Package verified demo outputs and explicitly record the unresolved mesh link."""
from pathlib import Path
import json, zipfile, shutil
from IPython.display import display, Markdown, Image
R=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
for name,out in [('visual_review_bundle.zip','visual_review'),('framework_final_scripts.zip','scripts')]:
    with zipfile.ZipFile(R/name) as z:z.extractall(R/out)
report=(R/'scripts/BASIC_DEMO_REPORT.md').read_text(encoding='utf-8-sig')
(R/'BASIC_DEMO_REPORT.md').write_text(report)
training=json.loads((R/'reports/training_demo_complete.json').read_text())
evaluation=json.loads((R/'reports/visual_eval.json').read_text())
rf=json.loads((R/'reports/rf_basic_verified.json').read_text())
assert training['iterations']==3000 and Path(training['checkpoint']).stat().st_size>1000000
assert rf['passed'] and rf['links']==81
assert len(list((R/'visual_renders').glob('eval_img_*.png')))==13
assert (R/'visual_review/captured_visual_unscaled.blend').is_file()
status={'basic_two_part_demo_complete':True,'captured_mesh_to_rf_verified':False,
 'visual_iterations':3000,'registered_views':131,'evaluation_views':13,
 'visual_metrics':evaluation['results'],'rf_links':81,
 'rf_geometry':'dimension-based empty-room proxy, not captured mesh',
 'remaining':'Clean and metrically align a usable captured mesh, then simulate RF on that geometry.'}
(R/'DEMO_STATUS.json').write_text(json.dumps(status,indent=2))
paths=[R/'BASIC_DEMO_REPORT.md',R/'DEMO_STATUS.json',R/'framework_final_scripts.zip',
       R/'visual_renders/eval_img_0000.png',R/'visual_renders/eval_img_0006.png',
       R/'reports/visual_eval.json',R/'reports/rf_basic_verified.json',
       *sorted((R/'visual_review').glob('capture_review_*.png')),
       *sorted((R/'rf_basic').rglob('*'))]
with zipfile.ZipFile(R/'SHARE_DEMO_PACKAGE.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in paths:
        if p.is_file():z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(R/'SHARE_DEMO_PACKAGE.zip') as z:
    assert z.testzip() is None
    print('Share package verified:',len(z.namelist()),'files;', (R/'SHARE_DEMO_PACKAGE.zip').stat().st_size,'bytes')
print(json.dumps(status,indent=2))
display(Markdown('## Basic demonstration ready\nVisual training/export and proxy-room RF simulation completed. **Captured-mesh-to-RF alignment remains unresolved.**'))
display(Image(filename=str(R/'rf_basic/room_cutaway.png'),width=650))
display(Image(filename=str(R/'rf_basic/dataset/gain_map.png'),width=650))
