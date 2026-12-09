from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from pypdf import PdfWriter
from xml.sax.saxutils import escape
from services.cours import FR,EN,EXTRA_FR,EXTRA_EN,TABLEAUX
from services.cours_detail import FR_DETAIL,EN_DETAIL,FR_PRACTICE,EN_PRACTICE
from reportlab.graphics.shapes import Drawing, Rect, Line, String, Polygon, Circle
from reportlab.lib.colors import Color
import os
fontroot=Path(os.environ.get('COURSE_FONT_DIR','/usr/share/fonts/truetype/dejavu'))
pdfmetrics.registerFont(TTFont('Course',str(fontroot/'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('CourseBold',str(fontroot/'DejaVuSans-Bold.ttf')))
green=HexColor('#006b37'); ink=HexColor('#12372c'); mint=HexColor('#eaf8ef')
styles={k:ParagraphStyle(k,fontName=f,fontSize=s,leading=l,textColor=c,spaceAfter=8) for k,f,s,l,c in [('title','CourseBold',26,32,green),('head','CourseBold',13,18,green),('body','Course',10.5,16,ink),('small','Course',9,13,ink)]}
def p(t,s='body'): return Paragraph(escape(t).replace('\n','<br/>'),styles[s])
def page(c,d):
 c.setFillColor(green);c.rect(0,A4[1]-14,A4[0],14,fill=1,stroke=0);c.setFont('Course',9);c.drawString(42,25,'Branch and Bound | UMMTO M1 ISI');c.drawRightString(A4[0]-42,25,str(d.page))
def tree(lang):
 d=Drawing(490,180)
 for x1,y1,x2,y2 in [(245,142,115,100),(245,142,375,100),(375,70,306,33),(375,70,432,33)]:d.add(Line(x1,y1,x2,y2,strokeColor=green,strokeWidth=1.4))
 for x,y,w,txt,sub in [(184,142,122,'P0: Z = 95/4',''),(50,70,130,'P1: Z = 23','(3, 2)'),(310,70,130,'P2: Z = 70/3','(4, 5/6)'),(239,3,128,'P3: Z = 22.5','x₂ ≤ 0'),(375,3,115,'P4: ∅','x₂ ≥ 1')]:
  d.add(Rect(x,y,w,30,rx=5,ry=5,fillColor=mint,strokeColor=green));d.add(String(x+w/2,y+17,txt,fontName='CourseBold',fontSize=9,fillColor=ink,textAnchor='middle'));d.add(String(x+w/2,y+5,sub,fontName='Course',fontSize=8,fillColor=ink,textAnchor='middle'))
 for x,y,t in [(157,122,'x₁ ≤ 3'),(334,122,'x₁ ≥ 4')]:d.add(String(x,y,t,fontName='Course',fontSize=9,fillColor=ink,textAnchor='middle'))
 return d

def region(lang):
 d=Drawing(490,195);ox,oy,k=45,28,29
 def xy(x,y):return ox+k*x,oy+k*y
 d.add(Polygon([v for pt in [(0,0),(4.5,0),(3.75,1.25),(0,5)] for v in xy(*pt)],fillColor=mint,strokeColor=green,strokeWidth=1.5))
 for i in range(6):
  x,y=xy(i,0);d.add(String(x,y-13,str(i),fontName='Course',fontSize=8,textAnchor='middle'))
  x,y=xy(0,i);d.add(String(x-12,y-3,str(i),fontName='Course',fontSize=8,textAnchor='end'))
 for x in range(5):
  for y in range(6):
   if x+y<=5 and 10*x+6*y<=45:d.add(Circle(*xy(x,y),2.5,fillColor=green,strokeColor=None))
 d.add(Line(ox,oy,ox+6*k,oy,strokeColor=ink));d.add(Line(ox,oy,ox,oy+5.5*k,strokeColor=ink));d.add(String(ox+6*k,oy-13,'x₁',fontName='Course',fontSize=10));d.add(String(ox-20,oy+5.5*k,'x₂',fontName='Course',fontSize=10));d.add(Circle(*xy(3.75,1.25),4,fillColor=HexColor('#bc3838'),strokeColor=None));d.add(String(244,128,'(15/4, 5/4) : Z = 95/4',fontName='CourseBold',fontSize=10,fillColor=HexColor('#bc3838')));d.add(String(244,99,'(3, 2) : Z = 23',fontName='CourseBold',fontSize=10,fillColor=green));d.add(String(244,70,'x₁+x₂ ≤ 5',fontName='Course',fontSize=10));d.add(String(244,50,'10x₁+6x₂ ≤ 45',fontName='Course',fontSize=10));d.add(Circle(*xy(3,2),4.3,fillColor=green,strokeColor=white));return d

# Refined academic layout following the supplied Simplex course reference:
# restrained cover, contents page, numbered headings, exercises and worked answers.
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import KeepTogether, HRFlowable
from pypdf import PdfReader
import os
from fontTools.ttLib import TTFont as InspectFont
fontroot=Path(os.environ.get('COURSE_FONT_DIR','/usr/share/fonts/truetype/dejavu'))
# Use a serif body where possible, falling back to the math-capable sans face for missing symbols.
pdfmetrics.registerFont(TTFont('Academic',str(fontroot/'DejaVuSerif.ttf')))
serifmap=set(InspectFont(str(fontroot/'DejaVuSerif.ttf')).getBestCmap())
sansmap=set(InspectFont(str(fontroot/'DejaVuSans.ttf')).getBestCmap())
styles.update({
 'title':ParagraphStyle('academicTitle',fontName='CourseBold',fontSize=23,leading=29,textColor=ink,spaceAfter=15),
 'head':ParagraphStyle('academicHead',fontName='CourseBold',fontSize=13,leading=17,textColor=green,spaceBefore=9,spaceAfter=7,keepWithNext=True),
 'body':ParagraphStyle('academicBody',fontName='Academic',fontSize=11,leading=16.5,textColor=HexColor('#172720'),spaceAfter=10),
 'small':ParagraphStyle('academicSmall',fontName='Course',fontSize=9,leading=13,textColor=HexColor('#4b6359'),spaceAfter=8),
 'formula':ParagraphStyle('academicFormula',fontName='Course',fontSize=12,leading=19,textColor=ink,alignment=TA_CENTER,spaceAfter=0),
 'coverNum':ParagraphStyle('coverNum',fontName='CourseBold',fontSize=39,leading=47,textColor=ink,spaceAfter=17),
 'coverTitle':ParagraphStyle('coverTitle',fontName='CourseBold',fontSize=24,leading=32,textColor=ink,spaceAfter=18),
 'toc':ParagraphStyle('toc',fontName='Course',fontSize=11,leading=17,textColor=ink,spaceAfter=7),
})

def p(t,s='body'):
 # Some mathematical glyphs are absent from DejaVu Serif; use sans for those.
 chunks=[]
 for ch in t:
  if s=='body' and ord(ch) not in serifmap and ord(ch) in sansmap: chunks.append('<font name="Course">'+escape(ch)+'</font>')
  else: chunks.append(escape(ch))
 return Paragraph(''.join(chunks).replace('\n','<br/>'),styles[s])

def ruled(): return HRFlowable(width='100%',thickness=.7,color=green,spaceBefore=0,spaceAfter=13)
def note(t):
 tab=Table([[p(t)]],colWidths=[465]);tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),mint),('LINEBEFORE',(0,0),(0,0),3,green),('BOX',(0,0),(-1,-1),.4,HexColor('#c5dfce')),('LEFTPADDING',(0,0),(-1,-1),13),('RIGHTPADDING',(0,0),(-1,-1),13),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),3)]));return tab

