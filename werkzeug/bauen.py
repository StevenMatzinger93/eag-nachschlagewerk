"""Baut das Nachschlagewerk als eine einzelne HTML-Datei.

Aufruf (im Repo-Ordner):   python werkzeug/bauen.py
Ergebnis:                  dist/<Name>.html

Voraussetzungen: poppler-utils (pdftoppm, pdftotext) und Python mit Pillow.
Die PDFs und ihre Beschreibung liegen in quellen/ (siehe quellen/dokumente.json).
"""
import hashlib, json, os, re, shutil, subprocess, sys, datetime, glob
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = os.path.join(ROOT, 'quellen')
CACHE = os.path.join(ROOT, '.cache')
DIST = os.path.join(ROOT, 'dist')
CFG = json.load(open(os.path.join(Q, 'dokumente.json'), encoding='utf-8'))
VERSION = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()
REPO = CFG.get('repo', '')

def did(e): return re.sub(r'[^A-Za-z0-9_-]', '_', os.path.splitext(e['datei'])[0])
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]

os.makedirs(os.path.join(CACHE, 'img'), exist_ok=True)
os.makedirs(os.path.join(CACHE, 'bbox'), exist_ok=True)
for e in CFG['dokumente']:
    pdf = os.path.join(Q, e['datei']); i = did(e)
    if not os.path.exists(pdf): sys.exit(f'FEHLT: {pdf}')
    h = sha(pdf); stamp = os.path.join(CACHE, 'img', i, '.hash')
    if os.path.exists(stamp) and open(stamp).read() == h:
        continue
    print('Seiten aufbereiten:', e['datei'], flush=True)
    d = os.path.join(CACHE, 'img', i); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run(['pdftoppm', '-scale-to-x', '1000', '-scale-to-y', '-1', '-png', pdf, os.path.join(d, 'p')], check=True)
    for png in sorted(glob.glob(os.path.join(d, 'p-*.png'))):
        Image.open(png).convert('RGB').save(png[:-4] + '.webp', 'WEBP', quality=58, method=4)
        os.remove(png)
    subprocess.run(['pdftotext', '-bbox-layout', pdf, os.path.join(CACHE, 'bbox', i + '.html')], check=True)
    open(stamp, 'w').write(h)

# Inhaltsverzeichnis des Lehrhefts (erstes Dokument mit art "lh")
lh = [e for e in CFG['dokumente'] if e['art'] == 'lh'][0]
subprocess.run(['pdftotext', '-f', '1', '-l', str(CFG.get('inhaltsverzeichnis_bis_seite', 14)), '-layout',
                os.path.join(Q, lh['datei']), os.path.join(CACHE, 'toc.txt')], check=True)

subprocess.run([sys.executable, os.path.join(ROOT, 'werkzeug', 'build.py'), Q, CACHE], check=True)

t = open(os.path.join(ROOT, 'werkzeug', 'template.html'), encoding='utf-8').read()
data = open(os.path.join(CACHE, 'data.json'), encoding='utf-8').read().replace('</', '<\\/')
imgs = open(os.path.join(CACHE, 'imgs.json')).read()
stand = datetime.date.today().strftime('%d.%m.%Y')
for k, v in {'__TITEL__': CFG['titel'], '__VERSION__': VERSION, '__STAND__': stand, '__REPO__': REPO}.items():
    t = t.replace(k, v)
t = t.replace('__DATA__', data).replace('__IMGS__', imgs)
os.makedirs(DIST, exist_ok=True)
out = os.path.join(DIST, CFG.get('dateiname', 'Nachschlagewerk') + '.html')
open(out, 'w', encoding='utf-8').write(t)
open(os.path.join(DIST, 'version.txt'), 'w').write(VERSION)
print(f'Fertig: {out}  ({os.path.getsize(out)/1e6:.1f} MB, Version {VERSION})')
print('Bericht:', json.dumps(json.load(open(os.path.join(CACHE, 'report.json'), encoding='utf-8')), ensure_ascii=False)[:600])
