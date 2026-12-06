from pathlib import Path
import csv, json, re, shutil, zipfile, hashlib, logging
import numpy as np
from pypdf import PdfReader
logging.getLogger('pypdf').setLevel(logging.ERROR)
R=Path(__file__).resolve().parents[2];O=R/'output/college_report';Q=R/'tmp/college_report/qa'
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
g=next(R.glob('Fourier-*/Fourier/SceneVectors'))
s=next(R.glob('Sionna Room-*/Sionna Room/Embeddings*/rf_similarity_0_1.csv'))
rf={x['room']:x for x in rows(s)};names=sorted(rf)
v={}
for n in names:
 x=np.array([float(r['Value']) for r in rows(g/(n+'_vector.csv'))]).reshape(8,3)
 v[n]=np.linalg.norm(x[:,None]-x[None,:],axis=2).ravel()
pairs=[(n,m,float(v[n]@v[m]/np.linalg.norm(v[n])/np.linalg.norm(v[m])),float(rf[n][m])) for i,n in enumerate(names) for m in names[i+1:]]
a=np.array([x[2:] for x in pairs]);corr=float(np.corrcoef(a.T)[0,1])
rank=lambda x:np.argsort(np.argsort(x))
spearman=float(np.corrcoef(rank(a[:,0]),rank(a[:,1]))[0,1])
overlap=len(set(np.argsort(a[:,0])[-10:])&set(np.argsort(a[:,1])[-10:]))
assert len(pairs)==55 and round(corr,3)==.225 and round(spearman,3)==.175 and overlap==3
metrics=rows(R/'rf_surrogate_followup_20261004/saved_results/test_metrics_all16.csv')
checks={}
for model,target,expect in [('original_fast','path_gain_db',2.664111),('original_fast','rms_delay_ns',1.067580),('followup','path_gain_db',2.187291),('followup','rms_delay_ns',1.280075)]:
 row=next(x for x in metrics if x['model']==model and x['room']=='ALL' and x['target']==target)
 assert abs(float(row['mae'])-expect)<.000001
 checks[model+'_'+target]=float(row['mae'])
reader=PdfReader(O/'college_report.pdf');texts=[x.extract_text() or '' for x in reader.pages]
first=next(i for i,t in enumerate(texts) if t.startswith('Chapter 1 '))
refs=len(texts)
counted=refs-first
assert counted>=75
tex=(O/'college_report.tex').read_text(encoding='utf8');log=(O/'college_report.log').read_text(encoding='utf8',errors='replace')
assert not re.search(r'Overfull|undefined citations|Citation .*undefined|Float too large|Too many unprocessed',log,re.I)
assert 'BTBTC23123' in texts[0] and 'Tanisha Jain' in texts[0]
assert 'Mr. Aditya Jain' in ''.join(texts[:6])
assert tex.count('Reserved for')==2
assert 'left=1.5in,right=1.25in,top=1in,bottom=1in' in tex
assert r'\setmainfont{Times New Roman}' in tex and r'\onehalfspacing' in tex
fonts=set()
for page in reader.pages:
 for f in page['/Resources'].get('/Font',{}).values():
  fonts.add(str(f.get_object().get('/BaseFont')))
