"""Build the frozen full inventory from observed authoritative UI output."""
from pathlib import Path
import json, re, ast, hashlib

HERE = Path(__file__).parent
audit = (HERE.parent/'dcxx_catalog_audit.txt').read_text(encoding='utf-8')
page = (HERE.parent/'dcxx_dataset_page.txt').read_text(encoding='utf-8')
spec = json.loads(audit.split('CURRENT_SPEC ')[-1].strip())
(HERE/'spec.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
rows = re.findall(r'^(dichasus-dc\d+\.tfrecords) (\d+) (\d+) (\{[^\n]+\})$',audit,re.M)
descriptions = {Path(x['filename']).name:x for x in spec['tfrecords']}
calibrations = json.loads((HERE/'calibrations.json').read_text())
entries=[]
for name, fid, size, check in rows:
    name=name.strip(); stem=Path(name).stem
    match=re.search(r'^'+re.escape(stem)+r'\s*\nTextual Description\b.*?File Size\s+(\d+)\s+Points',page,re.M|re.S)
    assert match, name
    count=int(match[1]); desc=descriptions[name]
    group=int(stem[-2])
    scene={0:'empty',1:'south_west_blocker',2:'north_west_blocker',3:'north_west_blocker',4:'empty'}[group]
    calibration_name='reftx-offsets-'+stem+'.json'
    entries.append({'name':name,'recording':stem,'id':int(fid),'bytes':int(size),'checksum':ast.literal_eval(check),
        'records':count,'scene':scene,'gain_db':desc['rx_gain_db'],'condition':f"{scene}_{desc['rx_gain_db']}dB",
        'description':desc['description'],'calibration_file':calibration_name,
        'calibration_url':'https://dichasus.inue.uni-stuttgart.de/datasets/data/dichasus-dcxx/'+calibration_name,
        'calibration_sha256':hashlib.sha256(json.dumps(calibrations[calibration_name],sort_keys=True).encode()).hexdigest()})
assert len(entries)==21 and sum(x['records'] for x in entries)==426864
assert sum(x['bytes'] for x in entries)==224112991008
manifest={'dataset':'dichasus-dcxx','doi':'10.18419/DARUS-3831','records_expected':426864,
          'raw_bytes':224112991008,'files':entries}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Frozen inventory:',len(entries),'recordings;',sum(x['records'] for x in entries),'records')