def formula_box(t):
 tab=Table([[p(t,'formula')]],colWidths=[465]);tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),HexColor('#f0f7f2')),('BOX',(0,0),(-1,-1),.5,HexColor('#bed5c5')),('TOPPADDING',(0,0),(-1,-1),13),('BOTTOMPADDING',(0,0),(-1,-1),13)]));return tab

def table(headers, rows, widths):
 data=[[p(str(x),'small') for x in headers]]+[[p(str(x),'small') for x in row] for row in rows]
 t=Table(data,colWidths=widths,repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),mint),('LINEBELOW',(0,0),(-1,0),.8,green),('LINEBELOW',(0,1),(-1,-1),.3,HexColor('#ccdcd2')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),1)]));return t

def callback(lang,i,title,count):
 fr=lang=='fr'
 def draw(c,d):
  w,h=A4;c.setFillColor(ink)
  if d.page==1:
   c.setFont('CourseBold',14);c.drawString(65,h-72,'BRANCH AND');c.setFillColor(green);c.drawString(177,h-72,'BOUND');c.setFillColor(ink);c.setFont('Course',8);c.drawRightString(w-65,h-72,'SUPPORT PÉDAGOGIQUE' if fr else 'TEACHING MATERIAL');c.setStrokeColor(ink);c.line(65,h-91,w-65,h-91);c.setFillColor(green);c.setFont('CourseBold',11);c.drawString(65,h-110,'RECHERCHE OPÉRATIONNELLE' if fr else 'OPERATIONS RESEARCH');c.setFillColor(ink);c.setFont('Course',8);c.drawString(65,67,'COLLECTION OPTIMISATION ENTIÈRE' if fr else 'INTEGER OPTIMIZATION COLLECTION');c.drawRightString(w-65,67,('CHAPITRE' if fr else 'CHAPTER')+f' {i:02d} / 9');c.line(65,52,w-65,52)
  else:
   c.setFont('Course',8);c.drawString(65,h-36,'BRANCH AND BOUND  |  '+('Recherche opérationnelle' if fr else 'Operations research'));c.drawRightString(w-65,h-36,('Chapitre' if fr else 'Chapter')+f' {i:02d}');c.setStrokeColor(ink);c.line(65,h-44,w-65,h-44);c.line(65,42,w-65,42);c.drawString(65,28,('Chapitre' if fr else 'Chapter')+f' {i:02d} | '+('Support de cours' if fr else 'Course material'));c.drawRightString(w-65,28,f'Page {d.page} / {count}')
 return draw

