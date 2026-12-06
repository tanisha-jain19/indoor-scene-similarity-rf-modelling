"""Inspect the private source video and save a small contact sheet in project Drive."""
from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
VIDEO = Path('/content/drive/MyDrive/myroom.mp4')
ROOT.mkdir(parents=True, exist_ok=True)
(ROOT / 'reports').mkdir(exist_ok=True)
assert VIDEO.is_file(), f'Missing input: {VIDEO}'
cap = cv2.VideoCapture(str(VIDEO))
assert cap.isOpened(), 'Video could not be decoded'
fps = cap.get(cv2.CAP_PROP_FPS)
count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
assert fps > 0 and count > 0
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
sheet = Image.new('RGB', (1280, 4 * 260), 'white')
draw = ImageDraw.Draw(sheet)
samples = []
for i, index in enumerate(np.linspace(0, count - 1, 16).astype(int)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
    ok, frame = cap.read()
    if not ok:
        samples.append({'frame': int(index), 'decoded': False})
        continue
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    samples.append({'frame': int(index), 'decoded': True,
                    'seconds': float(index / fps),
                    'laplacian_variance': float(cv2.Laplacian(gray, cv2.CV_64F).var())})
    im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    im.thumbnail((320, 230))
    x, y = (i % 4) * 320, (i // 4) * 260
    sheet.paste(im, (x, y))
    draw.text((x + 5, y + 233), f'{index/fps:.1f} seconds', fill='black')
cap.release()
report = {'source': str(VIDEO), 'bytes': VIDEO.stat().st_size,
          'fps': fps, 'frames': count, 'duration_seconds': count / fps,
          'width': width, 'height': height, 'samples': samples,
          'room_dimensions_m': [3.9116, 3.9116, 3.048],
          'dimensions_source': 'User supplied 12ft10in x 12ft10in x 10ft',
          'coverage_review': 'pending visual review'}
(ROOT / 'reports/capture_audit.json').write_text(json.dumps(report, indent=2))
sheet.save(ROOT / 'reports/capture_contact_sheet.jpg')
print(json.dumps(report, indent=2))
