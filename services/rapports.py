"""Bilingual, server-generated reports using the unchanged numerical solver.
All node summaries are retained up to explicit report limits; no fabricated calculations.
"""
from io import BytesIO
from math import isfinite, floor, ceil
from xml.sax.saxutils import escape
import numpy as np
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import FancyBboxPatch
from models.branch_bound import resoudre
from services.avance import verifier, detail
from services.pedagogie import enrichir
from services.validation import valider

MAX_NODE_ROWS=2000
MAX_TREE_NODES=120
MAX_TABLEAU_NODES=24
MAX_TABLEAUX=100
GREEN='#08793b'; DARK='#073d30'; MINT='#e8f7eb'

def generate(d,lang='fr',title=None,statement=None):
    valider(d)
    if lang not in ('fr','en'): raise ValueError('Langue invalide')
    fr=lang=='fr'; t=lambda a,b:a if fr else b
    C,A,b,s=[d[k] for k in ('C','A','b','signes')]; types=d.get('types') or ['I']*len(C); sense=d.get('sens','MAX'); strategy=d.get('strategie','BEST')
    r=resoudre(C,A,b,s,sense,types,strategy,d.get('limite',10000),d.get('temps_max',60),d.get('heuristique',True),True)
    enrichir(r,C,A,b,s,sense,types,lang,True)
    v=verifier(C,A,b,s,types,r['x']) if r['x'] is not None else None
    return build(d,r,v,lang,title,statement)

