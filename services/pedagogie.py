"""Données pédagogiques indépendantes de toute interface graphique."""
from itertools import combinations, product
from collections import Counter
import math
import numpy as np
from models.simplex import resoudre as simplex, forme_standard

MESSAGES = {
 'separe': ('Solution fractionnaire : séparation.', 'Fractional solution: branching.'),
 'entier': ('Solution entière admissible : fermeture du nœud.', 'Integer-feasible solution: node closed.'),
 'elague_borne': ('La borne ne permet pas d’améliorer la meilleure solution.', 'The bound cannot improve the incumbent.'),
 'irrealisable': ('Contraintes incompatibles : nœud éliminé.', 'Infeasible constraints: node pruned.'),
 'actif': ('Nœud restant à explorer.', 'Node awaiting exploration.'),
 'non_borne': ('Objectif non borné.', 'Unbounded objective.'),
 'non_borne_relaxation': ('Relaxation non bornée, statut entier non établi.', 'Unbounded relaxation, integer status unresolved.'),
}

def geometrie(C,A,b,signes,types,r):
    n=len(C); A=np.asarray(A,float); b=np.asarray(b,float)
    root=r['noeuds'][0]; result={'dimension':n,'optimum_relaxe':root.get('x'),'solution_entiere':r['x']}
    if n>3:
        result.update(mode='coordonnees_paralleles', region_exacte=False, axes=[f'x{i+1}' for i in range(n)], series=[{'noeud':v['id'],'x':v['x']} for v in r['noeuds'] if 'x' in v][:200], series_limite=200)
        return result
    rows=[]; rhs=[]
    for a,v,s in zip(A,b,signes):
        if s in ('<=','='): rows.append(a); rhs.append(v)
        if s in ('>=','='): rows.append(-a); rhs.append(-v)
    for i,t in enumerate(types):
        e=np.eye(n)[i]; rows.append(-e); rhs.append(0.)
        if t=='B': rows.append(e); rhs.append(1.)
    G=np.asarray(rows); h=np.asarray(rhs); eps=1e-7
    # Déterminer les limites des axes, y compris si l'objectif est borné mais pas le domaine.
    maxima=[]
    for i in range(n):
        s=simplex(np.eye(n)[i],G,h,['<=']*len(h),'MAX',detecter_multiples=False,garder_historique=False)
        if s.statut=='irrealisable': return dict(result,mode='geometrie',statut='irrealisable',sommets=[],points_entiers=[])
        maxima.append(float(s.z) if s.statut=='optimal' else None)
    # Fenêtre explicite pour les domaines non bornés ou indéterminés.
    limits=[max(1.,v) if v is not None else max(10.,(r['x'] or [0]*n)[i]*1.2,(root.get('x') or [0]*n)[i]*1.2) for i,v in enumerate(maxima)]
    H=np.vstack([G,np.eye(n)]); k=np.r_[h,limits]
    vertices=[]; seen=set()
    for ids in combinations(range(len(k)),n):
        try: p=np.linalg.solve(H[list(ids)],k[list(ids)])
        except np.linalg.LinAlgError: continue
        if np.all(H@p<=k+eps):
            key=tuple(np.round(p,8))
            if key not in seen: seen.add(key); vertices.append(p.tolist())
    if n==2 and vertices:
        center=np.mean(vertices,axis=0); vertices.sort(key=lambda p:math.atan2(p[1]-center[1],p[0]-center[0]))
    # Points de grille uniquement lorsque toutes les variables sont discrètes.
    sizes=[math.floor(v+eps)+1 for v in limits]; points=[]; complete=False
    if all(t!='C' for t in types) and math.prod(sizes)<=20000:
        points=[list(p) for p in product(*(range(s) for s in sizes)) if np.all(G@p<=h+eps)]; complete=all(v is not None for v in maxima)
    faces=[]
    if n==3 and len(vertices)>=4 and np.linalg.matrix_rank(np.asarray(vertices)-vertices[0],tol=eps)==3:
        V=np.asarray(vertices); known=set()
        for a,v in zip(H,k):
            ids=np.flatnonzero(np.abs(V@a-v)<=eps).tolist()
            if len(ids)<3 or np.linalg.norm(a)<=eps or np.linalg.matrix_rank(V[ids]-V[ids[0]],tol=eps)!=2: continue
            key=tuple(sorted(ids))
            if key in known: continue
            known.add(key); normal=a/np.linalg.norm(a); axis=np.eye(3)[np.argmin(np.abs(normal))]
            u=np.cross(normal,axis); u/=np.linalg.norm(u); w=np.cross(normal,u); center=V[ids].mean(axis=0)
            ids.sort(key=lambda i:math.atan2(float((V[i]-center)@w),float((V[i]-center)@u)))
            faces.extend([[ids[0],ids[j],ids[j+1]] for j in range(1,len(ids)-1)])
    return dict(result,faces=faces,mode='geometrie',statut='borne'  if all(v is not None for v in maxima) else 'fenetre_limitee',region_exacte=all(v is not None for v in maxima),fenetre=limits,sommets=vertices,points_entiers=points,points_entiers_complets=complete,contraintes={'A':G.tolist(),'b':h.tolist()})

def enrichir(r,C,A,b,signes,sens='MAX',types=None,langue='fr',graphique=True):
    if langue not in ('fr','en'): raise ValueError('Langue invalide')
    types=types if types is not None else ['I']*len(C)
    T,base,noms,art=forme_standard(np.asarray(A,float),np.asarray(b,float),signes)
    children={v['id']:[] for v in r['noeuds']}; edges=[]
    for v in r['noeuds']:
        if v['parent'] is not None:
            children[v['parent']].append(v['id']); edges.append({'source':v['parent'],'cible':v['id'],'contrainte':v['contraintes_ajoutees'][-1]})
    byid={v['id']:v for v in r['noeuds']}; texts=[]; idx=0 if langue=='fr' else 1
    for e in r['etapes']:
        v=byid[e['noeud']]; msg=MESSAGES.get(e['statut'],('Statut non résolu.', 'Unresolved status.'))[idx]
        if e['statut']=='separe':
            j=v['variable_separation']; x=v.get('x',v.get('point_admissible'))[j]; msg+=f' x{j+1} = {x:.8g} : x{j+1} <= {math.floor(x)}, x{j+1} >= {math.ceil(x)}.'
        texts.append(dict(e,explication=msg,z_relaxation=v.get('z')))
    conv=[]
    for i,e in enumerate(r['etapes']):
        lo,hi=e['BI'],e['BS']; incumbent=lo if sens=='MAX' else hi
        gap=None if lo is None or hi is None else max(0,hi-lo)/max(1,abs(incumbent))*100
        conv.append(dict(iteration=i+1,noeud=e['noeud'],BI=lo,BS=hi,gap_pct=gap))
    r['pedagogie']={'langue':langue,'formulation':{'C':list(C),'A':np.asarray(A).tolist(),'b':list(b),'signes':list(signes),'sens':sens,'types':list(types),'non_negativite':True},'forme_standard_initiale':{'tableau':T.tolist(),'base':base,'noms':noms,'artificielles':art,'note':'Contraintes initiales seules / Initial constraints only'},'arbre':{'racine':0,'aretes':edges,'enfants':children},'explications':texts,'convergence':conv,'statistiques':{'statuts':dict(Counter(v['statut'] for v in r['noeuds'])),'pivots':sum(v.get('pivots',0) for v in r['noeuds'])}}
    if graphique: r['pedagogie']['graphique']=geometrie(C,A,b,signes,types,r)
    return r
