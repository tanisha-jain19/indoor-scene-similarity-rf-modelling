"""Read public dataset documentation/archive; never run downloaded code or train.

All local changes are confined to this new search directory. Downloads are
small, explicitly named public files. Original experiments are never opened for writing.
"""
from pathlib import Path
import hashlib, json, urllib.request, zipfile, io, sys, csv, collections

ROOT=Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,str(ROOT/'_deps'))
FILES={
 'indoor_README.md':'https://zenodo.org/records/20411480/files/README.md?download=1',
 'indoor_SHA256SUMS.txt':'https://zenodo.org/records/20411480/files/SHA256SUMS.txt?download=1',
 'pcd_rssi_toolbox.zip':'https://zenodo.org/records/20411480/files/pcd_rssi_toolbox.zip?download=1',
}

def run():
    records={}
    for name,url in FILES.items():
        p=ROOT/name
        if not p.exists():
            req=urllib.request.Request(url,headers={'User-Agent':'RF-dataset-research/1.0'})
            with urllib.request.urlopen(req,timeout=45) as response:
                data=response.read(20_000_001)
            assert len(data)<=20_000_000,'Unexpectedly large file'
            p.write_bytes(data)
        records[name]={'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        print(name,records[name],flush=True)
    with zipfile.ZipFile(ROOT/'pcd_rssi_toolbox.zip') as z:
        assert z.testzip() is None
        inventory=[{'name':x.filename,'bytes':x.file_size} for x in z.infolist() if not x.is_dir()]
        records['archive_members']=inventory
        print('ARCHIVE\n'+json.dumps(inventory,indent=2),flush=True)
        docs={n:z.read(n).decode('utf-8',errors='replace') for n in z.namelist() if n.lower().endswith(('.md','.txt','.json')) and z.getinfo(n).file_size<50000}
        records['archive_docs']=docs
        expected={l.split(None,1)[1].strip():l.split()[0] for l in (ROOT/'indoor_SHA256SUMS.txt').read_text().splitlines() if len(l.split(None,1))==2}
        records['published_member_checksums']={n:hashlib.sha256(z.read(n)).hexdigest()==h if n in z.namelist() else 'not_in_archive' for n,h in expected.items()}
        raw=list(csv.DictReader(io.StringIO(z.read('data - RSSI/RSSI_raw_data.csv').decode('utf-8-sig'))))
        records['raw_record_count']=len(raw)
        records['raw_counts_per_setup']=dict(collections.Counter(row['Setup'] for row in raw))
        print('RAW COUNTS',records['raw_record_count'],records['raw_counts_per_setup'])
        print('CHECKSUMS',records['published_member_checksums'])
        # HDF5 reading is optional; metadata audit never requires third-party code.
        try: import h5py
        except ImportError: h5py=None
        if h5py:
            import numpy as np
            h5_records={}
            for n in z.namelist():
                if not n.endswith(('.h5','.hdf5')):continue
                with h5py.File(io.BytesIO(z.read(n)),'r') as h:
                    desc={}
                    def visit(key,obj):
                        if not isinstance(obj,h5py.Dataset):return
                        entry={'shape':list(obj.shape),'dtype':str(obj.dtype)}
                        a=obj[()]
                        if key.split('/')[-1] in ('ap_locations','setup'):entry['values']=a.tolist();entry['unique_count']=int(len(np.unique(a)))
                        if key.split('/')[-1]=='indices':entry['nonzero_counts_per_setup']=(a!=0).sum(axis=(1,2)).tolist()
                        if key.split('/')[-1]=='data':entry['nonzero_counts_per_setup']=(a!=0).sum(axis=(1,2)).tolist();entry['nonzero_range']=[float(a[a!=0].min()),float(a[a!=0].max())]
                        desc[key]=entry
                    h.visititems(visit)
                    # Independently check the interpolation/tail-padding logic
                    # observed in the distributed source; never import/run it.
                    fill=[]
                    for j in range(20):
                        vals=[float(row['Strength'].replace('dBm','')) for row in raw if row['Setup']==str(j+1)]
                        original_count=len(vals);interpolated=int(j+1 in (5,7,14))
                        if interpolated:vals.insert(0,(vals[0]+vals[1])/2)
                        repeated=53-len(vals);vals.extend([vals[-1]]*repeated)
                        observed=[float(h['data'][j][h['indices'][j]==i][0]) for i in range(1,54)]
                        fill.append({'setup':j+1,'raw':original_count,'interpolated':interpolated,
                                     'repeated_last_value':repeated,'matches_hdf5':bool(np.allclose(vals,observed))})
                    desc['fill_audit']=fill
                    desc['filled_cells_total']=sum(v['interpolated']+v['repeated_last_value'] for v in fill)
                    h5_records[n]=desc
            records['hdf5_audit']=h5_records
            print('HDF5\n'+json.dumps(h5_records,indent=2),flush=True)
    (ROOT/'indoor_archive_audit.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

if __name__=='__main__':run()
