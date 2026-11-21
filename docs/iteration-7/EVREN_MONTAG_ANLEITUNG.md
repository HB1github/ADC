# EVREN Montag (2026-11-23): 8 GPUs sinnvoll nutzen - Anleitung

Stand 2026-11-22. Reservierung 12:00-14:00 (vermutlich tuerkische Zeit = 10:00-12:00 MEZ). Kosten sind fuer Hakan unkritisch. Alle Daten **synthetisch**, Datensaetze **privat**. Grundregeln und Formular: `EVREN_TRAINING_ANLEITUNG.md`; Lauf 1: `EVREN_ERGEBNIS_LAUF1.md`.

## 1. Idee: 8 gleichzeitige Einzel-Jobs
Bei unseren kleinen Datensaetzen beschleunigen mehr GPUs einen einzelnen Lauf nicht (Nano-Medium dauern 4-20 min). Die 8 GPUs nutzen wir als **bis zu 8 Jobs gleichzeitig, je Tek GPU (1 GPU)**. Ob die Plattform parallele Jobs erlaubt, zeigt der zweite Start; sonst nacheinander (die Laufzeiten sind kurz).

## 2. Zwei Aufgaben, zwei Datensaetze
| | Datensatz | Aufgabe im Formular | Frage |
|---|---|---|---|
| **A Klassifizierung** | `ADC_vision_data_v2` (`/home/hb/adc-vision-data-v2.zip`, 4.800 Bilder: 3.200/800/800, 8 Klassen, **Val/Test = nie gesehene Layouts**) | Siniflandirma | Wie gut erkennt ein Modell den Dokumenttyp auf **neuen Layouts**? (v1 hatte 100 %, zu leicht) |
| **B Objekterkennung** | `ADC_vision_det_v1` (`/home/hb/adc-vision-det-v1.zip`, 2.800 Bilder: 2.000/400/400, **7 Objektklassen**: foto, kartennummer, iban, unterschrift, zugangsdaten, qr_code, stempel; Val/Test = neue Layouts) | Nesne Tespiti | Findet das Modell sensible Bereiche und wo (Rahmen)? Grundlage zum spaeteren Schwaerzen |

Neu erzeugen/aendern: `bash tools/vision_dataset/build_all.sh ~/` (Generatoren `make_dataset_v2.py`, `make_detection_dataset.py`).

## 3. Vorbereitung (SONNTAG/vor dem Slot, kostet je ca. 1 CR)
1. **Datensatz A importieren:** Veri Seti `ADC_vision_data_v2`, Tip **Gorsel**, Aufgabe **Goruntu Siniflandirma (`image-classification`)**, **Ozel** (privat), Topluluk Katkisi aus -> Ice Aktar -> ZIP. Pruefen: **4.800 Elemente, 8 Klassen, 3.200/800/800**.
2. **Datensatz B importieren:** Veri Seti `ADC_vision_det_v1`, Tip **Gorsel**, Aufgabe **Nesne Tespiti (`object-detection`)**, privat -> Ice Aktar -> ZIP (**YOLO-Format**: `images/` + `labels/` + `data.yaml`). Pruefen: **2.800 Bilder, 7 Klassen** (`foto, kartennummer, iban, unterschrift, zugangsdaten, qr_code, stempel`), Aufteilung **2.000/400/400**. Die Plattform soll Rahmen in der Galerie zeigen (Stichprobe ansehen: sitzen die Rahmen auf den Objekten?). ca. 12 % der Bilder haben bewusst keine Objekte (Negative).
3. **Trockenlauf B** (Format-Test): Projekt `adc-sensible-bereiche`, YOLO11 **Nano**, Tek GPU, Name `adc-det-yolo11n-test` - sollte in wenigen Minuten laufen. Schlaegt der Import/Lauf fehl: Fehlermeldung/Screenshot an mich, ich passe das Format an (so geht im Slot keine Zeit verloren).
4. **Experimente anlegen:** `adc-dokumenttyp-vergleich` (A) und `adc-sensible-bereiche` (B).

