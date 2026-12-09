from flask import Flask, jsonify, request, Response, render_template, abort
from models.branch_bound import resoudre
from services.pedagogie import enrichir
from services.avance import verifier, detail, export_csv
import numpy as np
import os, secrets
from models.simplex import forme_standard
from werkzeug.exceptions import BadRequest, UnsupportedMediaType, RequestEntityTooLarge
from services.validation import valider
from services.exercices import EXERCICES
from services.cours import FR, EN, EXTRA_FR, EXTRA_EN, TABLEAUX
from services.cours_detail import FR_DETAIL, EN_DETAIL, FR_PRACTICE, EN_PRACTICE
from pathlib import Path
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=1024*1024
app.config.update(SECRET_KEY=os.environ.get('BB_SECRET_KEY') or secrets.token_hex(32), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.environ.get('BB_HTTPS')=='1', ACCOUNT_DB=os.environ.get('BB_ACCOUNT_DB') or str(Path(app.instance_path)/'accounts.sqlite3'))
# V27: public learning platform. Legacy account routes are no longer registered.
# The private administration module will be implemented separately.
@app.get('/')
def accueil():
    lang = 'en' if request.args.get('lang') == 'en' else 'fr'
    return render_template('home.html', lang=lang, page='home', title='Accueil' if lang=='fr' else 'Home')
@app.get('/api')
def api_info():
    return jsonify(projet='Branch and Bound', version='0.5', endpoint='POST /api/branch-bound/resoudre')
@app.get('/<slug>')
def section(slug):
    labels = {'resolution':('Résolution','Problem solving'),'cours':('Cours','Courses'),'exercices':('Exercices','Exercises'),'a-propos':('À propos','About'),'confidentialite':('Confidentialité','Privacy'),'conditions':('Conditions d’utilisation','Terms of use'),'contact':('Contact','Contact')}
    if slug not in labels: abort(404)
    lang = 'en' if request.args.get('lang') == 'en' else 'fr'
    if slug == 'cours':
        chapters = FR if lang == 'fr' else EN
        chapter = request.args.get('chapitre', 1, type=int)
        if not 1 <= chapter <= len(chapters): abort(404)
        folder = Path(app.static_folder) / 'courses' / lang
        sizes = [(folder / f'{i:02d}.pdf').stat().st_size for i in range(1, len(chapters)+1)]
        return render_template('cours.html', lang=lang, page=slug, title=labels[slug][lang=='en'], chapters=chapters, chapter=chapter, sizes=sizes, total=sum(sizes), extra=(EXTRA_FR if lang=='fr' else EXTRA_EN)[chapter-1], tableaux=TABLEAUX, approfondissement=(FR_DETAIL if lang=='fr' else EN_DETAIL)[chapter-1], pratique=(FR_PRACTICE if lang=='fr' else EN_PRACTICE)[chapter-1])
    if slug == 'resolution':
        example_id=request.args.get('exercice',type=int)
        ex=next((e for e in EXERCICES if e['id']==example_id),None)
        example=ex['model'] if ex else None
        return render_template('workspace.html',lang=lang,page=slug,title=labels[slug][lang=='en'],example=example,example_title=ex['title'][lang] if ex else '')
    if slug == 'exercices':
        return render_template('exercices.html',lang=lang,page=slug,title=labels[slug][lang=='en'],exercises=EXERCICES)
    if slug == 'a-propos':
        return render_template('a_propos.html',lang=lang,page=slug,title=labels[slug][lang=='en'])
    return render_template('public.html',lang=lang,page=slug,title=labels[slug][lang=='en'],chapters=FR if lang=='fr' else EN,extras=EXTRA_FR if lang=='fr' else EXTRA_EN,practice=FR_PRACTICE if lang=='fr' else EN_PRACTICE)
@app.post('/api/contact')
def contact_submit():
    import sqlite3
    from services.contact import save_contact, ContactError, ContactLimit, MAX_ATTACHMENT, client_digest
    # Custom same-origin request header: browsers cannot send it cross-origin without CORS.
    if request.headers.get('X-BB-Contact') != '1':
        return jsonify(ok=False, message='Invalid request / Requête invalide'), 403
    en = request.form.get('lang') == 'en'
    def error(fr, english, status):
        return jsonify(ok=False, message=english if en else fr), status
    upload = request.files.get('attachment')
    filename = upload.filename if upload and upload.filename else ''
    content = upload.stream.read(MAX_ATTACHMENT+1) if filename else b''
    try:
        reference = save_contact(app.config.get('CONTACT_DB') or os.environ.get('BB_CONTACT_DB') or str(Path(app.instance_path)/'contact.sqlite3'), request.form, filename, content, client_digest(app.secret_key, request.remote_addr or 'unknown'))
    except ContactLimit:
        return error('Trop de demandes. Réessayez dans quelques minutes.', 'Too many requests. Try again in a few minutes.', 429)
    except ContactError as exc:
        if str(exc) == 'attachment':
            return error('Fichier invalide : PDF, PNG, JPG, TXT ou JSON, 512 Kio maximum.', 'Invalid file: PDF, PNG, JPG, TXT or JSON, up to 512 KiB.', 400)
        return error('Vérifiez les champs obligatoires et l’adresse e-mail.', 'Check required fields and email address.', 400)
    except (sqlite3.Error, OSError):
        app.logger.exception('Contact storage failed')
        return error('Enregistrement impossible. Réessayez plus tard.', 'Unable to save. Try again later.', 503)
    return jsonify(ok=True, reference=reference), 201

