# ADR-0030: Bildklassifizierung als Hochstufungs-Signal (Entwurf)

- Status: `accepted` (Hakan, 2026-11-23: Option A)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-23

## 1. Kontext
Pilot auf EVREN (Iteration 7): Bildklassifizierung "Dokumenttyp -> Datenklasse" (ADR-0025), ausschliesslich synthetische Daten. Belege: `docs/iteration-7/EVREN_ERGEBNIS_DET.md`, Gewichte in `~/Projekte/adc-vision-models/` (nicht im Repo).
Bestes Modell `yolo11s-cls` auf v4: Top-1 90,5 % (Validierung); Secret-Terminals zu 99 % erkannt, aber 3,2 % aller Bilder zu niedrig eingestuft (v7: 2,3 %, Secret 3 von 100 zu niedrig, davon 2 als Public). Test-Split (Holdout, lokal per ONNX ausgewertet): Top-1 85,4 %, Secret 7 von 100 zu niedrig (3 als Public); Daten synthetisch, Val/Test mit anderen Layout-Optionen als Training.

## 2. Optionen
| Option | Wirkung | Bewertung |
|---|---|---|
| A | Kein Bildmodell, Text-Klassifizierung bleibt allein | keine neue Abhaengigkeit, kein Risiko; Bilder werden nicht inhaltlich bewertet |
| B | Bildmodell nur als **Hochstufungs-Signal** (darf Klasse nur erhoehen, nie senken) | Fehlalarme schaden nur durch Uebervorsicht; braucht Bild-Laufzeit (neue Abhaengigkeit, ONNX) und echte Testbilder |
| C | Bildmodell als massgebliche Einstufung | verletzt "nie niedriger einstufen als noetig" (Befund), verworfen |

## 3. Empfehlung
Option A jetzt. Option B erst nach: (1) erneuter Pruefung mit besseren Daten, (2) Test auf echten, anonymisierten und freigegebenen Bildern, (3) Pruefung der Laufzeit-Abhaengigkeit (ONNX, kein Pickle-Laden von `.pt`), (4) Messung der Fehlalarmrate (Uebervorsicht). Option C wird nicht verfolgt.

## 4. Offene Punkte fuer Hakan
- Soll Option B weiterverfolgt werden (ja/nein)?
- Quelle fuer echte Testbilder (Freigabe, Anonymisierung)?

## 5. Entscheidung
Angenommen durch Hakan (2026-11-23): **Option A**. Kein Bildmodell im Produkt, die Text-Klassifizierung bleibt allein. Begruendung: Auf synthetischen Vorlagen Top-1 85-90 % (Test 85,4 %, Secret 7 von 100 zu niedrig), auf realen frei lizenzierten Bildern keine Uebertragung (Ausweis 2/20, Terminal 0/20), siehe `docs/iteration-7/EVREN_ERGEBNIS_DET.md`. Option B nur nach neuem Training mit freigegebenen realen Bildern erneut pruefen; die Gewichte bleiben ausserhalb des Repos in `~/Projekte/adc-vision-models/`.
