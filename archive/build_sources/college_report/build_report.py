from pathlib import Path
import re, shutil, json, csv, hashlib, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/college_report'
OUT.mkdir(parents=True,exist_ok=True)
FIG=OUT/'figures'; FIG.mkdir(exist_ok=True)
for f in (ROOT/'output/internship_report/figures').iterdir():
    if f.is_file(): shutil.copy2(f,FIG/f.name)
old=(ROOT/'output/internship_report/report.tex').read_text(encoding='utf-8')
blocks=[(m[1],m[2]) for m in re.finditer(r'\\subsection\{([^}]+)\}(.*?)(?=\\subsection\{|\\section\{|\\end\{document\})',old,re.S)]
parts=[]; provenance=[]
credits={
 'clip':('Radford et al., 2021','https://arxiv.org/abs/2103.00020'),
 'dino':('Oquab et al., 2023','https://arxiv.org/abs/2304.07193'),
 'sionna':('NVIDIA, 2026','https://nvlabs.github.io/sionna/rt/'),
 'gaussian':('Kerbl et al., 2023','https://arxiv.org/abs/2308.04079'),
 'rf3dgs':('Zhang et al., 2024','https://arxiv.org/abs/2411.19420'),
 'wrfgs':('Wen et al., 2025','https://doi.org/10.1109/TWC.2025.3631663'),
 'sklearn':('Scikit-learn Developers, n.d.','https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.ExtraTreesRegressor.html'),
 'dichasus':('University of Stuttgart, n.d.','https://doi.org/10.18419/DARUS-3831'),
 'calibration':('NVlabs, n.d.','https://github.com/NVlabs/diff-rt-calibration'),
 'colmap':('Schoenberger and Frahm, 2016','https://colmap.github.io/'),
 'nerfstudio':('Nerfstudio Contributors, n.d.','https://docs.nerf.studio/')}
def esc(x):
    s=str(x)
    s=s.replace('×',' x ').replace('–','--').replace('—','---').replace('’',"'").replace('“','``').replace('”',"''").replace('°',' degrees')
    return ''.join({'&':r'\&','%':r'\%','_':r'\_','#':r'\#','$':r'\$','{':r'\{','}':r'\}'}.get(c,c) for c in s)
def raw(s):parts.append(s+'\n')
def p(s):
    s=esc(s)
    s=re.sub(r'\[@([a-z0-9,]+)\]',lambda m:'('+ '; '.join(r'\href{'+credits[k][1]+'}{'+esc(credits[k][0])+'}' for k in m[1].split(','))+')',s)
    raw(s+'\n')
def chapter(t): raw(r'\chapter{'+esc(t)+'}')
def section(t):raw(r'\section{'+esc(t)+'}')
def sub(t):raw(r'\subsection{'+esc(t)+'}')
def table(caption,heads,rows,widths=None):
    n=len(heads)
    cols=widths or ['X']*n
    placement='H' if caption in {'Design decisions and their consequences','Primary local implementation and result locations','Role of existing methods and the local implementation'} else '!htbp'
    raw(r'\begin{table}['+placement+r']\centering\caption{'+esc(caption)+r'}\renewcommand{\arraystretch}{1.12}\begin{tabularx}{\linewidth}{'+''.join(r'>{\raggedright\arraybackslash}'+w for w in cols)+r'}\toprule')
    raw(' & '.join(r'\textbf{'+esc(h)+'}' for h in heads)+r'\\\midrule')
    labels={'fullyfurnishedroom':'furnished room','nopartitionroom':'no-partition room','nochairroom':'no-chair room','nosofaroom':'no-sofa room','nobedroom':'no-bed room','fullroom':'full room','north_west_blocker_58dB':'NW blocker 58 dB','north_west_blocker_66dB':'NW blocker 66 dB','south_west_blocker_58dB':'SW blocker 58 dB'}
    for row in rows:
        cells=[]
        for value in row:
            value=str(value)
            for k,v in labels.items():value=value.replace(k,v)
            cells.append(esc(value).replace(r'\_',r'\_\allowbreak '))
        raw(' & '.join(cells)+r'\\')
    raw(r'\bottomrule\end{tabularx}\end{table}')
def data(i,caption):
    matches=re.findall(r'\\begin\{tabular\}\{[^}]+\}(.*?)\\end\{tabular\}',blocks[i][1],re.S)
    for match in matches:
        content=re.sub(r'\\(toprule|midrule|bottomrule)','',match)
        rows=[r.strip() for r in content.split(r'\\') if r.strip()]
        rows=[[x.strip().replace(r'\_', '_').replace(r'\%', '%').replace(r'$^\circ$', ' deg') for x in r.split('&')] for r in rows]
        table(caption,rows[0],rows[1:])
    provenance.append({'type':'table','source_subsection':blocks[i][0],'source':'output/internship_report/report.tex','caption':caption})
def fig(name,caption,height='.46'):
    if name=='fig17.png':height='.32'
    if name=='fig18.png':height='.36'
    placement='H' if name=='fig18.png' else '!htbp'
    raw(r'\begin{figure}['+placement+r']\centering\includegraphics[width=\linewidth,height='+height+r'\textheight,keepaspectratio]{figures/'+name+r'}\caption{'+esc(caption)+r'}\end{figure}')
    provenance.append({'type':'figure','file':name,'caption':caption,'source':'archived internship output' if name in [x.name for x in (ROOT/'output/internship_report/figures').iterdir()] else 'new explanatory diagram'})
def diagram(name,labels,title):
    n=len(labels); im=Image.new('RGB',(1500,n*235+30),'white'); draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',36)
    for i,lab in enumerate(labels):
        y=i*235+15
        draw.rounded_rectangle((30,y,1470,y+175),radius=15,fill='#f3f5f7',outline='#334155',width=3)
        box=draw.multiline_textbbox((0,0),lab,font=font,align='center',spacing=7)
        draw.multiline_text((750-(box[2]-box[0])/2,y+85-(box[3]-box[1])/2),lab,font=font,fill='#111827',align='center',spacing=7)
        if i<n-1:
            draw.line((750,y+180,750,y+222),fill='#334155',width=4)
            draw.polygon([(739,y+212),(761,y+212),(750,y+229)],fill='#334155')
    im.save(FIG/name,dpi=(240,240))

