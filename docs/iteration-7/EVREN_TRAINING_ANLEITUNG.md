# EVREN-Training: Datensatz, Einstellungen und Laufplan (endgueltige Fassung)

Stand 2026-11-22 (Formular und Datensatz von Hakan per Screenshot bestaetigt). Reservierung 2026-11-23 12:00-14:00 (8 GPUs; Zeit vermutlich tuerkisch = 10:00-12:00 MEZ). Kosten sind fuer Hakan unkritisch (freie Credits). Die Oberflaeche ist tuerkisch, Begriffe in Klammern.

## 1. Ziel und Grenzen
**Pilot:** Bildklassifizierung "Dokumenttyp -> ADC-Datenklasse" (8 Klassen: ausweis, lohnabrechnung = Restricted; kreditkarte, rechnung, vertrag = Confidential; besprechungsnotiz = Internal; praesentationsfolie = Public; terminal_mit_zugangsdaten = Secret). Ausschliesslich **synthetische** Daten (erfundene Namen/Nummern), Datensatz **privat**. Das Modell lernt unsere Vorlagenwelt; es ist eine Machbarkeitsstudie und ersetzt nie die Text-Klassifizierung. Zur lokalen Nutzung braeuchte es eine Bild-Laufzeit (neue Abhaengigkeit, ADR und Hakans Wort).

## 2. Datensatz (erledigt)
- Bei EVREN: Veri Seti `ADC_vision_data`, Projekt `adc-dokumenttyp`, importiert per **Ice Aktar -> ZIP** (Klassenordner): **3.200 Bilder, 8 Klassen, 3.200 beschriftet, Training 2.240 / Validierung 640 / Test 320**, Gesundheit "Mukemmel" (A, 90).
- **Noch zu tun:** Aufgaben-Etikett des Datensatzes auf **Bildklassifizierung** stellen (steht noch auf "Metin siniflandirma"; Zahnrad -> Einstellungen).
- Lokal (nicht im Repo): `/home/hb/adc-vision-data/` und `.zip`; Generator `tools/vision_dataset/make_dataset.py`.

## 3. Formularwerte "Egitim Baslat" (gelten fuer alle Laeufe, nur Name/Familie/Groesse aendern sich)
| Feld | Wert |
|---|---|
| Calisma Adi | siehe Laufplan (4), z. B. `adc-cls-yolo11n-224` |
| Etiketler | `adc, synthetisch, dokumenttyp` |
| Proje | `adc-dokumenttyp` |
| Veri Seti | `ADC_vision_data` |
| Versiyon | Schalter **"Mevcut veri ile" an** (3.200 Elemente, automatische Version) |
| Deney (Experiment) | neu anlegen: `adc-dokumenttyp-vergleich` (alle Laeufe darin) |
| Sinif Secimi | **alle 8 Klassen** (Tumunu Sec) |
| **Gorev** | **Siniflandirma** (nicht Nesne Tespiti) |
| **Model Ailesi** | YOLO11, YOLO26, YOLOv8 (bei Klassifizierung die einzigen drei) |
| **Model Boyutu** | siehe Laufplan: Nano 2,6 M, Small 9,4 M, Medium 20,1 M (Large/XLarge nur falls Nano-Medium unterschiedlich) |
| Tarif | **Standart** |
| Batch Boyutu | **Otomatik** |
| Dogrulama Sikligi | **Otomatik** |
| (Anzeige) | Epoch 100, imgsz 224, Patience 50, Optimizer auto, Cache RAM, LR 0,01, Augmentasyon "Varsayilan (orta)" |
| **Hesaplama Gucu** | **Tek GPU (1 GPU)** |
| Oncelikli Egitim | aus |

**Warum 1 GPU:** Der Datensatz ist klein (2.240 Trainingsbilder); ein Nano-Lauf dauert etwa 8-10 min, Medium etwa 20 min. 8 GPUs beschleunigen einen einzelnen Lauf hier nicht; sie nuetzen nur, wenn **mehrere Laeufe gleichzeitig** je auf einer GPU laufen. Preise: Tek GPU 10 CR/h, Cift GPU 22, 4 GPU 48, Tam Node (8 GPU) 120.

**Plattform-Hinweise aus dem Formular (Screenshot 2026-11-22 00:19):** Kostenvoranschlag Medium/1 GPU **1,21 CR** (P95 ca. 2 CR), Dauer ca. 0,16 h; "Kapazitaet frei, startet sofort ohne Warteschlange" (die Reservierung ist fuer diese Laeufe nicht noetig); Abrechnung ueber das persoenliche Guthaben ("Kisisel", 797 CR); Server-Hinweis: "automatische Version wird erzeugt, Split-Kontrolle wird uebersprungen" -> auf der Ergebnisseite pruefen, dass 2.240/640/320 Bilder je Split verwendet wurden. Vor dem Start im Formular setzen: Name (z. B. `adc-cls-yolo11m-224`), Tags `adc, synthetisch, dokumenttyp`, Deney `adc-dokumenttyp-vergleich`, "Tumunu Sec" bei den Klassen.

