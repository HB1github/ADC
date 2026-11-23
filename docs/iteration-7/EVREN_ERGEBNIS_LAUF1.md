# Ergebnis EVREN-Lauf 1: YOLO11 Medium, Dokumenttyp-Klassifizierung (Pilot)

Stand 2026-11-22. Quelle: Trainingsprotokoll `training-01a20069-...log` (Hakan, liegt in `~/adc-vision-models/yolo11m-cls-adc-dokumenttyp-v1/`, nicht im Repo) und Gewichtsdatei `yolo11m-cls_best.pt` (20,9 MB, SHA-256 in `SHA256SUMS` dort).

## Fakten aus dem Protokoll
- **Aufbau:** 1 GPU, YOLO11 Medium (`yolo11m-cls`), **100 Epochen**, Batch 268, imgsz 224 (Standard); Datensatz 3.200 Bilder uebertragen in 5,2 s; **Split train 2.240 / valid 640 / test 320** (aus `run_manifest.json`) - wie erwartet.
- **Dauer:** 23:21:13 bis 23:25:02 (**3 min 49 s** gesamt, Training ca. 2,6 min), ca. 3.500 Bilder/s, VRAM 25,6 GB, Status `COMPLETED`.
- **Genauigkeit (Validierung, Top-1):** Epoche 1-9 unveraendert 13,75 % (Validierung lief erst ab Epoche 10, Wert nur uebernommen); **Epoche 10: 99,84 %; Epoche 100: 100 %**. Loss faellt von 2,19 auf 0,001.
- **Nicht im Protokoll:** Test-Genauigkeit (320 Bilder), Konfusionsmatrix, Precision/Recall je Klasse, Kosten in CR. [OFFEN, auf der Ergebnisseite oder im Lauf-Manifest suchen]
- **Auffaellig:** `val_loss` steht ab Epoche 10 konstant bei 1,2744 (bei 100 % Genauigkeit sehr hoch; vermutlich nur gelegentlich aktualisiert oder anders berechnet) - kein Grund zur Sorge, aber nicht aussagekraeftig.

## Bewertung (ehrlich)
**100 % auf Validierung beweisen hier nichts ueber echte Dokumente.** Der Datensatz kommt aus einem Generator mit wenigen Vorlagen je Klasse; train/val/test stammen aus derselben Vorlagenwelt (nur Zufall bei Schrift, Farbe, Drehung, Rauschen). Das Modell erkennt Vorlagen, nicht Dokumente. Ein Vergleich weiterer Modellgroessen/-familien auf diesem Datensatz waere sinnlos: alle erreichen die Obergrenze (Nano wahrscheinlich ebenfalls ~100 %).

## Folgerung / naechste Schritte (Vorschlag)
1. **Fehlende Metriken** (Test, Konfusionsmatrix) von der Ergebnisseite sichern.
2. **Schwierigeren Datensatz v2:** mehr Vorlagen je Klasse (verschiedene Layouts/Stile), Perspektive, Teilverdeckung, Zuschnitt, JPEG-Artefakte, unterschiedliche Aufloesungen, Hintergruende; getrennte **Vorlagen fuer Test** (nie im Training gesehen) = Out-of-Distribution-Test.
3. **Ehrliche Messung:** OOD-Test (andere Vorlagen) statt zufaelliger Split; erst dann Modellgroessen/Familien vergleichen (R1-R8 aus der Anleitung).
4. Fuer einen Betriebseinsatz zusaetzlich: echte (freigegebene, anonymisierte) Beispielbilder, Bild-Laufzeit (ADR), Kopplung an die Datenklassen-Durchsetzung (Hakans Wort).
