"""Run in Google Colab. Downloads public dc41 directly to mounted Google Drive.
Stage 1 only: verifies bytes, records actual tensor schema, audits finite values.
No RF3DGS training or spatial-spectrum conversion is claimed by this script.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import time

from google.colab import drive
drive.mount('/content/drive')

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
RAW = ROOT / 'raw'
REPORTS = ROOT / 'reports'
for folder in (RAW, REPORTS):
    folder.mkdir(parents=True, exist_ok=True)

import requests
from tqdm.auto import tqdm

CATALOG_URL = 'https://darus.uni-stuttgart.de/api/datasets/:persistentId/?persistentId=doi:10.18419/DARUS-3831'
response = requests.get(CATALOG_URL, timeout=90)
response.raise_for_status()
catalog = response.json()
(RAW / 'catalog.json').write_text(json.dumps(catalog, indent=2))
files = {x['dataFile']['filename']: x['dataFile'] for x in catalog['data']['latestVersion']['files']}

def fetch_verified(name):
    meta = files[name]
    target = RAW / name
    part = RAW / (name + '.partial')
    expected_size = meta['filesize']
    checksum = meta['checksum']
    algorithm = checksum['type'].lower().replace('-', '')
    def verify(path):
        if path.stat().st_size != expected_size:
            raise ValueError(f'Size mismatch for {path.name}')
        h = hashlib.new(algorithm)
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
                h.update(chunk)
        if h.hexdigest().lower() != checksum['value'].lower():
            raise ValueError(f'Checksum mismatch for {path.name}; retaining file for inspection')
    if target.exists():
        verify(target)
        print('Verified existing:', name)
        return target
    offset = part.stat().st_size if part.exists() else 0
    if offset == expected_size:
        verify(part)
        part.rename(target)
        return target
    if offset > expected_size:
        raise ValueError('Partial file exceeds expected size; inspect before continuing')
    url = f"https://darus.uni-stuttgart.de/api/access/datafile/{meta['id']}"
    headers = {'Range': f'bytes={offset}-'} if offset else {}
    with requests.get(url, headers=headers, stream=True, timeout=(30, 180)) as r:
        r.raise_for_status()
        if offset and r.status_code != 206:
            # Server ignored Range; replace incomplete temporary bytes only.
            offset = 0
        if offset and not r.headers.get('Content-Range', '').startswith(f'bytes {offset}-'):
            raise ValueError('Invalid resume range')
        free = shutil.disk_usage(RAW).free
        if free < expected_size - offset + 100_000_000:
            raise RuntimeError('Insufficient mounted-filesystem space; check Drive quota too')
        with part.open('ab' if offset else 'wb') as f, tqdm(total=expected_size, initial=offset, unit='B', unit_scale=True, desc=name) as bar:
            for chunk in r.iter_content(8 * 1024 * 1024):
                if chunk:
                    f.write(chunk)
                    bar.update(len(chunk))
    verify(part)
    part.rename(target)
    print('Verified download:', name)
    return target

spec_path = fetch_verified('spec.json')
data_path = fetch_verified('dichasus-dc41.tfrecords')
spec = json.loads(spec_path.read_text())

REPO = Path('/content/RF-3DGS')
COMMIT = '332ca7e16525ffc3ac95667b328a64c6bed090e7'
if not REPO.exists():
    subprocess.run(['git', 'clone', 'https://github.com/SunLab-UGA/RF-3DGS.git', str(REPO)], check=True)
subprocess.run(['git', '-C', str(REPO), 'checkout', '--detach', COMMIT], check=True)

import numpy as np
import tensorflow as tf
from tensorflow.core.framework import tensor_pb2

report = {'stage': 'data_audit', 'training_complete': False, 'source_commit': COMMIT,
          'file': data_path.name, 'checksum': files[data_path.name]['checksum'],
          'frequency_hz': spec['frequency'], 'bandwidth_hz': spec['bandwidth'],
          'warnings': spec.get('warnings', []), 'samples_inspected': 0, 'fields': {},
          'scope': 'TX-conditioned research adaptation; not an unmodified RF3DGS reproduction'}
positions = []
for record in tf.data.TFRecordDataset(str(data_path)).take(128):
    example = tf.train.Example.FromString(bytes(record.numpy()))
    for key, feature in example.features.feature.items():
        kind = feature.WhichOneof('kind')
        if kind == 'bytes_list':
            tensor = tensor_pb2.TensorProto()
            tensor.ParseFromString(feature.bytes_list.value[0])
            value = tf.make_ndarray(tensor)
        else:
            value = np.asarray(getattr(feature, kind).value)
        entry = report['fields'].setdefault(key, {'shape': list(value.shape), 'dtype': str(value.dtype), 'nonfinite': 0})
        if np.issubdtype(value.dtype, np.number):
            entry['nonfinite'] += int((~np.isfinite(value)).sum())
        if key == 'pos-tachy':
            positions.append(value.tolist())
    report['samples_inspected'] += 1
report['position_sample'] = positions[:5]
report['python'] = sys.version
report['tensorflow'] = tf.__version__
report['gpu_devices'] = [str(x) for x in tf.config.list_physical_devices('GPU')]
(REPORTS / 'dc41_initial_audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
print('DATA AUDIT COMPLETE. Raw measured data and report saved at', ROOT)
print('Training awaits validated TX-conditioned model and measured-spectrum preprocessing.')
