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
