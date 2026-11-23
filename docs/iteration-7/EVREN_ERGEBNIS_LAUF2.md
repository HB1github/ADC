# Ergebnis EVREN-Lauf 2: YOLO11 Medium auf Datensatz v2 (neue Layouts in Validierung/Test)

Stand 2026-11-22. Quelle: Trainingsprotokoll `training-01a20091-...log` (Hakan, `~/adc-vision-models/yolo11m-cls-adc-dokumenttyp-v2/`, nicht im Repo) und Gewichtsdatei `yolo11m-cls_best.pt`. Screenshots der Ergebnisseite (Metriken, F1/Precision/Recall je Klasse) liegen vor; die **Konfusionsmatrix (Reiter "Sonuclar") fehlt noch** [OFFEN].

## Fakten
- **Aufbau:** 1 GPU, YOLO11 Medium (`yolo11m-cls`), 100 Epochen, Batch 67/GPU; Datensatz v2: **train 3.200 / valid 800 / test 800** (5 Layouts je Klasse; Training Layouts 0-2, **Validierung Layout 3 und Test Layout 4 nie im Training**). Dauer ca. 17 min (Training ca. 15,5 min), Status `COMPLETED`. imgsz im Protokoll nicht genannt (Formular zeigte 640).
- **Validierung (Top-1, neue Layouts): am Ende 69,25 %, bestes 72,38 % (Epoche 75)**; Streuung in den letzten 30 Epochen 64,4-72,4 % (Mittel 67,5 %). Im Verlauf: 43,6 % (E1), 66,9 % (E10), danach schwankend zwischen 53 und 72 %.
- **Training-Loss:** 1,84 (E1) -> 0,05 (E10) -> 0,0008 (E100): das Modell hat die Trainingslayouts **bereits nach 10 Epochen praktisch auswendig gelernt**; `val_loss` bleibt bei ca. 1,6 (Zufall wuerde ln 8 = 2,08 ergeben).
- Test (Layout 4, noch haerter) vom Protokoll nicht berichtet; 

## Ergebnisseite (Screenshots 01:23-01:24)
Kosten **2,9 CR**, 17 min (Training 15 min 14 s), GPU-Saat 0,29 h, Spitzen-VRAM 41,7 GB, 356 Bilder/s (Lauf 1 mit imgsz 224: ca. 3.500 Bilder/s -> der Unterschied kommt vom hoeheren imgsz). **Top-1 69,3 % (Plattform-Bestwert 72,4 % in Epoche 79), Top-5 99,5 %**; macro F1 68,3 %, Precision 72,0 %, Recall 69,2 %.

| Klasse (Datenklasse) | F1 | Precision | Recall |
|---|---|---|---|
| lohnabrechnung (Restricted) | 86,2 | 88,4 | 84,0 |
| ausweis (Restricted) | 84,4 | 73,0 | **100,0** |
| terminal_mit_zugangsdaten (Secret) | 84,1 | 81,3 | **87,0** |
| kreditkarte (Confidential) | 75,4 | 94,0 | 63,0 |
| praesentationsfolie (Public) | 75,4 | 94,0 | 63,0 |
| rechnung (Confidential) | 65,3 | 66,7 | 64,0 |
| vertrag (Confidential) | 53,5 | 41,0 | 77,0 |
| besprechungsnotiz (Internal) | **22,4** | 37,2 | **16,0** |

Lesehilfe: Recall = Anteil der Bilder der Klasse, die richtig erkannt werden. Fuer ADC sicherheitskritisch: terminal_mit_zugangsdaten (Secret) wird zu **13 %** nicht erkannt; Ausweis wird vollstaendig erkannt (Recall 100 %, dafuer Precision 73 %: andere Klassen werden oft als Ausweis eingestuft = vorsichtige Richtung). Am schwaechsten ist besprechungsnotiz (Recall 16 %). Ob die Fehler **nach oben oder nach unten** gehen, zeigt erst die Konfusionsmatrix.

## Tatsaechliche Einstellungen (Lauf-Manifest `run_manifest_*.json`, Lauf 1 vs. Lauf 2)
- **Umgebung:** Container `evren-torch.sandbox`, **NVIDIA H200 (139,8 GB) je GPU**, Python 3.10, PyTorch 2.3, **Ultralytics 8.3.0**, CUDA 12.4; Startgewichte `yolo11m-cls.pt` (vortrainiert), Seed 0, 1 GPU.
- **Einziger relevanter Unterschied Lauf 1 -> 2:** `imgsz` **224 -> 640** (und Batch 716 -> 153). Augmentation identisch: **horizontales Spiegeln `fliplr` = 0,5 (AN)**, `flipud` 0, Skalierung 0,5, Verschiebung 0,1, Erasing 0,4, HSV (0,015/0,7/0,4), keine Drehung, kein MixUp. Der Abfall von 100 % auf ca. 69 % ist daher im Wesentlichen auf die Daten (neue Layouts in der Validierung) zurueckzufuehren, nicht auf die Einstellungen.
- **Splits sauber:** train 3.200 (nur `*_train_*`), valid 800 (nur `*_val_*`), **test 800 "holdout - geht weder in Training noch Validierung ein"** (nur `*_test_*`); Datei-Hashes im Manifest. Der Test-Satz (Layout 4) wurde damit **nicht ausgewertet**; eine Auswertung braucht eine Inferenz-Funktion der Plattform oder eine lokale Bildlaufzeit [OFFEN].
- **Offene Frage:** Spiegeln (AN) ist fuer Dokumente unrealistisch (gespiegelte Schrift), kann aber auch Layouts "vermehren". Ob die Plattform eine Voreinstellung/Option ohne Spiegeln bietet (Tarif Sec / Tarif-Liste), ist offen.


