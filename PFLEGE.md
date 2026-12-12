# Pflege des Nachschlagewerks

## Der einfachste Weg: im Claude-Chat

1. Neues PDF (z. B. eine neue Übung oder einen weiteren Theorieblock) im EAG-Projekt in den Chat ziehen.
2. Schreiben: *«Füge das ins Nachschlagewerk ein und veröffentliche eine neue Version.»*
3. Claude
   - legt das Original unverändert in `quellen/original/` ab,
   - sucht alle Fragen und Aufgaben darin, löst sie (offizielle Lösung → Lehrheft → Fachwissen), rechnet alles nach (`werkzeug/nachrechnen.py`),
   - trägt die Antworten blau ins PDF ein (`werkzeug/ausfuellen.py`, Antworttexte in `loesungsheft/loes_content.py`) und prüft jede Seite als Bild,
   - erzeugt das Lösungsheft neu (`loesungsheft/mkloes.py`),
   - trägt das PDF in `quellen/dokumente.json` ein,
   - baut und testet die HTML-Datei (`werkzeug/bauen.py`, `werkzeug/test_html.py`),
   - erhöht die Version in `VERSION`, schreibt den Eintrag im `CHANGELOG.md`,
   - lädt alles hoch.
4. Sobald sich `VERSION` ändert, baut GitHub daraus automatisch die exe (ca. 5–10 Minuten) und veröffentlicht sie unter **Releases**.
   Fortschritt: Reiter **Actions** im Repo.

## Versionsnummern

`HAUPT.NEBEN.KORREKTUR`, z. B. `1.2.0`

| Änderung | Beispiel | Neue Version |
|---|---|---|
| Neue Dokumente / neue Lösungen | Theorieblock 5 dazu | 1.1.0 → **1.2.0** |
| Korrekturen, Tippfehler, kleine Verbesserungen | Antwort korrigiert | 1.2.0 → **1.2.1** |
| Grosser Umbau / neues Lehrheft | neue Lehrheft-Ausgabe | 1.2.1 → **2.0.0** |

## Aufbau des Repos

```
quellen/                  bearbeitete PDFs (mit Lösungen) + dokumente.json (Reihenfolge, Name, Kürzel, Art)
quellen/original/         unveränderte Originale (Eingabe für ausfuellen.py, nicht im Nachschlagewerk)
loesungsheft/             alle Fragen und Antworten (loes_content.py) und Generator des Lösungshefts (mkloes.py)
werkzeug/ausfuellen.py    schreibt die Antworten blau in die Original-PDFs -> quellen/
werkzeug/nachrechnen.py   Nachrechnung aller Rechenaufgaben
werkzeug/bauen.py         baut dist/EAG_Nachschlagewerk.html aus den Quellen
werkzeug/build.py         Textanalyse: Kapitel, Abschnitte, Titel, Seitenzahlen, Suchindex
werkzeug/template.html    Oberfläche (Suche, Anzeige)
werkzeug/test_html.py     automatischer Test der HTML-Datei (Playwright)
werkzeug/mkicon.py        erzeugt das Icon (app/icon.ico, docs/icon.png)
app/                      Windows-App (Fenster mit WebView2) + Icon
.github/workflows/        automatischer Bau der exe und Veröffentlichung, sobald VERSION geändert wird
VERSION                   aktuelle Versionsnummer
CHANGELOG.md              Änderungen pro Version (erscheint im Release-Text)
```

## Einträge in `quellen/dokumente.json`

```json
{
  "datei": "Ue8_Frequenzumrichter.pdf",
  "name": "Übung 8 – Frequenzumrichter (ausgefüllt)",
  "kuerzel": "Ü8",
  "art": "auf",
  "kapitel": "5"
}
```

- **Reihenfolge** in der Liste = Reihenfolge im Nachschlagewerk (Lehrheft, Lösungsheft, dann nach Kapitel: Theorieblock mit den zugehörigen Übungen).
- **art:** `lh` Lehrheft · `loes` Lösungsheft · `tb` Folien eines Theorieblocks · `auf` Übung/Aufgabenblatt
- **kapitel** (optional): feste Kapitelzuordnung zum Lehrheft, z. B. `"kapitel": "5"`. Ohne Angabe wird automatisch nach Inhalt zugeordnet.

### Besonderheiten Lehrheft EAG

- Gedruckte Seitenzahlen stehen in der Kopfzeile («│ 37» rechts bzw. «36 │» links); daraus liest `build.py` die Seitennummern. Eingeschobene Lösungsseiten heissen «87a» usw.
- Das Inhaltsverzeichnis endet auf Seite 8 (`inhaltsverzeichnis_bis_seite`). Abschnitt 9.5 steht laut Verzeichnis auf S. 296, tatsächlich auf S. 295 – `build.py` sucht deshalb ±2 Seiten.
- Die offiziellen Lösungen stehen in Kap. 12 «Lösungsvorschläge».

## Von Hand bauen (optional)

Linux/WSL mit Python 3:

```bash
sudo apt install poppler-utils
pip install pillow pymupdf playwright && playwright install chromium
python werkzeug/ausfuellen.py         # Antworten eintragen: quellen/original/ -> quellen/
python loesungsheft/mkloes.py         # -> quellen/01_Loesungsheft_EAG.pdf
python werkzeug/bauen.py              # -> dist/EAG_Nachschlagewerk.html
python werkzeug/test_html.py          # Test (Suche, Filter, Sprünge, Konsole)
```

Neue Version veröffentlichen:

```bash
echo 1.1.0 > VERSION                  # und Abschnitt "## 1.1.0 – Datum" im CHANGELOG.md
git commit -am "Version 1.1.0" && git push
```

GitHub erstellt dann selbst das Tag `v1.1.0` und das Release. Ohne Änderung an `VERSION` wird nichts veröffentlicht (Korrekturen können so gesammelt werden).

Die exe wird nur auf GitHub (Windows-Runner) gebaut. Lokal starten ohne exe: `python app/nachschlagewerk_app.py` (nach `pip install pywebview` und einem Build in `dist/`).