# Small, topic-specific reference tables supplement the original text.
TABLES_FR={
1:(['Type','Domaine','Exemple'],[['Entier pur','ℤ, avec x≥0 dans le solveur','Nombre de produits'],['Binaire','{0,1}','Choisir un projet'],['Mixte','Entiers et réels','Activer une machine et régler sa production']]),
2:(['Sommet','Z=5x₁+4x₂','Entier ?'],[['(0,0)','0','Oui'],['(9/2,0)','45/2','Non'],['(15/4,5/4)','95/4','Non'],['(0,5)','20','Oui']]),
3:(['Résultat du nœud','Action'],[['Irréalisable','Fermer'],['Borne insuffisante','Élaguer'],['Optimum relaxé entier','Mettre à jour si meilleur et fermer'],['Optimum fractionnaire prometteur','Créer deux enfants']]),
4:(['Nœud','Contraintes ajoutées'],[['P0','Aucune'],['P1','x₁≤3'],['P2','x₁≥4'],['P3','x₁≥4 ; x₂≤0'],['P4','x₁≥4 ; x₂≥1']]),
5:(['Sens','Borne inférieure BI','Borne supérieure BS'],[['MAX','Solution réalisable','Relaxations actives'],['MIN','Relaxations actives','Solution réalisable']]),
6:(['Motif','MAX','MIN'],[['Irréalisable','Fermer','Fermer'],['Entier','Retenir si meilleur','Retenir si meilleur'],['Borne','Zᵢ≤BI','Zᵢ≥BS']]),
7:(['Stratégie','Structure','Priorité'],[['DFS','Pile','Dernier entré'],['BFS','File','Premier entré'],['BEST','File de priorité','Meilleure borne']]),
8:(['Nœud','Solution relaxée','Valeur','Décision'],[['P0','(15/4,5/4)','95/4','Séparer'],['P1','(3,2)','23','Entier'],['P2','(4,5/6)','70/3','Séparer'],['P3','(9/2,0)','45/2','Élagage'],['P4','Aucune','—','Irréalisable']]),
9:(['Modèle','Statut','Justification'],[['max x, x entier≥0','Non borné','x augmente sans limite'],['x entier, x=0,5','Irréalisable','Domaine incompatible'],['min x, x entier≥1','Optimum fini','x=1']])}
TABLES_EN={
1:(['Type','Domain','Example'],[['Pure integer','ℤ, x≥0 in the solver','Number of products'],['Binary','{0,1}','Select a project'],['Mixed','Integers and reals','Activate a machine and set production']]),
2:(['Vertex','Z=5x₁+4x₂','Integral?'],[['(0,0)','0','Yes'],['(9/2,0)','45/2','No'],['(15/4,5/4)','95/4','No'],['(0,5)','20','Yes']]),
3:(['Node result','Action'],[['Infeasible','Close'],['Insufficient bound','Prune'],['Integral relaxed optimum','Update if better and close'],['Promising fractional optimum','Create two children']]),
4:(['Node','Added constraints'],[['P0','None'],['P1','x₁≤3'],['P2','x₁≥4'],['P3','x₁≥4; x₂≤0'],['P4','x₁≥4; x₂≥1']]),
5:(['Direction','Lower bound LB','Upper bound UB'],[['MAX','Feasible solution','Active relaxations'],['MIN','Active relaxations','Feasible solution']]),
6:(['Reason','MAX','MIN'],[['Infeasible','Close','Close'],['Integral','Keep if better','Keep if better'],['Bound','Zᵢ≤LB','Zᵢ≥UB']]),
7:(['Strategy','Structure','Priority'],[['DFS','Stack','Last in'],['BFS','Queue','First in'],['BEST','Priority queue','Best bound']]),
8:(['Node','Relaxed solution','Value','Decision'],[['P0','(15/4,5/4)','95/4','Branch'],['P1','(3,2)','23','Integral'],['P2','(4,5/6)','70/3','Branch'],['P3','(9/2,0)','45/2','Pruned'],['P4','None','—','Infeasible']]),
9:(['Model','Status','Reason'],[['max x, integer x≥0','Unbounded','x grows indefinitely'],['integer x, x=0.5','Infeasible','Incompatible domain'],['min x, integer x≥1','Finite optimum','x=1']])}

