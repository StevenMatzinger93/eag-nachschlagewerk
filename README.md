<p align="center"><img src="docs/icon.png" width="96" alt=""></p>

<h1 align="center">EAG Nachschlagewerk</h1>

<p align="center">
Durchsuchbares Offline-Nachschlagewerk für das Fach <b>Elektrische Antriebstechnik Grundlagen (EAG)</b><br>
der Systemtechniker-Weiterbildung – gemacht für die Open-Book-Prüfung.
</p>

<p align="center">
<a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/StevenMatzinger93/eag-nachschlagewerk?label=Neueste%20Version&style=for-the-badge&color=1d4ed8" alt="Neueste Version"></a>
</p>

---

## ⬇️ Herunterladen – in 3 Schritten

> Du brauchst **kein GitHub-Konto** und musst **nichts installieren**.

1. **Hier klicken:** 👉 **[Neueste Version öffnen](../../releases/latest)**
2. Ganz unten bei **«Assets»** auf **`EAG_Nachschlagewerk.exe`** klicken. Der Download startet (ca. 60 MB).
3. Die Datei an einen Ort deiner Wahl verschieben (z. B. Desktop oder USB-Stick) und **doppelklicken**.

Fertig – das Nachschlagewerk öffnet sich in einem eigenen Fenster und funktioniert **ohne Internet**.

### Windows warnt beim ersten Start?

Weil die App nicht von einer grossen Firma signiert ist, zeigt Windows beim ersten Start evtl. eine blaue Meldung **«Der Computer wurde durch Windows geschützt»**.

➜ Auf **«Weitere Informationen»** klicken, dann auf **«Trotzdem ausführen»**. Das ist nur beim ersten Mal nötig.

> Der Browser (Edge/Chrome) fragt beim Download evtl. auch nach («Datei wird selten heruntergeladen») → **Behalten** wählen.

### Kein Windows oder die exe startet nicht?

Unter **Assets** liegt zusätzlich **`EAG_Nachschlagewerk.html`**. Diese Datei herunterladen und doppelklicken – sie öffnet sich in jedem Browser (Edge, Chrome, Firefox, Safari), auch auf Mac und Tablet, ebenfalls offline.

---

## 📖 So benutzt du das Nachschlagewerk

![Suche im Nachschlagewerk](docs/screenshot_suche.jpg)

**Links** ist die Suche, **rechts** das Lehrheft und alle Zusatzunterlagen originalgetreu untereinander.

### Suchen

| Was du eingibst | Was passiert |
|---|---|
| `schlupf` | findet auch *Schlupfdrehzahl*, *Nennschlupf* … (Wortteile, Gross-/Kleinschreibung und Umlaute egal) |
| `schlupf drehzahl` | beide Wörter müssen vorkommen |
| `"87 Hz"` | genau diese Wortfolge |
| `servo -schritt` | *servo*, aber nicht dort, wo auch *schritt* steht |
| 2. Feld **«Eingrenzen»** | zusätzlicher Begriff, der ebenfalls vorkommen muss |

**Optionen unter den Suchfeldern**

- **Begriffe zusammen:** im gleichen *Absatz*, auf der gleichen *Seite* (Standard) oder im gleichen *Abschnitt*
- **ganzes Wort:** `last` findet dann nicht mehr *Belastung*
- **nur Titel:** sucht nur in Kapitel-, Abschnitts- und Fragetiteln
- **Quellen:** jedes Dokument einzeln an-/abwählen, mit Trefferzahl. Knöpfe *Alle* und *Nur Lehrheft*

### Die Trefferliste

1. **Zusammenfassung** – wie viele Fundstellen auf wie vielen Seiten
2. **Kapitel und Titel mit dem Begriff** – oft der schnellste Weg zur richtigen Stelle
3. **Wo kommt es vor?** – Treffer pro Kapitel; Klick auf einen Balken grenzt auf dieses Kapitel ein
4. **Fundstellen** – nach Dokument → Kapitel → Abschnitt gruppiert, mit Textausschnitt

Ein Klick auf einen Treffer springt zur Stelle; sie ist auf der Seite **gelb** bzw. **orange** markiert.

### Tastatur

| Taste | Funktion |
|---|---|
| `Enter` / `Shift`+`Enter` | nächster / vorheriger Treffer |
| `Ctrl`+`F` oder `/` | ins Suchfeld springen |
| `F3` | nächster Treffer |

