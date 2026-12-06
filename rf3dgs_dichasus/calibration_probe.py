"""Exploratory array-convention diagnostic. Not training/evaluation targets."""
from pathlib import Path
import json
import numpy as np
import tensorflow as tf

ROOT = Path('/content/drive/MyDrive/RF3DGS_DICHASUS')
RAW = ROOT / 'raw'
spec = json.loads((RAW/'spec.json').read_text())
offsets = json.loads((RAW/'reftx-offsets-dichasus-dc41.json').read_text())
description = {'csi': tf.io.FixedLenFeature([], tf.string),
               'pos-tachy': tf.io.FixedLenFeature([], tf.string),
               'snr': tf.io.FixedLenFeature([], tf.string),
               'gt-interp-age-tachy': tf.io.FixedLenFeature([], tf.float32)}
array = spec['antennas'][0]
indices = np.asarray(array['assignments']).ravel()
assert len(np.unique(indices)) == 32
forward = np.array(array['direction']); forward /= np.linalg.norm(forward)
right = np.cross(forward, [0.,0.,1.]); right /= np.linalg.norm(right)
up = np.cross(right, forward)
xx, yy = np.meshgrid(np.linspace(-np.sqrt(3), np.sqrt(3), 65), np.linspace(-1,1,33))
directions = forward + xx[...,None]*right - yy[...,None]*up
directions /= np.linalg.norm(directions, axis=-1, keepdims=True)
directions = directions.reshape(-1,3)
rows, cols = np.indices((4,8))
subcarriers = np.arange(0,1024,16)
correction = np.exp(1j*(np.asarray(offsets['cpo'])[:,None] +
                 np.asarray(offsets['sto'])[:,None]*2*np.pi*np.arange(1024)/1024))
steering = {}
for sx in (-1,1):
    for sz in (-1,1):
        elements = sx*(cols.ravel()-3.5)[:,None]*array['spacingX']*right + sz*(1.5-rows.ravel())[:,None]*array['spacingY']*up
        steering[(sx,sz)] = np.exp(2j*np.pi*spec['frequency']/299792458 * (elements @ directions.T))
results = []
for i, record in enumerate(tf.data.TFRecordDataset(str(RAW/'dichasus-dc41.tfrecords')).take(128)):
    if i % 8:
        continue
    data = tf.io.parse_single_example(record, description)
    raw = tf.io.parse_tensor(data['csi'], tf.float32).numpy()
    h = np.fft.fftshift(raw[:,:,0]+1j*raw[:,:,1], axes=1)*correction
    h = h[indices][:,subcarriers]
    position = tf.io.parse_tensor(data['pos-tachy'], tf.float64).numpy()
    expected = position - np.array(array['location']); expected /= np.linalg.norm(expected)
    entry = {'record': i, 'position': position.tolist(), 'variants': {}}
    for signs,a in steering.items():
        power = np.mean(np.abs(a.conj().T @ h)**2, axis=1)/len(indices)**2
        predicted = directions[np.argmax(power)]
        entry['variants'][str(signs)] = float(np.degrees(np.arccos(np.clip(predicted@expected,-1,1))))
    results.append(entry)
summary = {str(k): float(np.median([r['variants'][str(k)] for r in results])) for k in steering}
output = {'diagnostic_only': True, 'samples': results, 'median_direct_path_angle_errors_deg': summary,
          'note': 'Dominant peak need not be LoS. Verify conventions with independent geometry/reference; do not tune on held-out data.'}
(ROOT/'reports'/'calibration_probe.json').write_text(json.dumps(output,indent=2))
print(json.dumps(summary,indent=2))
print('Probe saved; this is not a model evaluation.')
