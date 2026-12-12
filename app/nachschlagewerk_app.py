"""Windows-App fuer das Nachschlagewerk.

Oeffnet die eingebettete HTML-Datei in einem eigenen Fenster (Microsoft Edge WebView2,
bei Windows 10/11 vorhanden). Fehlt WebView2, wird die Seite im Standardbrowser geoeffnet.
Beim Start wird auf GitHub nachgeschaut, ob es eine neuere Version gibt.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.request
import webbrowser

REPO = "StevenMatzinger93/eag-nachschlagewerk"
HTML_NAME = "EAG_Nachschlagewerk.html"
TITEL = "EAG Nachschlagewerk"


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
    return os.path.join(base, name)


def version():
    try:
        return open(resource("version.txt"), encoding="utf-8").read().strip()
    except OSError:
        return "0.0.0"


def vtuple(v):
    out = []
    for p in v.lstrip("vV").split("."):
        num = "".join(c for c in p if c.isdigit())
        out.append(int(num) if num else 0)
    return tuple(out)


def neueste_version():
    """Liefert (tag, url) der neuesten Version auf GitHub oder None."""
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/releases/latest",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "nachschlagewerk-app"},
        )
        with urllib.request.urlopen(req, timeout=4) as r:
            d = json.load(r)
        return d.get("tag_name", ""), d.get("html_url", f"https://github.com/{REPO}/releases/latest")
    except Exception:
        return None


class Api:
    def download_oeffnen(self):
        webbrowser.open(f"https://github.com/{REPO}/releases/latest")

    def repo_oeffnen(self):
        webbrowser.open(f"https://github.com/{REPO}")


def update_hinweis(window, eigene):
    info = neueste_version()
    if not info:
        return
    tag, _url = info
    if tag and vtuple(tag) > vtuple(eigene):
        js = (
            "(function(){var b=document.createElement('div');"
            "b.style.cssText='position:fixed;right:16px;bottom:16px;z-index:9999;background:#1d4ed8;color:#fff;"
            "padding:10px 14px;border-radius:8px;font:14px system-ui;box-shadow:0 2px 8px rgba(0,0,0,.3);cursor:pointer';"
            f"b.innerHTML='Neue Version <b>{tag}</b> verfügbar (du hast v{eigene}). <u>Herunterladen</u> &nbsp;✕';"
            "b.onclick=function(e){if(e.target.tagName==='U'){window.pywebview.api.download_oeffnen()}b.remove()};"
            "document.body.appendChild(b)})();"
        )
        try:
            window.evaluate_js(js)
        except Exception:
            pass


def im_browser_oeffnen(html):
    ziel = os.path.join(tempfile.gettempdir(), HTML_NAME)
    shutil.copyfile(html, ziel)
    webbrowser.open("file:///" + ziel.replace("\\", "/"))


def main():
    html = resource(HTML_NAME)
    eigene = version()
    if "--selftest" in sys.argv:
        ok = os.path.exists(html) and os.path.getsize(html) > 1_000_000
        print(f"{TITEL} v{eigene}: HTML {'OK' if ok else 'FEHLT'} ({os.path.getsize(html) if ok else 0} Bytes)")
        sys.exit(0 if ok else 1)
    if "--browser" in sys.argv:
        im_browser_oeffnen(html)
        return
    try:
        import webview

        window = webview.create_window(
            f"{TITEL} – v{eigene}", url=html, js_api=Api(), width=1400, height=900, min_size=(900, 600)
        )
        window.events.loaded += lambda: threading.Thread(target=update_hinweis, args=(window, eigene), daemon=True).start()
        webview.start(gui="edgechromium", private_mode=False)
    except Exception:
        im_browser_oeffnen(html)


if __name__ == "__main__":
    main()
