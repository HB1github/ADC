# EVREN Montag (2026-11-23): 8 GPUs sinnvoll nutzen - Anleitung (Fassung 2, Nacht 22.11.)

Stand 2026-11-22 (nach Lauf 1 und 2). Reservierung 12:00-14:00 (vermutlich tuerkische Zeit = 10:00-12:00 MEZ). Kosten unkritisch. Alle Daten **synthetisch**, Datensaetze **privat**, "Topluluk Katkisi" aus. Formular/Preise: `EVREN_TRAINING_ANLEITUNG.md`; bisherige Ergebnisse: `EVREN_ERGEBNIS_LAUF1.md`, `EVREN_ERGEBNIS_LAUF2.md`; Nachtprotokoll: `PROTOKOLL_NACHT.md`.

## 1. Was wir gelernt haben (und was sich aendert)
- **Lauf 1 (v1):** 100 % = Artefakt (Vorlagenwelt). **Lauf 2 (v2):** 69 % auf neuen Layouts, **8,5 % der Bilder ab Confidential zu niedrig eingestuft** -> Hebel sind **Daten** (Layout-Vielfalt), nicht Modellgroesse.
- **Einstellungen der Plattform (Manifest):** jede GPU = **H200 (140 GB)**; Standard-Augmentation hat **horizontales Spiegeln AN** (`fliplr 0,5`), imgsz bei Klassifizierung zuletzt 640; Test-Split geht weder in Training noch Validierung ein (wird **nicht** ausgewertet).
- **8 GPUs = 8 gleichzeitige Einzel-Jobs** (ein Lauf profitiert nicht von mehr GPUs; mehr GPUs je Lauf verschlechtern bei so kleinen Daten eher die Konvergenz). Ein Job kostet ca. 1-3 CR und dauert 4-17 min.

## 2. Datensaetze (liegen in `/home/hb/`, nicht im Repo; erzeugt in der Nacht, Zahlen siehe `PROTOKOLL_NACHT.md`)
| Name bei EVREN | Datei | Aufgabe | Inhalt / Frage |
|---|---|---|---|
| `ADC_vision_data_v3` | `adc-vision-data-v3.zip` | Goruntu Siniflandirma, Train: Siniflandirma | 8 Klassen (wie v2), **30 prozedurale Layout-Familien je Klasse im Training, 5 neue in Val, 5 neue in Test**; Val/Test nutzen Optionen, die im Training nie vorkommen. Frage: Lernt ein Modell Dokumenttypen statt Layouts? |
| `ADC_vision_data_v4` | `adc-vision-data-v4.zip` | wie v3 | v3 + **3 Gegenbeispiel-Klassen**: `terminal_ohne_zugangsdaten`, `editor_ohne_zugangsdaten` (gleiches Aussehen wie die Secret-Klasse, aber ohne Geheimnis oder nur Platzhalter wie `YOUR_KEY_HERE`), `plakat_oeffentlich`. Frage: Erkennt das Modell das **Geheimnis**, nicht nur "Terminal"? |
| `ADC_vision_det_v5` | `adc-vision-det-v5.zip` | Goruntu/Nesne Tespiti (object-detection), Train: Nesne Tespiti | **Sensible Bereiche** in Dokumentseiten: foto, kartennummer, iban, unterschrift, zugangsdaten, qr_code, stempel; **Taeuschungen ohne Label** (Platzhalter-Schluessel, Bestell-/Telefonnummern, Strichcodes, Kritzeln, maskierte IBAN, Aufkleber). Frage: Findet es die Bereiche und nur diese? |
| `ADC_vision_det_v6` | `adc-vision-det-v6.zip` | wie v5 | **1-3 Dokumente auf einem Tisch**, Rahmen je Dokument, Klasse = Dokumenttyp (11 Klassen). Frage: Findet es Dokumente und ihren Typ im Foto? |
Import wie bisher: Veri Seti anlegen (Gorsel, **privat**), **Ice Aktar -> ZIP**. v3/v4: Klassenordner (`train|val|test/<klasse>/`), Pruefen: Klassenzahl (8 bzw. 11) und Aufteilung (Zahlen im Nachtprotokoll). v5/v6: **YOLO-Format** (`images/`, `labels/`, `data.yaml`), Galerie: **Rahmen auf den Objekten** (Stichprobe!).
**Tatsaechliche Zahlen:** v3 4.918 Bilder (8 Klassen), v4 6.316 (11 Klassen), v5 3.000 (7 Klassen, 5.145 Objekte), v6 3.200 (11 Klassen). **Bekannter Befund v4:** Trainingsklassen leicht unausgewogen (`editor_ohne_zugangsdaten` 126, `terminal_ohne_zugangsdaten` 252, `terminal_mit_zugangsdaten` 378, uebrige 420; Val/Test je 100) - bei der Auswertung beruecksichtigen (Recall je Klasse statt nur Gesamt-Top-1).
Alle Datensaetze wurden vor dem Verpacken automatisch geprueft (`verify_datasets.py`: keine identischen Dateien ueber Splits, Label-Format/-Grenzen, Layout-Familien in Val/Test nie im Training).