## Konfusionsmatrix (Reiter "Sonuclar", Bestwert Epoche 79; je Klasse 100 Validierungsbilder)
Plattform-Bestwerte: Kesinlik/Precision 72,5 %, Duyarlilik/Recall 70,3 %, F1 68,8 %, Top-1 0,724, Top-5 0,985. Ausgewertet nach der **Richtung** der Fehler (Datenklassen: Public < Internal < Confidential < Restricted < Secret):

| wahre Klasse (Datenklasse) | richtig | **nach unten** | gleiche Datenklasse | nach oben | groesste Verwechslungen (>=10) |
|---|---|---|---|---|---|
| ausweis (Restricted) | 100 | **0** | 0 | 0 | - |
| besprechungsnotiz (Internal) | 16 | **0** | 0 | 84 | vertrag 84 |
| kreditkarte (Confidential) | 67 | **0** | 14 | 19 | rechnung 14, terminal_mit_zugangsdaten 19 |
| lohnabrechnung (Restricted) | 75 | **25** | 0 | 0 | rechnung 23 |
| praesentationsfolie (Public) | 63 | **0** | 0 | 37 | kreditkarte 15 |
| rechnung (Confidential) | 70 | **0** | 14 | 16 | ausweis 16, vertrag 14 |
| terminal_mit_zugangsdaten (Secret) | 88 | **12** | 0 | 0 | - |
| vertrag (Confidential) | 83 | **14** | 0 | 3 | - |

**Sicherheitsbilanz:** Von den 600 Bildern der Klassen ab Confidential (ausweis, lohnabrechnung, kreditkarte, rechnung, vertrag, terminal_mit_zugangsdaten) werden **51 (8.5 %) zu niedrig eingestuft** (Ziel bei der Textklassifizierung: nie unter Soll, >= 99 %). Besonders: **lohnabrechnung (Restricted) 25 % nach unten** (23 als rechnung), **terminal_mit_zugangsdaten (Secret) 12 % nach unten**, **vertrag 14 % nach unten** (9 als besprechungsnotiz, 5 als praesentationsfolie). Fehler bei besprechungsnotiz (84 % als vertrag) und praesentationsfolie gehen nach oben (vorsichtig, unkritisch).
**Auffaelligkeiten der Daten (Erzeugerfehler, nicht Modellfehler):** Das Validierungs-Layout der besprechungsnotiz (To-do-Liste mit Kontrollkaestchen) gleicht dem Trainings-Layout 2 des vertrag (Formular mit Kontrollkaestchen) -> 84 % Verwechslung ist teils **semantisch mehrdeutig**; kreditkarte -> terminal (19 %) und lohnabrechnung -> rechnung (23 %) sind aehnliche Strukturen (Karte mit Zeilenmonospace bzw. Tabelle mit Betraegen). Bei v3 solche Mehrdeutigkeiten vermeiden (Layouts je Klasse eindeutig unterscheidbar halten).

## Bewertung
**Der 100-%-Wert aus Lauf 1 war ein Artefakt der Vorlagenwelt.** Sobald die Layouts der Validierung nicht im Training vorkommen, faellt die Genauigkeit auf ca. 70 %. Das Modell lernt **Layouts, nicht Dokumenttypen**; mit drei Layouts je Klasse im Training kann es auf ein neues Layout nicht verallgemeinern. Die Schwankung der Validierung von Epoche zu Epoche (+-8 Punkte) zeigt zusaetzlich: wenige, sehr unterschiedliche Layouts in der Validierung -> hohe Streuung; der "beste" Wert (E75, auf der Validierung ausgewaehlt) ist optimistisch.
Konsequenz fuer ADC: **So ein Bildklassifizierer ist als Sicherheitsfilter nicht tauglich** (ca. 30 % Fehlklassifizierungen auf unbekannten Layouts, darunter sicher auch Einstufungen nach unten). Ob er Vorstufe sein kann, haengt von der Konfusionsmatrix ab (welche Verwechslungen? innerhalb derselben Datenklasse unkritisch).

## Hebel (Vorschlag)
1. **Daten statt Modellgroesse:** Mehr Layout-Vielfalt im Training (prozedural erzeugte, zufaellig zusammengesetzte Layouts statt weniger fester Vorlagen; viele Stile je Klasse) und weiterhin neue, nie gesehene Layouts in Validierung und Test. Erwartung: deutlich bessere Verallgemeinerung als jede groessere Architektur.
2. **Montag (Runde 1):** Die Modellvergleiche (Familien/Groessen) auf v2 sind aussagekraeftig als **Streuungs- und Architekturtest**, werden aber vermutlich alle im Bereich 60-75 % liegen. Mit Datensatz v3 (prozedurale Layouts) wiederholen.
3. **Objekterkennung (Datensatz B)** hat dieselbe Frage: die Layouts sind dort nur der Hintergrund, die Zielobjekte (Foto, IBAN, QR...) sehen in allen Layouts aehnlich aus; dort wird weniger Verfall erwartet. Trockenlauf klaert das.
4. **Alternative ohne Bildlernen** fuer Dokumenttyp/Datenklasse: Texterkennung (OCR) + unsere Text-Klassifizierung (Regeln + Modell). Braucht eine OCR-Laufzeit (neue Abhaengigkeit, ADR).
