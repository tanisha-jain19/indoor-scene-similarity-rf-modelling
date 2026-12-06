"""Continue active preprocessing into split, training, evaluation and reporting.
No browser keepalive, no quota bypass and no claim of success before checks pass.
"""
from common import ROOT,atomic_json,inventory
from pathlib import Path
import json,subprocess,sys,time,traceback

def stage(name,script,*args):
    atomic_json(ROOT/'reports/pipeline_status.json',{'state':'running','stage':name,'updated_unix':time.time()})
    print('STAGE START',name,flush=True)
    subprocess.run([sys.executable,'-u',str(ROOT/'code'/script),*args],check=True)
    print('STAGE COMPLETE',name,flush=True)

def main():
    files=inventory()['files'];last=-1
    while True:
        count=sum((ROOT/'reports'/f'{m["recording"]}_preprocessing.json').exists() for m in files)
        if count!=last:
            print('WAITING FOR PREPROCESSING',count,'/21',flush=True);last=count
            atomic_json(ROOT/'reports/pipeline_status.json',{'state':'waiting','stage':'preprocessing','recordings_complete':count,'updated_unix':time.time()})
        if count==21:break
        process=json.loads((ROOT/'reports/preprocess_process.json').read_text())
        cmd=Path(f'/proc/{process["pid"]}/cmdline')
        if not cmd.exists() or b'preprocess.py' not in cmd.read_bytes():
            raise RuntimeError('Preprocessing stopped before all recordings completed; inspect full_preprocessing.log, then resume it')
        time.sleep(30)
    build=json.loads((ROOT/'reports/renderer_build_status.json').read_text())
    assert build['state']=='complete','Renderer build did not complete'
    check=json.loads((ROOT/'reports/full_integration.json').read_text());assert check['status']=='pass'
    stage('freeze_spatial_split','make_split.py')
    config=json.loads((ROOT/'metadata/split.json').read_text())
    for condition in config['conditions']:
        status=ROOT/'checkpoints'/condition/'progress.json'
        if not status.exists() or json.loads(status.read_text()).get('state')!='complete':
            stage('train_'+condition,'train_full.py','--condition',condition,'--epochs','2')
        stage('verify_'+condition,'predict_full.py','--condition',condition,'--verify')
    stage('report','finish_report.py')
    atomic_json(ROOT/'reports/pipeline_status.json',{'state':'complete','stage':'finished','updated_unix':time.time()})

if __name__=='__main__':
    try:main()
    except Exception as exc:
        traceback.print_exc()
        atomic_json(ROOT/'reports/pipeline_status.json',{'state':'failed','error':str(exc),'updated_unix':time.time()})
        raise
