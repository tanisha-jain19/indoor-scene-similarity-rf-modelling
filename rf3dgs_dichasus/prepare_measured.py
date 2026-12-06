"""Cache calibrated dc41 CSI with explicit frequency selection; no synthetic labels."""
from pathlib import Path
import json
import hashlib
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
from tqdm.auto import tqdm

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
RAW = ROOT/'raw'
OUT = ROOT/'processed'; OUT.mkdir(exist_ok=True)
spec = json.loads((RAW/'spec.json').read_text())
offset_path = RAW/'reftx-offsets-dichasus-dc41.json'
offsets = json.loads(offset_path.read_text())
cache_path=OUT/'dc41_calibrated_64tones.npz'
report_path=ROOT/'reports/dc41_full_scan.json'
if cache_path.exists() and report_path.exists():
    old_report=json.loads(report_path.read_text())
    if old_report.get('calibration_sha256')==hashlib.sha256(offset_path.read_bytes()).hexdigest():
        with np.load(cache_path) as cached:
            h=cached['csi']
            assert h.shape==(old_report['records_valid'],2,32,64) and np.isfinite(h).all()
            assert np.array_equal(cached['subcarriers'],np.arange(0,1024,16))
        print('Reusing validated calibrated CSI cache; raw checksum verified by download stage.')
        raise SystemExit(0)
description = {'csi': tf.io.FixedLenFeature([], tf.string),
               'pos-tachy': tf.io.FixedLenFeature([], tf.string),
               'snr': tf.io.FixedLenFeature([], tf.string),
               'time': tf.io.FixedLenFeature([], tf.float32),
               'gt-interp-age-tachy': tf.io.FixedLenFeature([], tf.float32)}
subcarriers = np.arange(0, 1024, 16)
indices = np.asarray([a['assignments'] for a in spec['antennas']]).reshape(2,32)
assert len(np.unique(indices)) == 64 and set(indices.ravel()) == set(range(64))
correction = np.exp(1j*(np.asarray(offsets['cpo'])[:,None] +
                 np.asarray(offsets['sto'])[:,None]*2*np.pi*np.arange(1024)/1024)).astype(np.complex64)
channels, positions, times, ages, snrs, ids = [], [], [], [], [], []
invalid = []
for i, record in enumerate(tqdm(tf.data.TFRecordDataset(str(RAW/'dichasus-dc41.tfrecords')),total=3282)):
    data = tf.io.parse_single_example(record, description)
    raw = tf.io.parse_tensor(data['csi'], tf.float32).numpy()
    pos = tf.io.parse_tensor(data['pos-tachy'], tf.float64).numpy()
    snr = tf.io.parse_tensor(data['snr'], tf.float32).numpy()
    age, time = float(data['gt-interp-age-tachy']), float(data['time'])
    if not (np.isfinite(raw).all() and np.isfinite(pos).all() and np.isfinite(snr).all() and np.isfinite(age) and np.isfinite(time)):
        invalid.append(i); continue
    h = np.fft.fftshift(raw[:,:,0]+1j*raw[:,:,1],axes=1)*correction
    channels.append(h[indices][:,:,subcarriers])
    positions.append(pos); snrs.append(snr); ages.append(age); times.append(time); ids.append(i)
positions = np.asarray(positions)
np.savez_compressed(OUT/'dc41_calibrated_64tones.npz', csi=np.asarray(channels),
                    positions=positions, snr=np.asarray(snrs), age=np.asarray(ages),
                    time=np.asarray(times), record_id=np.asarray(ids), subcarriers=subcarriers,
                    antenna_indices=indices)
report = {'records_total': i+1, 'records_valid': len(ids), 'nonfinite_record_ids': invalid,
          'position_min': positions.min(0).tolist(), 'position_max': positions.max(0).tolist(),
          'interpolation_age_quantiles_s': np.quantile(ages,[0,.5,.95,1]).tolist(),
          'snr_quantiles_native_units': np.quantile(snrs,[0,.5,.95,1]).tolist(),
          'selected_fftshifted_subcarrier_indices': subcarriers.tolist(),
          'calibration_sha256': hashlib.sha256(offset_path.read_bytes()).hexdigest(),
          'normalization': 'None; calibrated complex coefficients retained',
          'calibration': 'fftshift then exp(+j*(CPO+2*pi*STO*k/1024)); official NVlabs reference',
          'scope': 'Downsampled frequency cache, not full-band CSI reconstruction targets'}
(ROOT/'reports'/'dc41_full_scan.json').write_text(json.dumps(report,indent=2))
fig,ax = plt.subplots(figsize=(7,6))
ax.scatter(positions[:,0],positions[:,1],c=np.asarray(times),s=3,cmap='viridis')
for a in spec['antennas']:
    ax.scatter(*a['location'][:2],marker='^',s=70,label=a['name'])
ax.set(xlabel='Dataset X (m)',ylabel='Dataset Y (m)',title='dc41 measured transmitter trajectory')
ax.axis('equal'); ax.legend(); fig.tight_layout()
fig.savefig(ROOT/'reports'/'dc41_trajectory.png',dpi=150)
print(json.dumps(report,indent=2))
print('FULL SCAN AND CALIBRATED CSI CACHE COMPLETE')
