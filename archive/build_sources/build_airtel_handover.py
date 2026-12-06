"""Build a new handover folder from identified internship artifacts."""
from pathlib import Path
import csv, hashlib, json, re, shutil, zipfile
from itertools import combinations
import numpy as np
R=Path.cwd(); DL=Path.home()/'Downloads'; A=Path.home()/'OneDrive/Desktop/Airtel Report'
O=Path('D:/Airtel'); O.mkdir(exist_ok=False)
G=next(R.glob('Fourier-*/Fourier')); S=next(R.glob('Sionna Room-*/Sionna Room')); W=R/'wrfgs_one_room'; U=R/'rf_surrogate'; V=R/'rf_surrogate_followup_20261004'; H=R/'rf3dgs_dichasus'; B=R/'room_dataset_framework'
zs=[zipfile.ZipFile(DL/('drive-download-20261129T'+n+'Z-1-001.zip')) for n in ['173338','173422']]
notebooks={n:z for z in zs for n in z.namelist() if n.endswith('.ipynb')}
tasks=[]
def task(name,text):
 global t
 t=O/name;t.mkdir();(t/'README.md').write_text('# '+name[3:].replace('_',' ')+'\n\n'+text+'\n',encoding='utf8');tasks.append(name);print(name,flush=True)
def cp(src,folder='',name=None):
 src=Path(src);dst=t/folder/(name or src.name);dst.parent.mkdir(parents=True,exist_ok=True)
 if src.is_dir():shutil.copytree(src,dst,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc','node_modules'),dirs_exist_ok=True)
 else:shutil.copyfile(src,dst);assert src.stat().st_size==dst.stat().st_size
def files(base,pattern,folder):
 for p in sorted(base.glob(pattern)):
  if p.is_file():cp(p,folder)
def extract(z,folder):
 dest=t/folder;dest.mkdir(exist_ok=True,parents=True)
 for item in z.infolist():
  if item.is_dir():continue
  dst=(dest/item.filename).resolve();assert dst.is_relative_to(dest.resolve());dst.parent.mkdir(exist_ok=True,parents=True)
  with z.open(item) as a,dst.open('wb') as b:shutil.copyfileobj(a,b)
def nb(*names):
 for n in names:(t/n).write_bytes(notebooks[n].read(n))
def review(name,note,code):
 cells=[dict(cell_type='markdown',metadata={},source=[note]),dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(True))]
 (t/name).write_text(json.dumps(dict(nbformat=4,nbformat_minor=4,metadata=dict(kernelspec=dict(name='python3',language='python',display_name='Python 3')),cells=cells),indent=1),encoding='utf8')
task('01_Scene_Representation_Exploration','Start with SceneRepresentations.ipynb, followed by Scene_Project.ipynb and SceneProject1.ipynb. These original experiments explore object detection, image features and room-to-room comparison. The exported room images provide examples for inspection. Notebook cells retain the original Colab paths and their saved outputs.')
nb('SceneRepresentations.ipynb','Scene_Project.ipynb','SceneProject1.ipynb');files(A,'Room*.png','data');files(A,'OrgRoom*.png','data');files(A,'room*.jpeg','data');cp(A/'SceneEmbeddings.blend','data')
task('02_Indoor_Multiview_Embeddings','Start with ProjectPart1.ipynb (CLIP), then ClipDinoEmb.ipynb (combined CLIP and DINOv2). Multiple views were encoded, pooled per room and compared by cosine. The dated results archives preserve the original pair tables, embeddings and heatmaps. The source render filenames identify the series and camera angle. Point the notebooks at the matching ProjectPart1 scene folders.')
nb('ProjectPart1.ipynb','ClipDinoEmb.ipynb')
for p in A.glob('*.png'):
 if re.fullmatch(r'[a-p]\d+',p.stem):cp(p,'data/render_series')
for p in sorted(A.glob('drive-download-202607*.zip')):
 if '20260704' not in p.name:cp(p,'results')
