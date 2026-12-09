"""Comptes locaux autonomes. SQLite, mots de passe hachés et CSRF."""
import os, re, secrets, sqlite3, time
from pathlib import Path
from contextlib import contextmanager
from flask import Blueprint, current_app, session, request, render_template, redirect, url_for, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

bp=Blueprint('comptes',__name__)
@contextmanager
def db():
    """Open a transaction and always release its SQLite connection."""
    path = Path(current_app.config['ACCOUNT_DB'])
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    try:
        con.row_factory = sqlite3.Row
        with con:
            con.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)')
            yield con
    finally:
        con.close()

def csrf():
    if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)
    return session['csrf']

def check_csrf():
    if not secrets.compare_digest(session.get('csrf',''),request.form.get('csrf','')) or not session.get('csrf'): abort(403)

@bp.before_app_request
def user():
    g.account=None
    if session.get('uid'):
        with db() as con: g.account=con.execute('SELECT id,name,email FROM users WHERE id=?',(session['uid'],)).fetchone()
        if g.account is None: session.clear()

@bp.app_context_processor
def context(): return {'csrf_token':csrf}

def render_auth(mode,error='',status=200):
    lang='en' if request.args.get('lang')=='en' else 'fr'
    labels={'connexion':('Connexion','Log in'),'inscription':('Créer un compte','Create an account'),'profil':('Mon profil','My profile')}
    return render_template('auth.html',mode=mode,page=mode,lang=lang,title=labels[mode][lang=='en'],error=error),status

@bp.route('/connexion',methods=['GET','POST'])
@bp.route('/inscription',methods=['GET','POST'])
def auth():
    mode=request.path.strip('/'); lang='en' if request.args.get('lang')=='en' else 'fr'; fr=lang=='fr'
    if g.account: return redirect(url_for('comptes.profile',lang=lang))
    if request.method=='GET': return render_auth(mode)
    check_csrf(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
    if len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(password)>128:
        return render_auth(mode,'Adresse ou mot de passe invalide.' if fr else 'Invalid email or password.',400)
    # Limite locale par session ; un déploiement public doit ajouter une limite réseau partagée.
    if session.get('attempt_until',0)>time.time() and session.get('attempts',0)>=10: return render_auth(mode,'Réessayez dans une minute.' if fr else 'Try again in one minute.',429)
    if session.get('attempt_until',0)<=time.time(): session.update(attempt_until=time.time()+60,attempts=0)
    session['attempts']=session.get('attempts',0)+1
    with db() as con:
        if mode=='inscription':
            name=request.form.get('name','').strip()
            if not 2<=len(name)<=80 or len(password)<10 or password!=request.form.get('confirm'):
                return render_auth(mode,'Nom valide, 10 caractères minimum et confirmation identique requis.' if fr else 'Enter a valid name, at least 10 password characters and matching confirmation.',400)
            try: uid=con.execute('INSERT INTO users(name,email,password) VALUES(?,?,?)',(name,email,generate_password_hash(password))).lastrowid
            except sqlite3.IntegrityError: return render_auth(mode,'Impossible de créer ce compte.' if fr else 'Unable to create this account.',400)
        else:
            row=con.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if not row or not check_password_hash(row['password'],password): return render_auth(mode,'Identifiants invalides.' if fr else 'Invalid credentials.',401)
            uid=row['id']
    session.clear(); session['uid']=uid; csrf()
    return redirect(url_for('section',slug='resolution',lang=lang))

@bp.route('/profil',methods=['GET','POST'])
def profile():
    lang='en' if request.args.get('lang')=='en' else 'fr'; fr=lang=='fr'
    if not g.account: return redirect(url_for('comptes.auth',lang=lang))
    if request.method=='POST':
        check_csrf(); name=request.form.get('name','').strip(); new=request.form.get('password','')
        if not 2<=len(name)<=80 or len(new)>128: return render_auth('profil','Données invalides.' if fr else 'Invalid data.',400)
        with db() as con:
            row=con.execute('SELECT password FROM users WHERE id=?',(g.account['id'],)).fetchone()
            if not check_password_hash(row['password'],request.form.get('current','')): return render_auth('profil','Mot de passe actuel incorrect.' if fr else 'Incorrect current password.',400)
            if new:
                if len(new)<10 or new!=request.form.get('confirm'): return render_auth('profil','Nouveau mot de passe invalide.' if fr else 'Invalid new password.',400)
                con.execute('UPDATE users SET name=?,password=? WHERE id=?',(name,generate_password_hash(new),g.account['id']))
            else: con.execute('UPDATE users SET name=? WHERE id=?',(name,g.account['id']))
        return redirect(url_for('comptes.profile',lang=lang))
    return render_auth('profil')

@bp.post('/deconnexion')
def logout():
    check_csrf(); session.clear(); return redirect(url_for('accueil',lang=request.args.get('lang','fr')))