**Zusatz (Runde 2):** `ADC_vision_data_v7` (`adc-vision-data-v7.zip`, 5.938 Bilder, 11 Klassen): wie v4, aber 60 statt 30 Layout-Familien im Training (Seed 11). **Befund:** Terminal-/Editor-Klassen haben im Training weniger Bilder als in v4 (`editor_ohne` 63, `terminal_ohne` 126, `terminal_mit` 189, uebrige 420) - der Vergleich v4 gegen v7 ist daher nicht rein "mehr Layouts"; Recall je Klasse beachten. `ADC_vision_det_v8` (`adc-vision-det-v8.zip`, 3.000 Bilder, 7 Klassen, 640 px, Seed 21): wie v5, groessere Aufloesung und anderer Seed. v8 geprueft OK. v5 und v8 duerfen nur untereinander verglichen werden.

## 3. Vorbereitung (vor dem Slot; je Import-Probe ca. 1 CR)
1. Alle vier ZIP-Dateien importieren und kontrollieren (siehe oben).
2. **Trockenlaeufe**, damit im Slot keine Zeit verloren geht: v4 mit YOLO11 **Nano** (Format ok? Laeuft?), v5 mit YOLO11 **Nano** (Objekterkennung; Rahmen werden gelesen?). Fehler -> Screenshot/Meldung an mich, ich passe das Format an.
3. Projekte/Experimente: `adc-dokumenttyp-vergleich` (Klassifizierung), `adc-sensible-bereiche` (Objekterkennung); in "Tarif Seç" nachsehen, ob ein Tarif **ohne Spiegeln** oder eine **kleinere Bildgroesse** (224/320) existiert; falls ja, fuer Klassifizierung verwenden und notieren.

## 4. Jobs (Runde 1: 8 gleichzeitig, je Tek GPU, Tarif Standart, Oncelikli aus, "Mevcut veri ile" an, alle Klassen)
| Nr | Name | Aufgabe | Familie / Groesse | Datensatz |
|---|---|---|---|---|
| C1 | `adc-cls-v4-yolo11m` | Siniflandirma | YOLO11 / Medium | v4 |
| C2 | `adc-cls-v4-yolo11s` | Siniflandirma | YOLO11 / Small | v4 |
| C3 | `adc-cls-v4-yolo26m` | Siniflandirma | YOLO26 / Medium | v4 |
| C4 | `adc-cls-v3-yolo11m` | Siniflandirma | YOLO11 / Medium | v3 (ohne Gegenbeispiele, Vergleich zu v4 und v2) |
| D1 | `adc-det-v5-yolo11s` | Nesne Tespiti | YOLO11 / Small | v5 |
| D2 | `adc-det-v5-yolo11m` | Nesne Tespiti | YOLO11 / Medium | v5 |
| D3 | `adc-det-v6-yolo11s` | Nesne Tespiti | YOLO11 / Small | v6 |
| D4 | `adc-det-v6-yolo11m` | Nesne Tespiti | YOLO11 / Medium | v6 |

