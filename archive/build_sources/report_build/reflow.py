from pathlib import Path
import re,shutil
p=Path('output/internship_report/report.tex')
src=p.read_text(encoding='utf8')
ref=(Path.home()/'OneDrive/Desktop/Airtel Report/report.tex').read_text(encoding='utf-8-sig')
cover=ref[ref.index(r'\begin{titlepage}'):ref.index(r'\end{titlepage}')+len(r'\end{titlepage}')]
cover=cover.replace('Scene Representation and Similarity Analysis for Indoor Environments','Indoor Scene Similarity and Radio Propagation').replace('24 July 2026','20 November 2026').replace('Bharti Airtel Limited','Airtel Digital (Xtelify Limited)')
a=r'''\documentclass[12pt,a4paper,oneside]{article}
\usepackage[left=1.25in,right=1in,top=1in,bottom=1in]{geometry}
\usepackage{times,setspace,graphicx,booktabs,xcolor}
\usepackage[hidelinks]{hyperref}
\hypersetup{pdftitle={Indoor Scene Similarity and Radio Propagation},pdfauthor={Tanisha Jain},pageanchor=false}
\onehalfspacing
\begin{document}
'''+cover+r'''
\hypersetup{pageanchor=true}
\setcounter{page}{2}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\setcounter{tocdepth}{2}
\tableofcontents\clearpage
\setstretch{1.25}
\raggedbottom
'''
prev=''
for g,t,b in re.findall(r'\\hypertarget\{p\d+\}\{\}\\noindent\{\\small\\color\{ink\}\\MakeUppercase\{([^}]+)\}\}\\par\{\\LARGE\\bfseries (.*?)\}\\par\\smallskip (.*?)\\clearpage',src,re.S):
 if g!=prev:a+='\n\\section{'+g+'}\n';prev=g
 t=t.replace('A handover route for the mentor','Project handover')
 b=b.replace('width=\\linewidth,height=.46','width=\\linewidth,height=.39')
 b=re.sub(r'\\begin\{center\}(\\includegraphics.*?)\\par\\smallskip\\small\\itshape (.*?)\\end\{center\}',lambda m:r'\begin{figure}[htbp]\centering '+m[1]+r'\caption{'+m[2]+r'}\end{figure}',b)
 a+='\n\\subsection{'+t+'}\n'+b+'\n'
assert a.count(r'\subsection{')==56
p.write_text(a+r'\end{document}',encoding='utf8')