diagram('project_flow.png',['Room images and object coordinates\nCompare appearance and layout','Sionna path observations\nCompare layout descriptors with RF behaviour','Learned prediction\nDirectional maps and link descriptors','Measured hallway evaluation\nCalibrated targets and simpler baselines','Reusable room-data workflow\nCapture review, metric geometry and RF export'],'')
diagram('use_cases.png',['Project engineer\nPrepare room variants and valid endpoint positions','Experiment operator\nGenerate labels, train and select models','Evaluator\nCompare withheld outputs with fixed baselines','Mentor or next developer\nReload artifacts and repeat a documented query'],'')
diagram('surrogate_sequence.png',['Caller supplies scene, TX and RX\nLoad geometry and trained bundle once','Check coordinate validity and clearance\nBuild geometry-only features','Apply saved preprocessing and regressor\nRestore descriptor units','Return 16 values and elapsed query time\nKeep startup time separate'],'')
diagram('measured_flow.png',['Recording and matching calibration\nCheck identity, sizes and finite values','Calibrated channel observations\nConstruct two array-specific beam maps','Spatial grouping and guard exclusions\nFit normalization on training records','Gaussian model and simple baselines\nSelect using validation records','Held-out metrics and independent reload\nSave predictions with original record identifiers'],'')
diagram('capture_flow.png',['Room video\nSelect sharp frames and preserve timestamps','COLMAP and Nerfstudio\nRegister cameras and fit visual appearance','Mesh export and Blender review\nInspect artifacts and remove unusable fragments','Metric geometry acceptance gate\nVerify landmarks, scale, boundaries and materials','Sionna export and link dataset\nRun only with accepted geometry\nCurrent RF demonstration uses supplied dimensions'],'')

def uml_diagrams():
    font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',32)
    bold=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf',34)
    def label(d,xy,s,f=font):d.multiline_text(xy,s,font=f,fill='#111827',align='center',anchor='mm',spacing=8)
    def arrow(d,a,b):
        import math
        d.line((a,b),fill='#334155',width=3)
        th=math.atan2(b[1]-a[1],b[0]-a[0]); rr=17
        d.polygon([b,(b[0]-rr*math.cos(th-.5),b[1]-rr*math.sin(th-.5)),(b[0]-rr*math.cos(th+.5),b[1]-rr*math.sin(th+.5))],fill='#334155')
    im=Image.new('RGB',(1600,1120),'white');d=ImageDraw.Draw(im)
    d.rectangle((480,40,1570,1080),outline='#334155',width=3);label(d,(1025,85),'Indoor RF experiment software',bold)
    for x,y,txt in [(180,280,'Project engineer'),(180,820,'Evaluator / mentor')]:
        d.ellipse((x-24,y-84,x+24,y-36),outline='#334155',width=3);d.line((x,y-36,x,y+34),fill='#334155',width=3);d.line((x-45,y-8,x+45,y-8),fill='#334155',width=3);d.line((x,y+34,x-38,y+83),fill='#334155',width=3);d.line((x,y+34,x+38,y+83),fill='#334155',width=3);label(d,(x,y+130),txt)
    cases=[(650,155,1450,275,'Prepare scenes and queries'),(650,325,1450,445,'Generate reference targets'),(650,495,1450,615,'Train and select model'),(650,665,1450,785,'Evaluate and compare baselines'),(650,835,1450,955,'Reload and inspect artifacts')]
    for x1,y1,x2,y2,t in cases:d.ellipse((x1,y1,x2,y2),outline='#334155',width=3);label(d,((x1+x2)/2,(y1+y2)/2),t)
    for a,b in [((225,270),(650,215)),((225,270),(650,385)),((225,270),(650,555)),((225,810),(650,725)),((225,810),(650,895))]:d.line((a,b),fill='#64748b',width=3)
    im.save(FIG/'use_cases.png',dpi=(240,240))
    im=Image.new('RGB',(1600,1130),'white');d=ImageDraw.Draw(im)
    xs=[140,565,1030,1470];names=['Caller','RFSession','Feature builder','Saved model']
    for x,t in zip(xs,names):
        d.rectangle((x-120,30,x+120,110),outline='#334155',width=3);label(d,(x,70),t)
        for yy in range(120,1080,26):d.line((x,yy,x,yy+12),fill='#94a3b8',width=2)
    events=[(0,1,215,'predict(TX, RX)'),(1,2,360,'validate and build features'),(2,1,505,'ordered feature row'),(1,3,650,'apply saved transformations'),(3,1,795,'restore descriptor units'),(1,0,950,'16 named values + query time')]
    for a,b,y,t in events:arrow(d,(xs[a],y),(xs[b],y));label(d,((xs[a]+xs[b])/2,y-40),t)
    im.save(FIG/'surrogate_sequence.png',dpi=(240,240))
    im=Image.new('RGB',(1600,1230),'white');d=ImageDraw.Draw(im)
    boxes=[(70,70,700,360,'Scene configuration','scene_id; frame; materials'),(900,70,1530,360,'Query','query_id; TX; RX; split'),(70,780,700,1090,'Model run','run_id; settings; checkpoint'),(900,780,1530,1090,'Prediction','query_id; run_id; values')]
    for x1,y1,x2,y2,t,fields in boxes:
        d.rectangle((x1,y1,x2,y2),outline='#334155',width=3);d.line((x1,y1+100,x2,y1+100),fill='#334155',width=2);label(d,((x1+x2)/2,y1+50),t,bold);label(d,((x1+x2)/2,y1+190),fields)
    arrow(d,(700,215),(900,215));label(d,(800,165),'1 : many')
    arrow(d,(700,935),(900,935));label(d,(800,885),'1 : many')
    arrow(d,(1215,360),(1215,780));label(d,(1370,570),'1 : many')
    label(d,(490,580),'Logical file relationships\nCSV / JSON / NPZ / model bundles')
    im.save(FIG/'data_model.png',dpi=(240,240))
uml_diagrams()