## 4. Jobs im Slot (Runde 1: 8 Jobs gleichzeitig, jeweils Tek GPU, Tarif Standart, Oncelikli aus)
| Nr | Name | Aufgabe | Familie / Groesse | Datensatz |
|---|---|---|---|---|
| C1 | `adc-cls-yolo11s-v2` | Siniflandirma | YOLO11 / Small | A |
| C2 | `adc-cls-yolo11m-v2` | Siniflandirma | YOLO11 / Medium (Vergleich zu Lauf 1) | A |
| C3 | `adc-cls-yolo26m-v2` | Siniflandirma | YOLO26 / Medium | A |
| C4 | `adc-cls-yolov8m-v2` | Siniflandirma | YOLOv8 / Medium | A |
| D1 | `adc-det-yolo11n-v1` | Nesne Tespiti | YOLO11 / Nano | B |
| D2 | `adc-det-yolo11s-v1` | Nesne Tespiti | YOLO11 / Small | B |
| D3 | `adc-det-yolo11m-v1` | Nesne Tespiti | YOLO11 / Medium | B |
| D4 | `adc-det-yolo26s-v1` | Nesne Tespiti | YOLO26 / Small | B |

**Runde 2 (wenn Zeit bleibt, ebenfalls parallel):** C5 `adc-cls-yolo11l-v2` (YOLO11 Large), C6 `adc-cls-yolo26s-v2`, C7 `adc-cls-yolo11m-v2-s2` (zweiter Durchlauf zur Streuung, falls Startwert einstellbar), C8 `adc-cls-yolov8s-v2`; D5 `adc-det-rtdetr-v1` (RT-DETR, kleinste Groesse), D6 `adc-det-rfdetr-v1` (RF-DETR), D7 `adc-det-yolov10s-v1` (YOLOv10 Small), D8 `adc-det-dfine-v1` (D-FINE). Reihenfolge und Zahl nach Verfuegbarkeit; bei Objekterkennung ggf. die Groessenliste der Plattform nehmen.

Formularwerte wie in `EVREN_TRAINING_ANLEITUNG.md` Abschnitt 3 (Mevcut veri ile an, alle Klassen waehlen, Batch/Dogrulama Otomatik). Bei Objekterkennung zeigt das Formular andere Standardwerte (z. B. imgsz 640): **Standard lassen** und die Werte notieren.

## 5. Auswertung (je Lauf notieren/fotografieren, ich werte aus)
**A Klassifizierung:** Top-1 auf **Validierung (neue Layouts)**, Konfusionsmatrix, Precision/Recall je Klasse, Dauer, CR; falls getrennt angezeigt: **Test**. **Kritisch:** Einstufung nach unten bei Klassen mit hoeherer Datenklasse (terminal_mit_zugangsdaten = Secret, ausweis/lohnabrechnung = Restricted, kreditkarte/rechnung/vertrag = Confidential). Entscheidung: bestes Modell nach Val-Top-1, bei Gleichstand das mit weniger kritischen Verwechslungen und kleinerer Groesse.
**B Objekterkennung:** **mAP50**, **mAP50-95**, **AP/Precision/Recall je Klasse**, PR-Kurve, Beispielbilder der Vorhersagen (Galerie), Dauer, CR. **Kritisch ist Recall** bei `zugangsdaten`, `kartennummer`, `iban`: ein uebersehenes Objekt ist ein Leck (Anspruch: Recall >= 0,9 bei sinnvoller Schwelle; Precision nachrangig, weil zu viel Schwaerzen unkritisch ist). Entscheidung: bestes mAP50 bei hohem Recall der drei kritischen Klassen; Geschwindigkeit/Groesse beachten.
Tabelle (bitte ausfuellen oder Screenshot): `Lauf | Val Top-1 / mAP50 | kritische Verwechslungen / Recall kritische Klassen | Dauer | CR`.

## 6. Nach dem Slot
Beste Gewichte je Aufgabe herunterladen nach `~/adc-vision-models/<lauf>/` (nicht ins Repo; `.pt` ist ein Pickle, nicht lokal mit PyTorch laden; Hash notieren, siehe `EVREN_TRAINING_ANLEITUNG.md`). Protokolle und Screenshots in denselben Ordner. Danach Auswertung, Bericht `EVREN_ERGEBNIS_*`, Empfehlung. Ein Einsatz in ADC braucht echte (freigegebene) Testbilder, eine Bild-Laufzeit (ADR, neue Abhaengigkeit) und die Kopplung an die Datenklassen-Durchsetzung (Hakans Wort).

## 7. Zeitplan (2 h)
0:00 Runde 1 starten (8 Jobs) - 0:30 Ergebnisse sichten, Screenshots - 0:35 Runde 2 starten - 1:10 sichten - 1:15 Gewichte herunterladen, Protokolle sichern - Rest: Wiederholung/Korrektur (z. B. Lauf mit anderer Groesse). Alles ausserhalb des Slots laeuft auch, die Credits reichen (Lauf je ca. 1-3 CR).
