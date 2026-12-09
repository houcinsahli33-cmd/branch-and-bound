"""Export the displayed result snapshot to a real OOXML workbook."""
from io import BytesIO
import math
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def generate_excel(model, results, lang='fr'):
    if lang not in ('fr','en') or not isinstance(results,list) or not 1<=len(results)<=3:
        raise ValueError('Invalid export options')
    fr=lang=='fr'
    t=lambda a,b:a if fr else b
    wb=Workbook(); ws=wb.active; ws.title=t('Résultats','Results')
    def safe(v):
        if v is None or type(v) in (int,bool): return v
        if type(v) is float: return v if math.isfinite(v) else None
        if isinstance(v,list): v=' ; '.join(str(x) for x in v)[:32000]
        if not isinstance(v,str): raise ValueError('Invalid cell')
        return "'"+v[:31999] if v.startswith(('=','+','-','@')) else v[:32000]
    def row(sheet, values): sheet.append([safe(v) for v in values])
    row(ws,[t('Stratégie','Strategy'),t('Statut','Status'),'Z','BI','BS','GAP %',t('Temps (ms)','Time (ms)'),t('Nœuds','Nodes'),t('Solution','Solution')])
    for r in results:
        if not isinstance(r,dict) or r.get('strategie') not in ('DFS','BFS','BEST') or not isinstance(r.get('noeuds'),list) or not isinstance(r.get('etapes'),list): raise ValueError('Invalid result')
        row(ws,[r.get(k) for k in ('strategie','statut','z','BI','BS','gap_pct','temps_ms','noeuds_traites','x')])
    m=wb.create_sheet(t('Modèle','Model')); row(m,['#',*['x'+str(i+1) for i in range(len(model['C']))],t('Signe','Relation'),'b'])
    row(m,[model['sens'],*model['C'],None,None]); row(m,[t('Domaines','Domains'),*(model.get('types') or ['I']*len(model['C'])),None,None])
    for i,(a,s,b) in enumerate(zip(model['A'],model['signes'],model['b']),1): row(m,[i,*a,s,b])
    for i,r in enumerate(results,1):
        n=wb.create_sheet(f'{r["strategie"]}-{i} '+t('Nœuds','Nodes')); row(n,['ID',t('Parent','Parent'),t('Statut','Status'),'Z',t('Solution','Solution'),'Pivots'])
        for v in r['noeuds'][:50000]: row(n,[v.get(k) for k in ('id','parent','statut','z','x','pivots')])
        e=wb.create_sheet(f'{r["strategie"]}-{i} '+t('Bornes','Bounds')); row(e,['#',t('Nœud','Node'),t('Statut','Status'),'BI','BS'])
        for j,v in enumerate(r['etapes'][:50000],1): row(e,[j,v.get('noeud'),v.get('statut'),v.get('BI'),v.get('BS')])
    for s in wb:
        s.freeze_panes='B2'; s.auto_filter.ref=s.dimensions
        for c in s[1]: c.fill=PatternFill('solid',fgColor='087D31'); c.font=Font(color='FFFFFF',bold=True); c.alignment=Alignment(horizontal='center')
        for col in s.iter_cols(max_row=min(s.max_row,100)):
            width=max(len(str(c.value or '')) for c in col); s.column_dimensions[get_column_letter(col[0].column)].width=min(45,max(12,width+3))
    stream=BytesIO();wb.save(stream);return stream.getvalue()
