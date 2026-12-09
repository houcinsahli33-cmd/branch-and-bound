"""Validation stricte du contrat JSON avant allocation de tableaux."""
import math

def valider(d):
    if not isinstance(d,dict): raise ValueError('Objet JSON attendu')
    C,A,b,s=(d[k] for k in ('C','A','b','signes'))
    if not all(isinstance(v,list) for v in (C,A,b,s)): raise ValueError('Listes attendues')
    n,m=len(C),len(b)
    if not 1<=n<=50 or not 1<=m<=50 or len(A)!=m or len(s)!=m: raise ValueError('Dimensions invalides')
    if any(not isinstance(row,list) or len(row)!=n for row in A): raise ValueError('Matrice invalide')
    for v in C+b+[v for row in A for v in row]:
        if type(v) not in (int,float) or not math.isfinite(v): raise ValueError('Coefficient numérique fini attendu')
    if any(v not in ('<=','>=','=') for v in s): raise ValueError('Signe invalide')
    t=d.get('types')
    if t is not None and (not isinstance(t,list) or len(t)!=n or any(v not in ('I','B','C') for v in t)): raise ValueError('Types invalides')
    for k in ('pedagogie','graphique','verification','heuristique','historique'):
        if k in d and type(d[k])!=bool: raise ValueError('Option booléenne invalide : '+k)
    if d.get('export') not in (None,'csv','json'): raise ValueError('Export invalide')
    if 'contraintes_ajoutees' in d and (not isinstance(d['contraintes_ajoutees'],list) or any(not isinstance(p,dict) for p in d['contraintes_ajoutees'])): raise ValueError('Chemin invalide')
