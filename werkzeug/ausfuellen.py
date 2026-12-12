# -*- coding: utf-8 -*-
"""Phase 1: Lösungen an Ort und Stelle in die PDFs schreiben.

Aufruf (im Repo-Ordner):  python werkzeug/ausfuellen.py
Liest  quellen/original/*.pdf  und  loesungsheft/loes_content.py
Schreibt die ausgefüllten Fassungen nach quellen/ (Namen siehe DOCS unten)
und einen Bericht nach .cache/ausfuellen_bericht.json.

Regeln: Lösungen als echter Text (durchsuchbar) in Blau, 8–10 pt, in den freien Platz
unter der Frage. Reicht der Platz nicht: Kurzfassung + «→ Fortsetzung S. Xa» und eine
eingefügte Lösungsseite «Lösungen zu Seite X» direkt nach der Seite.
"""
import os, sys, json, html, math, re
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'loesungsheft'))
import loes_content as L

ORIG = os.path.join(ROOT, 'quellen', 'original')
OUT = os.path.join(ROOT, 'quellen')
# Kürzel -> (Originaldatei, Ausgabedatei, Art)
DOCS = {
    'LH':  ('751011.21 EAG Elektrische Antriebstechnik Grundlagen.pdf', '00_Lehrheft_EAG.pdf', 'lh'),
    'TB1': ('EAG_2026_TB1_Ueberblick_Elektrische_Antriebe.pdf', 'TB1_Ueberblick_Elektrische_Antriebe.pdf', 'tb'),
    'TB2': ('EAG_2026_TB2_Grundlagen.pdf', 'TB2_Grundlagen.pdf', 'tb'),
    'TB3': ('EAG_2026_TB3_Gleichstrommaschine.pdf', 'TB3_Gleichstrommaschine.pdf', 'tb'),
    'TB4': ('EAG_2026_TB4_Drehfeldmaschinen (1).pdf', 'TB4_Drehfeldmaschinen.pdf', 'tb'),
    'TB6': ('EAG_2026_TB6_Servoantriebe (1).pdf', 'TB6_Servoantriebe.pdf', 'tb'),
    'Ü1': ('EAG_2026_Uebung1_Typenschilder.pdf', 'Ue1_Typenschilder.pdf', 'ue'),
    'Ü2': ('EAG_2026_Uebung2_MechanischeGrundlagen.pdf', 'Ue2_Mechanische_Grundlagen.pdf', 'ue'),
    'Ü3': ('EAG_2026_Uebung3_ElektrischeGrundlagen.pdf', 'Ue3_Elektrische_Grundlagen.pdf', 'ue'),
    'Ü4': ('EAG_2026_Uebung4_Gleichstrommaschine.pdf', 'Ue4_Gleichstrommaschine.pdf', 'ue'),
    'Ü5': ('EAG_2026_Uebung5_Drehstrom.pdf', 'Ue5_Drehstrom.pdf', 'ue'),
    'Ü6': ('EAG_2026_Uebung6_Asynchronmaschine.pdf', 'Ue6_Asynchronmaschine.pdf', 'ue'),
    'Ü7': ('EAG_2026_Uebung7_Typenschilder_Asynchronmaschine.pdf', 'Ue7_Typenschilder_Asynchronmaschine.pdf', 'ue'),
}
BLUE = '#1538b0'
BLUE_RGB = (0x15/255, 0x38/255, 0xb0/255)
SIZES = [10, 9.5, 9, 8.5, 8]
E = html.escape

def tagtext(q):
    t, src = q['tag'], q['quelle']
    if t == 'LH': return 'LH ' + src
    if t == 'AB': return 'AB'
    return 'ERG, ' + (src if src.startswith('LH') else ('nicht im LH' if 'nicht im LH' in src or not src else 'nicht im LH: ' + src))

def full_text(q):
    a = q['a']
    if q.get('korr'): a += ' Hinweis: ' + q['korr']
    return a

def short_text(q):
    if q.get('s'): return q['s']
    a = q['a']
    m = re.match(r'(.{20,140}?[.:;])\s', a + ' ')
    return m.group(1) if m else a[:140] + ' …'

def letter(q):  # "M1 a" -> "a)"   "A1 b" -> "b)"   "3" -> "3."
    m = re.search(r'\s([a-z])$', q['nr'])
    return (m.group(1) + ')') if m else (q['nr'] + ':')

