# EVREN Lauf 3: yolo11m-cls auf Datensatz v3 (8 Klassen, prozedurale Layout-Familien)

Quelle: `~/adc-vision-models/yolo11m-cls-adc-dokumenttyp-v3/` (Manifest `run_manifest_01a20285-…json`, Log, 4 Screenshots, `yolo11m-cls_best.pt`, SHA-256 `263fe8ba…c8c`, 20,9 MB; nicht lokal geladen).

## Einstellungen (aus dem Manifest, kontrolliert)
YOLO11m-cls, 1x H200, Task classify, Epoch 100, Patience 50, **imgsz 640** (Bilder sind 320 px, also hochskaliert; nicht 320 wie vermutet), Batch automatisch (effektiv 153), Optimizer auto, LR 0,01, **fliplr 0,5 an**, mosaic 1, erasing 0,4, Seed 0, Torch 2.3, ultralytics 8.3.0. Splits: train 3.318 / val 800 / **test 800 (Holdout, nicht ausgewertet)**; Summe 4.918 wie v3. Kosten 3,0 CR, 18 min, Peak VRAM 41,7 GB. Hinweis: `run_name` im Manifest = "ADV_vision_data_v3" (Formularname wurde nicht in v3 geaendert; Ordner ist trotzdem korrekt zugeordnet).

## Ergebnis (Validierung = 800 Bilder aus 5 im Training nie gesehenen Layout-Familien je Klasse)
- **Top-1 98,6 % (bester Epoch 74), letzter Epoch 98,0 %**; Top-5 100 %; Makro-F1 97,1-98,0 %. Lauf 2 (v2): 69 %.
- Schwaechste Klassen laut Screenshot: vertrag F1 96,6 %, besprechungsnotiz 97,4 %, kreditkarte 97,5 %.
- Konfusionsmatrix (aus dem Screenshot abgelesen, Zahlen nicht aus der Datei verifiziert): Fehler sind klein; groesster Posten praesentationsfolie -> ausweis 5 (nach oben, unkritisch). **Nach unten** ca. 3-4 von 800 (z. B. lohnabrechnung -> vertrag 2, kreditkarte -> praesentationsfolie 1) = rund 0,5 % statt 8,5 % in Lauf 2.

## Einordnung (ehrlich)
- Der Sprung 69 % -> 98 % belegt, dass die **Daten** (Layout-Vielfalt) der Hebel waren. Er belegt **nicht** Eignung fuer echte Dokumente: Training und Validierung stammen aus demselben Generator (gleiche Bausteine, neue Kombinationen/Optionen); eine reale Verteilung ist nicht gemessen.
- Der "beste Epoch" (74) wurde auf der Validierung gewaehlt -> leicht optimistisch; der Test-Holdout (800) wurde nie benutzt. Fuer eine saubere Zahl muesste der Test ausgewertet werden (EVREN wertet ihn nicht aus; lokales Laden der .pt ist laut Regel nicht erlaubt).
- Keine Gegenbeispiele (kein `terminal_ohne_zugangsdaten`): v3 sagt nichts ueber "Geheimnis vs. nur Terminal" - das prueft v4.
- Naechster Schritt (Montag): gleiche Einstellung auf v4 und v7 (11 Klassen), dann Vergleich auf den 8 gemeinsamen Klassen; imgsz einheitlich waehlen.
