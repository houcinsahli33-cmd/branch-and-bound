"""A bilingual report of the exact displayed comparison snapshot."""
from io import BytesIO
from math import isfinite
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def generate_comparison(model, results, lang='fr'):
    if lang not in ('fr','en') or not isinstance(results,list) or not 1<=len(results)<=3:
        raise ValueError('Invalid comparison')
    fr=lang=='fr';t=lambda a,b:a if fr else b
    valid=lambda v:type(v) in (float,int) and isfinite(v)
    def fmt(v): return ('%.7g'%v).replace('.',',' if fr else '.') if valid(v) else '—'
    def expr(a):
        terms=[]
        for i,c in enumerate(a):
            if c:terms.append((' + ' if c>0 and terms else ' - ' if c<0 else '')+(fmt(abs(c))+' ' if abs(c)!=1 else '')+f'x{i+1}')
        return ''.join(terms) or '0'
    statuses={'optimal':t('Optimal','Optimal'),'irrealisable':t('Irréalisable','Infeasible'),'non_borne':t('Non borné','Unbounded'),'limite_noeuds':t('Limite de nœuds','Node limit'),'limite_temps':t('Limite de temps','Time limit'),'indetermine':t('Indéterminé','Undetermined')}
    for v in results:
        if not isinstance(v,dict) or v.get('strategie') not in ('DFS','BFS','BEST') or not isinstance(v.get('noeuds'),list) or not isinstance(v.get('etapes'),list) or not valid(v.get('noeuds_traites')) or not valid(v.get('temps_ms')):raise ValueError('Invalid result')
        if any(not isinstance(e,dict) for e in v['noeuds']+v['etapes']):raise ValueError('Invalid node')
    styles=getSampleStyleSheet();styles.add(ParagraphStyle(name='TitleBB',fontName='Helvetica-Bold',fontSize=22,leading=26,textColor=colors.HexColor('#07552b'),spaceAfter=15));styles.add(ParagraphStyle(name='HeadBB',fontName='Helvetica-Bold',fontSize=14,leading=18,textColor=colors.HexColor('#087d31'),spaceBefore=10,spaceAfter=8));styles.add(ParagraphStyle(name='TextBB',fontName='Helvetica',fontSize=10,leading=15,spaceAfter=6,textColor=colors.HexColor('#183a2d')));styles.add(ParagraphStyle(name='CellBB',parent=styles['TextBB'],fontSize=8,leading=11,spaceAfter=0,wordWrap='CJK'));styles.add(ParagraphStyle(name='CellHeadBB',parent=styles['CellBB'],fontName='Helvetica-Bold',textColor=colors.white));story=[];buffers=[]
    def p(s,style='TextBB'):story.append(Paragraph(escape(str(s)),styles[style]))
    def figure(fig):
        buf=BytesIO();FigureCanvasAgg(fig);fig.savefig(buf,format='png',dpi=145,bbox_inches='tight',facecolor='white');buf.seek(0);buffers.append(buf);im=Image(buf);scale=min(505/im.imageWidth,170/im.imageHeight);im.drawWidth=im.imageWidth*scale;im.drawHeight=im.imageHeight*scale;story.extend([im,Spacer(1,7)])
    p('Branch and Bound','TitleBB');p(t('Rapport de comparaison des stratégies','Strategy comparison report'),'HeadBB');p(t('Comparaison des résultats calculés, avec les mêmes paramètres du modèle. Les temps dépendent de la machine et de la charge.','Comparison of computed results under the same model settings. Timings depend on the machine and load.'))
    p(t('1. Modèle analysé','1. Model analyzed'),'HeadBB');p(f"{model['sens']} Z = {expr(model['C'])}")
    for a,s,b in zip(model['A'],model['signes'],model['b']):p(f'{expr(a)} {s} {fmt(b)}')
    p(' ; '.join(f'x{i+1}: '+({'I':t('entier','integer'),'B':t('binaire','binary'),'C':t('continu','continuous')}[ty]) for i,ty in enumerate(model.get('types') or ['I']*len(model['C']))))
    p(t('2. Résultats comparés','2. Comparison results'),'HeadBB')
    heads=[t('Stratégie','Strategy'),t('Statut','Status'),'Z','BI','BS','GAP %',t('Nœuds','Nodes'),t('Élagués','Pruned'),t('Temps ms','Time ms')]; rows=[]
    for v in results:rows.append([v['strategie'],statuses.get(v.get('statut'),str(v.get('statut','—'))),fmt(v.get('z')),fmt(v.get('BI')),fmt(v.get('BS')),fmt(v.get('gap_pct')),fmt(v.get('noeuds_traites')),sum(n.get('statut') in ('elague_borne','irrealisable') for n in v['noeuds']),fmt(v.get('temps_ms'))])
    matrix=[[Paragraph(escape(str(x)),styles['CellHeadBB']) for x in heads]]+[[Paragraph(escape(str(x)),styles['CellBB']) for x in row] for row in rows];tab=Table(matrix,colWidths=[60,80,45,45,45,55,55,55,60],repeatRows=1);tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#087d31')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eaf7ed')]),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#cadfd0')),('VALIGN',(0,0),(-1,-1),'TOP')]));story.append(tab)
    for v in results:p(v['strategie']+' — '+t('Solution','Solution')+' : '+(' ; '.join(f'x{i+1}={fmt(x)}' for i,x in enumerate(v['x'])) if isinstance(v.get('x'),list) else '—'))
    p(t('3. Graphiques','3. Charts'),'HeadBB');fig=Figure(figsize=(6.3,2.2));ax=fig.add_subplot(111);palette={'DFS':'#e4a80c','BFS':'#1677ce','BEST':'#078d36'}
    for v in results:
        for k,style in [('BI','--'),('BS','-')]:
            ys=[e.get(k) if valid(e.get(k)) else float('nan') for e in v['etapes']];
            if ys and any(isfinite(x) for x in ys):ax.plot(range(1,len(ys)+1),ys,style,color=palette[v['strategie']],label=v['strategie']+' '+k,linewidth=1.6,drawstyle='steps-post')
    ax.set_xlabel(t('Nœuds traités','Processed nodes'));ax.set_ylabel('Z');ax.grid(alpha=.2)
    if ax.lines:ax.legend(fontsize=7,ncol=3)
    figure(fig);fig=Figure(figsize=(6,2));ax=fig.add_subplot(111);ax.bar([v['strategie'] for v in results],[v['noeuds_traites'] for v in results],color=[palette[v['strategie']] for v in results]);ax.set_ylabel(t('Nœuds traités','Processed nodes'));ax.grid(axis='y',alpha=.2);figure(fig)
    p(t('4. Conclusion','4. Conclusion'),'HeadBB');optimal=[v for v in results if v.get('statut')=='optimal']
    if optimal:
        best=min(optimal,key=lambda v:(v['noeuds_traites'],v['temps_ms']));p(t('Parmi les stratégies ayant prouvé l’optimalité, le plus petit nombre de nœuds est obtenu par ','Among strategies with proven optimality, the fewest nodes were processed by ')+best['strategie']+f" ({best['noeuds_traites']}).")
    else:p(t('Aucune stratégie ne fournit de preuve d’optimalité dans cette comparaison.','No strategy provides a proof of optimality in this comparison.'))
    p(t('Le classement dépend du problème et des limites de calcul ; aucune stratégie n’est universellement la meilleure.','Ranking depends on the problem and computation limits; no strategy is universally best.'))
    buf=BytesIO();doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=39,rightMargin=39,topMargin=40,bottomMargin=40,title='Branch and Bound – comparison');doc.build(story);return buf.getvalue()