cp(next(A.glob('Outputs-*.zip')),'results')
task('03_Blender_Geometry_and_Scene_Similarity','Start with DistanceMatrix.ipynb and FourierEncoding.ipynb. Eleven configurations share a master list of eight object slots. The exported coordinates were used to compute pairwise distances and Fourier features, then compare layouts by cosine. Open the two result heatmaps alongside the original Blender variants. Colab expects MyDrive/Fourier.')
nb('DistanceMatrix.ipynb','FourierEncoding.ipynb');cp(G,'data','Fourier');cp(A/'Blend','data','Blender_scenes')
task('04_Visual_Gaussian_Splatting','Start with 3DGS.ipynb and RF3DGS.ipynb for early Gaussian-splatting experiments. The two saved GaussianSplating tutorial variants document setup and visualization practice. Some original cells use upstream downloads or temporary Colab paths. Treat the notebook outputs as exploration. The dedicated radio renderer experiment is in task 05.')
nb('3DGS.ipynb','RF3DGS.ipynb');files(DL,'*GaussianSplating*.ipynb','');cp(DL/'3dgs-acceleration-main.zip','source')
task('05_Early_RF_3DGS','Start with RF-3DGS.ipynb. The original RF rendering experiment used a packaged dataset and produced saved training and test renders. Extract RF-3DGS_dataset.zip for inputs and rf3dgs_result.zip for outputs. For a quick review compare matching filenames under test/ours_40000/gt and renders. The July scene archive includes visual frames, geometry and material assignments.')
nb('RF-3DGS.ipynb');cp(A/'RF-3DGS_dataset.zip','data');cp(next(A.glob('drive-download-20260704*.zip')),'data');cp(A/'rf3dgs_result.zip','results');cp(A/'cbf_power.csv','data')
task('06_Sionna_Simulation_and_RF_Descriptors','Start with RFdescriptors.ipynb for link-level extraction. The two Sionna setup notebooks preserve the earlier experiments. data/Sionna Room contains scene XML, meshes and the per-room reference paths and receiver summaries. The descriptors capture path strength, delays and direction. Open Result_Dir for the saved link outputs. Adjust the original Drive paths to your installation.')
nb('sionna.ipynb','Sionna(1).ipynb','RFdescriptors.ipynb');cp(S/'Rooms_XML','data/Sionna Room');cp(S/'Result_Dir','data/Sionna Room');cp(DL/'RFdescriptorsipynb.ipynb','earlier_export')
task('07_RF_Embeddings_and_Layout_Comparison','Open Compare_rooms.ipynb from this directory with NumPy and pandas installed. This handover notebook recomputes the layout-versus-RF comparison from the saved room vectors and RF matrix. The original embedding tables, PCA and receiver sensitivity results are in data. Across 55 unique pairs, only three pairs appear in both top-ten lists. See the saved presentation for the original workflow.')
cp(G/'SceneVectors','data');cp(S/'Embeddings & Similarity Results','data','RF');cp(DL/'scene_rf_difference_heatmap.png','results');cp(DL/'RF_Embedding_Similarities.pptx','results')
review('Compare_rooms.ipynb','Handover analysis using the original saved inputs. Run from this task folder.',"""from pathlib import Path
import numpy as np
import pandas as pd
from itertools import combinations
rf = pd.read_csv('data/RF/rf_similarity_0_1.csv', index_col=0)
vectors = {}
for path in sorted(Path('data/SceneVectors').glob('*_vector.csv')):
    xyz = pd.read_csv(path)['Value'].to_numpy().reshape(-1, 3)
    vectors[path.stem.removesuffix('_vector')] = np.linalg.norm(xyz[:, None] - xyz[None, :], axis=2).ravel()
pairs = []
for left, right in combinations(sorted(vectors), 2):
    a, b = vectors[left], vectors[right]
    pairs.append((left, right, a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), rf.loc[left, right]))
scores = pd.DataFrame(pairs, columns=['left', 'right', 'layout', 'radio'])
print('Unique pairs:', len(scores))
print('Pearson:', scores.layout.corr(scores.radio))
print('Rank correlation:', scores.layout.rank().corr(scores.radio.rank()))
print('Top-ten overlap:', len(set(scores.nlargest(10,'layout').index) & set(scores.nlargest(10,'radio').index)))
scores.assign(gap=(scores.layout-scores.radio).abs()).nlargest(10,'gap')
""")
task('08_WRF_GS_One_Room','Start with WRF-GS+.ipynb for the executed Colab experiment. The clean notebook and source package are also included. Sionna directional images were used to train and test WRF-GS+ in one room. On 90 held-out positions, MAE was 0.0183 and SSIM 0.862. The room scene is included. Original 600 reference images, checkpoint and predictions belong to MyDrive/WRFGS_fullroom.')
nb('WRF-GS+.ipynb');cp(W/'WRFGS_Fullroom_Colab.ipynb');cp(W/'scene_fullroom','data');cp(R/'output/wrfgs_one_room/WRFGS_Fullroom_Package.zip','source');files(R/'output/wrfgs_one_room','*.png','results');cp(W/'START_HERE.md','source');cp(R/'output/wrfgs_one_room/COMPLETED_RUN.md','results')
task('09_RF_Surrogate','Start with RF_Surrogate_Completed_Run_20260923.ipynb. Sionna supplied 1,815 reference queries across 11 configurations. The fast predictor estimated 16 descriptors. Path-gain MAE was 2.66 dB over 320 held-out links. data/dataset_arrays.npz is the consolidated training dataset. The code archive includes the original scene folder structure. Original model storage: MyDrive/RF_Surrogate_20260923.')
nb('RF_Surrogate_Completed_Run_20260923.ipynb','RF_Surrogate_Room_Generalization.ipynb');cp(DL/'dataset_arrays.npz','data');cp(U/'results','data');cp(U/'scenes','data');cp(U/'RF_Surrogate_Package.zip','source');cp(U/'RESULTS_SUMMARY.md','results');cp(U/'predict_rf.py','source');files(U,'*.py','source')
task('10_RF_Surrogate_Followup','Start with RF_Surrogate_Followup_20261004.ipynb. The same 1,815 examples and room split were used to test specialized gain, delay and dominant-fraction heads. Gain MAE improved to 2.19 dB; delay error and latency worsened. The original fast model remains the baseline. saved_results includes the follow-up model, predictions and REVIEW_RESULTS.ipynb.')
nb('RF_Surrogate_Followup_20261004.ipynb');cp(DL/'dataset_arrays.npz','data');cp(V/'saved_results');files(V,'*.py','source')
task('11_Public_Dataset_Audit','Open Review_dataset_audit.ipynb for the saved audit. This task was carried out with Python scripts. Three sources were compared for measurement type, geometry and transmitter coverage. The DICHASUS hallway was selected for measured channel work. The indoor RSSI archive and campus station catalogue are included. The full campus raw release was outside this audit.')
aa=R/'dataset_search_20261027'
for p in aa.iterdir():
 if p.suffix in ['.py','.json','.csv','.zip','.txt'] or p.name=='SHORTLIST_AND_RECOMMENDATION.md':cp(p,'audit')
