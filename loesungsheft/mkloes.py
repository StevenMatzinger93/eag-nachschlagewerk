"""Erzeugt quellen/01_Loesungsheft_EAG.pdf aus loes_content.py.
Aufruf: python loesungsheft/mkloes.py   (braucht: pip install playwright && playwright install chromium)
"""
import html, asyncio, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from loes_content import LEHRHEFT, UEBUNGEN, FOLIEN, LH, AB, ERG
E = html.escape
col = {LH: '#1d4ed8', AB: '#047857', ERG: '#c2410c'}
NAME = {LH: 'LH', AB: 'AB', ERG: 'ERG'}
DOK = {'LH': 'Lehrheft', 'Ü1': 'Übung 1', 'Ü2': 'Übung 2', 'Ü3': 'Übung 3', 'Ü4': 'Übung 4', 'Ü5': 'Übung 5',
       'Ü6': 'Übung 6', 'Ü7': 'Übung 7', 'TB1': 'TB1', 'TB2': 'TB2', 'TB3': 'TB3', 'TB4': 'TB4'}

def ans(q):
    tag = q['tag']
    lab = NAME[tag] + ((' · ' + q['quelle']) if q['quelle'] else '')
    h = f'<div class="a"><span class="tag" style="color:{col[tag]};border-color:{col[tag]}">{E(lab)}</span> {E(q["a"])}</div>'
    if q.get('korr'):
        h += f'<div class="k">Ergänzung/Korrektur: {E(q["korr"])}</div>'
    if q.get('pruefen'):
        h += '<div class="k">Bitte besonders prüfen.</div>'
    return h

def wo(q):
    s = f"{DOK.get(q['doc'], q['doc'])}, S. {q['page']}"
    if q.get('prak'): s += ' · praktische Übung'
    return s

def block(sections, prefix=''):
    h = ''
    for num, title, src, qs in sections:
        h += f'<h3>{E(prefix + num)} {E(title)}</h3><div class="src">{E(src)}</div>'
        for q in qs:
            h += f'<div class="q">{E(q["nr"])}. {E(q["frage"])} <span class="wo">({E(wo(q))})</span></div>' + ans(q)
    return h

alle = [q for s in LEHRHEFT + UEBUNGEN + FOLIEN for q in s[3]]
n = len(alle); n_lh = sum(q['tag'] == LH for q in alle); n_erg = sum(q['tag'] == ERG for q in alle)
n_prak = sum(bool(q.get('prak')) for q in alle); n_korr = sum(bool(q.get('korr')) for q in alle)

h = f'''<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><style>
@page{{size:A4;margin:18mm 18mm 18mm 20mm}}
body{{font-family:"DejaVu Sans",Arial,sans-serif;font-size:10.5pt;line-height:1.38;color:#111}}
h1{{font-size:20pt;margin:0 0 6pt}}
h2{{font-size:15pt;margin:16pt 0 6pt;break-after:avoid}}
h3{{font-size:13pt;margin:14pt 0 2pt;break-after:avoid;border-bottom:1px solid #bbb;padding-bottom:2pt}}
.src{{font-size:9pt;color:#555;margin:0 0 6pt}}
.q{{margin:8pt 0 2pt;font-weight:bold;break-after:avoid}}
.wo{{font-weight:normal;font-size:8.5pt;color:#666}}
.a{{margin:2pt 0 2pt 16pt;break-inside:avoid}}
.k{{margin:1pt 0 2pt 16pt;font-size:9pt;color:#9a3412;font-style:italic}}
.tag{{margin-right:5pt;font-size:8pt;font-weight:bold;border:1px solid;border-radius:3px;padding:0 3px;white-space:nowrap}}
.lead{{font-size:10pt;color:#333}}
table.s{{border-collapse:collapse;font-size:10pt;margin:6pt 0}} table.s td{{border:1px solid #bbb;padding:2pt 8pt}}
.pb{{break-before:page}}
</style></head><body>
<h1>Lösungsheft EAG</h1>
<p class="lead">Elektrische Antriebstechnik Grundlagen – alle Aufgaben aus dem Lehrheft, alle Übungsblätter (Übung 1–7) und die Fragen auf den Folien der Theorieblöcke, mit Antworten. In den PDFs des Nachschlagewerks stehen dieselben Antworten in Blau direkt bei der Frage.<br>
Kennzeichnung: <b style="color:#1d4ed8">LH</b> = Lösungsvorschlag aus dem Lehrheft Kap. 12 (mit Seitenzahl) · <b style="color:#047857">AB</b> = Antwortblatt (für EAG nicht vorhanden) · <b style="color:#c2410c">ERG</b> = selbst erarbeitet, mit Fundstelle im Lehrheft bzw. «nicht im LH». Alle Rechnungen wurden mit Python nachgerechnet. Ergänzte Antworten vor der Prüfung kurz gegenprüfen.</p>
<table class="s"><tr><td>Fragen gesamt</td><td><b>{n}</b></td></tr><tr><td>mit offizieller Lösung (LH)</td><td>{n_lh}</td></tr>
<tr><td>ergänzt (ERG)</td><td>{n_erg}</td></tr><tr><td>davon praktische Übungen / Gruppenarbeiten</td><td>{n_prak}</td></tr>
<tr><td>mit Ergänzungs-/Korrekturhinweis</td><td>{n_korr}</td></tr></table>
<h2>Teil A – Aufgaben aus dem Lehrheft</h2>
'''
h += block(LEHRHEFT, 'Kap. ')
h += '<h2 class="pb">Teil B – Übungsblätter</h2>' + block(UEBUNGEN)
h += '<h2 class="pb">Teil C – Fragen auf den Folien (Theorieblöcke)</h2>' + block(FOLIEN)
h += '</body></html>'
TMP = os.path.join(HERE, '_loes.html'); open(TMP, 'w', encoding='utf-8').write(h)
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None); pg = await b.new_page()
        await pg.goto('file://' + TMP.replace(os.sep, '/') if TMP.startswith('/') else 'file:///' + TMP.replace(os.sep, '/'))
        await pg.pdf(path=os.path.join(ROOT, 'quellen', '01_Loesungsheft_EAG.pdf'), format='A4', print_background=True,
            display_header_footer=True, header_template='<span></span>',
            footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#888">Lösungsheft EAG · Seite <span class="pageNumber"></span> von <span class="totalPages"></span></div>',
            margin={'top': '18mm', 'bottom': '18mm', 'left': '20mm', 'right': '18mm'})
        await b.close()
asyncio.run(main())
os.remove(TMP)
print(f'Lösungsheft erstellt: {n} Fragen, LH {n_lh}, ERG {n_erg}, praktisch {n_prak}, Hinweise {n_korr}.')
