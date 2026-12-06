"""Download only public small metadata, never CSI recordings or executable code."""
from pathlib import Path
import hashlib,json,urllib.request,sys
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parent
sources={
 'dichasus_current_spec.json':'https://darus.uni-stuttgart.de/api/access/datafile/269444',
 'dichasus_catalog.json':'https://darus.uni-stuttgart.de/api/datasets/:persistentId/?persistentId=doi:10.18419/DARUS-3831',
}
results={}
for name,url in sources.items():
    p=root/name
    try:
        if not p.exists():
            req=urllib.request.Request(url,headers={'User-Agent':'RF-dataset-research/1.0'})
            with urllib.request.urlopen(req,timeout=30) as r:body=r.read(1_000_001)
            assert len(body)<=1_000_000
            json.loads(body)
            p.write_bytes(body)
        data=json.loads(p.read_bytes())
        results[name]={'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        print(name,results[name],flush=True)
        if 'spec' in name:
            print(json.dumps(data,indent=2)[:14000],flush=True)
        else:
            files=data['data']['latestVersion']['files']
            results[name]['files']=[{'name':v['dataFile']['filename'],'bytes':v['dataFile']['filesize'],'id':v['dataFile']['id']} for v in files]
            print('FILES',results[name]['files'],flush=True)
    except Exception as e:
        results[name]={'url':url,'error':str(e)};print('ERROR',name,str(e),flush=True)
(root/'dichasus_metadata_access.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