review('Review_dataset_audit.ipynb','Handover reader for the original script-based audit.',"""from pathlib import Path
import json
print(Path('audit/SHORTLIST_AND_RECOMMENDATION.md').read_text(encoding='utf-8'))
print('Indoor audit fields:', list(json.loads(Path('audit/indoor_archive_audit.json').read_text(encoding='utf-8'))))
""")
task('12_DICHASUS_Measured_Pilot','Start with RF3DGS_DICHASUS_01_Data_Audit.ipynb, then RF3DGS_DICHASUS_Measured_Pilot.ipynb. The dc41 pilot calibrated measured CSI and trained a transmitter-conditioned Gaussian renderer. Gaussian MSE was 0.00876 over 126 held-out records. A position-only MLP achieved 0.00538. The pilot scripts, calibration, target definition and plots are included. The raw recording is available from https://doi.org/10.18419/DARUS-3831 and the checkpoint was saved under MyDrive/RF3DGS_DICHASUS.')
nb('RF3DGS_DICHASUS_01_Data_Audit.ipynb');files(H,'*.ipynb','');files(H,'*.py','source')
for n in ['reftx-offsets-dichasus-dc41.json','target_definition.json','dcxx_catalog_audit.txt']:cp(H/n,'data')
for n in ['pilot_metrics.json','heldout_comparison.png','geometry_alignment.png','PILOT_REPORT.md']:cp(H/n,'results')
task('13_DICHASUS_Full_Hallway','For review, open RF3DGS_DCXX_Basic_Demo.ipynb first. The clean full pipeline and executed setup notebook cover 21 recordings, 426,864 raw records and five conditions. The full result JSON covers 29,035 test records. data/manifest.json identifies source recordings and checksums. The 224 GB raw public release is available by recording at https://doi.org/10.18419/DARUS-3831. Processed targets and checkpoint storage: MyDrive/RF3DGS_DICHASUS_DCXX.')
h=H/'full_dcxx';nb('RF3DGS_DICHASUS_DCXX_Full_Setup.ipynb')
for n in ['RF3DGS_DCXX_Basic_Demo.ipynb','RF3DGS_DICHASUS_DCXX_Full_Pipeline.ipynb']:cp(h/n)
for n in ['manifest.json','spec.json','geometry_report.json','calibrations.json','blend_inventory.json']:cp(h/n,'data')
for n in ['basic_demo_measured_vs_predicted.png','demo_results.json','EXPERIMENT_GUIDE.md']:cp(h/n,'results')
cp(DL/'full_results.json','results');files(h,'*.py','source')
task('14_Custom_Room_Dataset_Framework','Start with MyRoom_Visual_RF_Dataset.ipynb. A room video supplied 280 selected frames, of which 131 registered in one component. COLMAP and Nerfstudio produced a visual model; Blender was used to inspect and clean the mesh. The captured geometry still requires metric alignment. A separate dimension-based room produced 81 Sionna links. Open demo/rf_basic/dataset for the actual coefficients, delays and gain map. data/myroom.mp4 is the original personal room recording. The trained visual checkpoint is recorded in the linked Drive folder: https://drive.google.com/drive/folders/1d22AAa12z6L2BECoxMmB8jUiiDdfXM2d.')
nb('MyRoom_Visual_RF_Dataset.ipynb');cp(DL/'myroom.mp4','data');cp(B/'visual_review','data');cp(B/'basic_room','data')
for p in (B/'capture_cleanup').iterdir():
 if p.suffix in ['.ply','.blend','.json'] or p.name in ['door_review.jpg','bed_frame_review.jpg']:cp(p,'data/capture_cleanup')
files(B,'*.py','source');cp(B/'project_config.json','source');extract(zipfile.ZipFile(DL/'SHARE_DEMO_PACKAGE.zip'),'demo')
(O/'README.md').write_text('# Airtel internship technical handover\n\nTanisha Jain | 25 May to 20 November 2026\n\nOpen the README in the task you want to review. Original Colab notebooks retain their historical Drive paths and setup cells. Review the saved results before running training. The comparison and public-data audit include newly prepared review notebooks. Large remote-only artifacts are identified in the corresponding README.\n\n'+'\n'.join('- ['+n.replace('_',' ')+']('+n+'/README.md)' for n in tasks)+'\n',encoding='utf8')
for t in O.iterdir():
 if not t.is_dir():continue
 assert (t/'README.md').exists() and list(t.glob('*.ipynb'))
 for p in t.rglob('*.ipynb'):
  b=json.loads(p.read_bytes());assert b['nbformat']==4 and b['cells']
print('VERIFIED',len(tasks),'tasks',len(list(O.rglob('*.ipynb'))),'notebooks',sum(p.stat().st_size for p in O.rglob('*') if p.is_file()),'bytes',flush=True)