raw(r'''\documentclass[12pt,a4paper,oneside]{report}
\usepackage[left=1.5in,right=1.25in,top=1in,bottom=1in]{geometry}
\usepackage{fontspec}
\setmainfont{Times New Roman}
\setsansfont{Times New Roman}
\usepackage{setspace,graphicx,booktabs,tabularx,array,amsmath,amssymb,float,placeins,titlesec,longtable}
\usepackage[hidelinks,unicode]{hyperref}
\hypersetup{pdftitle={Indoor Scene Similarity and Radio Propagation Modelling},pdfauthor={Tanisha Jain}}
\onehalfspacing
\titleformat{\chapter}[hang]{\normalfont\bfseries\fontsize{12}{18}\selectfont}{Chapter \thechapter}{0.6em}{}
\titlespacing*{\chapter}{0pt}{0pt}{18pt}
\titleformat{\section}{\normalfont\bfseries\fontsize{12}{18}\selectfont}{\thesection}{0.5em}{}
\titleformat{\subsection}{\normalfont\bfseries\fontsize{12}{18}\selectfont}{\thesubsection}{0.5em}{}
\titlespacing*{\section}{0pt}{10pt}{5pt}
\titlespacing*{\subsection}{0pt}{8pt}{4pt}
\setlength{\parindent}{0pt}
\setlength{\parskip}{3pt}
\setlength{\LTleft}{0pt}
\setlength{\LTright}{0pt}
\setlength{\LTpre}{8pt}
\setlength{\LTpost}{8pt}
\setlength{\textfloatsep}{12pt}
\setlength{\floatsep}{12pt}
\setlength{\intextsep}{12pt}
\setcounter{topnumber}{3}
\setcounter{bottomnumber}{2}
\setcounter{totalnumber}{5}
\renewcommand{\topfraction}{.95}
\renewcommand{\bottomfraction}{.8}
\renewcommand{\textfraction}{.05}
\renewcommand{\floatpagefraction}{.95}
\setlength{\emergencystretch}{2em}
\setcounter{tocdepth}{1}
\setcounter{secnumdepth}{2}
\renewcommand{\arraystretch}{1.12}
\raggedbottom
\makeatletter
\setlength{\@fptop}{0pt}
\setlength{\@fpsep}{18pt}
\setlength{\@fpbot}{0pt plus 1fil}
\makeatother
\pagestyle{plain}
\begin{document}
\pagenumbering{roman}
\begin{titlepage}\thispagestyle{empty}\centering
{\bfseries Indoor Scene Similarity and Radio Propagation Modelling\par}
\vspace{1cm}
Project Report\par
\vspace{.6cm}
Submitted by\par
\textbf{Tanisha Jain}\par
BTBTC23123\par
\vspace{.6cm}
For the award of the degree of\par
\textbf{B.Tech (Computer Science)}\par
\vspace{.8cm}
Under the supervision of\par
\textbf{Mr. Alok Mathur}\par
General Manager\par
Airtel Digital, Bangalore\par
\vspace{.7cm}
Internship at Airtel Digital\par
Data Science Team, Gurugram\par
25 May 2026 -- 20 November 2026\par
\vspace{.6cm}
\includegraphics[width=3cm,height=3cm,keepaspectratio]{figures/banasthali_monogram.jpg}\par
\vfill
Faculty of Mathematics and Computing\par
Banasthali Vidyapith\par
Banasthali -- 304022, Rajasthan\par
Session 2026--2027\par
\end{titlepage}
\chapter*{Project Certificate}
\addcontentsline{toc}{chapter}{Project Certificate}
\vspace*{3cm}
\begin{center}Reserved for the signed project certificate on company letterhead.\end{center}
\vfill
\clearpage
\chapter*{Internship Completion Certificate}
\addcontentsline{toc}{chapter}{Internship Completion Certificate}
\vspace*{3cm}
\begin{center}Reserved for the internship completion certificate issued by the company.\end{center}
\vfill\clearpage
\chapter*{Abstract}\addcontentsline{toc}{chapter}{Abstract}
''')
p('This project was carried out during a six-month internship in the Data Science Team at Airtel Digital. It examined how indoor environments can be represented for radio propagation analysis and developed software workflows for comparing rooms, predicting radio descriptors, evaluating directional radio maps, and preparing data from a new room.')
p('The work began with visual and coordinate descriptions of controlled room variants. These descriptions were compared with radio-frequency summaries generated using Sionna. Across eleven configurations, the agreement between structural and RF similarity was weak, which limited the use of layout similarity as a direct substitute for radio information. The prediction stage therefore used endpoint positions and more task-specific inputs. A WRF-GS+ adaptation predicted normalized directional maps at withheld transmitter positions, while a geometry-based surrogate estimated sixteen simulated link descriptors. The original fast surrogate achieved a path-gain mean absolute error of 2.664 dB on 320 test links; delay prediction remained substantially less reliable.')
p('The evaluation was extended to calibrated DICHASUS hallway measurements using a transmitter-conditioned Gaussian renderer and simple reference models. A position-only neural network was stronger than the Gaussian adaptation in the pilot, showing the importance of baseline comparisons. The final workstream processed a room video, reviewed reconstructed geometry, and generated an 81-link RF demonstration using a room with supplied dimensions. The captured mesh still required metric scale verification. The deliverables comprise experiment pipelines, saved outputs, prediction interfaces, validation records, and a reusable data-preparation workflow. Their usefulness is tied to the documented simulation, geometry, and measurement conditions.')
raw(r'\chapter*{Acknowledgement}\addcontentsline{toc}{chapter}{Acknowledgement}')
p('I am grateful to Mr. Alok Mathur, General Manager, Airtel Digital, for supervising my internship and guiding the direction of the project. His feedback helped me connect the early room-similarity experiments with the later work on RF prediction, measured data, and a reusable room-data framework.')
p('I sincerely thank Mr. Aditya Jain, Lead Data Scientist and Head of the Data Science Team, for his support as my reporting manager. I appreciate the opportunity to work with the Data Science Team at Airtel Digital, Gurugram, and to develop practical experience in implementing algorithms, inspecting results, and documenting experimental limitations.')
p('I thank the Faculty of Mathematics and Computing, Banasthali Vidyapith, for including the internship in the seventh-semester curriculum and providing the opportunity to present this work. I also acknowledge the researchers, dataset contributors, and open-source developers whose methods, software, and public measurements supported the implementation.')
raw(r'\clearpage{\setlength{\parskip}{0pt}\tableofcontents}\clearpage\listoffigures\clearpage\listoftables\clearpage')
raw(r'\chapter*{Abbreviations}\addcontentsline{toc}{chapter}{Abbreviations}')
table('Abbreviations used in the report',['Term','Meaning'],[['RF','Radio frequency'],['TX / RX','Transmitter / receiver'],['CSI','Channel state information'],['LOS','Line of sight'],['MLP','Multilayer perceptron'],['MAE / MSE','Mean absolute / squared error'],['SSIM','Structural similarity index'],['PSNR','Peak signal-to-noise ratio'],['SfM','Structure from motion'],['SRS / SDS','Software requirements / design specification'],['CBF','Conventional beamforming'],['TSDF','Truncated signed distance function']])
raw(r'\clearpage\pagenumbering{arabic}')