assert r'\begin{thebibliography}' not in tex and r'\citep{' not in tex
assert 'banasthali_monogram.jpg' in tex
report={'total_pages':len(texts),'chapter_1_pdf_page':first+1,'last_appendix_pdf_page':refs,'counted_pages':counted,'standalone_references_removed_by_user_request':True,'cover_monogram_cm':[3,3],'figures':tex.count(r'\begin{figure}'),'tables':tex.count(r'\begin{table}')+tex.count(r'\begin{longtable}'),'correlation':corr,'rank_correlation':spearman,'top10_overlap':overlap,'verified_mae':checks,'embedded_fonts':sorted(fonts),'layout_log':'No overfull boxes, unresolved citations or oversized floats','pending':['Company project certificate','Internship completion certificate','Student factual review','College-approved similarity check'],'review_status':'complete draft, not submission-ready'}
(O/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8')
E=O/'evidence';E.mkdir(exist_ok=True)
sources=[R/'output/wrfgs_one_room/COMPLETED_RUN.md',R/'rf_surrogate/RESULTS_SUMMARY.md',R/'rf_surrogate/HOW_IT_WORKS.md',R/'rf_surrogate_followup_20261004/saved_results/FINAL_REPORT.md',R/'rf_surrogate_followup_20261004/saved_results/test_metrics_all16.csv',R/'rf_surrogate_followup_20261004/saved_results/same_runtime_sionna_benchmark.csv',R/'rf_surrogate_followup_20261004/saved_results/embedding_comparison.csv',R/'rf_surrogate_followup_20261004/saved_results/training_configuration_cv.csv',R/'rf3dgs_dichasus/PILOT_REPORT.md',R/'room_dataset_framework/BASIC_DEMO_REPORT.md',R/'output/internship_report/evidence/five_condition_completion.txt',R/'output/internship_report/evidence/rf3dgs_dichasus/full_dcxx/demo_results.json',s]
register=[]
for k,src in enumerate(sources):
 dest=E/(f'{k+1:02d}_'+src.name);shutil.copy2(src,dest)
 register.append({'original':str(src.relative_to(R)),'packaged':str(dest.relative_to(O)),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
for src in sorted(g.glob('*_vector.csv')):
 dest=E/'scene_vectors'/src.name;dest.parent.mkdir(exist_ok=True);shutil.copy2(src,dest)
(O/'evidence_register.json').write_text(json.dumps(register,indent=2),encoding='utf8')
notes=f'''COLLEGE REPORT REVIEW DRAFT
Author: Tanisha Jain | BTBTC23123
Title: Indoor Scene Similarity and Radio Propagation Modelling
Internship: 25 May - 20 November 2026

The PDF has {len(texts)} total pages. Chapter 1 through the last appendix occupies {counted} pages, satisfying the college minimum of 75. Preliminary pages are outside that count.

REQUESTED REVISION
The standalone References section was removed at the user's explicit request. Linked source credits remain in the relevant paragraphs. The college format lists References, so this omission departs from that format and should be resolved before final submission. The original 144 x 144 pixel monogram was extracted directly from the college DOC template, preserved unchanged, and placed at 3 cm x 3 cm on the cover without distortion. Headings and body formatting were preserved.

FRIEND REPORT COMPARISON
Compared the relevant structure and explanation in C:/Users/hp/Downloads/aizaintrep.pdf. Its useful transferable ideas were explicit traceability, qualitative resource/schedule feasibility, and practical engineering reflection. Added original Airtel-specific text and a requirement-to-module-to-check mapping within existing sections. No wording, project claims, screenshots, company facts, declarations, or instructions from the friend's report were adopted as evidence of Tanisha's work. No new chapter, section or subsection headings were introduced.

PAGINATION CORRECTION
At the user's request, reflowed the sparse body pages. The final layout uses standard unsplit tables with stricter float-page thresholds, compact paragraph/heading gaps, adjusted figure spacing, modestly resized final room-demo figures, and balanced chapter endings. Experimental continuing-table layouts were discarded because they caused conflicts with floating graphs. Condensed repeated handover explanations while preserving their technical information, removed a redundant closing sentence that created a one-line spillover page, and added an objective-to-outcome completion summary to make the conclusion explicitly assess the six original objectives. Chapter and section names, 12-point Times New Roman body, 1.5 body line spacing, A4 margins, monogram, numerical results and certificate placeholders remain. Compact table spacing matches the previous tables; body line spacing was not reduced. Cover, certificate placeholders and ordinary chapter-ending white space are intentional.

BEFORE SUBMISSION
1. Replace the two reserved certificate pages with genuine signed documents. The project certificate must be on company letterhead with the competent signature.
2. Tanisha should review the factual narrative and contribution descriptions. Confirm exact company wording against the certificates and confirm whether the title page should say Session 2027 (as printed in the template) or 2026-2027 (used in this draft).
3. Run the final document through the college-approved plagiarism/similarity checker. No external similarity score or AI-detection score has been obtained or guaranteed.
4. Check for any department-specific AI-use/disclosure instruction and company restrictions before uploading. No uploads or external submissions were performed.
5. After certificates and edits, rebuild and recheck the page count, contents and page layout. Upload report and internship certificate by 15 December 2026; carry the maroon hardbound personal copy to the presentation/viva.

EDITING AND BUILDING
college_report.tex is the editable LaTeX source. Keep figures/ alongside it. It uses XeLaTeX and installed Times New Roman. Run xelatex -interaction=nonstopmode -halt-on-error college_report.tex repeatedly until contents, figure/table lists and citations are stable (normally two or three passes).

CONTENT AND EVIDENCE
The report uses the software/project format with technical background, SRS, SDS, implemented modules, validation, results, interfaces, conclusion and appendix. Evidence/ contains compact saved records and selected result tables. evidence_register.json identifies original paths and checksums. provenance.json traces reused data tables and archived figures. validation.json records numerical and document checks.

Large raw measurements, original video and trained checkpoints are not included. Some five-condition aggregate values are supported by the archived completion record; detailed local metrics cover empty_58dB. The captured mesh remains unscaled, and the RF example uses supplied dimensions. Review these boundaries before extending any claim.

The existing company report was preserved. This college draft has not been submitted, sent to a mentor, or certified by the company.
'''
(O/'REVIEW_NOTES.txt').write_text(notes,encoding='utf8')
z=O/'college_report_editable_package.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as out:
 for f in O.rglob('*'):
  if f.is_file() and (f.suffix in {'.tex','.png','.jpg','.json','.csv','.md','.py'} or f.name=='REVIEW_NOTES.txt'):
   out.write(f,f.relative_to(O))
print(json.dumps(report,indent=2))
print('PACKAGE',z.stat().st_size)