# Generate explicit page sections to make the contents accurate and the reading order clear.
# Each page is checked for overflow before the final merge.
for lang,items,details,extras,tables in [('fr',FR,FR_DETAIL,EXTRA_FR,TABLES_FR),('en',EN,EN_DETAIL,EXTRA_EN,TABLES_EN)]:
 fr=lang=='fr';root=Path('static/courses')/lang;root.mkdir(parents=True,exist_ok=True)
 for i,(title,definition,formula,obj,ex,deep) in enumerate(items,1):
  sections=details[i-1]; extra=extras[i-1]; practice=(FR_PRACTICE if fr else EN_PRACTICE)[i-1]; count=7 if i==8 else 6
  # page 1: cover
  story=[Spacer(1,183),p(('Chapitre' if fr else 'Chapter')+f' {i:02d}','coverNum'),p(title,'coverTitle'),HRFlowable(width='20%',hAlign='LEFT',thickness=1.5,color=green,spaceBefore=10,spaceAfter=24),p('Cours, méthodes et exercices d’application corrigés' if fr else 'Course, methods and worked practice exercises'),Spacer(1,20),formula_box(formula),Spacer(1,22),p('Adaptation pédagogique du support « Optimisation en nombres entiers », LESLOUS, UMMTO M1 ISI.' if fr else 'Educational adaptation of “Optimisation en nombres entiers”, LESLOUS, UMMTO M1 ISI.','small'),PageBreak()]
  # page 2: contents and learning objectives
  story.extend([p('Table des matières' if fr else 'Contents','title'),ruled()])
  labels=[('1. '+('Objectifs et notions fondamentales' if fr else 'Objectives and fundamental concepts'),3),('2. '+sections[1][0],3),('3. '+sections[2][0],4),('4. '+sections[3][0],4)]
  if i==8:labels.append(('5. '+('Tableaux du simplexe' if fr else 'Simplex tableaux'),5))
  else:labels.append(('5. '+('Synthèse et repères' if fr else 'Summary and reference points'),5))
  labels.append(('6. '+('Exercice d’application' if fr else 'Practice exercise'),6))
  if i==8:labels.append(('7. '+('Arbre et vérification finale' if fr else 'Tree and final verification'),7))
  toc=Table([[p(x,'toc'),p(str(y),'toc')] for x,y in labels],colWidths=[430,35]);toc.setStyle(TableStyle([('LINEBELOW',(0,0),(-1,-1),.25,HexColor('#d0dfd5')),('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(1,0),(1,-1),'RIGHT')]));story.extend([toc,Spacer(1,26),p('Objectifs pédagogiques' if fr else 'Learning objectives','head'),note(obj),Spacer(1,16),p('Pré-requis' if fr else 'Prerequisites','head'),p('Notions de programmation linéaire, lecture des contraintes, résolution du simplexe et calcul élémentaire des fractions. Les exemples sont expliqués progressivement ; la programmation non linéaire n’est pas traitée par ce solveur.' if fr else 'Basic linear programming, interpretation of constraints, simplex solution and elementary fraction arithmetic. Examples are explained progressively; nonlinear programming is not covered by this solver.'),p('Convention de notation' if fr else 'Notation convention','head'),p('BI ≤ Zopt ≤ BS. En anglais : LB (lower bound) et UB (upper bound). Dans les tableaux du simplexe, la ligne Zⱼ−Cⱼ est utilisée pour MAX. Les variables du solveur sont non négatives.' if fr else 'LB ≤ Zopt ≤ UB (French: BI and BS). The simplex tableaux use the Zⱼ−Cⱼ row for MAX. Solver variables are nonnegative.'),PageBreak()])
  # page 3
  story.extend([p('1. '+('Objectifs et notions fondamentales' if fr else 'Objectives and fundamental concepts'),'title'),ruled(),p(definition),p('1.1. '+sections[0][0],'head'),p(sections[0][1]),p('2. '+sections[1][0],'head'),p(sections[1][1]),Spacer(1,5),formula_box(formula),PageBreak()])
  # page 4
  story.extend([p('3. '+sections[2][0],'title'),ruled(),p(sections[2][1]),p('4. '+sections[3][0],'head'),p(sections[3][1]),Spacer(1,6),p('Exemple de référence' if fr else 'Reference example','head'),p(ex),PageBreak()])
  # page 5: table, special figures or simplex
  if i==8:
   story.extend([p('5. '+('Tableaux du simplexe' if fr else 'Simplex tableaux'),'title'),ruled(),p('Les rapports positifs sélectionnent la variable sortante ; chaque pivot conserve les équations et la faisabilité de la base. Les tableaux donnent les valeurs exactes en fractions.' if fr else 'Positive ratios select the leaving variable; each pivot preserves equations and basis feasibility. The tableaux give exact fractional values.')])
   names=['Tableau initial','Pivot 1 : x₁ entre, s₂ sort','Pivot 2 : x₂ entre, s₁ sort'] if fr else ['Initial tableau','Pivot 1: x₁ enters, s₂ leaves','Pivot 2: x₂ enters, s₁ leaves']
   for name,tab in zip(names,TABLEAUX):
    story.extend([p(name,'head'),table(['Base' if fr else 'Basis','x₁','x₂','s₁','s₂','b'],tab,[77.5]*6)])
   story.extend([Spacer(1,10),note('Z = 95/4 ; x₁ = 15/4 ; x₂ = 5/4. '+('Les coefficients réduits sont non négatifs. La relaxation est optimale, mais fractionnaire.' if fr else 'Reduced coefficients are nonnegative. The relaxation is optimal, but fractional.'))])
  else:
   story.extend([p('5. '+('Synthèse et repères' if fr else 'Summary and reference points'),'title'),ruled()])
   headers,rows=tables[i];story.extend([table(headers,rows,[465/len(headers)]*len(headers)),Spacer(1,16)])
   if i==2:story.extend([region(lang),p('Figure 1. Points entiers admissibles en vert ; optimum relaxé en rouge. Le polygone est le domaine continu.' if fr else 'Figure 1. Integer-feasible points in green; relaxed optimum in red. The polygon is the continuous region.','small')])
   elif i==4:story.extend([tree(lang),p('Figure 1. Arbre du problème de référence, avec contraintes héritées du chemin.' if fr else 'Figure 1. Reference problem tree, with constraints inherited along each path.','small')])
   story.extend([p('Repères du support et compléments' if fr else 'Source notes and extensions','head'),p(deep),p('À retenir' if fr else 'Key takeaway','head'),note(obj)])
  story.append(PageBreak())
  # page 6: exercises and answer with a concrete check and self-assessment.
  story.extend([p('6. '+('Exercice d’application' if fr else 'Practice exercise'),'title'),ruled(),p('Énoncé' if fr else 'Problem statement','head'),note(extra[0]),Spacer(1,20),p('Corrigé détaillé' if fr else 'Worked solution','head'),p(practice[0]),note(extra[1]),Spacer(1,8),p('Auto-évaluation' if fr else 'Self-assessment','head'),p(practice[1]),p('Réponse : ' + practice[2] if fr else 'Answer: '+practice[2]),Spacer(1,10),p('Source et portée' if fr else 'Source and scope','head'),p('LESLOUS, « Optimisation en nombres entiers », UMMTO M1 ISI, 11 pages. Les développements, exercices complémentaires et corrections numériques sont des ajouts pédagogiques, non une reproduction officielle du polycopié.' if fr else 'LESLOUS, “Optimisation en nombres entiers”, UMMTO M1 ISI, 11 pages. Expanded explanations, additional exercises and numerical corrections are pedagogical additions, not an official reproduction of the notes.','small')])
  if i==8:
   headers,rows=tables[i];story.extend([PageBreak(),p('7. '+('Arbre et vérification finale' if fr else 'Tree and final verification'),'title'),ruled(),tree(lang),p('Figure 1. Arbre corrigé de l’exemple du support (sans resserrement de la borne entière).' if fr else 'Figure 1. Corrected reference tree (without integer bound tightening).','small'),table(headers,rows,[70,135,80,180]),Spacer(1,12),p(deep),note('Zopt = 23, (x₁,x₂) = (3,2). BI = BS = 23.' if fr else 'Zopt = 23, (x₁,x₂) = (3,2). LB = UB = 23.')])
  path=root/f'{i:02d}.pdf';doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=65,leftMargin=65,topMargin=65,bottomMargin=60,title=title,author='Branch and Bound — educational adaptation')
  cb=callback(lang,i,title,count);doc.build(story,onFirstPage=cb,onLaterPages=cb)
  actual=len(PdfReader(path).pages);print(lang,i,actual,'expected',count);assert actual==count,(lang,i,actual,count)
 writer=PdfWriter()
 for i in range(1,10):writer.append(str(root/f'{i:02d}.pdf'),outline_item=items[i-1][0])
 writer.add_metadata({'/Title':'Branch and Bound — '+('Cours complet' if fr else 'Complete course')});writer.write(str(root/'complet.pdf'));writer.close()