chapter('Introduction and Objectives')
section('Internship context')
p('I worked as a Project Intern in the Data Science Team at Airtel Digital, Gurugram, from 25 May to 20 November 2026. The internship formed part of the seventh-semester curriculum of B.Tech (Computer Science) at Banasthali Vidyapith. Mr. Alok Mathur, General Manager, Airtel Digital, Bangalore, supervised the internship. Mr. Aditya Jain, Lead Data Scientist and Head of the Data Science Team, was my reporting manager.')
p('The project combined software implementation with experimental evaluation. Its subject was the relationship between indoor scene descriptions and radio propagation. The practical work included scene preparation, numerical feature construction, simulation, model adaptation, prediction, measured-data processing, and visual reconstruction. Each stage produced reusable inputs or raised a question that informed a later stage. This report presents those stages through their requirements, design, implementation, tests, and observed results.')
section('Problem statement')
p('An indoor radio channel depends on more than the visible appearance of a room. The transmitter and receiver positions determine which surfaces can contribute direct or reflected paths. Object placement, material properties, and the radio configuration also affect the result. A room image may look almost unchanged after furniture moves, although a particular link encounters a different obstruction or reflection. Conversely, two visually different rooms can share some radio characteristics at selected positions.')
p('The initial problem was to investigate whether a compact description of room layout could indicate similarity in radio behaviour. If such a relationship were reliable, existing radio information might help guide analysis of a related configuration. The work therefore needed separate descriptions of geometry and RF behaviour, a consistent way to compare room identities, and numerical evidence about agreement between the descriptions. It also needed a way to inspect exceptions rather than depend only on a coloured similarity matrix.')
p('As the limits of room-level comparison became clearer, the software problem expanded to prediction at specified endpoints. Two output types were investigated: a small collection of link descriptors and an image describing relative power by direction. A final practical question concerned data preparation: how could a future user produce suitable geometry and RF inputs for a new room?')
section('Project objectives')
table('Objectives and the evidence used to assess them',['Objective','Expected evidence'],[['Represent indoor configurations','Rendered views, ordered coordinates and descriptor matrices'],['Compare layout and RF similarity','Matched room pairs, correlations and receiver sensitivity'],['Predict directional RF maps','Withheld-position outputs and baseline comparisons'],['Estimate link descriptors efficiently','Errors in physical units and matched query timings'],['Evaluate measured observations','Calibrated targets, spatial splits and independent inference'],['Prepare reusable room inputs','Capture review, dimensioned RF scene and validated link export']])
p('These objectives do not assume that every proposed method will outperform a simpler alternative. An objective is addressed by implementing the workflow, defining a fair comparison, and interpreting its outcome. For example, finding weak agreement between layout and RF similarity is useful because it identifies a limitation of the proposed shortcut. Similarly, a failed model improvement should remain in the account when it changes the recommended handover model.')
section('Scope and boundaries')
p('The controlled scene collection consists of variants of a shared indoor enclosure. The original RF-similarity analysis and the surrogate experiments use this room family. Holding out a furniture configuration tests a narrower setting than holding out a completely different building. The one-room WRF-GS+ experiment uses one fixed receiver and a fixed transmitter height. Its target is a normalized directional image, so its scores do not establish calibrated received power.')
p('The measured-data work uses tracked transmitter positions and the original two fixed receiver arrays in a known hallway. The room-capture stage evaluates visual reconstruction separately from RF data generation. The RF demonstration uses explicit room dimensions because the captured mesh has no verified metric scale. There is no claim of a deployed network-planning service, a calibrated digital twin, or successful transfer to arbitrary buildings.')
section('Progression across the internship')
fig('project_flow.png','Logical progression of the internship. Later stages address limitations or input needs identified during earlier work.','.55')
p('The starting point was a description of the environment: images capture appearance, and object coordinates capture a simplified layout. The second stage introduced an independent description based on simulated radio paths. Comparing those descriptions showed why a general room-similarity score could not answer every link-specific question. The prediction experiments consequently supplied position and task-specific information rather than relying on a layout score alone.')
p('Simulated labels offered controlled experiments, but they left an important gap: performance against synthetic references did not establish performance on measured channels. The hallway work addressed that gap through calibrated observations and new evaluation rules. Finally, the new-room workflow returned to the input side. Predictions depend on trustworthy geometry and units, so capture quality and metric alignment became explicit acceptance conditions.')
data(2,'Milestones associated with the saved internship outputs')
p('The periods in the milestone table identify stages supported by saved outputs. Workstreams overlapped, and the table is not a daily attendance record. The sequence is used to explain the development of the project without assigning an unsupported number of weeks to every experiment.')
section('Personal contribution and report organization')
p('My contribution was the preparation and integration of experiment pipelines, adaptations of existing models to the available data, comparison with simpler methods, inspection of results, and documentation for reuse. The image encoders, ray tracer, Gaussian rendering methods, reconstruction tools, and public measurements were supplied by their respective authors. Their use is acknowledged in the relevant chapters through linked source credits.')
p('The report first introduces the technical background needed to understand the design. It then specifies the software requirements and architecture, explains the implemented workstreams, records validation procedures, and discusses results. Interfaces and handover instructions describe how another developer can start from the saved artifacts. The conclusion separates completed deliverables from the remaining work on transfer and captured-room geometry.')

