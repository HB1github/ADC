# EVREN-Training: Datensatz hochladen und Einstellungen (Anleitung fuer Hakan)

Stand 2026-11-21. Reservierung: 2026-11-23 12:00-14:00 (8 GPUs, wahrscheinlich tuerkische Zeit = 10:00-12:00 MEZ). Die Oberflaeche ist tuerkisch; Begriffe stehen in Klammern. **Wichtig:** Ich kenne nur das Formular "Egitim Baslat" aus deinem Screenshot (Felder: Calisma Adi, Etiketler, Proje, Veri Seti, Versiyon, Deney, Gorev, Model Ailesi, Model Boyutu, Egitim Ayarlari/Tarif). Die Seiten "Projeler" und "Veri Setleri" (Upload) kenne ich nicht; Abschnitte dazu sind [ANNAHME]. Schick mir bitte Screenshots davon (ohne Zugangsdaten), dann ergaenze ich genau.

## 1. Was trainiert wird (Pilot)
**Bildklassifizierung (Siniflandirma) "Dokumenttyp -> Datenklasse"**: Ein Bildmodell erkennt, welche Art Dokument ein Bild zeigt. 8 Klassen und die zugeordnete ADC-Datenklasse (ADR-0025):

| Klasse | Datenklasse | | Klasse | Datenklasse |
|---|---|---|---|---|
| ausweis | Restricted | | besprechungsnotiz | Internal |
| lohnabrechnung | Restricted | | praesentationsfolie | Public |
| kreditkarte | Confidential | | terminal_mit_zugangsdaten | Secret |
| rechnung | Confidential | | vertrag | Confidential |

Der Datensatz ist **vollstaendig synthetisch** (erfundene Namen/Nummern, aus HTML-Vorlagen gerendert), keine echten Daten. Er ist ein Pilot: Das Modell lernt unsere Vorlagenwelt; auf echten Scans waere es noch nicht verlaesslich und ersetzt nie die Text-Klassifizierung.

## 2. Datensatz vorbereiten (hast du schon, ich habe ihn erzeugt)
- Ordner: `/home/hb/adc-vision-data/` und `/home/hb/adc-vision-data.zip` (3.200 Bilder, 320x320 px, PNG). **Liegt nicht im Repo.**
- Aufbau (Ordner je Klasse, wie bei Ultralytics-Klassifizierung): `train/<klasse>/*.png` (70 %), `val/<klasse>/*.png` (20 %), `test/<klasse>/*.png` (10 %); dazu `manifest.csv` (Datei, Klasse, Datenklasse, Split, Seed) und `DATASET_CARD.md` (Herkunft, Lizenz, Grenzen).
- Neu erzeugen mit anderer Menge/Seed: `python3 tools/vision_dataset/make_dataset.py --out ~/adc-vision-data --per-class 400 --size 320 --seed 1 --zip`.
- Vor dem Hochladen: Stichprobe ansehen (3-5 Bilder je Klasse). Du darfst kein Bild hochladen, das echte Daten zeigt; hier ist nichts echt.

## 3. Hochladen [ERLEDIGT 2026-11-22, Screenshots Hakan]
1. **Veri Setleri -> Yeni Veri Seti**: Veri Tipi **Gorsel**, Name `ADC_vision_data`, Sahiplik **Bireysel (ben)**; Sichtbarkeit **Ozel** (privat, nicht "Herkese Acik"), **Topluluk Katkisi aus**; Lizenz optional, Tags/Sprache/Aufgabe nach Wunsch. **Aufgabe bitte "Bildklassifizierung"** (nicht "Metin siniflandirma").
2. **"Yukle" (Upload) nimmt kein ZIP an. Der Weg ist "Ice Aktar" (Import) -> "ZIP'ten Ice Aktar"**: unterstuetzt YOLO (Kasten/Polygon/OBB), COCO JSON, Pascal VOC XML und **Klassenordner**. Importiert wurde `adc-vision-data.zip` (Struktur `train|val|test/<klasse>/`).
3. Ergebnis (geprueft): **3.200 Elemente, 3.200 beschriftet, 8 Klassen, 155,6 MB**; **Aufteilung Training 2.240 (70 %) / Validierung 640 (20 %) / Test 320 (10 %)** aus den Ordnern uebernommen; Datensatz-Gesundheit "Mukemmel" (A, 90). Die Ersatz-ZIP `adc-vision-data-klassenordner.zip` (nur Klassenordner) wird nicht gebraucht.
4. Naechster Schritt: Reiter **Versiyonlar** -> Version `v1` erzeugen, **Plattform-Augmentation aus**.

## 3b. Formularstand und Kosten (Screenshots 2026-11-22 00:07-00:11, Hakan)
- **Bei Aufgabe Siniflandirma** gibt es nur die Familien **YOLO26, YOLO11, YOLOv8** (Objekterkennung: alle acht). Groessen: Nano 2,6 M (530 Bilder/s), Small 9,4 M (340), Medium 20,1 M (195), Large 25,3 M (120), XLarge 56,9 M (70).
- **Standardwerte** (Tarif "Standart"): Epoch 100, Batch automatisch, imgsz 224, Patience 50, Validierung automatisch, Optimizer auto, Cache RAM, Augmentation "Varsayilan (orta)", LR 0,01.
- **Hesaplama Gucu (Abrechnung CR pro Stunde):** Tek GPU 10, Cift GPU 22, 4 GPU 48, 6 GPU 78, Tam Node (8 GPU) 120, 16 GPU 288. "Oncelikli Egitim" = 1,5-facher Preis, Vorrang in der Warteschlange.
- **Rechnung:** 2.240 Trainingsbilder; Nano ca. 8-10 min, Medium ca. 20 min, XLarge ca. 1 h bei 100 Epochen -> auf **einer GPU ca. 1,5-10 CR je Lauf**, alle Laeufe zusammen < 50 CR. Die Reservierung (8 GPUs x 2 h = 288 CR, entspricht 120 CR/h x 2 h x 1,2) ist fuer diesen Datensatz **ueberdimensioniert**; 8 GPUs beschleunigen einen einzelnen Lauf bei 3.200 Bildern nicht. Empfehlung: **Tek GPU** je Lauf; Reservierung stornieren/aendern, oder (falls nicht erstattbar) mehrere Laeufe parallel mit je 1 GPU.
- **Fruehstart moeglich:** Ein Nano-Lauf auf 1 GPU kostet ca. 1,5 CR, ein Testlauf vor dem Slot ist unkritisch.
- **Offen:** Augmentation "Varsayilan (orta)" enthaelt vermutlich horizontales Spiegeln (fuer Dokumente unerwuenscht); Tarif-/Augmentationsoptionen noch nicht gesehen.

