"""Self-contained recovery notebook, including verified public geometry/calibration."""
from pathlib import Path
import json,base64,gzip,hashlib,ast
HERE=Path(__file__).parent
sources={}
for name in ['verify_completion.py','EXPERIMENT_GUIDE.md']:
    sources[name]=(HERE/name).read_bytes()
for name in ['common.py','preprocess.py','make_split.py','train_full.py','predict_full.py','test_full_integration.py','finish_report.py','continue_pipeline.py','run_stage.py','export_geometry.py']:
    sources['code/'+name]=(HERE/name).read_bytes()
for name in ['conditional_radiance.py','setup_gpu.py']:
    sources['code/'+name]=(HERE.parent/name).read_bytes()
for name in ['manifest.json','spec.json','calibrations.json','geometry_empty.npz','geometry_north_west_blocker.npz','geometry_south_west_blocker.npz','geometry_report.json','inue-all.blend']:
    sources['metadata/'+name]=(HERE/name).read_bytes()
packed={name:base64.b64encode(gzip.compress(value)).decode() for name,value in sources.items()}
hashes={name:hashlib.sha256(value).hexdigest() for name,value in sources.items()}
cells=[]
def md(text):cells.append({'cell_type':'markdown','metadata':{},'source':text.splitlines(True)})
def code(text):
    ast.parse(text)
    cells.append({'cell_type':'code','metadata':{},'source':text.splitlines(True),'execution_count':None,'outputs':[]})
md('''# Full measured DICHASUS dcxx — TX-conditioned RF3DGS adaptation

**Scope:** 21 recordings, 426,864 expected raw measurements, 224.1 GB public raw downloads.
This is a research adaptation of the official RF3DGS renderer, not the unmodified paper reproduction.
It predicts measured 64-tone conventional-beamforming log-power images at the two fixed arrays.
It does not reconstruct the full complex CSI tensor. Scene/gain variants use five separate models.

This notebook is a reproducible runner, **not evidence that the experiment is already complete**.
Completion requires `reports/full_results.json` and five passing independent inference checks.

Use the Drive belonging to `jain.tanisha1905@gmail.com`. Completed target files/checkpoints are reused.
Raw files are checksum-verified one at a time on Colab temporary disk, then removed after processed targets are verified on Drive.
The 64-tone/float16-log-power target representation and its measured quantization errors are recorded in metadata/reports.
If Colab expires, incomplete temporary downloads may need restarting; completed Drive artifacts persist.
''')
code("from google.colab import drive\ndrive.mount('/content/drive')\n")
code("""from pathlib import Path
import json,subprocess,sys,base64,gzip,hashlib,shutil
ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX')
assert ROOT.parent.is_dir()
for name in ('code','metadata','reports','processed','checkpoints'): (ROOT/name).mkdir(parents=True,exist_ok=True)
# Refuse to duplicate a running experiment from another notebook tab.
for process in Path('/proc').iterdir():
    if not process.name.isdigit():continue
    try:command=(process/'cmdline').read_bytes()
    except OSError:continue
    assert str(ROOT/'code').encode() not in command, 'An existing project worker is active; inspect its notebook before launching another.'
print('Drive free GiB',round(shutil.disk_usage(ROOT).free/2**30,2))
""")
code('assets='+repr(packed)+'\nexpected_sha256='+repr(hashes)+'''\nfor name,encoded in assets.items():
    data=gzip.decompress(base64.b64decode(encoded))
    assert hashlib.sha256(data).hexdigest()==expected_sha256[name]
    (ROOT/name).write_bytes(data)
print('Pinned code, full inventory, per-file calibration, and official geometry restored.')
''')
code('''def run_stage(name,script,*args):
    with (ROOT/'reports'/f'{name}.log').open('a') as log:
        p=subprocess.Popen([sys.executable,'-u',str(ROOT/'code/run_stage.py'),name,str(ROOT/'code'/script),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in p.stdout:
            print(line,end='');log.write(line);log.flush()
        assert p.wait()==0, f'{name} failed; inspect its log before continuing'
''')
md('## 1. Build the pinned official CUDA renderer\nSelect a T4 GPU runtime. Only the documented `<cstdint>` compatibility patch is applied to official source.')
code("run_stage('renderer_build','setup_gpu.py')\n")
md('## 2. Scan and process every recording\nAll 21 files are included. Already-completed artifacts are checksum verified and reused.')
code("run_stage('preprocessing','preprocess.py')\n")
md('## 3. Verify actual CUDA optimization and freeze the spatial split\nThe integration probe uses already-observed dc41 points. Global spatial cells and a 0.25 m guard separate train/validation/test; dc41 pilot cells are train-only.')
code("run_stage('full_integration','test_full_integration.py')\nrun_stage('freeze_spatial_split','make_split.py')\n")
md('## 4. Train, evaluate and verify each known condition\nTwo complete epochs over every accepted training record, both arrays per step. Mean, nearest-position and position-only MLP baselines use the same split. Test data is evaluated after model selection.')
code("""split=json.loads((ROOT/'metadata/split.json').read_text())
for condition in split['conditions']:
    progress=ROOT/'checkpoints'/condition/'progress.json'
    if not progress.exists() or json.loads(progress.read_text()).get('state')!='complete':
        run_stage('train_'+condition,'train_full.py','--condition',condition,'--epochs','2')
    run_stage('verify_'+condition,'predict_full.py','--condition',condition,'--verify')
run_stage('report','finish_report.py')
run_stage('completion_verification','../verify_completion.py')
""")
md('## 5. Inspect actual results\nLower errors for a baseline are reported honestly. This experiment does not establish superiority over the baselines, unseen-scene generalization, calibrated dBm, or material-property recovery.')
code("""from IPython.display import display,Markdown,Image
display(Markdown((ROOT/'FULL_RUN_REPORT.md').read_text()))
display(Image(filename=str(ROOT/'reports/heldout_comparison.png')))
display(Image(filename=str(ROOT/'reports/geometry_and_split.png')))
""")
md('''## Inference
After training, use `code/predict_full.py --condition empty_66dB --tx X Y Z`.
The two receiver arrays remain at their original locations. Use only a trained condition and a suitable in-domain TX coordinate.

Sources: [official RF3DGS](https://github.com/SunLab-UGA/RF-3DGS), pinned `332ca7e16525ffc3ac95667b328a64c6bed090e7`; [DICHASUS dcxx](https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/), DOI `10.18419/DARUS-3831`.
''')
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'colab':{'name':'RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb'},'kernelspec':{'display_name':'Python 3','name':'python3'},'accelerator':'GPU'},'cells':cells}
path=HERE/'RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb';path.write_text(json.dumps(nb,indent=1),encoding='utf-8')
(HERE/'source_manifest.json').write_text(json.dumps(hashes,indent=2))
print('Built',path,'cells',len(cells),'bytes',path.stat().st_size)