@app.post('/api/branch-bound/standard')
def standard():
    try:
        d=request.get_json(); valider(d)
        A=np.asarray(d['A'],float); b=np.asarray(d['b'],float); signes=list(d['signes'])
        for i,t in enumerate(d.get('types') or ['I']*len(d['C'])):
            if t=='B': A=np.vstack((A,np.eye(len(d['C']))[i])); b=np.r_[b,1]; signes.append('<=')
        T,base,noms,art=forme_standard(A,b,signes)
        return jsonify(tableau=T.tolist(),base=base,noms=noms,artificielles=art)
    except (ValueError,TypeError,KeyError,OverflowError) as e: return jsonify(erreur=str(e)),400
@app.post('/api/branch-bound/resoudre')
def calcul():
    try:
        d=request.get_json()
        valider(d)
        ped=d.get('pedagogie',False); graph=d.get('graphique',True); langue=d.get('langue','fr')
        if type(ped)!=bool or type(graph)!=bool or langue not in ('fr','en'): raise ValueError('Options pédagogiques invalides')
        args=[d[k] for k in ('C','A','b','signes')]; sens=d.get('sens','MAX'); types=d.get('types')
        r=resoudre(*args,sens,types,d.get('strategie','DFS'),d.get('limite',10000),d.get('temps_max',60),d.get('heuristique',True),d.get('historique',ped))
        if ped: enrichir(r,*args,sens,types,langue,graph)
        if d.get("verification",False) and r["x"] is not None: r["verification"]=verifier(*args,types or ["I"]*len(args[0]),r["x"])
        if d.get("export") == "csv": return Response(export_csv(r),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=noeuds.csv"})
        return jsonify(r)
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return jsonify(erreur=str(e)),400
@app.post('/api/branch-bound/noeud')
def noeud():
    try:
        d=request.get_json()
        valider(d)
        C,A,b,s=(d[k] for k in ('C','A','b','signes'))
        n=len(C); m=len(b); types=d.get('types',['I']*n); sens=d.get('sens','MAX')
        if not 1<=n<=50 or not 1<=m<=50 or np.asarray(A).shape!=(m,n) or np.asarray(C).shape!=(n,) or np.asarray(b).shape!=(m,) or len(s)!=m or len(types)!=n or any(t not in ('I','B','C') for t in types) or any(t not in ('<=','>=','=') for t in s) or sens not in ('MAX','MIN'): raise ValueError('Données invalides')
        if not all(np.isfinite(np.asarray(v,float)).all() for v in (C,A,b)): raise ValueError('Coefficients non finis')
        graph=d.get('graphique',False)
        if type(graph)!=bool: raise ValueError('Option graphique invalide')
        return jsonify(detail(C,A,b,s,sens,types,d.get('contraintes_ajoutees',[]),graph))
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return jsonify(erreur=str(e)),400
@app.post('/api/branch-bound/rapport')
def rapport():
    try:
        from services.rapports import generate
        d=request.get_json(); valider(d)
        lang=d.get('langue','fr')
        pdf=generate(d,lang)
        return Response(pdf,mimetype='application/pdf',headers={'Content-Disposition': 'attachment; filename=branch-and-bound-rapport-'+lang+'.pdf','Cache-Control':'no-store'})
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return jsonify(erreur=str(e)),400

@app.post('/api/branch-bound/excel')
def excel():
    try:
        from services.excel_export import generate_excel
        request.max_content_length=16*1024*1024
        data=request.get_json(); model=data['modele']; valider(model)
        content=generate_excel(model,data['resultats'],data.get('langue','fr'))
        return Response(content,mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=branch-and-bound.xlsx','Cache-Control':'no-store'})
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError) as e:
        return jsonify(erreur=str(e)),400

@app.post('/api/branch-bound/comparaison-pdf')
def comparaison_pdf():
    try:
        from services.comparison_report import generate_comparison
        request.max_content_length=16*1024*1024
        data=request.get_json(); model=data['modele']; valider(model)
        content=generate_comparison(model,data['resultats'],data.get('langue','fr'))
        return Response(content,mimetype='application/pdf',headers={'Content-Disposition':'attachment; filename=branch-and-bound-comparaison.pdf','Cache-Control':'no-store'})
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError) as e:
        return jsonify(erreur=str(e)),400

@app.errorhandler(BadRequest)
@app.errorhandler(UnsupportedMediaType)
@app.errorhandler(RequestEntityTooLarge)
def erreur_http(e):
    return jsonify(erreur=e.name),e.code

if __name__=='__main__': app.run(port=5000)
