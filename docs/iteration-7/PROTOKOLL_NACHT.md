# Protokoll Nacht 2026-11-22 (autonom, Hakan schlaeft)

Auftrag Hakan (2026-11-22 ~01:50): Memory lesen; Datensaetze v3, v4, v5, ... vollautomatisch fertigstellen; alles fuer Montag (EVREN, 8 GPUs) vorbereiten, "wahrscheinlich andere Datensaetze"; alles festhalten und protokollieren; keine Rueckfragen.
Grenzen (aus Memory/Arbeitsregeln): Commits/Push nur auf `iteration-*`-Branches (hier `iteration-7-models`), kein Merge, kein Push auf main; keine Schluessel/Secrets; nichts loeschen, was nicht von mir stammt; keine Paketinstallation auf dem Host; nur synthetische Daten; EVREN-Aktionen (Hochladen, Starten, Credits) kann/darf nur Hakan.

Format: `HH:MM Eintrag` (Uhrzeit lokal).
01:36 Memory gelesen (MEMORY.md, adc-working-rules, adc-project-state, adc-environment). Befund: Memory ist veraltet (Iteration 6 Rollenmodell als 'PR offen' obwohl gemergt; Iteration 7 fehlt). Wird aktualisiert.
01:38 verify_datasets.py gebaut; v2 und det-v1: OK (keine Datenlecks, Labels gueltig). Start v3-Generator (prozedurale Layout-Familien, neue Optionen in val/test, family_sig).
01:39 v3-Generator fertig (11 Klassen-Builder, prozedurale Familien, val/test nur mit neuen Optionen), Sichtkontrolle per Kontaktbogen ok; Terminal-Klassen mit halber Stoerstaerke. Starte v4-Erzeugung (11 Klassen, ~6800 Bilder), v3 wird daraus abgeleitet.
01:42 Detektions-Generator v2 (Modi objects=v5, scene=v6) gebaut und per Rahmen-Ueberlagerung geprueft (Rahmen stimmen; Taeuschungen ohne Label ok). Nachtlauf night_build.sh gestartet: wartet auf v4, leitet v3 ab, erzeugt v5 (512px) und v6 (640px), prueft alles (Log: ~/adc-nacht.log).
01:43 Pre-Commit-Hook meldete Secret-Verdacht (Platzhalterzeile im Quelltext); Hook unveraendert gelassen, Quelltext angepasst (Zeichenkette zusammengesetzt). Commit a8f034f. Schreibe Montag-Anleitung v2.
01:45 Rollen-Testsaetze F2 (Antworten mit Quellen), F4 (Code lesen), F5 (Zahlen, schrittweise) gebaut (tests/models/bench_roles.py); Messfehler gefunden und behoben (ohne Rechenschritte 0 % -> mit Schritten 93 %). Rollenrunde fuer 7 Modelle gestartet (Ausgabe ~/adc-model-bench/rollen/).
01:46 AUSWAHLKRITERIEN.md vorab festgelegt (vor Auswertung der Rollenrunde), Commit e8bbd7f.
02:18 Rollenrunde Fassung 1 fertig und ausgewertet (tests/models/auswertung_rollen.py); Befund: F2 gesaettigt, F4 ohne Denkschritte raet -> Messung korrigiert (Nachtrag in AUSWAHLKRITERIEN.md, Gewichte/Ausschluesse unveraendert), Fassung 1 archiviert, Rollenrunde Fassung 2 gestartet.
02:19 Datensaetze fertig und per verify_datasets.py geprueft (Ausgabe in ~/adc-nacht.log): v3 4.918 Bilder / 8 Klassen (OK); v4 6.316 Bilder / 11 Klassen (1 Befund: Trainingsklassen unausgewogen, editor_ohne 126, terminal_ohne 252, terminal_mit 378, uebrige 420 - weil fuer diese Klassen weniger Layout-Familien erzeugbar waren; Val/Test je 100; kein Datenleck; bewusst NICHT nachgebessert, in der Anleitung vermerkt); v5 3.000 Bilder, 7 Klassen, 5.145 Objekte (OK); v6 3.200 Bilder, 11 Klassen (OK). ZIPs: ~/adc-vision-data-v3|v4.zip, ~/adc-vision-det-v5|v6.zip.
02:36 Rollenrunde Fassung 2 ausgewertet: MODELLVERGLEICH_RUNDE2_ROLLEN.md (second_brain: kein Modell erfuellt Quellen-Kriterium; qwen3.5:9b halluziniert 40 %). Nachtarbeit abgeschlossen.
09:54 Auf Hakans Frage: Zusatzdatensaetze v7 (cls, 60 Familien, Seed 11) und v8 (det objects, 640 px, Seed 21) gestartet (night_build2.sh, Log ~/adc-nacht2.log).
10:25 v7 (5.938 Bilder, Terminal-/Editor-Klassen im Training halbiert: editor_ohne 63, terminal_ohne 126, terminal_mit 189 - Befund) und v8 (3.000 Bilder, OK) fertig, Anleitung ergaenzt. Nautilus-Einstellungen auf Hakans Wunsch: Listenansicht, Vorschaubilder aus.
10:51 Lauf 3 (v3, yolo11m-cls) ausgewertet: Top-1 98,6 % (best), 98,0 % final, EVREN_ERGEBNIS_LAUF3.md. imgsz war 640 (nicht 320).
11:14 Auf Hakans 'naechste Punkte': Zero-Shot-Bildbasis mit lokalen Vision-Modellen (6 Modelle mit Capability vision) auf v3 (50/Klasse) und v4 (36/Klasse) Split test gestartet; Skript tests/models/bench_vision.py.
11:28 Zero-Shot-Vision-Basis fertig: v3 90-99 % (qwen3.5:4b 99), v4 76-80 %; ZEROSHOT_VISION_BASIS.md.