**Runde 2 (wenn Zeit bleibt, ebenfalls parallel):** C5 `adc-cls-v4-yolov8m`, C6 `adc-cls-v4-yolo11l`, C7 `adc-cls-v4-yolo26s`, C8 `adc-cls-v4-yolo11m-s2` (zweiter Durchlauf, wenn der Startwert einstellbar ist, sonst Wiederholung zur Streuung); D5 `adc-det-v5-yolo26s`, D6 `adc-det-v5-rtdetr` (RT-DETR, kleinste Groesse), D7 `adc-det-v6-yolo26s`, D8 `adc-det-v6-rfdetr` (RF-DETR). Bei Objekterkennung die Groessenliste der Plattform nehmen. Wenn parallele Jobs nicht erlaubt sind: Reihenfolge C1, D1, C2, D3, ..., nacheinander (je 5-15 min).

## 5. Auswertung (je Lauf notieren/fotografieren; ich werte aus)
**Klassifizierung (v3/v4):** Top-1/Top-5 auf der Validierung (neue Layout-Familien), Konfusionsmatrix (Reiter "Sonuclar"), Precision/Recall je Klasse, Dauer, CR, Manifest (`run_manifest_*.json`) und Protokoll herunterladen. **Kritisch:** Einstufung **nach unten** (Datenklassen: Public < Internal < Confidential < Restricted < Secret) und bei v4 die Paare `terminal_mit` <-> `terminal_ohne`/`editor_ohne` (Secret-Recall = wie viele Geheimnis-Bilder werden erkannt; Fehlalarm = Gegenbeispiele als Secret). Ziel im Vergleich: deutlich ueber den 69 % von Lauf 2 und kein Anstieg der Einstufungen nach unten.
**Objekterkennung (v5/v6):** mAP50, mAP50-95, AP/Precision/Recall je Klasse, PR-Kurve, Beispielvorhersagen aus der Galerie, Dauer, CR. **Kritisch ist Recall** bei zugangsdaten, kartennummer, iban (uebersehen = Leck); **Fehlalarme** auf den Taeuschungen (Platzhalter-Schluessel, Bestellnummern) sind die Gegenprobe. Bei v6: Klassenverwechslungen zwischen Dokumenttypen, besonders nach unten.
Tabelle je Lauf: `Lauf | Val Top-1 / mAP50 | kritische Fehler (nach unten / Recall) | Dauer | CR`.

## 6. Nach dem Slot
Beste Gewichte je Aufgabe nach `~/adc-vision-models/<lauf>/` (nicht ins Repo; `.pt` ist ein Pickle, nicht lokal mit PyTorch laden; Hash notieren). Protokolle, Manifeste und Screenshots in denselben Ordner. Dann Auswertung, Bericht `EVREN_ERGEBNIS_*`, Empfehlung. Ein Einsatz in ADC braucht echte (freigegebene) Testbilder, eine Bild-Laufzeit (ADR, neue Abhaengigkeit) und die Kopplung an die Datenklassen-Durchsetzung (Hakans Wort). Bis dahin: Machbarkeitsstudie.

## 7. Zeitplan (2 h) und Regeln
0:00 Runde 1 starten - 0:20 sichten, Screenshots, Gewichte sichern - 0:25 Runde 2 starten - 0:50 sichten - 1:00 Wiederholungen/Korrekturen (z. B. bester Lauf mit zweiter Groesse) - Rest Puffer. Nur synthetische Daten, Datensaetze privat, keine Zugangsdaten in Chat/Repo/Screenshots.
