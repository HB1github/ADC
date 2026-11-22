# Ergebnis EVREN-Lauf 2: YOLO11 Medium auf Datensatz v2 (neue Layouts in Validierung/Test)

Stand 2026-11-22. Quelle: Trainingsprotokoll `training-01a20091-...log` (Hakan, `~/adc-vision-models/yolo11m-cls-adc-dokumenttyp-v2/`, nicht im Repo) und Gewichtsdatei `yolo11m-cls_best.pt`. Screenshots mit Klassenleistung/Konfusionsmatrix liegen noch nicht vor [OFFEN].

## Fakten
- **Aufbau:** 1 GPU, YOLO11 Medium (`yolo11m-cls`), 100 Epochen, Batch 67/GPU; Datensatz v2: **train 3.200 / valid 800 / test 800** (5 Layouts je Klasse; Training Layouts 0-2, **Validierung Layout 3 und Test Layout 4 nie im Training**). Dauer ca. 17 min (Training ca. 15,5 min), Status `COMPLETED`. imgsz im Protokoll nicht genannt (Formular zeigte 640).
- **Validierung (Top-1, neue Layouts): am Ende 69,25 %, bestes 72,38 % (Epoche 75)**; Streuung in den letzten 30 Epochen 64,4-72,4 % (Mittel 67,5 %). Im Verlauf: 43,6 % (E1), 66,9 % (E10), danach schwankend zwischen 53 und 72 %.
- **Training-Loss:** 1,84 (E1) -> 0,05 (E10) -> 0,0008 (E100): das Modell hat die Trainingslayouts **bereits nach 10 Epochen praktisch auswendig gelernt**; `val_loss` bleibt bei ca. 1,6 (Zufall wuerde ln 8 = 2,08 ergeben).
- Test (Layout 4, noch haerter) vom Protokoll nicht berichtet; Konfusionsmatrix/Precision/Recall je Klasse fehlen noch.

## Bewertung
**Der 100-%-Wert aus Lauf 1 war ein Artefakt der Vorlagenwelt.** Sobald die Layouts der Validierung nicht im Training vorkommen, faellt die Genauigkeit auf ca. 70 %. Das Modell lernt **Layouts, nicht Dokumenttypen**; mit drei Layouts je Klasse im Training kann es auf ein neues Layout nicht verallgemeinern. Die Schwankung der Validierung von Epoche zu Epoche (+-8 Punkte) zeigt zusaetzlich: wenige, sehr unterschiedliche Layouts in der Validierung -> hohe Streuung; der "beste" Wert (E75, auf der Validierung ausgewaehlt) ist optimistisch.
Konsequenz fuer ADC: **So ein Bildklassifizierer ist als Sicherheitsfilter nicht tauglich** (ca. 30 % Fehlklassifizierungen auf unbekannten Layouts, darunter sicher auch Einstufungen nach unten). Ob er Vorstufe sein kann, haengt von der Konfusionsmatrix ab (welche Verwechslungen? innerhalb derselben Datenklasse unkritisch).

## Hebel (Vorschlag)
1. **Daten statt Modellgroesse:** Mehr Layout-Vielfalt im Training (prozedural erzeugte, zufaellig zusammengesetzte Layouts statt weniger fester Vorlagen; viele Stile je Klasse) und weiterhin neue, nie gesehene Layouts in Validierung und Test. Erwartung: deutlich bessere Verallgemeinerung als jede groessere Architektur.
2. **Montag (Runde 1):** Die Modellvergleiche (Familien/Groessen) auf v2 sind aussagekraeftig als **Streuungs- und Architekturtest**, werden aber vermutlich alle im Bereich 60-75 % liegen. Mit Datensatz v3 (prozedurale Layouts) wiederholen.
3. **Objekterkennung (Datensatz B)** hat dieselbe Frage: die Layouts sind dort nur der Hintergrund, die Zielobjekte (Foto, IBAN, QR...) sehen in allen Layouts aehnlich aus; dort wird weniger Verfall erwartet. Trockenlauf klaert das.
4. **Alternative ohne Bildlernen** fuer Dokumenttyp/Datenklasse: Texterkennung (OCR) + unsere Text-Klassifizierung (Regeln + Modell). Braucht eine OCR-Laufzeit (neue Abhaengigkeit, ADR).
