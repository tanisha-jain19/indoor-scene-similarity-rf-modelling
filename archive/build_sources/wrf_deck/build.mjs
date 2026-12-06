import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const root='C:/Users/hp/OneDrive/Documents/ChatGPT/Airtel_Similarity';
const tmp=root+'/tmp/wrf_deck';
const skill='C:/Users/hp/.codex/plugins/cache/openai-primary-runtime/presentations/26.909.12148/skills/presentations';
const source='C:/Users/hp/Downloads/RF_Embedding_Similarities.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(source));
const C={navy:'#15324A',teal:'#2B6F77',body:'#25374A',muted:'#5E6F80',bg:'#F7F9FC',line:'#D7E2EA',green:'#F4FAFA',amber:'#FFFDF8'};
function text(s,t,x,y,w,h,size=20,bold=false,color=C.body){let z=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});z.text=t;z.text.style={typeface:'Aptos',fontSize:size,bold,color,autoFit:'none'};return z;}
function box(s,x,y,w,h,fill='#FFFFFF',line=C.line){return s.shapes.add({geometry:'roundRect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:line,width:1},borderRadius:12});}
function arrow(s,x,y,w=30,h=26){return s.shapes.add({geometry:'chevron',position:{left:x,top:y,width:w,height:h},fill:C.teal,line:{fill:'none',width:0}});}
function header(s,title,sub){text(s,title,58,42,1164,52,34,true,C.navy);text(s,sub,60,96,1160,34,17,false,C.muted);}
function banner(s,t,y=609){box(s,66,y,1148,49,C.navy,C.navy);text(s,t,84,y+10,1110,32,19,true,'#FFFFFF');}
function note(s,t){s.speakerNotes.textFrame.setText(t+'\n\nExperiment evidence: saved WRF-GS+.ipynb, cells 3, 7–9, https://colab.research.google.com/drive/1lAgtuO_5wLq38wdweBeyYr42GDgrjeUH ; local output/wrfgs_one_room/COMPLETED_RUN.md. Implementation: https://github.com/wenchaozheng/WRF-GSplus (commit e564f3184463717ae08660a8b7232c6318c73ca6). Sionna RT 1.2.1: https://github.com/NVlabs/sionna-rt/tree/v1.2.1.');}
async function img(s,file,x,y,w,h,crop){return s.images.add({blob:new Uint8Array(await fs.readFile(tmp+'/'+file)),contentType:'image/png',alt:file,position:{left:x,top:y,width:w,height:h},fit:'contain',...(crop?{crop}: {})});}
// Reuse all seven imported slides and their master; replace their content for this experiment.
for (const s of p.slides.items){s.shapes.deleteAll();for(const im of [...s.images.items])im.delete();s.background.fill=C.bg;}
const master=p.masters.getDefault();
if(master)for(const sh of master.shapes.items){if(String(sh.text).includes('RF Embedding Pipeline'))sh.text='WRF-GS+ | One-room experiment';}
const ss=p.slides.items;
// 1 — same large cover panel and five-stage flow as the reference.
{
let s=ss[0];box(s,58,62,1162,572);text(s,'WRF-GS+ RF Image Prediction\nOne-room implementation',82,151,1080,118,43,true,C.navy);
text(s,'From a furnished 3D room to predicted radio arrival-direction images',85,296,1080,38,23,false,C.muted);
const labels=['One room','600 Sionna\nRF images','Train\nWRF-GS+','Test 90\nnew positions','Save model\nand results'];
for(let i=0;i<5;i++){let x=86+i*214;box(s,x,415,169,76,i%2?C.green:'#F5F7FB');text(s,labels[i],x+12,430,149,48,19,true,C.navy);if(i<4)arrow(s,x+177,440,28,27);}
text(s,'Goal: predict the RF image for a new transmitter position in the same room.',86,548,1068,35,21,true,C.teal);
text(s,'Completed on Google Colab T4 • Adapted from the authors’ implementation',86,589,1070,27,17,false,C.muted);
note(s,'Simple explanation: Sionna acts as the teacher and WRF-GS+ is the student. The teacher computes how radio waves arrive at a fixed receiver for many transmitter locations. The student learns this mapping and then predicts RF images at withheld positions. This is a one-room simulated-data adaptation of the authors’ Gaussian model, deformation network and custom RF renderer. It is not a reproduction of the paper’s real-world benchmark. Earlier scene/RF embeddings compared whole rooms; this task learns a position-to-RF-image mapping within one room. The earlier embeddings were not model inputs.');
}
// 2 — reference image-led layout.
{
let s=ss[1];header(s,'1. Scene and radio setup','Input: the existing fullroom 3D scene, radio materials, and transmitter / receiver positions');
box(s,65,143,341,449);text(s,'One furnished room',84,164,301,35,24,true,C.teal);
text(s,'8.15 m × 5 m floor\nY-up coordinates; no ceiling mesh',84,210,303, sixty(66),19);
text(s,'600 transmitter (TX) positions\nOne fixed 4 × 4 receiver (RX)\nAll centres at height 1.2 m',84,292,305,100,20);
text(s,'Carrier: 3.5 GHz\nMaterials: concrete, wood, metal\nDirect path + ≤3 specular bounces',84,409,305,113,19);
text(s,'TX = radio source   RX = listener',84,550,305,30,16,false,C.muted);
await img(s,'room_plan.png',433,144,781,475);
text(s,'Simulation scope: no diffraction, transmission or diffuse scattering. Shading shows object footprints.',67,643,1147,30,17,false,C.muted);
note(s,'Geometry: existing fullroom mesh, approximately 8.15 × 5 m, Y-up, with furniture and walls; no ceiling mesh. Simplified radio materials: concrete for walls/floor/pillar, wood for furniture including pillow, metal for TV. RX at [0.85, 1.2, -4.2] m, 4×4 planar array with half-wavelength spacing, isotropic vertically polarized elements and zero orientation (array in YZ plane). 600 TX coordinates sampled at Y=1.2 m with seed 2026, conservative intersection checks, 0.15 m minimum TX separation and 0.7 m separation from RX. LOS and specular reflections up to depth 3; excluded diffraction, transmission/refraction and diffuse scattering. Top-down plot is the actual saved room_plan.png from notebook cell 3. Projected furniture footprints can overlap plotted points because antennas are at a fixed height above some furniture.');
}
// 3 — three panels matching the reference conceptual slide.
{
let s=ss[2];header(s,'2. What is an RF image—and what does the model learn?','Each image describes the directions from which radio energy reaches the fixed receiver.');
const xs=[67,456,845];for(const x of xs)box(s,x,150,368,420);
text(s,'A. Build the reference',86,174,329,39,24,true,C.teal);
text(s,'Sionna traces radio paths\nthrough the room.\n\nCombine path amplitude + phase\nat the receiver’s 16 antennas.\n\nScan arrival directions using\nBartlett beamforming.',86,230,327,286,21);
text(s,'B. Form an RF image',475,174,329,39,24,true,C.teal);
text(s,'90 × 360 angular power map\n\nHorizontal: longitude / azimuth\nVertical: latitude / elevation\n\nBright = stronger relative energy\nNormalize each image to peak 1.',475,230,327,286,21);
text(s,'C. Learn the mapping',864,174,329,39,24,true,C.teal);
text(s,'Input: TX position relative to RX\n\nLearned 3D Gaussian blobs +\nposition-dependent deformation\n\nRF renderer produces a map.\nTraining adjusts it to match\nthe Sionna reference image.',864,230,327,298,21);
banner(s,'At inference: new TX position → trained WRF-GS+ → predicted 90 × 360 RF image');
note(s,'Saved dataset: TX array shape (600,3), RF targets shape (600,90,360). The existing 600 Sionna images were reused and verified rather than generated again during the final resumed run. Complex baseband path coefficients, including carrier phase, are coherently summed at each antenna. Bartlett steering evaluates angular power over a full sphere. Renderer coordinates use longitude atan2(x,z), range -180° to 180°, and latitude asin(y/r), range -90° to 90°. Each image is linear power divided by its own maximum; these are relative directional patterns, not absolute RSSI/dBm or photographs/room occupancy maps. A planar array can produce front–back ambiguity and mirrored peaks. WRF-GS+ uses TX coordinates relative to RX, cast to float32, learned virtual Gaussian parameters, deformation network and authors’ RF CUDA renderer. The room mesh is used by Sionna; it is not supplied as a scene embedding to the trained model. Gaussians are virtual representation elements and need not lie within the physical room.');
}
// 4 — training and checks.
{
let s=ss[3];header(s,'3. Train, select, reload—and validate','Separate training examples, model-selection examples and a final untouched test set.');
const xs=[67,458,849], nums=['420 training','90 validation','90 final test'], desc=['Learn the mapping','Choose the best checkpoint','Measure unseen-position results'];
for(let i=0;i<3;i++){box(s,xs[i],148,364,100,i===1?C.amber:C.green);text(s,nums[i],xs[i]+18,165,329,36,28,true,C.navy);text(s,desc[i],xs[i]+18,209,329,29,18,false,C.muted);}
box(s,67,275,558,292);text(s,'Training and selection',87,295,516,35,24,true,C.teal);
text(s,'• 8,000 initial Gaussians; growth capped at 16,000\n• 10,000 updates on a Colab T4 GPU\n• Loss: 0.8 × L1 + 0.2 × (1 − SSIM)\n• Validate every 500 updates; select lowest MAE\n• Best checkpoint: update 5,000',87,345,516,204,20);
box(s,650,275,563,292);text(s,'Validation checks performed',670,295,522,35,24,true,C.teal);
text(s,'• Dataset finite, dimensions and hashes verified\n• Direct-path analytic check: MAE ≈ 2.8 × 10⁻⁸\n• One pilot with doubled rays: image MAE = 0\n• CUDA forward / backward + both optimizers pass\n• Reload both model parts in a fresh test process',670,345,522,204,20);
banner(s,'The test set evaluates prediction at new TX positions—not a new room or receiver.');
note(s,'Splits are unique: 420 train, 90 validation, 90 test. Test data are not used for checkpoint selection. Validation selects iteration 5000 by MAE, not the final iteration nor the highest SSIM. This adapted run performs 10,000 updates; it is not the authors’ full benchmark training schedule. Training took 272.43349 seconds (excludes setup and dataset generation). Initial virtual Gaussians 8,000, capped at 16,000. Checkpoints include Gaussian and deformation network weights, optimizer states and RNG state. Final evaluation starts in a separate process and restores both model parts, then predicts all 90 held-out TX positions. Analytic direct-path spectrum MAE = 2.7958037662756396e-08. Doubled-ray pilot check used one sample and the same seed (MAE 0); this is limited numerical consistency evidence, not proof of physical realism. Three CPU numerical tests passed. CUDA smoke-test losses: 0.4048576, 0.3820214, 0.3575767, with gradients for both learned components. Environment: Python 3.11, PyTorch 2.6.0+cu124, Sionna RT 1.2.1, T4 GPU; GCC 12 resolved CUDA build compatibility. Other corrections exposed subprocess errors, fixed PATH/compiler selection, removed unsupported normals argument and cast TX arrays to float32.');
}
// 5 — actual visual comparison. Crop only the first two complete sample rows.
{
let s=ss[4];header(s,'4. Actual output: predicted RF images','Two of the six saved examples; all 90 held-out positions are included in the numerical evaluation.');
box(s,65,144,1148,403);
await img(s,'comparison_two_rows.png',78,154,1122,375);
text(s,'Read left → right: Sionna reference  |  WRF-GS+ prediction  |  absolute pixel error',83,559,1110,30,21,true,C.navy);
text(s,'TX 454: dominant lobes closely match.  TX 510: dominant lobes match, but weaker structures are missed.',83,602,1110,49,20);
text(s,'All maps use the same 0–1 colour range: purple = low, yellow = high. Axes are arrival angles in degrees.',83,652,1110,27,16,false,C.muted);
note(s,'Actual saved comparisons.png, first two rows of six deterministically spaced test examples (TX 454 and TX 510). Cropping keeps all three columns and axes for those two rows. The full six-row source is included as a companion PNG. Columns are Sionna target, predicted RF angular image, and absolute element-wise difference. All plots have fixed vmin=0, vmax=1; dark error maps indicate small normalized errors, but the fixed range can make subtle errors harder to see. Sample 454 shows close agreement of main lobes. Sample 510 visibly misses weaker structures, despite capturing strong lobes. These examples illustrate behavior; aggregate test metrics on the next slide provide the 90-sample comparison. No RF image here is AI-generated or an illustrative placeholder.');
}
// 6 — native, editable evidence table.
{
let s=ss[5];header(s,'5. Final test results: better than both simple baselines','Same 90 test positions, same Sionna references, same image scale and metrics.');
const vals=[['Method','MAE ↓','SSIM ↑'],['WRF-GS+ (best checkpoint)','0.018261','0.862078'],['Nearest training-position image','0.020114','0.845950'],['Mean of training images','0.049067','0.647438']];
let tb=s.tables.add({rows:4,columns:3,left:67,top:158,width:1146,height:245,columnWidths:[658,244,244],values:vals});
tb.borders.assign({fill:C.line,width:1,style:'solid'});
for(let r=0;r<4;r++){tb.rows[r].height=r===0?57:62;for(let c=0;c<3;c++){let ce=tb.getCell(r,c);ce.fill=r===0?C.navy:(r===1?C.green:'#FFFFFF');ce.text.style={typeface:'Aptos',fontSize:22,bold:r<2,color:r===0?'#FFFFFF':C.body};}}
text(s,'MAE: average pixel error; lower is better.      SSIM: image-structure similarity; higher is better.',71,427,1138,33,20,false,C.muted);
box(s,67,480,553,108,C.green);text(s,'9.2% lower MAE',87,494,511,38,30,true,C.teal);text(s,'than copying the nearest training-position image',87,544,511,29,19);
box(s,645,480,568,108);text(s,'7.49 ms per RF image',665,494,528,38,30,true,C.teal);text(s,'Median warmed GPU model + renderer time',665,544,528,29,19);
text(s,'Scores are not accuracy percentages. Timing excludes setup / data loading; no Sionna speedup benchmark.',70,624,1140,39,18,false,C.muted);
note(s,'Full-precision results: WRF-GS+ MAE 0.018260778861844705, SSIM 0.8620782315625962; nearest training-position baseline MAE 0.020114465044268098, SSIM 0.8459503626110277; mean training-image baseline MAE 0.049067460952533615, SSIM 0.6474381531623805. Baseline 1 returns the training RF image whose TX coordinates are nearest to the test TX. Baseline 2 returns the average of training images for every test TX. Neither uses test targets for prediction. Relative MAE improvement against nearest copying is (0.020114465044268098 - 0.018260778861844705) / 0.020114465044268098 × 100 ≈ 9.2%. Median warmed model/render inference 7.49051149978186 ms on T4. This excludes end-to-end setup and is not a measured speedup over Sionna. No RF3DGS benchmark was run. MAE and SSIM are normalized-image metrics, not percentage accuracy.');
}
// 7 — final scope and handoff.
{
let s=ss[6];header(s,'6. What we achieved—and what to share','A working, saved one-room WRF-GS+ adaptation with held-out RF-image predictions.');
box(s,67,146,548,324,C.green);text(s,'Expected → obtained',87,168,507,38,25,true,C.teal);
text(s,'A model for one room → trained + saved\n\nRF images for new TX positions → 90 predictions\n\nEvidence of quality → images, errors and baselines\n\nReusable experiment → checkpoints + corrected code',87,225,510,220,20);
box(s,646,146,567,324);text(s,'Share with sir',666,168,525,38,25,true,C.teal);
text(s,'1. This PPT + full comparison figure\n2. Mentor report + metrics / summary files\n3. Colab notebook and source package\n4. Results ZIP, including best.pt and predictions.npy',666,224,526,165,20);
text(s,'Drive: MyDrive/WRFGS_fullroom_results.zip\nDetailed files: MyDrive/WRFGS_fullroom/',666,409,525,48,16,false,C.muted);
box(s,67,496,1146,80,C.amber,'#E7D9B0');text(s,'Scope: one simulated room, one fixed RX and one TX height; relative RF patterns.\nAbsolute received power, real-world transfer and new-room generalization remain untested.',86,510,1105,58,20);
banner(s,'Earlier work: compare rooms using embeddings.  This work: predict RF images within one room.',607);
note(s,'Suggested message to mentor: “I implemented a WRF-GS+ adaptation on our fullroom Sionna data. I trained on 420 transmitter positions, used 90 for validation and tested on 90 unseen positions. The selected model achieved test MAE 0.0183 and SSIM 0.862, outperforming nearest-position copying and the training-mean baseline. RF predictions, error plots, metrics, checkpoints and the corrected code are saved.”\nSaved outputs: model/best.pt and last.pt, model/history.csv and training_status.json; evaluation/predictions.npy, test_indices.npy, metrics.csv, summary.json, comparisons.png, validation_curve.png, mentor_report.md; EXPLAIN_TO_MENTOR.md, RESULTS_MANIFEST.json, radio dataset and corrected WRF source package. Archive was verified with zip.testzip(), size 139216981 bytes, 1237 saved files before manifest. Dataset and model SHA-256 recorded. The PPT is a concise presentation; the detailed report and archive provide reproducibility. Next sensible research steps, not completed results: more transmitter heights, receiver locations and scenes; direct RF3DGS comparison under the same split; absolute-power calibration and real measurements.');
}
function sixty(x){return x;}
// Match the template footer while keeping imported master/theme.
for(let i=0;i<7;i++){let s=ss[i];box(s,39,683,355,30,C.bg,C.bg);text(s,'WRF-GS+ | One-room experiment',52,691,347,21,12,false,'#7A8794');text(s,String(i+1),1201,691,35,21,12,false,'#7A8794');}
await fs.mkdir(root+'/output/wrfgs_one_room',{recursive:true});
const candidate=tmp+'/candidate.pptx';
await (await PresentationFile.exportPptx(p)).save(candidate);
const {finalizePresentation}=await import(pathToFileURL(skill+'/container_tools/artifact_tool_utils.mjs').href);
const final=root+'/output/wrfgs_one_room/WRFGS_One_Room_Final.pptx';
const sha=crypto.createHash('sha256').update(await fs.readFile(source)).digest('hex');
const result=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:'C:/Users/hp/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','6'],explicitTotalSlideCount:7,requiredNativeTableOwnerSlides:[6],fontPolicy:{basis:'reference',families:['Aptos'],referencePath:source,referenceSha256:sha},verifyArtifactToolImport:true,receiptPath:tmp+'/validation-final.json'});
console.log(JSON.stringify(result));
const finalP=await PresentationFile.importPptx(await FileBlob.load(final));
for(let i=0;i<7;i++){const b=await finalP.slides.items[i].export({format:'png',scale:1});await fs.writeFile(tmp+`/final-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));}
await fs.copyFile(tmp+'/comparisons.png',root+'/output/wrfgs_one_room/WRFGS_RF_Image_Comparisons.png');
console.log('DONE '+final);

