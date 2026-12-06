"""Create a clean, self-contained Colab notebook from versioned stage scripts."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
cells=[]
def markdown(text):cells.append({'cell_type':'markdown','metadata':{},'source':text.splitlines(True)})
def code(text):cells.append({'cell_type':'code','metadata':{},'source':text.splitlines(True),'execution_count':None,'outputs':[]})
markdown('''# Measured DICHASUS dc41: TX-conditioned RF-3DGS pilot

This notebook adapts the official RF-3DGS CUDA renderer to moving transmitter positions and two fixed receiver arrays. It is **not** an unmodified reproduction of the paper. It predicts calibrated, conventional-beamforming log-power images from real dc41 measurements, not complex CSI.

Select a **T4 GPU runtime**, then run cells in order. Files are saved under `MyDrive/RF3DGS_DICHASUS`. The public dc41 download is about 1.72 GB. First compilation can take several minutes. Google may ask you to authorize Drive access. Reconnect and rerun after a runtime reset; saved training checkpoints resume without clearing learned features.

The pilot uses one short trajectory, a simplified matching hallway mesh, and a spatially separated train/validation/test split. It does not establish full-dcxx, new-receiver, or new-building generalization. Large regenerable target arrays use `/content/RF3DGS_DICHASUS_runtime` to conserve Drive quota; rerun target generation after a runtime reset. Compact inference metadata, checkpoints and reports remain on Drive.
''')
code('''from google.colab import drive
drive.mount('/content/drive')
from pathlib import Path
import subprocess, sys, json
ROOT=Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
for folder in ('raw','code','reports','processed'):
    (ROOT/folder).mkdir(parents=True,exist_ok=True)

def run_stage(name, source):
    script=ROOT/'code'/name
    script.write_text(source)
    with (ROOT/'reports'/(name+'.log')).open('a') as log:
        process=subprocess.Popen([sys.executable,'-u',str(script)],stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in process.stdout:
            print(line,end='',flush=True);log.write(line);log.flush()
        if process.wait()!=0:
            raise RuntimeError(f'{name} failed. Read the output/log before continuing.')
''')
stages=[('1. Build the pinned official CUDA extensions','setup_gpu.py'),
        ('2. Download and checksum the public dc41 measurement file','colab_data_audit.py')]
for title,name in stages:
    markdown('## '+title)
    code('run_stage('+repr(name)+', '+repr((HERE/name).read_text())+')')
markdown('''## 3. Preserve official calibration and conditional-model source

The calibration JSON below was read from the official HTTPS dataset page after Python certificate-chain verification failed. Certificate verification was never disabled. These offsets are for **dc41 only**.

[Official calibration source](https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/reftx-offsets-dichasus-dc41.json)
''')
offsets=json.loads((HERE/'reftx-offsets-dichasus-dc41.json').read_text())
code("offsets = "+repr(offsets)+"\n(ROOT/'raw/reftx-offsets-dichasus-dc41.json').write_text(json.dumps(offsets,indent=2))\n"+
     "run_stage('conditional_radiance.py', "+repr((HERE/'conditional_radiance.py').read_text())+")")
for title,name in [('4. Validate official renderer forward and backward','test_renderer.py'),
                   ('5. Scan all records and cache calibrated CSI','prepare_measured.py'),
                   ('6. Generate measured spectra and spatial splits','prepare_targets.py'),
                   ('7. Align matching simplified hallway geometry','prepare_geometry.py'),
                   ('8. Train, checkpoint, and evaluate against baselines','train_pilot.py'),
                   ('9. Reload the checkpoint and verify inference','predict.py')]:
    markdown('## '+title)
    code('run_stage('+repr(name)+', '+repr((HERE/name).read_text())+')')
markdown('''## 10. Inspect results

`pilot_v1/metrics.json` contains validation/test metrics and limitations. `best.pt` is selected using validation only; `latest.pt` stores complete continuation state. The held-out comparison shows measured targets and conditional Gaussian predictions. Errors are in the normalized clipped log-power domain, not CSI NMSE or received-power error in calibrated dBm.

The conditional model learns MLP radiance and Gaussian opacity; mesh-sampled centers, scales, and rotations remain fixed. It does not use visual RGB pretraining or Gaussian densification. Compare baselines before drawing conclusions about the value of scene geometry.

To predict at another TX coordinate without training, run `python /content/drive/MyDrive/RF3DGS_DICHASUS/code/predict.py --tx X Y Z`. Coordinates must be meters in the original dataset frame. Predictions remain for the two original fixed receiver arrays; out-of-trajectory predictions are unvalidated extrapolations.
''')
code('''from IPython.display import display, Image
print((ROOT/'pilot_v1/metrics.json').read_text())
for file in ('reports/targets_and_split.png','reports/geometry_alignment.png','pilot_v1/heldout_comparison.png'):
    display(Image(str(ROOT/file)))
''')
for index,cell in enumerate(cells):
    cell['id']=f'pilot-stage-{index:02d}'
notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','name':'python3'},
          'language_info':{'name':'python'},'accelerator':'GPU','colab':{'gpuType':'T4'}},'cells':cells}
path=HERE/'RF3DGS_DICHASUS_Measured_Pilot.ipynb'
path.write_text(json.dumps(notebook,indent=2),encoding='utf-8')
print(path)
