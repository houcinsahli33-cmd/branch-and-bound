"""Branch and Bound pédagogique, variables non négatives."""
import math
import time
from dataclasses import asdict
from fractions import Fraction
import numpy as np
from .simplex import resoudre as simplex


def resoudre(C, A, b, signes, sens='MAX', types=None, strategie='DFS', limite=10000, temps_max=60, heuristique=True, historique=False):
    debut=time.monotonic()
    C=np.asarray(C,dtype=float); b=np.asarray(b,dtype=float)
    if C.ndim!=1 or not len(C) or b.ndim!=1: raise ValueError('Dimensions invalides')
    A=np.asarray(A,dtype=float).reshape((0,len(C))) if not len(A) else np.asarray(A,dtype=float)
    signes=list(signes); types=list(types) if types is not None else ['I']*len(C)
    if not 1<=len(C)<=50 or not 1<=len(b)<=50: raise ValueError('Dimensions: 1 a 50 variables et contraintes initiales')
    if A.shape!=(len(b),len(C)) or len(signes)!=len(b) or not all(np.isfinite(v).all() for v in (C,A,b)): raise ValueError('Données invalides')
    if any(s not in ('<=','>=','=') for s in signes) or len(types)!=len(C) or any(t not in ('I','B','C') for t in types): raise ValueError('Signes ou types invalides')
    if sens not in ('MAX','MIN') or strategie not in ('DFS','BFS','BEST') or type(limite)!=int or not 1<=limite<=50000: raise ValueError('Options invalides')
    if type(temps_max) not in (int,float) or not math.isfinite(temps_max) or not 0<temps_max<=120 or type(heuristique)!=bool or type(historique)!=bool: raise ValueError('Options invalides')
    eps=1e-8; direction=1 if sens=='MAX' else -1
    indices=[i for i,t in enumerate(types) if t!='C']
    for i,t in enumerate(types):
        if t=='B': A=np.vstack((A,np.eye(len(C))[i])); b=np.r_[b,1]; signes.append('<=')
    nodes=[]; queue=[]; events=[]; best=None; score=-math.inf; unresolved=[]; unbounded=False; processed=0
    def add(parent, path, bound):
        n={'id':len(nodes),'parent':parent,'contraintes_ajoutees':path,'statut':'actif','borne_heritee':bound if math.isfinite(bound) else None}
        nodes.append(n); queue.append((n,bound))
    entier_objectif=all((t!='C' and c==round(c)) or c==0 for t,c in zip(types,C))
    def borne(v):
        return math.floor(v+eps) if entier_objectif and math.isfinite(v) else v
    def candidat(x):
        nonlocal best,score
        x=x.copy()
        x[indices]=np.round(x[indices])
        d=A@x-b
        if np.any(x < -eps) or any(abs(a)>eps if s=='=' else a>eps if s=='<=' else a < -eps for a,s in zip(d,signes)): return
        if any(abs(x[i]-round(x[i]))>eps for i in indices): return
        val=float(C@x)*direction
        if val>score+eps:
            best=x.tolist(); score=val
    add(None,[],math.inf)
    def bounds():
        optimistic=max([score]+[v for _,v in queue]+unresolved)
        low,high=(score,optimistic) if direction==1 else (-optimistic,-score)
        return {'BI':low if math.isfinite(low) else None,'BS':high if math.isfinite(high) else None}
    while queue and processed<limite and time.monotonic()-debut<temps_max:
        k=-1 if strategie=='DFS' else 0 if strategie=='BFS' else max(range(len(queue)),key=lambda j:queue[j][1])
        n, inherited=queue.pop(k); processed+=1
        path=n['contraintes_ajoutees']; aa=A.copy(); bb=b.copy(); ss=signes.copy()
        for p in path:
            aa=np.vstack((aa,np.eye(len(C))[p['variable']])); bb=np.r_[bb,p['valeur']]; ss.append(p['signe'])
        r=simplex(C,aa,bb,ss,sens,detecter_multiples=False,garder_historique=historique and processed<=10)
        if historique and processed<=10:
            def serial(v):
                if isinstance(v,np.ndarray): return serial(v.tolist())
                if isinstance(v,(list,tuple)): return [serial(a) for a in v]
                if isinstance(v,dict): return {k:serial(a) for k,a in v.items()}
                if isinstance(v,(float,np.floating)): return float(v) if math.isfinite(v) else None
                if isinstance(v,np.integer): return int(v)
                return v
            n['tableaux_simplexe']=[serial(asdict(e)) for e in r.historique]
        n['statut_relaxation']=r.statut; n['pivots']=r.pivots
        if r.statut=='optimal':
            x=r.x.copy(); z=float(r.z); v=direction*z; n.update(x=x.tolist(),z=z)
            frac=[i for i in indices if abs(x[i]-round(x[i]))>eps]
            if not math.isfinite(z) or not np.isfinite(x).all():
                n["statut"]="erreur_numerique"; n.pop("z",None); n.pop("x",None); unresolved.append(inherited); events.append({"noeud":n["id"],"statut":n["statut"],**bounds()}); continue
            if heuristique and frac:
                for f in (np.round,np.floor,np.ceil):
                    y=x.copy(); y[indices]=f(y[indices]); candidat(y)
            if frac and borne(v)<=score+eps and heuristique: n['statut']='elague_borne'
            elif v<=score+eps: n['statut']='elague_borne' 
            elif not frac:
                for i in indices: x[i]=round(x[i])
                d=aa@x-bb
                if np.any(x < -eps) or any(abs(a)>eps if s=='=' else a>eps if s=='<=' else a < -eps for a,s in zip(d,ss)):
                    n['statut']='erreur_numerique'; unresolved.append(v)
                else:
                    val=float(C@x)
                    if direction*val>score: best=x.tolist(); score=direction*val
                    n['statut']='entier'; n['solution_entiere']=x.tolist()
            else:
                j=max(frac,key=lambda i:min(x[i]-math.floor(x[i]),math.ceil(x[i])-x[i])); n['statut']='separe'; n['variable_separation']=j
                children=[{'variable':j,'signe':'<=','valeur':math.floor(x[j])},{'variable':j,'signe':'>=','valeur':math.ceil(x[j])}]
                for p in (reversed(children) if strategie=='DFS' else children): add(n['id'],path+[p],borne(v) if heuristique else v)
        elif r.statut=='irrealisable': n['statut']='irrealisable'
        elif r.statut=='non_borne':
            # Explorer la faisabilité entière lorsque le point LP est fractionnaire.
            p=r.point_admissible; ray=r.rayon
            frac=[] if p is None else [i for i in indices if abs(p[i]-round(p[i]))>eps]
            if p is not None and frac:
                j=max(frac,key=lambda i:abs(p[i]-round(p[i])))
                n.update(statut='separe',variable_separation=j,point_admissible=p.tolist())
                children=[{'variable':j,'signe':'<=','valeur':math.floor(p[j])},{'variable':j,'signe':'>=','valeur':math.ceil(p[j])}]
                for child in (reversed(children) if strategie=='DFS' else children): add(n['id'],path+[child],math.inf)
            else:
                # Vérifier un certificat rationnel sur les coefficients décimaux.
                # En cas de doute numérique, rester indéterminé.
                def q(v): return Fraction(str(float(v)))
                def check(vec,rhs):
                    return all((v<=w if s=='<=' else v>=w if s=='>=' else v==w) for v,w,s in zip((sum(q(a)*x for a,x in zip(row,vec)) for row in aa),rhs,ss))
                if p is not None and ray is not None and np.isfinite(p).all() and np.isfinite(ray).all():
                    pp=[Fraction(round(v)) if i in indices else q(v).limit_denominator(1000000) for i,v in enumerate(p)]
                    rr=[q(v).limit_denominator(1000000) for v in ray]
                    if min(pp)>=0 and min(rr)>=0 and check(pp,[q(v) for v in bb]) and check(rr,[0]*len(bb)) and direction*sum(q(c)*v for c,v in zip(C,rr))>0:
                        n['statut']='non_borne'; n['certificat']={'point':[str(v) for v in pp],'rayon':[str(v) for v in rr]}; unbounded=True; events.append({'noeud':n['id'],'statut':n['statut'],'BI':None,'BS':None}); break
                n['statut']='non_borne_relaxation'; unresolved.append(math.inf)
        else: n['statut']=r.statut; unresolved.append(inherited)
        events.append({'noeud':n['id'],'statut':n['statut'],**bounds()})
    statut='non_borne' if unbounded else ('limite_noeuds' if processed>=limite else 'limite_temps') if queue else 'indetermine' if unresolved else 'optimal' if best is not None else 'irrealisable'
    bornes=bounds() if not unbounded else {'BI':None,'BS':None}
    gap=None if best is None or any(v is None for v in bornes.values()) else max(0.,bornes['BS']-bornes['BI'])/max(1.,abs(score))*100
    return {'temps_ms':round((time.monotonic()-debut)*1000,3),'gap_pct':gap,'strategie':strategie,'historique_limite':10 if historique else 0,'statut':statut,'x':best,'z':float(direction*score) if best is not None else None,'noeuds':nodes,'etapes':events,'noeuds_traites':processed,**(bounds() if not unbounded else {'BI':None,'BS':None})}
