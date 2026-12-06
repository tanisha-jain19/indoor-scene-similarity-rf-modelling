"""Shared full-dcxx paths and verified I/O. Raw files live only on Colab disk."""
from pathlib import Path
import hashlib, json, os, shutil, time
import requests

ROOT = Path(os.environ.get('DCXX_ROOT','/content/drive/MyDrive/RF3DGS_DICHASUS_DCXX'))
WORK = Path(os.environ.get('DCXX_WORK','/content/RF3DGS_DCXX_work'))
WORK.mkdir(parents=True,exist_ok=True)
for name in ('metadata','reports','processed','checkpoints','code'):
    (ROOT/name).mkdir(parents=True,exist_ok=True)

def digest(path, algorithm='sha256'):
    h=hashlib.new(algorithm)
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def atomic_json(path, value):
    path=Path(path); tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False));tmp.replace(path)

def publish(local, destination):
    """Verify bytes after copying to mounted Drive before publishing a marker."""
    local,destination=Path(local),Path(destination)
    if shutil.disk_usage(destination.parent).free < local.stat().st_size+512*2**20:
        raise RuntimeError('Drive quota insufficient; no unrelated files will be removed')
    expected=digest(local)
    tmp=destination.with_name(destination.name+'.partial')
    shutil.copyfile(local,tmp)
    assert digest(tmp)==expected, f'Drive copy checksum failed: {destination}'
    tmp.replace(destination)
    return expected

def download(meta):
    raw=WORK/'raw';raw.mkdir(exist_ok=True)
    final=raw/meta['name'];part=raw/(meta['name']+'.partial')
    algorithm=meta['checksum']['type'].lower().replace('-','')
    def verify(path):
        assert path.stat().st_size==meta['bytes'], 'Raw byte count mismatch'
        assert digest(path,algorithm)==meta['checksum']['value'], 'Raw checksum mismatch'
    if final.exists():verify(final);return final
    for attempt in range(4):
        offset=part.stat().st_size if part.exists() else 0
        if offset==meta['bytes']:break
        assert offset<meta['bytes'], 'Oversized partial file; inspect it'
        if shutil.disk_usage(raw).free<meta['bytes']-offset+2*2**30:
            raise RuntimeError('Insufficient runtime staging disk')
        try:
            with requests.get(f"https://darus.uni-stuttgart.de/api/access/datafile/{meta['id']}",
                    headers={'Range':f'bytes={offset}-'} if offset else {},stream=True,timeout=(30,120)) as response:
                response.raise_for_status()
                if offset and response.status_code!=206:offset=0
                if offset:assert response.headers.get('Content-Range','').startswith(f'bytes {offset}-')
                last=time.monotonic();start=last;initial=offset
                with part.open('ab' if offset else 'wb') as f:
                    for chunk in response.iter_content(8*1024*1024):
                        if not chunk:continue
                        f.write(chunk);offset+=len(chunk)
                        if time.monotonic()-last>15:
                            print('DOWNLOAD',meta['recording'],f'{offset/meta["bytes"]:.1%}',
                                  f'{(offset-initial)/max(1,time.monotonic()-start)/1e6:.1f} MB/s',flush=True)
                            last=time.monotonic()
            break
        except requests.RequestException:
            if attempt==3:raise
            print('Retrying interrupted public download',meta['recording'],flush=True)
            time.sleep(2**attempt)
    verify(part);part.replace(final)
    print('RAW CHECKSUM PASS',meta['recording'],flush=True)
    return final

def inventory():return json.loads((ROOT/'metadata/manifest.json').read_text())
