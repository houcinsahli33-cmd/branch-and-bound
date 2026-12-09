"""Private contact inbox. No outbound email or public attachment access."""
import hashlib
import re
import secrets
import sqlite3
import time
from pathlib import Path
from contextlib import closing

MAX_ATTACHMENT = 512 * 1024
CATEGORIES = {'course', 'exercise', 'technical', 'issue', 'other'}
EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.txt', '.json'}

class ContactError(ValueError):
    pass

class ContactLimit(ContactError):
    pass


def validate_contact(fields, filename='', content=b''):
    values = {}
    for key, maximum in [('name',120), ('email',254), ('subject',160), ('message',4000)]:
        value = fields.get(key, '')
        if not isinstance(value, str) or not value.strip() or len(value) > maximum or '\x00' in value:
            raise ContactError(key)
        value = value.strip()
        if key != 'message' and ('\r' in value or '\n' in value):
            raise ContactError(key)
        values[key] = value
    if not re.fullmatch(r'[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+', values['email']):
        raise ContactError('email')
    if fields.get('category') not in CATEGORIES:
        raise ContactError('category')
    values['category'] = fields['category']
    values['lang'] = 'en' if fields.get('lang') == 'en' else 'fr'
    if filename:
        filename = filename.replace('\\','/').rsplit('/',1)[-1]
        if len(filename)>180 or any(ord(c)<32 for c in filename) or Path(filename).suffix.lower() not in EXTENSIONS or not content or len(content)>MAX_ATTACHMENT:
            raise ContactError('attachment')
    elif content:
        raise ContactError('attachment')
    return values, filename, content


def save_contact(path, fields, filename='', content=b'', client_key='local'):
    v, filename, content = validate_contact(fields, filename, content)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    now = int(time.time()); ref = secrets.token_hex(8)
    with closing(sqlite3.connect(path, timeout=10)) as con:
        with con:
            con.execute('''CREATE TABLE IF NOT EXISTS contact_messages(
                reference TEXT PRIMARY KEY, created_at INTEGER NOT NULL, client_key TEXT NOT NULL,
                name TEXT NOT NULL, email TEXT NOT NULL, subject TEXT NOT NULL, category TEXT NOT NULL,
                message TEXT NOT NULL, lang TEXT NOT NULL, attachment_name TEXT, attachment BLOB)''')
            con.execute('CREATE INDEX IF NOT EXISTS contact_recent ON contact_messages(client_key,created_at)')
            con.execute('BEGIN IMMEDIATE')
            if con.execute('SELECT count(*) FROM contact_messages WHERE client_key=? AND created_at>?',(client_key,now-600)).fetchone()[0]>=5:
                raise ContactLimit('rate')
            con.execute('INSERT INTO contact_messages VALUES(?,?,?,?,?,?,?,?,?,?,?)',(ref,now,client_key,v['name'],v['email'],v['subject'],v['category'],v['message'],v['lang'],filename or None,content or None))
    return ref


def client_digest(secret, address):
    import hmac
    return hmac.new(str(secret).encode(), str(address).encode(), hashlib.sha256).hexdigest()