chapter('Technical Background and Related Methods')
section('Appearance descriptors and room comparison')
p('An image encoder transforms an image into a numerical vector. Similarity between two vectors can support retrieval even when the original images contain many pixels. CLIP learns visual representations through image-text supervision; DINOv2 learns visual features using self-supervised training. In this project I used pretrained encoders as feature extractors rather than training either foundation model from scratch. Their role was to provide compact descriptions of rendered room views [@clip,dino].')
p('A room can be viewed from several sides, and different views reveal different objects. Combining vectors from several views can reduce dependence on one camera direction. However, this does not guarantee sensitivity to a small furniture change. A model can assign high similarity because room shape, materials, and common objects dominate its representation. The project therefore paired visual inspection with a coordinate description whose entries could be traced to named objects.')
section('Coordinate and distance representations')
p('A coordinate representation assigns each known object an XYZ position in a common frame. This is inexpensive to store and straightforward to inspect. A pairwise distance representation instead records the separation between pairs of objects. For observed points, a common rigid translation or rotation preserves their distances. Neither representation captures every property of a physical object: shape, orientation, surface thickness, and material require additional information.')
raw(r'For positions $\mathbf{x}_i$ and $\mathbf{x}_j$, the Euclidean separation is \begin{equation}d_{ij}=\sqrt{\sum_{k=1}^{3}(x_{ik}-x_{jk})^2}.\end{equation}')
p('The shared object order is as important as the distance formula. Comparing entries with different identities produces an apparently valid calculation with no consistent interpretation. Missing objects also need an explicit convention. A zero-filled slot is numerically convenient but creates distances to the origin. This limitation is retained when interpreting the historical exported vectors.')
section('Cosine similarity and Fourier encoding')
raw(r'For nonzero descriptors $\mathbf{u}$ and $\mathbf{v}$, cosine similarity is \begin{equation}s(\mathbf{u},\mathbf{v})=\frac{\mathbf{u}^{T}\mathbf{v}}{\|\mathbf{u}\|_2\|\mathbf{v}\|_2}.\end{equation}')
p('Cosine compares vector directions. Its interpretation depends on feature scaling and preprocessing. A score near one means close directions in the chosen representation; it does not by itself mean that two rooms have nearly identical RF performance. Centred RF features can produce negative cosine values. Mapping a score using (s + 1)/2 changes the displayed range but supplies no new validation.')
p('Fourier encoding maps a coordinate into sine and cosine values at several frequencies. In the saved implementation, six frequencies produce twelve values for each original coordinate. Higher frequencies respond to finer coordinate changes. The encoding is frame-dependent, so consistent axes and scaling remain necessary. Its role here was a scene descriptor; it was not evidence that the physical room contains sinusoidal geometry.')
section('Radio paths and simulated descriptors')
p('Ray tracing models propagation through a scene with specified surfaces, materials, antennas, and endpoint positions. Sionna RT provides the path-solving software used in the simulation stages [@sionna]. Each retained path contributes a complex coefficient and delay. Depending on the experiment, angular information also supports a directional representation. The resulting reference is conditional on the simulation assumptions rather than a direct measurement of the room.')
raw(r'With path powers $p_\ell=|a_\ell|^2$, the noncoherent summed path gain is \begin{equation}G_{\mathrm{dB}}=10\log_{10}\left(\sum_\ell p_\ell\right).\end{equation}')
p('This sum adds path powers before conversion to decibels. It is a link gain in dB, not received power in dBm. It also differs from coherent addition of complex path coefficients, where phase affects constructive and destructive interference. The distinction matters because the surrogate learns the specific descriptor used to generate its labels.')
raw(r'The power-weighted mean delay and RMS delay spread are \begin{equation}\bar\tau=\frac{\sum_\ell p_\ell\tau_\ell}{\sum_\ell p_\ell},\qquad \tau_{\mathrm{rms}}=\sqrt{\frac{\sum_\ell p_\ell(\tau_\ell-\bar\tau)^2}{\sum_\ell p_\ell}}.\end{equation}')
p('Delay spread describes the dispersion of arrivals rather than the travel time of the strongest path alone. Weak components at larger delays can affect it. A geometry summary that predicts total gain reasonably well can therefore remain inadequate for delay spread. This helps explain why separate output-level evaluation was necessary.')
section('Gaussian representations for directional prediction')
p('Three-dimensional Gaussian splatting represents a field using spatial Gaussian primitives and a differentiable rendering process. The visual method introduced by Kerbl and colleagues provides the broader representation and rendering context [@gaussian]. RF-3DGS and WRF-GS+ apply Gaussian-based ideas to wireless field representations [@rf3dgs,wrfgs]. This project used and adapted those implementations for available simulated and measured targets.')
p('The local experiments should be distinguished from the original publications. The WRF-GS+ adaptation used the existing one-room Sionna data and its own reserved positions. The measured adaptation conditioned outputs on transmitter position while retaining fixed hallway geometry and receiver views. The software could execute and reproduce saved predictions without reproducing every training assumption or performance claim in the papers.')
section('Tree models and reference baselines')
p('The surrogate maps inexpensive geometry features to simulated RF descriptors. Extra Trees averages randomized decision trees, while gradient boosting combines stages that progressively fit residual structure. These models can represent nonlinear relationships without invoking the ray tracer at prediction time. The implementation uses scikit-learn estimators and saved preprocessing [@sklearn]. It does not learn arbitrary electromagnetics from a small dataset.')
p('Simple baselines are essential to interpreting a learned model. A mean output measures how much benefit comes from predicting variation at all. Nearest-position lookup tests whether a local reference already answers much of the query. A position-only MLP tests the value of learned interpolation without a Gaussian geometry representation. All compared methods need the same targets, split, and evaluation units for the comparison to be meaningful.')
section('Measured channels and conventional beamforming')
p('A measured channel observation contains complex responses across antenna elements and frequencies. With the array configuration and matching calibration, conventional beamforming evaluates the response associated with candidate arrival directions. The project computes a separate image for each of the two fixed arrays. A bright beam indicates a strong relative array response under the selected processing convention; it is not automatically an isolated physical ray.')
p('The DICHASUS release and matching hallway resources supply measured data and geometry for this stage [@dichasus,calibration]. Array orientation, antenna ordering, coordinate transforms, and training-only normalization are part of the target definition. A dense pixel grid samples the displayed directions finely, but it does not create additional physical angular resolution beyond the array and signal configuration.')
section('Visual reconstruction as an input workflow')
p('COLMAP estimates camera poses and sparse structure from corresponding image features [@colmap]. Nerfstudio provides tools for fitting and evaluating a visual field from registered observations [@nerfstudio]. Their use in this internship investigated whether a short room capture could become a reusable input to the RF workflow. The appearance model and exported mesh were inspected as separate artifacts.')
p('A plausible rendered image does not establish metric geometry. Feature reprojection error describes agreement between reconstructed features and observed image locations. It does not certify the completeness of walls or the physical distance between two surfaces.')
raw(r'\pagebreak')
p('An RF scene additionally needs scale, clean boundaries, endpoint placement, and material assumptions. That requirement connects visual reconstruction to the design acceptance gate used later in the report.')
section('Methods selected for this implementation')
table('Role of existing methods and the local implementation',['Resource','Use in this project','Local work'],[['CLIP and DINOv2','Pretrained image features','View pooling and room comparisons'],['Sionna RT','Simulated path references','Scene inputs, descriptors and checks'],['WRF-GS+','Directional RF predictor','One-room adapter and evaluation'],['RF-3DGS rasterizer','Differentiable rendering','TX conditioning for measured targets'],['Scikit-learn','Regression estimators','Features, selection and timing'],['COLMAP and Nerfstudio','Visual reconstruction','Capture processing and geometry review']])
p('The related methods are presented to explain implemented dependencies and choices. The report does not claim an exhaustive survey or a new theoretical propagation model. The original work lies in the preparation, integration, controlled comparisons, and practical conclusions drawn from the internship data.')