def para(body, size, lead=1.18):
    return (f'<div style="font-family:sans-serif;font-size:{size}pt;line-height:{lead};color:{BLUE}">{body}</div>')

def fits(page, rect, htm):
    """Probe in einer Kopie: passt der Text ohne Verkleinerung?"""
    tmp = pymupdf.open(); p = tmp.new_page(width=page.rect.width, height=page.rect.height)
    r = p.insert_htmlbox(rect, htm, scale_low=1)
    tmp.close(); return r[0] >= 0

# ---------------------------------------------------------------- Geometrie
def obstacles(page):
    obs = []
    for b in page.get_text('blocks'):
        if b[4].strip(): obs.append(pymupdf.Rect(b[:4]))
    for im in page.get_image_info():
        r = pymupdf.Rect(im['bbox'])
        if r.width > 3 and r.height > 3: obs.append(r)
    PA = abs(page.rect)
    for d in page.get_drawings():
        r = pymupdf.Rect(d['rect'])
        if abs(r) > 0.4 * PA: continue   # Hintergrundflächen ignorieren
        if r.width < 0.5: r.x0 -= 0.5; r.x1 += 0.5
        if r.height < 0.5: r.y0 -= 0.5; r.y1 += 0.5
        obs.append(r)
    return obs

def lines_of(page):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans'])
            if t.strip(): out.append((pymupdf.Rect(l['bbox']), t))
    out.sort(key=lambda x: (x[0].y0, x[0].x0)); return out

def find_anchor(page, anchor):
    if anchor.startswith('IMG:'):
        k = int(anchor[4:])
        ims = sorted([pymupdf.Rect(i['bbox']) for i in page.get_image_info() if i['bbox'][1] > 90 and i['width'] > 200], key=lambda r: r.y0)
        return ims[k], True
    idx = 1
    if '#' in anchor: anchor, idx = anchor.rsplit('#', 1); idx = int(idx)
    hits = page.search_for(anchor)
    # Treffer derselben Zeile zusammenfassen
    uniq = []
    for h in hits:
        if not any(abs(h.y0 - u.y0) < 2 for u in uniq): uniq.append(h)
    if len(uniq) < idx: raise SystemExit(f'Anker nicht gefunden: {anchor!r} (S. {page.number+1})')
    return uniq[idx-1], False

def question_bottom(page, ar):
    """Unterkante des Frage-Absatzes ab der Ankerzeile."""
    ls = lines_of(page); bottom = ar.y1; left = ar.x0
    for r, t in ls:
        if r.y0 >= bottom - 1 and r.y0 - bottom < 6 and r.x1 > left - 40 and r.y0 > ar.y0 + 1:
            bottom = max(bottom, r.y1)
    return bottom

def body_right(page):
    xs = [pymupdf.Rect(b[:4]).x1 for b in page.get_text('blocks') if b[4].strip() and len(b[4]) > 40]
    return min(max(xs) if xs else page.rect.width - 60, page.rect.width - 36)

def free_rect(page, x0, y0, x1, obs, ylimit):
    y1 = ylimit
    for o in obs:
        if o.y1 > y0 + 0.5 and o.x1 > x0 + 1 and o.x0 < x1 - 1:
            if o.y0 >= y0 - 0.5: y1 = min(y1, o.y0 - 2)
            elif o.y1 > y0: y0 = o.y1 + 1   # Hindernis ragt in den Bereich: darunter beginnen
    return pymupdf.Rect(x0, y0, x1, y1)

def gaps(x0, x1, y0, ylimit, obs):
    """Freie senkrechte Intervalle im Streifen x0..x1 zwischen y0 und ylimit."""
    occ = sorted((max(o.y0, y0), o.y1) for o in obs if o.x1 > x0 + 1 and o.x0 < x1 - 1 and o.y1 > y0 and o.y0 < ylimit)
    out = []; cur = y0
    for a, b in occ:
        if a > cur + 1: out.append((cur, a - 2))
        cur = max(cur, b + 1)
    if ylimit > cur + 1: out.append((cur, ylimit))
    return [pymupdf.Rect(x0, a, x1, b) for a, b in out]