### Kopfleiste

- **LH-Seite:** gedruckte Seitenzahl des Lehrhefts eingeben → Sprung dorthin (auch eingeschobene Lösungsseiten wie `87a`)
- **− / + / Breite:** Zoom
- **▲ / ▼:** durch die Treffer blättern
- Links oben siehst du immer, **wo du gerade bist** (Dokument, Seite, Kapitel, Abschnitt).

Bei **leerem Suchfeld** zeigt die linke Seite das **Inhaltsverzeichnis** des Lehrhefts und darunter alle **weiteren Unterlagen** zum Anklicken.

![Inhaltsverzeichnis](docs/screenshot_inhalt.jpg)

---

## 📚 Was ist drin?

| Kürzel | Dokument |
|---|---|
| **LH** | Lehrheft Elektrische Antriebstechnik Grundlagen (sfb), **mit eingetragenen Lösungen** |
| **LÖS** | Lösungsheft – alle 186 Aufgaben, Übungen und Folienfragen mit Antworten |
| **TB1–TB4, TB6** | Theorieblöcke (Folien): Überblick, Grundlagen, Gleichstrommaschine, Drehfeldmaschinen, Servoantriebe |
| **Ü1–Ü7** | Übungen: Typenschilder, Mechanische und Elektrische Grundlagen, Gleichstrommaschine, Drehstrom, Asynchronmaschine, Typenschilder ASM – **ausgefüllt** |

Die vollständige Liste steht in [`quellen/dokumente.json`](quellen/dokumente.json), die Änderungen pro Version im [CHANGELOG](CHANGELOG.md).

**Zu den Lösungen:** Alle Antworten sind **blau** direkt bei der Frage eingetragen (als echter Text, also durchsuchbar). Reicht der Platz nicht, steht dort eine Kurzantwort mit «→ Fortsetzung S. 87a», und direkt dahinter folgt eine eingeschobene Seite «Lösungen zu Seite 87». Jede Antwort ist markiert:

- **[LH S. …]** – offizielle Lösung aus dem Lehrheft (Kap. 12 Lösungsvorschläge)
- **[ERG, LH S. …]** – ergänzt, aus dem Lehrhefttext an dieser Stelle erarbeitet
- **[ERG, nicht im LH]** – ergänzt aus allgemeinem Fachwissen

Alle Berechnungen wurden nachgerechnet ([`werkzeug/nachrechnen.py`](werkzeug/nachrechnen.py)). Wo eine offizielle Lösung einen Fehler hat, steht ein **«Hinweis:»** dabei; die offizielle Lösung selbst wurde nicht verändert. Ergänzte Antworten bitte selbst kurz gegenprüfen. Die unveränderten Original-PDFs liegen in [`quellen/original/`](quellen/original/).

### Grenzen

- Text **in Bildern** (Schemas, Fotos, Kennlinien) ist nicht durchsuchbar. Fast reine Bildseiten im Lehrheft: S. 6, 8, 20, 51, 88, 200, 276, 278, 288, 296, 312, 318, 336, 356, 362.
- Folien und Übungen sind fest einem Lehrheft-Kapitel zugeordnet, ausser **TB2** (Kap. 2 und 3): dort ist die Zuordnung automatisch (nach Inhalt) und mit *(autom.)* markiert. Folientitel werden aus der obersten Zeile gelesen; Titelfolien heissen nur «EAG 2026».

---

## 🔄 Neue Version?

Die App prüft beim Start (falls Internet vorhanden), ob es eine neuere Version gibt, und zeigt unten rechts einen Hinweis **«Neue Version verfügbar»**. Einfach die neue exe herunterladen und die alte löschen.

Alle Versionen: **[Releases](../../releases)**

---

## ⚖️ Hinweis zu den Inhalten

Das Lehrheft und die Unterlagen stammen von der **sfb** und werden **mit deren Erlaubnis** hier zur Verfügung gestellt. Alle Rechte an den Lehrmitteln liegen bei der sfb. Das Nachschlagewerk ist eine private Lernhilfe von Kursteilnehmenden, kein offizielles Produkt der sfb.

---

<details>
<summary><b>Für die Pflege des Projekts (neue Dokumente, neue Version)</b></summary>

Siehe **[PFLEGE.md](PFLEGE.md)**.

</details>