chapter('Requirement Analysis and Specification')
section('Users and operational context')
p('The intended users are the project engineer preparing scenes, the operator running experiments, the evaluator checking outputs, and the mentor or next developer reusing saved artifacts. One person may perform several of these roles. The implemented product is a collection of coordinated scripts, notebooks, scene assets, and result files. Interaction takes place through notebooks, command-line arguments, plots, and Blender inspection rather than a dedicated customer-facing website.')
p('The requirements in this chapter describe the behaviour needed by those workflows. They organize the implemented project for academic review; they should not be read as a historical signed customer specification. Where a requirement remains incomplete, its status is stated. This is particularly important for captured-room geometry, where visual processing succeeded but physical scale was not accepted.')
fig('use_cases.png','Primary use cases and the users of the experiment software.','.46')
section('Functional requirements')
table('Functional requirement specification',['ID','Required behaviour','Evidence or status'],[['FR01','Read named objects in a consistent order','Coordinate exports and master list'],['FR02','Produce room descriptors and pairwise scores','Saved visual and geometry matrices'],['FR03','Prepare RF link and room summaries','Sionna descriptors and embeddings'],['FR04','Align scene identities before comparison','Matched eleven-room comparison'],['FR05','Train and evaluate directional predictions','One-room model and held-out maps'],['FR06','Predict descriptors from geometry and endpoints','Standalone surrogate interface'],['FR07','Process calibrated measured records','Pilot and condition processing'],['FR08','Compare with simple baseline methods','Saved metrics and predictions'],['FR09','Reload trained artifacts for inference','Independent reload checks'],['FR10','Export reusable room RF records','81-link dimension-based dataset'],['FR11','Verify captured mesh in metres before RF use','Pending metric alignment']])
p('A functional requirement describes an observable action. Producing a descriptor file is different from establishing that its values predict physical behaviour well. Similarly, successful training means that the software completed a defined optimization, whereas useful prediction requires comparison on held-out data. The testing and results chapters therefore assess execution and predictive performance separately.')
section('Input and output requirements')
table('Input and output contracts by workflow',['Workflow','Required input','Produced output'],[['Room comparison','Views, object identities and coordinates','Vectors, matrices and ranked pairs'],['RF simulation','Metric scene, materials, TX/RX and radio settings','Paths, descriptors and RF maps'],['Surrogate inference','Known-family scene, saved model and endpoints','Sixteen estimated descriptors'],['Measured prediction','Calibrated records, positions and array metadata','Normalized maps and evaluation metrics'],['Capture processing','Video and frame timestamps','Registered views, visual model and mesh'],['RF dataset export','Accepted geometry and query grid','Per-link arrays and summary records']])
p('Coordinates must use the frame expected by the chosen experiment. The source scene axes cannot be inferred from a screenshot. RF outputs need units in their field names or accompanying metadata. The software should preserve query identity so that a prediction can be joined back to the corresponding reference. A joined table is safer than relying on the row order of two independently sorted files.')
p('Invalid numerical values require explicit handling. The measured pilot checked channel arrays, positions, SNR, timestamps, and interpolation ages for finite values. The prediction interface rejects endpoint placements that fail its conservative clearance checks and requires a minimum separation. These checks protect the interface contract, although they do not establish measurement accuracy or prove that every accepted query is well represented by training data.')
section('Nonfunctional requirements')
table('Quality requirements and their practical interpretation',['Requirement','Implementation interpretation'],[['Reproducibility','Save configuration, split IDs, model and reference outputs'],['Traceability','Retain recording/query identity and source metadata'],['Numerical consistency','Check shapes, finite values, units and simple physics'],['Fair evaluation','Separate fitting, selection and final testing'],['Usability','Provide concrete input/output examples and scope'],['Runtime efficiency','Measure full query work and separate startup'],['Recoverability','Checkpoint long runs and preserve processed stages'],['Maintainability','Keep data preparation separate from inference']])
p('Reproducibility has several levels. Recompiling a document from saved tables is easier than rerunning a GPU experiment from raw recordings. The handover therefore records which outputs are locally packaged and which require large checkpoints or original storage. A report should not imply that all raw data and environments are contained in the PDF package.')
section('Hardware and software requirements')
p('GPU experiments were executed on Colab Tesla T4 runtimes. A GPU with compatible CUDA extensions was required for the Gaussian rasterizers and visual training stages. CPU-only work included coordinate processing, result analysis, and the surrogate prediction route. Local Blender inspection supported scene review. Large measured recordings required enough temporary storage for sequential processing rather than retention of the whole release in one runtime.')
table('Software dependencies used across the project',['Component','Purpose','Environment consideration'],[['Python and NumPy','Data processing and numerical descriptors','Array shapes and floating-point units'],['Blender','Scene preparation and geometry review','Coordinate transforms and material export'],['Sionna RT','Simulation and RF dataset generation','Saved solver settings; basic demo uses 2.2.0'],['PyTorch and CUDA','Gaussian model training and rendering','Compiler/runtime compatibility'],['Scikit-learn and joblib','Surrogate training and saved inference','Estimator and preprocessing compatibility'],['COLMAP','Camera registration and sparse geometry','Consistent image identities'],['Nerfstudio','Appearance model and mesh export','Saved training configuration']])
p('Versions are experiment-specific. The pilot run record reports Python 3.13.16, PyTorch 2.11.0 with CUDA 13.0, and a T4 GPU, while the one-room implementation required its own compiler adjustments. These should not be merged into one supposedly universal environment. Reproduction should begin from the requirements and run records of the selected workstream.')
section('Technical feasibility')
p('The available room assets, simulation tools, and public measured data made a prototype feasible. The principal engineering risks were compatibility of compiled extensions, the cost of simulation or target generation, and incomplete geometry metadata. Small numerical and GPU smoke tests were used before larger runs. A working pilot reduced uncertainty about data loading, gradients, and checkpoint restoration before the measured collection was expanded.')
p('The main scientific risk was insufficient diversity. Eleven furniture configurations of a shared enclosure cannot establish transfer across buildings. A feasible implementation can therefore produce useful code while leaving broad generalization unresolved. The design addresses that risk through restricted claims, baselines, and documented future tests rather than an unsupported promise of universal accuracy.')
section('Operational and storage feasibility')
p('The measured collection is large enough that storage management affects execution. The archived accounting records approximately 224 GB of raw acquisition data. Processing recordings sequentially allowed each download to be verified, calibrated, and converted before temporary storage was released. Saved processed stages and manifests also made interrupted work easier to resume.')
p('For the surrogate, operational feasibility depends on query volume. A persistent session loads geometry and model once and can then answer repeated queries. A fresh process incurs loading overhead each time. Warm speedup measurements are useful for repeated operation but should not be presented as end-to-end savings for a single cold query. Neither training cost nor storage cost was converted into a financial return estimate.')
raw(r'\pagebreak')
p('Resource feasibility was assessed qualitatively. Reusing the existing scene assets, pretrained encoders, public measurements, and open-source software reduced the amount of preparation needed for a new experiment. GPU time, temporary storage, downloads, and engineering effort still remained costs. Without a financial usage record, the measured query speedup supports a computational comparison rather than a claim about monetary savings.')
p('The fixed internship period also required experiments to progress in manageable stages. Small numerical checks and pilot runs preceded larger training or data-processing stages. Saved checkpoints and per-recording outputs allowed completed work to survive runtime interruptions. The unscaled captured mesh shows the boundary of that schedule: the dimension-based RF demonstration was completed, while metric acceptance of the capture remained a documented next step.')
section('Acceptance conditions and scope of completion')
p('The software acceptance conditions are successful data preparation, explicit split construction, completion of selected model training, saved predictions, baseline comparison, and reloaded inference within a stated tolerance. Predictive acceptance remains output-specific. Path-gain performance does not automatically accept delay predictions or room embeddings. A Gaussian renderer that executes correctly is not accepted as superior when a simpler neural network performs better.')
p('For the captured-room branch, acceptance requires a reviewed mesh in a verified metric frame before simulated labels can be attributed to the capture. That condition remains unmet. The separate dimensioned room satisfies the input requirements for a controlled RF export and demonstrates the downstream software, while preserving the outstanding geometry work as an explicit handover item.')

