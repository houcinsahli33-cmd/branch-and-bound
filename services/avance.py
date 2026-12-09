"""Inspection pédagogique, vérification et exports sans état serveur."""
import math, csv, io
from fractions import Fraction
from dataclasses import asdict
from itertools import combinations, product
import numpy as np
from models.simplex import resoudre as simplex
from services.pedagogie import geometrie

def verifier(C,A,b,signes,types,x,tol=1e-8):
    C,A,b,x=(np.asarray(v,float) for v in (C,A,b,x))
    if x.shape!=C.shape or not np.isfinite(x).all(): raise ValueError('Solution invalide')
    rows=[]
    for i,(v,r,s) in enumerate(zip(A@x,b,signes)):
        e=float(r-v if s=='<=' else v-r if s=='>=' else -abs(v-r))
        rows.append(dict(index=i,gauche=float(v),droite=float(r),signe=s,ecart=e,active=bool(abs(v-r)<=tol),respectee=bool(e>=-tol)))
    variables=[dict(index=i,valeur=float(v),type=t,respectee=bool(v>=-tol and (t=='C' or abs(v-round(v))<=tol) and (t!='B' or v<=1+tol))) for i,(v,t) in enumerate(zip(x,types))]
    return dict(admissible=all(v['respectee'] for v in rows+variables),z=float(C@x),contraintes=rows,variables=variables)

def serial(v):
    if isinstance(v,np.ndarray): return serial(v.tolist())
    if isinstance(v,dict): return {k:serial(a) for k,a in v.items()}
    if isinstance(v,(tuple,list)): return [serial(a) for a in v]
    if isinstance(v,(float,np.floating)): return float(v) if math.isfinite(v) else None
    if isinstance(v,np.integer): return int(v)
    return v

def fractions(v):
    if isinstance(v,list): return [fractions(a) for a in v]
    if v is None: return None
    return str(Fraction(float(v)).limit_denominator(1000000))

def detail(C,A,b,signes,sens,types,path,graphique=False):
    n=len(C); A=[list(a) for a in A]; b=list(b); signes=list(signes)
    if not isinstance(path,list) or len(path)>200: raise ValueError('Chemin limité à 200 contraintes')
    for i,t in enumerate(types):
        if t=='B': A.append(np.eye(n)[i].tolist()); b.append(1); signes.append('<=')
    for p in path:
        j=p['variable']; s=p['signe']; v=p['valeur']
        if type(j)!=int or not 0<=j<n or types[j]=='C' or s not in ('<=','>=') or type(v) not in (int,float) or not math.isfinite(v) or v!=round(v): raise ValueError('Branche invalide')
        A.append(np.eye(n)[j].tolist()); b.append(v); signes.append(s)
    r=simplex(C,A,b,signes,sens,detecter_multiples=False,garder_historique=True,max_iterations=300)
    out=serial(asdict(r)); out['x_fraction']=fractions(out['x']); out['z_fraction']=fractions(out['z']); out['fractions_approximatives']=True
    out['formulation']=dict(A=A,b=b,signes=signes,C=C,types=types,sens=sens)
    if graphique and n<=3 and len(A)<=60:
        out['graphique']=geometrie(C,A,b,signes,types,{'noeuds':[{'x':out['x']}],'x':None})
    elif graphique: out['graphique_indisponible']='Dimension ou nombre de contraintes trop élevé pour ce détail'
    return out

def export_csv(r):
    f=io.StringIO(); w=csv.writer(f,delimiter=';'); w.writerow(['id','parent','statut','z','x'])
    for n in r['noeuds']: w.writerow([n['id'],n['parent'],n['statut'],n.get('z'), ' '.join(map(str,n.get('x',[])))])
    return f.getvalue()

def enumeration(C,A,b,signes,types,limites,sens='MAX'):
    """Référence exhaustive sur une boîte entière fournie; pas de preuve hors boîte."""
    if any(t=='C' for t in types) or len(limites)!=len(C) or any(type(v)!=int or v<0 for v in limites) or math.prod(v+1 for v in limites)>20000: raise ValueError('Enumeration limitée aux petites boîtes entières')
    best=None; solutions=[]
    for x in product(*(range(v+1) for v in limites)):
        r=verifier(C,A,b,signes,types,x)
        if not r['admissible']: continue
        z=r['z']
        if best is None or (z>best+1e-8 if sens=='MAX' else z<best-1e-8): best=z; solutions=[list(x)]
        elif abs(z-best)<=1e-8: solutions.append(list(x))
    return dict(z=best,solutions=solutions,limites=limites,preuve_globale=False)
