# Camera geometry first: independent of Nerfstudio's CUDA extension.
from pathlib import Path
import os, subprocess, shutil, time, json, struct, sqlite3
ROOT=Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
assert (ROOT/'reports/frame_manifest.json').exists()
WORK=Path('/content/room_sfm'); WORK.mkdir(exist_ok=True)
IMG=WORK/'images'; shutil.copytree(ROOT/'input_images',IMG,dirs_exist_ok=True)
SPARSE=WORK/'sparse'; SPARSE.mkdir(exist_ok=True)
checkpoint=ROOT/'sfm_checkpoint'
checkpoint.mkdir(exist_ok=True)
db=WORK/'database.db'
snapshots=sorted(checkpoint.glob('snapshot_*.db'))
restore=snapshots[-1] if snapshots else checkpoint/'database.db'
if not db.exists() and restore.exists():
    shutil.copy2(restore,db)
    print('Restored saved feature/matching database',flush=True)

def save_database():
    if not db.exists(): return
    # SQLite online backup gives a consistent snapshot while COLMAP writes.
    temporary=WORK/'database_backup.db'
    source=sqlite3.connect(str(db))
    target=sqlite3.connect(str(temporary))
    try:
        source.backup(target)
    finally:
        source.close()
        target.close()
    # Unique names avoid relying on overwrite/rename propagation in DriveFS.
    saved=checkpoint/f'snapshot_{int(time.time())}.db'
    shutil.copy2(temporary,saved)
env=os.environ.copy(); env['QT_QPA_PLATFORM']='offscreen'
def stage(cmd,name):
    log=ROOT/'reports'/f'sfm_{name}.log'
    print('START',name,flush=True)
    with log.open('w') as f:
        p=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,env=env)
        prev=''
        last_backup=time.monotonic()
        while p.poll() is None:
            time.sleep(20)
            tail=log.read_text(errors='replace')[-1400:]
            if tail!=prev: print(tail,flush=True); prev=tail
            if name in ('features','matching') and time.monotonic()-last_backup>300:
                save_database()
                print('Feature/matching progress saved to Drive',flush=True)
                last_backup=time.monotonic()
    print(log.read_text(errors='replace')[-1800:],flush=True)
    if p.returncode: raise RuntimeError(f'{name} failed; see {log}')
    if name in ('features','matching'): save_database()
    print('DONE',name,flush=True)
stage(['bash','-lc','apt-get update -qq && apt-get install -y colmap ffmpeg'],'install')
# Check option names against the installed COLMAP CLI before dispatch.
helptext=subprocess.run(['colmap','feature_extractor','-h'],capture_output=True,text=True,env=env)
helptext=helptext.stdout+helptext.stderr
assert 'SiftExtraction.use_gpu' in helptext,helptext[-3000:]
db=WORK/'database.db'
complete_features=False
if db.exists():
    connection=sqlite3.connect(str(db))
    try:
        counts={table:connection.execute('SELECT COUNT(*) FROM '+table).fetchone()[0] for table in ['images','keypoints','descriptors','matches']}
        print('Restored database contents:',counts,flush=True)
        complete_features=all(counts[table]==len(list(IMG.glob('*.jpg'))) for table in ['images','keypoints','descriptors'])
    finally: connection.close()
if complete_features:
    print('All image features already saved; skipping extraction',flush=True)
else:
    stage(['colmap','feature_extractor','--database_path',str(db),'--image_path',str(IMG),'--ImageReader.single_camera','1','--ImageReader.camera_model','OPENCV','--SiftExtraction.use_gpu','0','--SiftExtraction.num_threads','2'],'features')
stage(['colmap','sequential_matcher','--database_path',str(db),'--SiftMatching.use_gpu','0','--SiftMatching.num_threads','2','--SequentialMatching.overlap','15'],'matching')
stage(['colmap','mapper','--database_path',str(db),'--image_path',str(IMG),'--output_path',str(SPARSE),'--Mapper.num_threads','2'],'mapping')
models=sorted(p for p in SPARSE.iterdir() if p.is_dir() and (p/'images.bin').exists())
assert models,'No reconstruction model created; inspect capture overlap and camera translation'
for model in models:
    stage(['colmap','model_converter','--input_path',str(model),'--output_path',str(model),'--output_type','TXT'],'convert_'+model.name)
    stage(['colmap','model_converter','--input_path',str(model),'--output_path',str(model/'points.ply'),'--output_type','PLY'],'ply_'+model.name)
shutil.copytree(WORK,ROOT/'sfm',dirs_exist_ok=True)
counts={m.name:struct.unpack('<Q',(m/'images.bin').read_bytes()[:8])[0] for m in models}
(ROOT/'reports/sfm_components.json').write_text(json.dumps(counts,indent=2))
print('SFM COMPLETE; component image counts:',counts,flush=True)