def region_for(page, anchor, kind):
    ar, is_img = find_anchor(page, anchor)
    obs = obstacles(page)
    H, W = page.rect.height, page.rect.width
    ylimit = H - 40 if kind != 'tb' else H - 30
    y0 = (ar.y1 + 2) if is_img else (question_bottom(page, ar) + 4)
    x0 = ar.x0
    if not is_img:   # Textanfang der Frage (ohne Nummer), nicht die Ankerposition mitten in der Zeile
        ws = [w for w in page.get_text('words') if abs((w[1] + w[3]) / 2 - (ar.y0 + ar.y1) / 2) < 3 and w[2] <= ar.x1 + 1]
        ws.sort(key=lambda w: w[0])
        if ws:
            k = 1 if re.fullmatch(r'\d{1,2}[.)]?|[a-z]\)|[•▪]', ws[0][4]) and len(ws) > 1 else 0
            x0 = min(x0, ws[k][0])
    x1 = body_right(page) if kind != 'tb' else W - 40
    if kind == 'lh': x1 = max(x1, x0 + 300)
    obs2 = [o for o in obs if o.y1 > y0 + 0.5]
    if kind == 'lh':
        return free_rect(page, x0, y0, x1, obs2, ylimit), ar
    cands = []
    xr = [(x0, x1)]
    if kind == 'ue': xr = [(min(x0, 71), x1)]
    right_obs = [o for o in obs2 if o.x0 > x0 + 60 and o.y0 < y0 + 80]
    if right_obs: xr.append((x0, min(o.x0 for o in right_obs) - 6))
    if kind == 'tb':
        # rechts neben dem Inhalt (Folien haben oft rechts Platz)
        left_obs = [o for o in obs2 if o.y0 < y0 + 200 and o.x1 < W - 120]
        xm = max([o.x1 for o in left_obs] + [x0 + 200]) + 8
        if W - 40 - xm > 150: xr.append((xm, W - 40))
    for a, b in xr:
        for g in gaps(a, b, y0, ylimit, obs2):
            if g.width >= 120: cands.append(g)
    if not cands: return pymupdf.Rect(x0, y0, x1, y0), ar
    first = [g for g in cands if g.height >= (8 if is_img else 40)]
    # nächste genügend grosse Lücke unter der Frage, sonst die grösste
    best = min(first, key=lambda g: (round(g.y0 / 10), -g.width)) if first else max(cands, key=lambda g: abs(g))
    return best, ar

# ---------------------------------------------------------------- Zeichnungen
def draw_arrow(page, p0, p1, color, width=1.4, head=6):
    page.draw_line(p0, p1, color=color, width=width)
    ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
    for s in (+1, -1):
        a = ang + math.pi - s * 0.4
        page.draw_line(p1, pymupdf.Point(p1.x + head * math.cos(a), p1.y + head * math.sin(a)), color=color, width=width)

def label(page, rect, text, size=8.5, color=BLUE, align='left', bold=False):
    w = 'bold' if bold else 'normal'
    page.insert_htmlbox(rect, f'<div style="font-family:sans-serif;font-size:{size}pt;color:{color};text-align:{align};font-weight:{w}">{E(text)}</div>', scale_low=0)

