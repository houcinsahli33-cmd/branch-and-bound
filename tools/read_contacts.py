"""Local-only reader of the private contact inbox; no public endpoint."""
import os, sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone

path = Path(os.environ.get('BB_CONTACT_DB') or Path(__file__).resolve().parents[1]/'instance'/'contact.sqlite3')
if not path.is_file():
    print('Aucun message enregistré / No saved messages.')
else:
    with closing(sqlite3.connect(path)) as con:
        for row in con.execute('SELECT reference,created_at,name,email,subject,category,message,attachment_name FROM contact_messages ORDER BY created_at DESC'):
            ref, stamp, name, email, subject, category, message, attachment = row
            print(f'\n{ref} | {datetime.fromtimestamp(stamp, timezone.utc).isoformat()} | {category}\n{name} <{email}>\n{subject}\n{message}\nFichier / File: {attachment or "—"}')