## 4. Laufplan (Reihenfolge; jeder Lauf = eigener Job, Tek GPU)
Alle mit imgsz 224 (Standard), damit die Ergebnisse vergleichbar sind. Wenn die Plattform parallele Jobs erlaubt, starte Gruppe A und B gleichzeitig (bis zu 8 Jobs mit je 1 GPU der Reservierung).

| Nr | Name (EVREN) | Familie | Groesse | Ordner in `~/Projekte/adc-vision-models/` |
|---|---|---|---|---|
| **R1 (Testlauf, schon jetzt moeglich)** | `adc-cls-yolo11n-224` | YOLO11 | Nano | `yolo11n-cls-adc-dokumenttyp-224-v1` |
| R2 | `adc-cls-yolo11s-224` | YOLO11 | Small | `yolo11s-cls-adc-dokumenttyp-224-v1` |
| R3 | `adc-cls-yolo11m-224` | YOLO11 | Medium | `yolo11m-cls-adc-dokumenttyp-224-v1` |
| R4 | `adc-cls-yolo26n-224` | YOLO26 | Nano | `yolo26n-cls-adc-dokumenttyp-224-v1` |
| R5 | `adc-cls-yolo26s-224` | YOLO26 | Small | `yolo26s-cls-adc-dokumenttyp-224-v1` |
| R6 | `adc-cls-yolo26m-224` | YOLO26 | Medium | `yolo26m-cls-adc-dokumenttyp-224-v1` |
| R7 | `adc-cls-yolov8n-224` | YOLOv8 | Nano | `yolov8n-cls-adc-dokumenttyp-224-v1` |
| R8 | `adc-cls-yolov8s-224` | YOLOv8 | Small | `yolov8s-cls-adc-dokumenttyp-224-v1` |

**Ordnerschema:** `<familie><groesse>-cls-adc-dokumenttyp-<imgsz>-v<N>`; vN zaehlt pro Modell/Groesse hoch, wenn sich Datensatz oder Einstellungen aendern (vorhandene `yolo11m-cls-adc-dokumenttyp-v1..v4` bleiben unveraendert). Inhalt je Ordner: `*_best.pt`, Manifest, Log, Screenshots. 320er-Runde: `...-320-v1`.

Danach (zweite Runde, nur fuer die zwei besten): gleicher Lauf mit **imgsz 320** (unsere Bilder sind 320x320), falls das Formular imgsz nicht anbietet, entfaellt das. Large/XLarge nur, wenn Medium deutlich besser als Small ist.

**Augmentation:** Standard ("Varsayilan (orta)") fuer alle Laeufe der ersten Runde (Vergleichbarkeit). Enthaelt sie horizontales Spiegeln (fuer Dokumente unerwuenscht), bitte die Tarif-/Augmentationsoptionen fotografieren: gibt es eine Stufe ohne Spiegeln, wird R1 damit wiederholt und verglichen.

## 5. Ablauf
1. Datensatz-Etikett korrigieren (2), Experiment anlegen.
2. **R1 starten** (Test). Auf der Detailseite des Jobs: Konsolenausgabe, Verlauf, Endergebnis ansehen. Pruefen: Lauf endet ohne Fehler, Genauigkeit plausibel (> 90 % erwartet, weil Vorlagen).
3. Reservierung: bitte pruefen, ob sie sich stornieren/aendern laesst (288 CR fuer 8 GPUs x 2 h; fuer diesen Plan reichen 2 GPUs). Ist sie nicht erstattbar, im Slot R2-R8 moeglichst parallel starten.
4. Nach jedem Lauf Werte notieren (6).

## 6. Auswertung (bitte je Lauf notieren oder fotografieren)
Genauigkeit **Top-1 auf Validierung und Test**, **Konfusionsmatrix**, Dauer, verbrauchte CR, Epochen bis zum Besten (Early-Stopping).
- **Kritisch** sind Verwechslungen zwischen Klassen mit **unterschiedlicher** Datenklasse, besonders eine Einstufung **nach unten** (z. B. ausweis -> besprechungsnotiz, terminal_mit_zugangsdaten -> praesentationsfolie). Verwechslungen innerhalb **derselben** Datenklasse (rechnung <-> vertrag <-> kreditkarte, alle Confidential; ausweis <-> lohnabrechnung, beide Restricted) sind unkritisch.
- Sicherheitsziel wie bei der Textklassifizierung: nie niedriger einstufen als noetig.

| Lauf | Val Top-1 | Test Top-1 | kritische Verwechslungen | Dauer | CR |
|---|---|---|---|---|---|
| R1 | | | | | | `yolo11n-cls-adc-dokumenttyp-224-v1` |

## 7. Danach
Beste Gewichte (`best.pt`/ONNX, falls angeboten) herunterladen nach `~/Projekte/adc-vision-models/<Ordner>/` (nicht ins Repo). Das Ergebnis dient als **Machbarkeitsnachweis**; fuer einen Betriebseinsatz bräuchte es echte (anonymisierte, freigegebene) Testbilder, eine Bild-Laufzeit (ADR) und die Kopplung an die Datenklassen-Durchsetzung. Entscheidung dazu: Hakan.

## 8. Nicht vergessen
Nur synthetische Daten, Datensatz privat, "Topluluk Katkisi" aus, keine Zugangsdaten in Chat/Repo/Screenshots. Reservierungszeit pruefen (tuerkische Zeit).
