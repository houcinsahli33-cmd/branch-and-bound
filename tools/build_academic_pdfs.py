"""Compile the reviewed LaTeX chapter sources (optional developer task)."""
from pathlib import Path
import subprocess
import shutil
import tempfile
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    for lang in ('fr','en'):
        dest=ROOT/'static'/'courses'/lang
        for i in range(1,10):
            src=ROOT/'tools'/'latex'/f'chapter{i:02d}-{lang}.tex'
            for _ in range(2):
                subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-output-directory',str(out),str(src)],check=True)
            shutil.copyfile(out/(src.stem+'.pdf'),dest/f'{i:02d}.pdf')
        subprocess.run(['pdfunite',*[str(dest/f'{i:02d}.pdf') for i in range(1,10)],str(out/f'complet-{lang}.pdf')],check=True)
        shutil.copyfile(out/f'complet-{lang}.pdf',dest/'complet.pdf')
