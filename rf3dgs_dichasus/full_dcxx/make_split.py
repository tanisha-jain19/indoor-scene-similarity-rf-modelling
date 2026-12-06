"""Freeze spatial split across ALL recordings before fitting targets/models."""
from common import ROOT, WORK, inventory, digest, atomic_json, publish
import numpy as np
import json, hashlib
from scipy.spatial import cKDTree

def main():
    manifest=inventory();positions=[];record_ids=[];recordings=[];conditions=[];db=[];offset=0;coverage=[]
    names=sorted({m['condition'] for m in manifest['files']})
    for fi,m in enumerate(manifest['files']):
        path=ROOT/'processed'/f'{m["recording"]}.npz'
        report=json.loads((ROOT/'reports'/f'{m["recording"]}_preprocessing.json').read_text())
        assert digest(path)==report['artifact_sha256']
        with np.load(path) as a:
            p=a['positions'];n=len(p)
            positions.append(p);record_ids.append(a['record_id']);recordings.extend([fi]*n)
            conditions.extend([names.index(m['condition'])]*n)
        coverage.append({'recording':m['recording'],'start':offset,'stop':offset+n,'records_valid':n,
                         'records_total':report['records_total'],'condition':m['condition']})
        offset+=n
    pos=np.concatenate(positions);file_ids=np.asarray(recordings,np.int16);condition=np.asarray(conditions,np.int8)
    cells=np.floor(pos[:,:2]/1.0).astype(np.int64)
    unique,inverse=np.unique(cells,axis=0,return_inverse=True)
    # Stable hash of coordinates; independent of file order and observed spectra.
    buckets=np.array([int(hashlib.sha256(f'dcxx-v1:20261031:{x}:{y}'.encode()).hexdigest()[:8],16)%100 for x,y in unique])
    group=np.where(buckets<70,0,np.where(buckets<85,1,2)).astype(np.int8)
    oldfile=next(i for i,m in enumerate(manifest['files']) if m['recording']=='dichasus-dc41')
    # dc41 pilot targets/results were already examined. Its cells are train-only.
    group[np.unique(inverse[file_ids==oldfile])]=0
    split=group[inverse]
    train=np.flatnonzero(split==0);val=np.flatnonzero(split==1);test=np.flatnonzero(split==2)
    assert min(map(len,(train,val,test)))>0
    gap=.25
    train=train[cKDTree(pos[np.r_[val,test],:2]).query(pos[train,:2],workers=2)[0]>=gap]
    val=val[cKDTree(pos[test,:2]).query(pos[val,:2],workers=2)[0]>=gap]
    split[:]=-1;split[train]=0;split[val]=1;split[test]=2
    min_dist={}
    for a,b,label in [(train,val,'train_validation'),(train,test,'train_test'),(val,test,'validation_test')]:
        distance=float(cKDTree(pos[a,:2]).query(pos[b,:2],workers=2)[0].min())
        assert distance>=gap-1e-9
        min_dist[label]=distance
    counts={}
    for ci,name in enumerate(names):
        counts[name]={label:int(((condition==ci)&(split==s)).sum()) for s,label in [(-1,'guard'),(0,'train'),(1,'validation'),(2,'test')]}
        assert min(counts[name][x] for x in ('train','validation','test'))>=30, f'Insufficient separated data: {name}'
    index=WORK/'index.npz'
    np.savez_compressed(index,positions=pos,record_id=np.concatenate(record_ids),file_id=file_ids,condition=condition,split=split)
    sha=publish(index,ROOT/'metadata/index.npz')
    # Fit dB reference only on training pixels, each condition and array separately.
    # Fixed histogram bins avoid gathering gigabytes in RAM; <=0.01 dB bin width.
    bins=np.linspace(-300,300,60001);hist=np.zeros((len(names),2,len(bins)-1),np.int64)
    for m,cov in zip(manifest['files'],coverage):
        with np.load(ROOT/'processed'/f'{m["recording"]}.npz') as a:
            values=a['log_power_db'];mask=split[cov['start']:cov['stop']]==0
            ci=names.index(m['condition'])
            for ai in range(2):
                for start in range(0,len(values),512):
                    selected=values[start:start+512][mask[start:start+512],ai].astype(np.float32)
                    assert np.all((selected>=bins[0])&(selected<=bins[-1]))
                    hist[ci,ai]+=np.histogram(selected,bins=bins)[0]
    reference=[]
    for ci in range(len(names)):
        reference.append([float(bins[np.searchsorted(h.cumsum(),h.sum()*.999)+1]) for h in hist[ci]])
    result={'version':'dcxx-split-v1','index_sha256':sha,'coverage':coverage,'conditions':names,'split_counts':counts,
            'spatial_cell_m':1.0,'minimum_gap_m':gap,'actual_cross_split_distance_m':min_dist,
            'prior_pilot_policy':'All spatial cells visited in dc41 forced train-only before guard filtering',
            'normalization':'Condition/array training-only 99.9th percentile dB reference; histogram resolution 0.01 dB; clip [-40,0] then [0,1]',
            'reference_db':reference,'records_audited':sum(x['records_total'] for x in coverage),'records_finite':len(pos),
            'scope':'Within-known-condition spatial generalization; no claim of unseen-scene/recording generalization'}
    assert result['records_audited']==426864
    atomic_json(ROOT/'metadata/split.json',result)
    print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':main()
