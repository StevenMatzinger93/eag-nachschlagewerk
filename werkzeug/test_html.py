"""Playwright-Test für dist/EAG_Nachschlagewerk.html.
Aufruf: python werkzeug/test_html.py [--screenshots]
Browser: CHROMIUM=/pfad/zu/chrome (optional, sonst Playwright-Standard)."""
import os, sys, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "dist" / "EAG_Nachschlagewerk.html"
SHOTS = "--screenshots" in sys.argv
ok = True
def check(cond, msg):
    global ok
    print(("OK   " if cond else "FEHL ") + msg)
    ok &= bool(cond)

def hits(pg):
    pg.wait_for_timeout(700)
    t = pg.inner_text("#hitc")
    m = re.search(r"/\s*(\d+)", t)
    return int(m.group(1)) if m else 0

def seiten(pg):
    m = re.search(r"auf (\d+) Seite", pg.inner_text("#res"))
    return int(m.group(1)) if m else 0

with sync_playwright() as p:
    kw = {"executable_path": os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {}
    b = p.chromium.launch(**kw)
    pg = b.new_page(viewport={"width": 1500, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.goto(HTML.as_uri(), wait_until="load", timeout=180000)
    pg.wait_for_timeout(2500)
    check("Inhalt" in pg.inner_text("#res") or len(pg.inner_text("#res")) > 200, "Startseite zeigt Inhaltsverzeichnis")
    if SHOTS:
        pg.screenshot(path=str(ROOT / "docs" / "screenshot_inhalt.jpg"), quality=80)

    # Suche
    pg.fill("#q", "schlupf"); n1 = hits(pg)
    check(n1 > 20, f"Suche «schlupf»: {n1} Fundstellen")
    print("     " + pg.inner_text("#res").split("\n")[0][:160])
    # Eingrenzen
    s1 = seiten(pg)
    pg.fill("#q2", "drehzahl"); n2 = hits(pg); s2 = seiten(pg)
    check(0 < s2 < s1, f"Eingrenzen «drehzahl»: {s2} statt {s1} Seiten ({n2} Fundstellen beider Begriffe)")
    pg.fill("#q2", ""); hits(pg)
    # Quellenfilter
    pg.click("#srcd > summary"); pg.click("#slh"); n3 = hits(pg)
    check(0 < n3 < n1, f"Quellenfilter «Nur Lehrheft»: {n3} Fundstellen")
    pg.click("#sall"); n4 = hits(pg)
    check(n4 == n1, f"Quellenfilter «Alle»: {n4} Fundstellen")
    pg.click("#srcd > summary")
    # Sprung zur LH-Seite
    pg.fill("#q", ""); pg.wait_for_timeout(500)
    pg.fill("#goto", "156"); pg.press("#goto", "Enter"); pg.wait_for_timeout(1200)
    pos = pg.inner_text("#pos")
    check("156" in pos, f"Sprung LH-Seite 156 → «{pos[:80]}»")
    pg.fill("#goto", "87a"); pg.press("#goto", "Enter"); pg.wait_for_timeout(1200)
    pos = pg.inner_text("#pos")
    check("87a" in pos, f"Sprung Einschubseite 87a → «{pos[:80]}»")
    # Eingetragene Lösung finden und markieren (LH Aufg. 2.5: M = 65,86 Nm)
    pg.fill("#q", '"65,86"'); n5 = hits(pg)
    check(n5 >= 1, f"Eingetragene Lösung «65,86» gefunden: {n5}")
    pg.click(".hit >> nth=0"); pg.wait_for_timeout(1500)
    vis = pg.evaluate("""()=>{const v=document.getElementById('viewer').getBoundingClientRect();
        return [...document.querySelectorAll('.ov i.cur')].some(e=>{const r=e.getBoundingClientRect();return r.top>=v.top&&r.bottom<=v.bottom&&r.width>0})}""")
    check(vis, "Fundstelle auf der Seite markiert und sichtbar: " + pg.inner_text("#pos")[:80])
    # Fortsetzungsseite
    pg.fill("#q", '"Lösungen zu Seite"'); n6 = hits(pg)
    check(n6 >= 7, f"Einschubseiten «Lösungen zu Seite»: {n6}")
    if SHOTS:
        pg.fill("#q", "schlupf"); hits(pg)
        pg.click(".hit >> nth=2"); pg.wait_for_timeout(1500)
        pg.screenshot(path=str(ROOT / "docs" / "screenshot_suche.jpg"), quality=80)
    for t in ["Schlupf", "Drehmoment", "Servo", "Typenschild", "Wirkungsgrad"]:
        pg.fill("#q", t.lower()); print(f"     Treffer «{t}»: {hits(pg)}")
    check(not errs, f"Keine Konsolenfehler ({len(errs)})" + ("".join("\n       " + e[:200] for e in errs)))
    b.close()
print("ALLES OK" if ok else "FEHLER")
sys.exit(0 if ok else 1)
