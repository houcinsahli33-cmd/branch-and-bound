from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from concurrent.futures import ProcessPoolExecutor
from services.exercices import EXERCICES
from services.rapports import generate
from pypdf import PdfWriter, PdfReader

def one(args):
 e,lang=args; f=Path('static/exercises')/lang/f"{e['id']:02}.pdf";f.write_bytes(generate(dict(e['model'],strategie='BEST',heuristique=False),lang,e['title'][lang],e['description'][lang]));return lang,e['id'],len(PdfReader(f).pages)
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=4) as pool:
  for v in pool.map(one,[(e,l) for l in ('fr','en') for e in EXERCICES]): print(v,flush=True)
 for l in ('fr','en'):
  folder=Path('static/exercises')/l; w=PdfWriter()
  for e in EXERCICES:w.append(str(folder/f"{e['id']:02}.pdf"),outline_item=e['title'][l])
  with open(folder/'complet.pdf','wb') as f:w.write(f)