chapter('System Design')
section('Overall architecture')
p('The software is organized around data preparation, representation, prediction, evaluation, and artifact storage. Scene and measurement inputs enter through different preparation routes. They meet at explicit representations: ordered room vectors, per-link descriptor rows, directional target arrays, or geometry with known coordinates. Each predictor consumes one defined representation and returns outputs with a matching reference definition.')
p('This modular structure avoids treating every output as the same kind of RF prediction. The room-similarity module compares complete configurations, the surrogate predicts descriptor values for a link, and the Gaussian models predict directional images. Their shared purpose is indoor RF analysis, but their input/output contracts remain distinct. Evaluation is therefore attached to the module that defines the target.')
table('Module responsibilities in the system',['Module','Main responsibility','Boundary'],[['Scene adapter','Read geometry, transforms and named objects','No claim of RF accuracy'],['Descriptor builder','Construct numerical features and targets','Fixed units and feature order'],['Model trainer','Fit models on assigned training data','No final-test selection'],['Prediction adapter','Load artifact and accept valid query','Documented geometry and radio scope'],['Evaluator','Compare references and baseline outputs','Same split and target convention'],['Artifact store','Retain models, configs, results and manifests','Raw and derived data identified']])
section('High level data flow')
p('At the highest level, preparation produces an analysis-ready dataset and a manifest. Training reads that dataset with a fixed split. The evaluator reads selected checkpoints and reserved references. Reporting reads the resulting metrics and prediction files rather than running a hidden new model. A developer can inspect each boundary and verify that the identifiers and shapes agree.')
p('For geometry comparison, the flow is scene assets to coordinate rows to ordered descriptors to similarities. For simulation, it is scene and endpoints to paths to per-link descriptors or directional maps. For measured data, it is calibrated channel observations to beam maps and split records. For capture, it is video to registered views to a visual field and a mesh; accepted metric geometry is then required before entering the RF branch.')
section('Data entities and storage design')
p('The project does not require a relational database service. Its data model is implemented through files and explicit identifiers. A scene configuration has geometry and material metadata; a query belongs to a configuration and contains transmitter and receiver positions; a reference record belongs to a query; a prediction belongs to both a query and a model run. A measured recording similarly owns many measurement records and one matching calibration context.')
table('Logical data entities and identifying fields',['Entity','Identity and important fields','Relationship'],[['Scene configuration','Scene name, coordinate frame, mesh/material references','Parent of simulated queries'],['Query','Query ID, scene, TX XYZ, RX XYZ, split','Links inputs to reference and prediction'],['Run','Run name, settings, model, selected step','Owns predictions and metrics'],['Measurement record','Recording ID, record index, position, condition','Links raw CSI to target arrays'],['Artifact','Path, type, hash or size, source stage','Supports restoration and audit']])
p('CSV files support tabular inspection and joins. NPZ files preserve numerical arrays, such as complex coefficients and delays. JSON captures configuration and metrics. Model bundles preserve learned parameters and preprocessing. Blender, XML, and mesh files preserve geometry. The storage design uses these formats for their existing roles rather than introducing a database solely to satisfy a generic report heading.')
section('Logical relationships and component interfaces')
fig('data_model.png','Logical entity relationships implemented through files. A query can be evaluated by multiple model runs.','.45')
p('A scene can contain many queries, and one query can have predictions from several models. The comparison key must therefore include query identity and model identity. The scene name alone is insufficient. For measured targets, record identifiers need recording context because local indices repeat between files. Split assignments should also be stored independently of filesystem enumeration.')
p('The effective component interfaces are the geometry reader, feature builder, model bundle, evaluator, and artifact writer. The geometry reader resolves surfaces and transforms; the feature builder returns an ordered numeric row; the model bundle applies the saved transformations and inverse transformations; the evaluator compares outputs using their original units. Keeping these responsibilities separate makes it possible to run surrogate inference without importing the simulator.')
section('Surrogate prediction sequence')
fig('surrogate_sequence.png','Sequence of a repeated surrogate query after loading the scene and model.','.49')
p('The caller supplies transmitter and receiver coordinates in the scene frame. The session validates placement, extracts geometry-only features, predicts transformed targets, restores original units, and returns named descriptors. The result includes query timing. Geometry and model loading are measured separately so a repeated session can be compared with a fresh command-line invocation.')
p('The interface prevents a label shortcut by keeping simulated path values out of the features. It also omits a room-name feature. The predictor must use the available positions, boundaries, and approximate material geometry rather than retrieve the answer through the identity of a test scene. This does not eliminate all modelling limitations, but it makes the intended inference dependency clear.')
section('Training and evaluation activity design')
p('A model run begins with dataset checks and a fixed split. Training fits parameters and any data-dependent preprocessing using the allowed training records. Validation selects settings or checkpoints. Final evaluation loads the selected artifact and compares predictions with reserved references and baselines. An independent reload tests that the saved artifact is sufficient to reproduce the prediction.')
p('The design separates exploration after evaluation from untouched final testing. The surrogate follow-up reused configurations whose original results were already observed, so its comparison is marked exploratory. This remains true even though its immediate model selection used validation labels. Documenting that history is necessary to interpret what the later numbers establish.')
section('Measured target preparation design')
fig('measured_flow.png','Measured-data processing and evaluation flow. Array-specific calibration and spatial grouping belong to the input contract.','.53')
p('The measured route keeps raw observations distinct from calibrated channels and normalized targets. Recording identity selects the matching calibration and condition. Each array is processed separately, and normalization references are derived from training data. Spatial grouping assigns nearby positions together before model evaluation so that repeated observations do not silently leak across splits.')
p('A prediction maps one transmitter position to the two original receiver views for a known condition. That interface cannot accept an arbitrary new receiver without additional modelling. The metadata and target convention are therefore stored with the condition model. A picture of the hallway is helpful for inspection, but it cannot replace the numeric array transforms or antenna ordering.')
section('Capture workflow and geometry acceptance gate')
fig('capture_flow.png','Capture-to-RF workflow with a metric geometry acceptance gate. The completed RF example uses a dimension-based room.','.55')
p('The capture stage preserves timestamps when selecting frames, allowing a problematic region to be traced back to the video. Registered camera poses and a visual checkpoint support view synthesis. Mesh export then produces a separate surface artifact for inspection in Blender. The geometry acceptance gate checks whether the surface is complete enough, positioned sensibly, scaled in metres, and ready for material assignment.')
p('The gate matters because visual plausibility can hide RF-relevant errors. A fragmented wall may still support recognizable rendered views but allow incorrect simulated paths. An arbitrary scale factor changes link lengths and delays. The implemented demonstration therefore substitutes a room with supplied dimensions while retaining the captured mesh as an unfinished input branch.')
section('Failure handling and restart design')
p('Long-running stages save checkpoints and reports so that a runtime interruption does not force all preparation to restart. The measured pipeline separates per-recording processing from model training. A completed recording can be reused after verifying its outputs. The visual workflow similarly preserves registered views and training configuration. Where large derived targets are regenerable, the handover identifies the required source and transformation.')
p('Build failures are handled before committing to long training. The Gaussian work used forward/backward smoke tests and explicit process logs. A compiler adjustment or compatibility patch is recorded with the corresponding experiment. A recovery that makes the software run is still followed by inference and numerical checks; a successful installation alone does not validate a model result.')
section('Design decisions and tradeoffs')
table('Design decisions and their consequences',['Decision','Reason','Consequence'],[['Use shared room variants','Control selected changes','Limited building diversity'],['Use compact object origins','Inspect inexpensive descriptors','Shape and materials omitted'],['Keep fast inference independent of Sionna','Support repeated queries','Geometry features remain approximate'],['Compare simple baselines','Test value of added complexity','Complex model may lose'],['Group measured splits spatially','Reduce near-duplicate leakage','Smaller, still correlated holdout'],['Use dimensioned RF proxy','Preserve known geometry units','Captured-mesh RF chain remains pending']])
p('These choices made the internship implementable within available data and runtime constraints. Their consequences are part of the result rather than details to omit. The next chapter describes how the modules were implemented and where the saved outputs confirm their operation.')

# Remaining chapters are defined in a separate task-local source file.
exec((Path(__file__).with_name('chapters_implementation.py')).read_text(encoding='utf-8'))
raw(r'\end{document}')
(OUT/'college_report.tex').write_text('\n'.join(parts),encoding='utf-8')
(OUT/'provenance.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
print('Wrote',OUT/'college_report.tex')