def draw_ue4_kennlinie(page):
    """Übung 4, Seite 2: Kennlinien M = f(n) für UAN = 12 V und UA = 6,51 V."""
    X0, Y0, X1, Y1 = 110, 150, 500, 470   # Diagrammfläche (Punkte)
    nmax, Mmax = 20000, 10.0
    X = lambda n: X0 + (X1 - X0) * n / nmax
    Y = lambda M: Y1 - (Y1 - Y0) * M / Mmax
    label(page, pymupdf.Rect(70, 108, 540, 140), '[ERG, LH S. 66–70] Aufgabe 1 e) und g): Kennlinien M = f(n) der kleinen Gleichstrommaschine', 10, bold=True)
    black = (0.25, 0.25, 0.25)
    for n in range(0, nmax + 1, 2000):
        page.draw_line((X(n), Y1), (X(n), Y0), color=(0.85, 0.87, 0.95), width=0.4)
        label(page, pymupdf.Rect(X(n) - 20, Y1 + 3, X(n) + 20, Y1 + 15), f'{n//1000}k' if n else '0', 8, align='center')
    for M in range(0, 11):
        page.draw_line((X0, Y(M)), (X1, Y(M)), color=(0.85, 0.87, 0.95), width=0.4)
        label(page, pymupdf.Rect(X0 - 30, Y(M) - 6, X0 - 4, Y(M) + 6), str(M), 8, align='right')
    draw_arrow(page, pymupdf.Point(X0, Y1), pymupdf.Point(X1 + 12, Y1), black, 1)
    draw_arrow(page, pymupdf.Point(X0, Y1), pymupdf.Point(X0, Y0 - 12), black, 1)
    label(page, pymupdf.Rect(X1 - 60, Y1 + 16, X1 + 30, Y1 + 28), 'n in min⁻¹', 8.5)
    label(page, pymupdf.Rect(X0 - 40, Y0 - 28, X0 + 80, Y0 - 14), 'M in mNm', 8.5)
    # Kennlinie Nennspannung
    page.draw_line((X(0), Y(9.549)), (X(18000), Y(0)), color=BLUE_RGB, width=2)
    page.draw_line((X(0), Y(5.18)), (X(9770), Y(0)), color=(0.0, 0.55, 0.75), width=2)
    for n, M, t in ((12000, 3.183, 'N (12 000 min⁻¹; 3,18 mNm)'), (6000, 2.0, 'P (6000 min⁻¹; 2 mNm)')):
        page.draw_circle((X(n), Y(M)), 3, color=BLUE_RGB, fill=BLUE_RGB)
        label(page, pymupdf.Rect(X(n) + 5, Y(M) - 14, X(n) + 200, Y(M) - 2), t, 8.5)
    label(page, pymupdf.Rect(X(0) + 6, Y(9.549) - 4, X(0) + 260, Y(9.549) + 10), 'UAN = 12 V: M0 = 9,55 mNm, n0 = 18 000 min⁻¹', 8.5)
    label(page, pymupdf.Rect(X(0) + 6, Y(5.18) + 2, X(0) + 260, Y(5.18) + 16), 'UA = 6,51 V: M0 = 5,18 mNm, n0 = 9770 min⁻¹', 8.5, color='#00708f')
    label(page, pymupdf.Rect(70, Y1 + 34, 530, Y1 + 120),
          'Beide Kennlinien sind parallele Geraden mit der Steigung dM/dω = −kT²/RA (gleicher Ankerwiderstand 8 Ω, gleiche Drehmomentkonstante 6,37 mNm/A). '
          'Eine kleinere Ankerspannung verschiebt die Kennlinie parallel nach links (Leerlaufdrehzahl ~ UA).', 9)

