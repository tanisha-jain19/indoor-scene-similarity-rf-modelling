"""Extract one relatively sharp frame per time window; preserve chronological order."""
from pathlib import Path
import cv2, json, shutil
ROOT = Path('/content/drive/MyDrive/ROOM_DATASET_FRAMEWORK')
WORK = Path('/content/room_work')
WORK.mkdir(exist_ok=True)
source = ROOT.parent/'myroom.mp4'
video = WORK/'myroom.mp4'
if not video.exists() or video.stat().st_size != source.stat().st_size:
    shutil.copy2(source, video)
images = ROOT/'input_images'
images.mkdir(exist_ok=True)
cap = cv2.VideoCapture(str(video))
assert cap.isOpened()
fps = cap.get(cv2.CAP_PROP_FPS)
window = max(1, round(fps * 0.7))
records, best, best_score, best_index = [], None, -1, -1
index = 0

def save_best():
    name = f'frame_{len(records):05d}.jpg'
    assert cv2.imwrite(str(images/name), best, [cv2.IMWRITE_JPEG_QUALITY,95])
    records.append(dict(file=name, source_frame=best_index, seconds=best_index/fps, sharpness=best_score))

while True:
    ok, frame = cap.read()
    if not ok: break
    if index % window == 0 and best is not None:
        save_best()
        best, best_score = None, -1
    if index % 3 == 0:
        h,w = frame.shape[:2]
        frame = cv2.resize(frame, (round(w*min(1,1280/max(h,w))), round(h*min(1,1280/max(h,w)))))
        score = float(cv2.Laplacian(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),cv2.CV_64F).var())
        if score > best_score: best, best_score, best_index = frame, score, index
    index += 1
if best is not None: save_best()
cap.release()
manifest = dict(source=str(source), interval_seconds=0.7, selection='highest Laplacian variance among every third frame within each window; no absolute rejection threshold', max_image_dimension=1280, count=len(records), frames=records)
(ROOT/'reports/frame_manifest.json').write_text(json.dumps(manifest,indent=2))
assert len(records)>50
print('FRAME EXTRACTION COMPLETE:',len(records),'images', flush=True)
print('Images:', images, flush=True)