def build(d,r,v,lang='fr',title=None,statement=None):
    fr=lang=='fr'; t=lambda a,b:a if fr else b
    C,A,b,s=[d[k] for k in ('C','A','b','signes')]; types=d.get('types') or ['I']*len(C); sense=d.get('sens','MAX'); n=len(C)
    def fmt(x):
        if x is None: return '—'
        if isinstance(x,(float,int,np.number)): return format(float(x),'.8g').replace('.',',' if fr else '.') if isfinite(x) else '—'
        return str(x)
    def vec(x): return '('+' ; '.join(fmt(i) for i in x)+')' if x is not None else '—'
    def expr(a):
        terms=[]
        for j,c in enumerate(a):
            if c: terms.append(('+' if c>0 and terms else '-' if c<0 else '')+(fmt(abs(c))+' ' if abs(c)!=1 else '')+f'x{j+1}')
        return ' '.join(terms) or '0'
    statuses={'optimal':t('Optimal','Optimal'),'separe':t('Séparé','Branched'),'entier':t('Entier admissible','Integer feasible'),'elague_borne':t('Élagué par borne','Pruned by bound'),'irrealisable':t('Irréalisable','Infeasible'),'non_borne':t('Non borné','Unbounded'),'actif':t('Non exploré','Unexplored'),'limite_noeuds':t('Limite de nœuds','Node limit'),'limite_temps':t('Limite de temps','Time limit'),'indetermine':t('Indéterminé','Undetermined'),'non_borne_relaxation':t('Relaxation non bornée, statut entier non établi','Unbounded relaxation, integer status unresolved')}
    status=lambda s:statuses.get(s,s)
    branch=lambda a:f"x{a['variable']+1} {a['signe']} {fmt(a['valeur'])}"
    sty=getSampleStyleSheet(); sty.add(ParagraphStyle(name='BBBody',fontName='Helvetica',fontSize=10.2,leading=15,textColor=colors.HexColor('#183329'),spaceAfter=7));sty.add(ParagraphStyle(name='BBTitle',fontName='Helvetica-Bold',fontSize=25,leading=30,textColor=colors.HexColor(DARK),spaceAfter=12));sty.add(ParagraphStyle(name='BBHeading',fontName='Helvetica-Bold',fontSize=16,leading=21,textColor=colors.HexColor(GREEN),spaceBefore=13,spaceAfter=8,keepWithNext=True));sty.add(ParagraphStyle(name='BBSub',fontName='Helvetica-Bold',fontSize=12,leading=16,textColor=colors.HexColor(DARK),spaceBefore=8,spaceAfter=5,keepWithNext=True));sty.add(ParagraphStyle(name='BBCell',fontName='Helvetica',fontSize=8.4,leading=11,textColor=colors.HexColor(DARK),wordWrap='CJK'));sty.add(ParagraphStyle(name='BBHeadCell',parent=sty['BBCell'],fontName='Helvetica-Bold',textColor=colors.white))
    story=[]; buffers=[]
    def p(text,style='BBBody'): story.append(Paragraph(escape(str(text)).replace('\n','<br/>'),sty[style]))
    def h(text): p(text,'BBHeading')
    def sub(text): p(text,'BBSub')
    def table(headers,rows,widths=None):
        if not rows: return
        def cell(x,head=False): return Paragraph(escape(fmt(x)),sty['BBHeadCell' if head else 'BBCell'])
        tab=Table([[cell(x,True) for x in headers]]+[[cell(x) for x in row] for row in rows],colWidths=widths or [511/len(headers)]*len(headers),repeatRows=1,hAlign='LEFT')
        tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(GREEN)),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor(MINT)]),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#d5e6da')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.extend([tab,Spacer(1,8)])
    def figure(fig,height=225):
        buf=BytesIO(); FigureCanvasAgg(fig); fig.savefig(buf,format='png',dpi=145,bbox_inches='tight',facecolor='white',pad_inches=.12);buf.seek(0); buffers.append(buf); im=Image(buf); scale=min(511/im.imageWidth,height/im.imageHeight); im.drawWidth=im.imageWidth*scale;im.drawHeight=im.imageHeight*scale;story.extend([im,Spacer(1,8)])
    p(t('Rapport de résolution','Solution report'),'BBTitle');p(title or t('Problème personnalisé','Custom problem'),'BBSub')
    if statement:p(statement)
    table([t('Statut','Status'),t('Stratégie','Strategy'),t('Variables / contraintes','Variables / constraints')],[[status(r['statut']),r['strategie'],f'{n} / {len(b)}']]);table(['Z','BI / LB','BS / UB','GAP (%)',t('Nœuds traités','Processed nodes')],[[r['z'],r['BI'],r['BS'],r['gap_pct'],r['noeuds_traites']]])
    h(t('Sommaire','Contents'));p(t('1. Modélisation et domaines\n2. Relaxation et forme standard\n3. Arbre et décisions de séparation\n4. Tableaux du simplexe et pivots\n5. Graphiques et convergence\n6. Solution, vérification et conclusion','1. Model and domains\n2. Relaxation and standard form\n3. Search tree and branching decisions\n4. Simplex tableaux and pivots\n5. Charts and convergence\n6. Solution, verification and conclusion'))
    h(t('1. Modélisation et domaines','1. Model and domains'));p(f'{sense} Z = {expr(C)}');
    for i,(a,rel,rhs) in enumerate(zip(A,s,b),1):p(f'C{i}: {expr(a)} {rel} {fmt(rhs)}')
    table([t('Variable','Variable'),t('Coefficient objectif','Objective coefficient'),t('Domaine','Domain')],[[f'x{i+1}',c,{'I':t('Entier >= 0','Integer >= 0'),'B':'{0, 1}','C':t('Réel >= 0','Real >= 0')}[ty]] for i,(c,ty) in enumerate(zip(C,types))]);
    h(t('2. Relaxation et forme standard','2. Relaxation and standard form'));p(t('On conserve les contraintes linéaires et les bornes binaires 0 <= x <= 1, en supprimant provisoirement les conditions d’intégralité. Après normalisation du second membre, une contrainte <= reçoit une variable d’écart ; >= une variable d’excédent et, si nécessaire, une artificielle ; = une artificielle.','Retain linear constraints and binary bounds 0 <= x <= 1 while temporarily removing integrality. After RHS normalization, <= receives a slack variable; >= a surplus and, when needed, an artificial variable; = an artificial variable.'))
    p(t('En maximisation, la relaxation fournit une borne supérieure ; en minimisation, une borne inférieure. Une solution entière admissible fournit la borne opposée.','For maximization the relaxation yields an upper bound; for minimization a lower bound. An integer-feasible solution provides the opposite bound.'))
    nodes=r['noeuds']; root=nodes[0]; p(f"P0 : {status(root.get('statut_relaxation'))} ; x = {vec(root.get('x'))} ; Z = {fmt(root.get('z'))}")
    h(t('3. Arbre et décisions de séparation','3. Search tree and branching decisions'))
    # Small trees are drawn completely. Large trees show a labeled overview plus a node ledger.
    shown=nodes[:MAX_TREE_NODES]; depths={}; layers={}
    for node in shown:
        dep=0 if node['parent'] is None else depths.get(node['parent'],0)+1;depths[node['id']]=dep;layers.setdefault(dep,[]).append(node)
    # Paginate by groups of depths and columns if too wide: for large trees show first 30 nodes only, full ledger below.
    if len(shown)>30 or max(map(len,layers.values()))>8 or len(layers)>8: shown=shown[:min(20,len(shown))]; layers={}
    for node in shown:
        if not any(node in l for l in layers.values()):layers.setdefault(depths[node['id']],[]).append(node)
    if len(shown)<len(nodes):p(t(f'Aperçu de {len(shown)} nœuds sur {len(nodes)} ; les relations parent-enfant figurent dans le tableau ci-dessous.',f'Preview of {len(shown)} of {len(nodes)} nodes; parent-child relationships are in the ledger below.'))
    fig=Figure(figsize=(8.1,max(2.2,min(8,1.15*len(layers)))));ax=fig.add_subplot(111);ax.axis('off');width=max(3,max(map(len,layers.values())));pos={}
    for dep,layer in layers.items():
        for i,node in enumerate(layer):pos[node['id']]=((i+.5)*width/len(layer),-dep*1.5)
    for node in shown:
        if node['parent'] in pos:
            x,y=pos[node['id']];px,py=pos[node['parent']];ax.plot([px,x],[py-.39,y+.39],color='#339354',lw=1.4,zorder=1);a=node['contraintes_ajoutees'][-1];ax.text((px+x)/2,(py+y)/2,branch(a),fontsize=7,ha='center',va='center',bbox=dict(facecolor='white',edgecolor='none',pad=1))
    for node in shown:
        x,y=pos[node['id']];bad=node['statut'] in ('irrealisable','elague_borne');fc='#fee5e3' if bad else '#c8f1c8' if node['statut']=='entier' else '#eaf7ed';ec='#c84a43' if bad else GREEN;ww=min(.94,width/max(map(len,layers.values()))*.9);ax.add_patch(FancyBboxPatch((x-ww/2,y-.38),ww,.76,boxstyle='round,pad=.035',facecolor=fc,edgecolor=ec,zorder=2));ax.text(x,y,f"P{node['id']}\nZ = {fmt(node.get('z'))}\n{status(node['statut'])}",ha='center',va='center',fontsize=7.3,zorder=3)
    ax.set_xlim(-.15,width+.15);ax.set_ylim(-max(layers)*1.5-.65,.65);figure(fig,310)
    if len(nodes)>MAX_NODE_ROWS:p(t(f'Le rapport limite le registre à {MAX_NODE_ROWS} nœuds. Export CSV du solveur pour le registre complet.',f'Report ledger limited to {MAX_NODE_ROWS} nodes. Use solver CSV for the complete ledger.'))
    table([t('Nœud','Node'),t('Parent','Parent'),t('Branche','Branch'),'Z LP',t('Décision','Decision')],[[f"P{a['id']}",f"P{a['parent']}" if a['parent'] is not None else '—',branch(a['contraintes_ajoutees'][-1]) if a['contraintes_ajoutees'] else '—',a.get('z'),status(a['statut'])] for a in nodes[:MAX_NODE_ROWS]],[42,45,118,72,234]);
    ev={e['noeud']:e for e in r['etapes']}
    for node in nodes[:MAX_NODE_ROWS]:
        a=ev.get(node['id'],{});msg=f"P{node['id']} : {status(node['statut'])}."
        if node.get('x') is not None:msg+=f" x = {vec(node['x'])}, Z = {fmt(node.get('z'))}."
        if node['statut']=='separe':
            j=node['variable_separation']; xx=node.get('x',node.get('point_admissible'))[j];msg+=t(' Variable fractionnaire : ',' Fractional variable: ')+f'x{j+1} = {fmt(xx)}; x{j+1} <= {floor(xx)} / x{j+1} >= {ceil(xx)}.'
        elif node['statut']=='elague_borne':msg+=t(' La borne optimiste ne permet pas d’améliorer la solution entière connue (éventuellement après arrondi de la borne pour un objectif entier).',' The optimistic bound cannot improve the incumbent (possibly after rounding the bound for an integer-valued objective).')
        elif node['statut']=='irrealisable':msg+=t(' Aucun point ne satisfait les contraintes du sous-problème.',' No point satisfies the subproblem constraints.')
        elif node['statut']=='entier':msg+=t(' Les variables discrètes respectent leur domaine ; le nœud est fermé.',' Discrete variables satisfy their domains; the node is closed.')
        if node.get('certificat'):msg+=t(' Certificat : ',' Certificate: ')+str(node['certificat'])
        if a:msg+=f" BI = {fmt(a.get('BI'))}, BS = {fmt(a.get('BS'))}."
        p(msg)
    h(t('4. Tableaux du simplexe et pivots','4. Simplex tableaux and pivots'))
    p(t('Tableaux enregistrés avant chaque pivot. La colonne entrante et la ligne sortante déterminent le pivot p ; on divise la ligne pivot par p puis on annule les autres coefficients de sa colonne. Les tableaux larges sont découpés horizontalement.','Tableaux recorded before each pivot. The entering column and leaving row determine pivot p; divide the pivot row by p, then eliminate other coefficients in its column. Wide tableaux are split horizontally.'))
    processed=[a for a in nodes if a['id'] in ev];total=0; included=0
    # For small cases, include all recorded tableaux and recompute missing node details deterministically.
    for node in processed[:MAX_TABLEAU_NODES]:
        if total>=MAX_TABLEAUX:break
        hist=node.get('tableaux_simplexe')
        if hist is None:
            try: hist=detail(C,A,b,s,sense,types,node['contraintes_ajoutees'])['historique']
            except (ValueError,ArithmeticError):hist=[]
        sub(f"P{node['id']} - {status(node['statut'])}"); included+=1
        if not hist:p(t('Aucun tableau disponible.','No tableau available.'))
        for k,a in enumerate(hist):
            if total>=MAX_TABLEAUX:break
            total+=1; names=a['noms'];base=a['base'];ent=a.get('entrante');out=a.get('sortante');phase={'Nettoyage':t('Nettoyage','Cleanup'),'Phase 1':'Phase 1','Phase 2':'Phase 2'}.get(a['phase'],a['phase'])
            p(f"{t('Tableau','Tableau')} {k+1} - {phase} | {t('Entrante','Entering')}: {names[ent] if ent is not None else '—'} | {t('Sortante','Leaving')}: {names[base[out]] if out is not None and out<len(base) else '—'} | Pivot: {fmt(a.get('pivot'))}")
            if a.get('rapports') is not None:p(t('Rapports : ','Ratios: ')+vec(a['rapports']))
            T=a['tableau']; headers=names+['b'];
            if len(headers)>25 and k not in (0,len(hist)-1):
                p(t('Tableau intermédiaire omis pour limiter la taille du rapport ; les détails du pivot sont conservés.', 'Intermediate tableau omitted to limit report size; pivot details are retained.')); continue
            for start in range(0,len(headers),8):
                stop=min(start+8,len(headers));table([t('Base','Basis')]+headers[start:stop],[[names[base[i]] if i<len(base) else 'Z',*row[start:stop]] for i,row in enumerate(T)])
    if included<len(processed) or total>=MAX_TABLEAUX:p(t(f'Annexe limitée à {MAX_TABLEAU_NODES} nœuds et {MAX_TABLEAUX} tableaux ; les autres tableaux sont accessibles dans le solveur.',f'Appendix limited to {MAX_TABLEAU_NODES} nodes and {MAX_TABLEAUX} tableaux; other tableaux are available in the solver.'))
    h(t('5. Graphiques et convergence','5. Charts and convergence'))
    conv=r['pedagogie']['convergence'];fig=Figure(figsize=(7.7,3.1));ax=fig.add_subplot(111)
    for key,col in [('BI','#d29a10'),('BS',GREEN)]:
        vals=[np.nan if a[key] is None else a[key] for a in conv]
        if any(np.isfinite(vals)):ax.step(range(1,len(vals)+1),vals,where='post',label=key,color=col,lw=2);ax.scatter(range(1,len(vals)+1),vals,color=col,s=12 if len(vals)<100 else 2)
    ax.set_xlabel(t('Nœuds traités','Processed nodes'));ax.set_ylabel('Z');ax.grid(alpha=.2);handles,_=ax.get_legend_handles_labels()
    if handles:ax.legend();fig.tight_layout();figure(fig)
    else:p(t('Aucune borne finie enregistrée.','No finite bound recorded.'))
    g=r['pedagogie'].get('graphique',{});V=np.asarray(g.get('sommets',[]));P=np.asarray(g.get('points_entiers',[]));lim=g.get('fenetre');
    if lim and n in (2,3) and len(V):
        sub(t('Région admissible et solution','Feasible region and solution'));fig=Figure(figsize=(7.6,4.2));ax=fig.add_subplot(111,projection='3d' if n==3 else None)
        if n==2:
            if len(V)>=3:ax.fill(V[:,0],V[:,1],color='#bcebc3',alpha=.7,label=t('Région relaxée','Relaxed region'))
            else:ax.plot(V[:,0],V[:,1],color=GREEN,lw=2,marker='o',label=t('Région relaxée','Relaxed region'))
            xx=np.linspace(0,lim[0]*1.08,100)
            for i,(a,rhs) in enumerate(zip(A,b),1):
                if a[1]:ax.plot(xx,(rhs-a[0]*xx)/a[1],lw=1,label=f'C{i}')
                elif a[0]:ax.axvline(rhs/a[0],lw=1,label=f'C{i}')
            ax.set_xlim(0,lim[0]*1.08);ax.set_ylim(0,lim[1]*1.08);ax.grid(alpha=.2)
        else:
            from mpl_toolkits.mplot3d.art3d import Poly3DCollection
            faces=g.get('faces',[])
            if faces:ax.add_collection3d(Poly3DCollection(V[faces],facecolor='#98dda8',edgecolor='#408b57',alpha=.3))
            ax.scatter(*V.T,color='#418d54',s=12);ax.set_zlabel('x3');ax.set_xlim(0,lim[0]*1.08);ax.set_ylim(0,lim[1]*1.08);ax.set_zlim(0,lim[2]*1.08)
        if len(P):ax.scatter(*P.T,color=GREEN,s=16,label=t('Points entiers','Integer points'))
        for x,col,marker,label in [(g.get('optimum_relaxe'),'#e8a21c','D',t('Relaxation','Relaxation')),(r['x'],'#cc3333','*',t('Solution retenue','Selected solution'))]:
            if x is not None:ax.scatter(*x,color=col,marker=marker,s=90,label=label,zorder=10)
        ax.set_xlabel('x1');ax.set_ylabel('x2');ax.legend(fontsize=7,loc='best');fig.tight_layout();figure(fig,285)
        if not g.get('region_exacte'):p(t('Domaine non borné : représentation limitée à la fenêtre indiquée.','Unbounded domain: displayed within the indicated window only.'))
        if not g.get('points_entiers_complets'):p(t('Les points entiers ne constituent pas nécessairement une énumération exhaustive.','Integer points are not necessarily an exhaustive enumeration.'))
    elif n>3:
        sub(t('Coordonnées parallèles','Parallel coordinates'));fig=Figure(figsize=(7.7,3.1));ax=fig.add_subplot(111);series=g.get('series',[])[:30]
        for a in series:ax.plot(range(1,n+1),a['x'],color='#90c6a0',alpha=.5)
        if r['x'] is not None:ax.plot(range(1,n+1),r['x'],color=GREEN,lw=2,label=t('Solution retenue','Selected solution'));ax.legend()
        ax.set_xlabel(t('Indice de variable','Variable index'));ax.set_ylabel(t('Valeur','Value'));ax.grid(alpha=.2);fig.tight_layout();figure(fig);p(t('Cette représentation montre des vecteurs de solutions, pas la région admissible.','This shows solution vectors, not the feasible region.'))
    else:p(t('Région 2D/3D indisponible pour ce problème.','2D/3D region unavailable for this problem.'))
    h(t('6. Solution, vérification et conclusion','6. Solution, verification and conclusion'));p(f"{status(r['statut'])} | Z = {fmt(r['z'])} | x = {vec(r['x'])}",'BBSub')
    if v:
        table([t('Variable','Variable'),t('Valeur','Value'),t('Domaine respecté','Domain satisfied')],[[f"x{a['index']+1}",a['valeur'],t('Oui','Yes') if a['respectee'] else t('Non','No')] for a in v['variables']]);table([t('Contrainte','Constraint'),t('Valeur calculée','Computed LHS'),t('Signe','Relation'),'b',t('Respectée','Satisfied')],[[a['index']+1,a['gauche'],a['signe'],a['droite'],t('Oui','Yes') if a['respectee'] else t('Non','No')] for a in v['contraintes']]);p(f"Z = {expr(C)} = {fmt(v['z'])}")
    if r['statut']=='optimal' and v and v['admissible']:p(t('Les bornes coïncident à la tolérance numérique du solveur. La solution est admissible et optimale. Il peut exister d’autres solutions optimales.','The bounds coincide within solver numerical tolerance. The solution is feasible and optimal. Other optimal solutions may exist.'))
    elif r['statut']=='irrealisable':p(t('Aucune solution admissible n’a été trouvée et la recherche conclut à l’irréalisabilité.','No feasible solution exists according to the completed search.'))
    elif r['statut']=='non_borne':p(t('Le moteur a établi un certificat de non-bornitude.','The solver established an unboundedness certificate.'))
    else:p(t('La résolution ne certifie pas une solution optimale. Examiner le statut et les bornes disponibles.','The run does not certify an optimal solution. Review its status and available bounds.'))
    stream=BytesIO();doc=SimpleDocTemplate(stream,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=57,bottomMargin=48,title=title or 'Branch and Bound',author='Branch and Bound')
    def frame(canvas,doc):
        W,H=A4;canvas.setFillColor(colors.HexColor(DARK));canvas.rect(0,H-40,W,40,fill=1,stroke=0);canvas.setFillColor(colors.white);canvas.setFont('Helvetica-Bold',13);canvas.drawString(42,H-25,'Branch and Bound');canvas.setFont('Helvetica',9);canvas.drawRightString(W-42,H-25,t('Rapport académique','Academic report'));canvas.setStrokeColor(colors.HexColor('#d1e8d7'));canvas.line(42,36,W-42,36);canvas.setFillColor(colors.HexColor(DARK));canvas.setFont('Helvetica',8);canvas.drawString(42,23,t('Optimisation en variables entières','Integer optimization'));canvas.drawRightString(W-42,23,f'Page {doc.page}')
    doc.build(story,onFirstPage=frame,onLaterPages=frame);return stream.getvalue()