def draw_ue5_drehfeld(page):
    """Übung 5, Seite 3: Teilflüsse (rot, blau, grün) und resultierender Fluss in die 6 Kreise."""
    im = [pymupdf.Rect(i['bbox']) for i in page.get_image_info() if i['bbox'][1] > 90][0]
    cw, ch = im.width / 3, im.height / 2
    R = 0.40 * cw                        # Kreisradius im Bild ≈ 0,40·Zellenbreite
    col = {'r': (0.85, 0.05, 0.05), 'b': (0.0, 0.55, 0.95), 'g': (0.05, 0.6, 0.2)}
    axis = {'r': 90, 'b': 330, 'g': 210}
    wts = [60, 120, 180, 330, 450, 600]
    for k, wt in enumerate(wts):
        # Kreismittelpunkte im Bild (gemessen, relativ zur Bildgrösse)
        cx = im.x0 + im.width * (0.1749, 0.5016, 0.8364)[k % 3]; cy = im.y0 + im.height * (0.2808, 0.7651)[k // 3]
        val = {'r': -math.cos(math.radians(wt)), 'b': math.cos(math.radians(wt - 60)), 'g': math.cos(math.radians(wt + 60))}
        s = 0.5 * R
        pos = pymupdf.Point(cx, cy)
        # Teilvektoren Spitze an Ende (geometrische Addition)
        for c in ('r', 'b', 'g'):
            a = math.radians(axis[c]); v = val[c] * s
            if abs(v) < 1e-6: continue
            nxt = pymupdf.Point(pos.x + v * math.cos(a), pos.y - v * math.sin(a))
            draw_arrow(page, pos, nxt, col[c], 1.6, 5); pos = nxt
        draw_arrow(page, pymupdf.Point(cx, cy), pos, (0.08, 0.1, 0.45), 2.2, 7)
        ang = math.degrees(math.atan2(-(pos.y - cy), pos.x - cx)) % 360
        label(page, pymupdf.Rect(cx - 0.48 * cw, cy + 0.375 * ch, cx + 0.48 * cw, cy + 0.47 * ch),
              f'ωt = {wt % 360}°: |φRes| = 1,5·φmax, {ang:.0f}°', 8, align='center')
    label(page, pymupdf.Rect(im.x0, im.y1 + 8, im.x1, im.y1 + 110),
          '[ERG, LH S. 92–94] Teilflüsse proportional zu den Momentanwerten zu den Zeitpunkten 1–6 (ωt = 60°, 120°, 180°, 330°, 90°, 240°), '
          'Spitze an Ende addiert (rot φ1, blau φ2, grün φ3; dunkelblau φRes). Der resultierende Fluss hat immer den Betrag 1,5·φmax und dreht '
          'sich gleichmässig mit der Netzfrequenz (zeitlich 60° weiter = räumlich 60° weiter): Drehfeld.', 9)

DRAW = {('Ü4', 2): draw_ue4_kennlinie, ('Ü5', 3): draw_ue5_drehfeld}

# ---------------------------------------------------------------- Hauptteil
def page_label(kind, doc, pi):
    if kind == 'lh':
        t = doc[pi].get_text()[:200]
        m = re.search(r'│\s*(\d+)\s*\n', t) or re.match(r'\s*(\d+)\s*│', t)
        return m.group(1) if m else str(pi + 1)
    return str(pi + 1)

def lh_index(doc, printed):
    for pi in range(len(doc)):
        if page_label('lh', doc, pi) == str(printed): return pi
    raise SystemExit(f'LH-Seite {printed} nicht gefunden')

def make_cont_page(doc, after_pi, title, header, items, kind):
    """Fügt Lösungsseite(n) nach after_pi ein. items: Liste (frage_html, antwort_html)."""
    src = doc[after_pi]; W, H = src.rect.width, src.rect.height
    pages = []; cur = []
    def body(lst, size):
        h = f'<div style="font-family:sans-serif;font-size:{size+5}pt;font-weight:bold;color:#222;margin-bottom:8pt">{E(title)}</div>'
        for fq, fa in lst:
            h += f'<div style="font-family:sans-serif;font-size:{size}pt;color:#333;margin-top:7pt"><b>{fq}</b></div>'
            h += f'<div style="font-family:sans-serif;font-size:{size}pt;line-height:1.25;color:{BLUE};margin-left:10pt">{fa}</div>'
        return h
    m = 56 if kind != 'tb' else 50
    box = pymupdf.Rect(m, 84, W - m, H - 50)
    for it in items:
        if cur and not fits(src, box, body(cur + [it], 10)):
            pages.append(cur); cur = []
        cur.append(it)
    if cur: pages.append(cur)
    for k, lst in enumerate(pages):
        suffix = 'abcdefgh'[k]
        p = doc.new_page(after_pi + 1 + k, width=W, height=H)
        lab = header + suffix
        hdr = (f'Elektrische Antriebstechnik Grundlagen │ Lehrheft │ Lösungen zu Seite {header} │ {lab}' if kind == 'lh'
               else f'Eingefügte Lösungsseite │ Lösungen zu Seite {header} │ {lab}')
        p.insert_htmlbox(pymupdf.Rect(m, 28, W - m, 48), f'<div style="font-family:sans-serif;font-size:8.5pt;color:#555;text-align:right">{E(hdr)}</div>')
        p.draw_line((m, 50), (W - m, 50), color=(0.7, 0.7, 0.7), width=0.5)
        r = p.insert_htmlbox(box, body(lst, 10), scale_low=1)
        if r[0] < 0: p.insert_htmlbox(box, body(lst, 8), scale_low=0)
    return len(pages)

def run():
    report = dict(docs={}, fragen=[], fortsetzung=[])
    by_doc = {}
    for sec in L.ALLE:
        for q in sec[3]:
            q['_kap'] = sec[0]; by_doc.setdefault(q['doc'], []).append(q)
    for key, (orig, outname, kind) in DOCS.items():
        doc = pymupdf.open(os.path.join(ORIG, orig))
        qs = by_doc.get(key, [])
        # Seiten bestimmen und gruppieren
        units = {}   # (pi, group/nr) -> [q]
        for q in qs:
            pi = lh_index(doc, q['page']) if kind == 'lh' else q['page'] - 1
            q['_pi'] = pi
            units.setdefault((pi, q.get('group') or q['nr'] + '|' + q['anchor']), []).append(q)
        conts = {}  # pi -> items
        for (pi, _), grp in sorted(units.items(), key=lambda x: x[0][0]):
            page = doc[pi]
            plabel = page_label(kind, doc, pi)
            rect, ar = region_for(page, grp[-1]['anchor'], kind)
            multi = len(grp) > 1
            def build(mode, size):
                parts = []
                for q in grp:
                    tx = full_text(q) if mode == 'full' else short_text(q)
                    t = f'<b>[{E(tagtext(q))}]</b> {E(tx)}'
                    parts.append((f'<b>{E(letter(q))}</b> ' if multi else '') + t)
                if mode != 'full':
                    parts.append(f'<i>→ Fortsetzung S. {plabel}a</i>')
                return para('<br>'.join(parts), size)
            done = None
            if rect.height >= 9 and rect.width >= 60:
                for mode in ('full', 'short'):
                    for sz in SIZES:
                        h = build(mode, sz)
                        if fits(page, rect, h):
                            page.insert_htmlbox(rect, h, scale_low=1); done = (mode, sz); break
                    if done: break
                if not done and not multi:   # gekürzte Antwort in einer Zeile
                    q = grp[0]; base = short_text(q)
                    for n in range(int(rect.width / 4.0), 20, -6):
                        cut = base if len(base) <= n else base[:n].rsplit(' ', 1)[0] + ' …'
                        h = para(f'<b>[{E(tagtext(q))}]</b> {E(cut)} <i>→ S. {plabel}a</i>', 8)
                        if fits(page, rect, h):
                            page.insert_htmlbox(rect, h, scale_low=1); done = ('gekürzt', 8); break
                if not done:
                    h = para(f'<b>[{E(tagtext(grp[0]))}]</b> Lösung → Fortsetzung S. {plabel}a', 8)
                    if fits(page, rect, h): page.insert_htmlbox(rect, h, scale_low=1); done = ('verweis', 8)
            if not done:  # rechts neben der letzten Fragezeile
                r2 = pymupdf.Rect(ar.x1 + 4, ar.y0 - 1, page.rect.width - 30, ar.y1 + 12)
                h = para(f'→ Lösung S. {plabel}a', 8)
                page.insert_htmlbox(r2, h, scale_low=0); done = ('rand', 8)
            for q in grp:
                report['fragen'].append(dict(doc=key, seite=plabel, nr=q['nr'], tag=q['tag'], modus=done[0], pt=done[1],
                                             rect=[round(v) for v in rect], prak=bool(q.get('prak'))))
                if done[0] != 'full':
                    conts.setdefault(pi, []).append(
                        (E(f"{q['nr']}  {q['frage']}"), f'<b>[{E(tagtext(q))}]</b> {E(full_text(q))}'))
        # Zeichnungen
        for (k2, pg), fn in DRAW.items():
            if k2 == key: fn(doc[pg - 1])
        # Fortsetzungsseiten (von hinten, damit die Indizes stimmen)
        for pi in sorted(conts, reverse=True):
            plabel = page_label(kind, doc, pi)
            n = make_cont_page(doc, pi, f'Lösungen zu Seite {plabel}', plabel, conts[pi], kind)
            report['fortsetzung'].append(dict(doc=key, nach=plabel, seiten=n, fragen=len(conts[pi])))
        doc.save(os.path.join(OUT, outname), garbage=3, deflate=True)
        report['docs'][key] = dict(datei=outname, seiten=len(doc), fragen=len(qs))
        print(f'{key:4s} {outname:45s} Fragen {len(qs):3d}  Seiten {len(doc)}', flush=True)
    os.makedirs(os.path.join(ROOT, '.cache'), exist_ok=True)
    json.dump(report, open(os.path.join(ROOT, '.cache', 'ausfuellen_bericht.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    run()