## 4. Training starten (Egitim -> Yeni Egitim)
Felder des Formulars und empfohlene Werte:

| Feld | Wert | Warum |
|---|---|---|
| Calisma Adi | `adc-cls-yolo11n-v1` (Modell, Version) | Spaeter wiederfinden |
| Etiketler | `adc, synthetisch, dokumenttyp` | Ordnung |
| Proje / Veri Seti / Versiyon | dein Projekt, der Datensatz, `v1` | |
| Deney (Experiment) | neues Experiment `adc-dokumenttyp` | Laeufe vergleichbar gruppieren |
| **Gorev (Aufgabe)** | **Siniflandirma** (Klassifizierung) | nicht Nesne Tespiti |
| **Model Ailesi** | **YOLO11** (Klassifizierungsvariante) | kleines, schnelles, bewaehrtes Modell; YOLO26 als zweiter Lauf zum Vergleich |
| **Model Boyutu** | Lauf 1: **n** (nano), Lauf 2: **s** (small), Lauf 3: **m** | Bei 3.200 Bildern reichen kleine Modelle; groessere zeigen, ob Kapazitaet fehlt |
| Egitim Ayarlari / Tarif | zuerst **Standart**; **Hesaplama Gucu: Tek GPU (1 GPU)**; Oncelikli Egitim aus | Kosten, siehe 3b |

**Wenn das Formular Hyperparameter zeigt (sonst Standard lassen):**
- **imgsz (Bildgroesse): 224** (Lauf 1) und **320** (Lauf 2); unsere Bilder sind 320x320.
- **epochs: 60**, **patience (frueher Abbruch): 15**, **batch: 64-128** (8 GPUs, pro Lauf ausreichend), Vortrainierte Gewichte (**pretrained**) **an**.
- **Augmentation:** **horizontales Spiegeln (fliplr) AUS = 0**, **vertikales Spiegeln AUS = 0** (gespiegelte Schrift/Karten gibt es in echt nicht; sonst lernt das Modell Unsinn). Erlaubt: leichte Drehung (degrees <= 5), Helligkeit/Kontrast (hsv_*) Standard, Skalierung (scale) <= 0.2, Mosaik/MixUp aus (bei Klassifizierung ohne Nutzen).
- **seed: 1**, deterministisch an, **best** und **last** Gewichte speichern.
- Optimierer/Lernrate: Standard (auto).

## 5. Zeitplan fuer den 2-Stunden-Slot
Training ist bei diesem Datensatz sehr schnell (vermutlich Minuten je Lauf); der Slot reicht fuer mehrere Laeufe. Reihenfolge (jeweils nach Abschluss die Genauigkeit pruefen, dann weiter):
1. YOLO11 **n**, imgsz 224 (Baseline).
2. YOLO11 **s**, imgsz 320.
3. YOLO26 **n/s** zum Vergleich der Familie.
4. Nur wenn Zeit bleibt: YOLO11 **m**.
Alle Laeufe im selben **Deney (Experiment)**, damit der Vergleich auf einer Seite steht. Konsolenausgabe und Fortschritt siehst du auf der Detailseite des Trainingsjobs.

## 6. Auswertung (bitte notieren und mir geben)
Je Lauf: **Top-1-Genauigkeit auf val** und **auf test** (falls die Plattform test getrennt berichtet), die **Konfusionsmatrix** (welche Klassen werden verwechselt), Trainingsdauer, Credits. Gewuenscht: Verwechslungen zwischen Klassen mit **unterschiedlicher Datenklasse** (z. B. ausweis <-> besprechungsnotiz) sind kritisch; Verwechslungen innerhalb gleicher Datenklasse (rechnung <-> vertrag, beide Confidential) sind unkritisch. Sicherheitsziel: nie niedriger einstufen (wie bei der Textklassifizierung).
Gewichte (`best.pt` / ONNX, falls angeboten) herunterladen und in `~/adc-vision-models/` ablegen (nicht ins Repo). **Hinweis:** Zur lokalen Nutzung braeuchten wir eine Bild-Laufzeit (z. B. `onnxruntime` oder `ultralytics`), die auf dem Host/der VM nicht installiert ist; das ist eine neue Abhaengigkeit und braucht einen ADR und dein Wort. Bis dahin ist das ein reiner Pilot.

## 7. Nicht vergessen
- Nur synthetische Daten hochladen; Datensatz privat lassen.
- Zugangsdaten/API-Schluessel nie in Chat oder Repo.
- Reservierung hat feste Zeiten; Laeufe vorher als Vorlage vorbereiten (Namen/Einstellungen in einer Notiz), damit im Slot keine Zeit verloren geht.
- Credits: geschaetzt 288 CR fuer den Slot; Trainingslaeufe verbrauchen innerhalb davon.
