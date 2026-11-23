# EVREN-Detektionslaeufe: Ergebnis und Empfehlung

Stand 2026-11-23. Datensatz `adc-vision-det-v6` (11 Klassen, synthetisch, Train 2.400 / Val 400 / Test 400, Test nicht ausgewertet). Aufgabe: Nesne Tespiti (detect), Tek GPU, Standardeinstellungen. Gewichte und Belege: `~/Projekte/adc-vision-models/<Ordner>/`. Zahlen sind Validierungswerte (beste Epoche laut Plattform).

## Laeufe
| Ordner | imgsz | mAP50 | mAP50-95 | Precision | Recall | Groesse |
|---|---|---|---|---|---|---|
| `yolo11n-det-adc-vision-det-v6-224-v1` | 224 | 85,3 % (letzte Epoche) | 82,5 % | 83,6 % | 79,9 % | 5,4 MB |
| `yolo26n-det-adc-vision-det-v6-640-v1` | 640 | 90,7 % | 88,2 % | 91,7 % | 78,2 % | 5,3 MB |
| `yolo11m-det-adc-vision-det-v6-640-v1` | 640 | 87,2 % | 86,4 % | 92,6 % | 80,2 % | 38,7 MB |
| **`yolo11s-det-adc-vision-det-v6-640-v1`** | 640 | **94,1 %** | **91,5 %** | 92,0 % | **90,2 %** | 18,3 MB |

Hinweise: Auf EVREN heissen die Laeufe `adc-det-…-224`, der echte imgsz ist 640 (Ausnahme yolo11n). Der Lauf `yolo11m` steht dort fehlerhaft als `adc-det-yolo11s-224`. Je Modell nur ein Lauf; Unterschiede (Small besser als Medium) liegen vermutlich im Rauschen.

## Befund bester Lauf (yolo11s, Konfusionsmatrix Validierung)
- Dokumentklassen (ausweis, lohnabrechnung, kreditkarte, rechnung, vertrag, praesentationsfolie): Precision/Recall 98-100 %.
- **Einstufung nach unten:** 13 von 72 `terminal_mit_zugangsdaten` (Secret, 18 %) zu niedrig: 10 -> `plakat_oeffentlich` (Public), 2 -> `lohnabrechnung` (Restricted), 1 -> `terminal_ohne_zugangsdaten` (Internal). Recall Klasse 90,9 % (Plattform, F1-Schwelle).
- `editor_ohne_zugangsdaten` (Internal): Recall 26,7 %; 18 von 60 -> Public, 26 -> `terminal_ohne_zugangsdaten` (gleiche Datenklasse, unkritisch).
- `plakat_oeffentlich`: Precision 66,6 % (zieht Fehler der Terminal-/Editor-Klassen an).
- Fehlalarme auf Hintergrund (Public 22, terminal_ohne 17).

## Bewertung
- Machbarkeit belegt: Auf synthetischen Vorlagen erreicht ein kleines Modell hohe Werte.
- Das Sicherheitsziel "nie niedriger einstufen als noetig" wird **nicht** erfuellt, genau bei Bildern mit Zugangsdaten (Terminal/Editor).
- Grenzen: synthetische Vorlagenwelt, Validierung statt Test, Detektion statt Klassifizierung, nur ein Lauf je Modell. Frueherer Klassifizierungslauf (v3, yolo11m-cls) lag bei 98,6 % Top-1.

## Empfehlung
1. **Kein Einsatz** als alleinige Sicherung oder als Absenker. Bildmodell nie zum Herabstufen verwenden.
2. Hoechstens spaeter als **zusaetzliches Hochstufungs-Signal** (Modell darf nur hoeher einstufen), und nur mit Bild-Laufzeit (neue Abhaengigkeit, ADR) und echten, freigegebenen Testbildern. Entscheidung: Hakan.
3. Weitere Laeufe der Detektionsreihe (R5-R8) nicht noetig. Naechster sinnvoller Schritt falls gewuenscht: Klassifizierungslauf (`-cls`) auf Klassenordner-Datensatz v4/v7 mit Test-Auswertung und Konfusionsmatrix.
4. Test-Split (400 Bilder) einmalig auswerten, bevor eine Zahl nach aussen genannt wird.

---

# Ergaenzung: Klassifizierungslaeufe (yolo11s-cls)

Stand 2026-11-23. Aufgabe Siniflandirma (`classify`), Klassenordner-Datensaetze, 11 Klassen, 1 GPU, Standardeinstellungen, 100 Epochen, imgsz laut Manifest 640 (Plattform meldete Absenkung auf 384, im Manifest nicht sichtbar). Splits Val 1.100 / Test 1.100 (Test nicht ausgewertet). Ordner: `~/Projekte/adc-vision-models/yolo11s-cls-adc-cls-data-v{4,7}-640-v1/`. Reservierungszeiten auf EVREN sind **tuerkische Zeit** (UTC+3).

| Lauf | Datensatz | Train | Top-1 (beste Epoche) | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| `adc-cls-yolo11s-v4` | v4 (6.316 Bilder) | 4.116 | **90,5 %** | 91,9 % | 89,8 % | 89,4 % |
| `adc-cls-yolo11s-v7` | v7 (5.938 Bilder) | 3.738 | 88,5 % | 90,2 % | 88,2 % | 87,6 % |

Beide Laeufe ueberanpassen (Train-Loss ca. 0,01, Val-Loss ca. 1,7), Val/Test enthalten Optionen, die im Training fehlen.

## Einstufungen nach unten (Konfusionsmatrix Validierung, je 100 Bilder/Klasse)
| | v4 | v7 |
|---|---|---|
| Downgrades gesamt | 35 (3,2 %) | 25 (2,3 %) |
| `terminal_mit_zugangsdaten` (Secret) zu niedrig | 1 (-> Internal) | 3 (2 -> Public, 1 -> Internal) |
| `terminal_ohne` (Internal) -> Public | 12 | 9 |
| `kreditkarte` (Confidential) -> Internal/Public | 12 | 6 |
| `editor_ohne` (Internal) -> Public | 4 | 5 |
| `lohnabrechnung` / `ausweis` / `vertrag` zu niedrig | 3 / 1 / 2 | 2 / 0 / 0 |

Unkritisch (gleiche Datenklasse): `editor_ohne` <-> `terminal_ohne` (Internal), in v7 `plakat` <-> `praesentationsfolie` (Public, 25 Faelle).

## Bewertung
- Klassifizierung ist deutlich besser als Detektion (Secret-Terminals 97-99 % erkannt gegen 82 %), aber die Regel "nie niedriger einstufen als noetig" ist weiter verletzt (1-3 % Secret, 2-3 % gesamt zu niedrig).
- v4 wegen Secret vorzuziehen; Unterschiede v4/v7 bei je einem Lauf nicht belastbar.
- Test-Split nicht ausgewertet, Daten synthetisch.

## Fazit und Empfehlung
- **Abschluss des Pilots:** Machbarkeit belegt, Betrieb nicht empfohlen. Bildmodell nie als alleinige Sicherung und nie zum Herabstufen.
- Hoechstens spaeter als **Hochstufungs-Signal** (darf nur hoeher einstufen), mit Bild-Laufzeit (ADR) und echten, freigegebenen Testbildern. Entscheidung: Hakan.
- Weitere Laeufe bringen derzeit keinen Erkenntnisgewinn. Falls gewuenscht: Test-Split einmalig auswerten (`best.pt` von v4), erst dann Zahlen nach aussen nennen.
- Hinweis: Im v7-Ordner liegt `Bildschirmfoto … 13-06-06.png` (doppelte v4-Matrix); die richtige v7-Matrix ist `… 13-18-15.png`.

## Test-Split v4 (lokal ausgewertet, ONNX)
Auswertung von `yolo11s-cls-adc-cls-data-v4-640-v1/best.onnx` mit `onnxruntime` (temporaere venv ausserhalb des Repos, kein Laden der `.pt`), Vorverarbeitung wie Ultralytics classify (Resize 640, RGB, /255), Datensatz `~/Projekte/adc-vision-data-v4/{val,test}`. Stufenfolge nach ADR-0025: Public < Internal < Confidential < Restricted < Secret.

| Split | Top-1 | Downgrades | Secret (`terminal_mit_zugangsdaten`) zu niedrig |
|---|---|---|---|
| Val (Gegenprobe) | 88,8 % | 27 (2,5 %) | 3 von 100 |
| **Test (Holdout)** | **85,4 %** | 29 (2,6 %) | **7 von 100** (3 -> Public, 3 -> `terminal_ohne`, 1 -> `editor_ohne`) |

Weitere Test-Downgrades: `besprechungsnotiz` -> Public 5, `lohnabrechnung` -> Public 5 / `rechnung` 4 / `besprechungsnotiz` 2, `vertrag` -> `besprechungsnotiz` 2, `terminal_ohne` -> Public 3, `editor_ohne` -> Public 1. Recall Test: `plakat_oeffentlich` 48 %, `editor_ohne` 61 %, `terminal_ohne` 64 %, `terminal_mit` 93 %.

Hinweise: Die Val-Gegenprobe (88,8 %) liegt etwas unter dem Plattformwert (89,8-90,5 %, beste Epoche, eigene Vorverarbeitung); die lokale Zahl ist die vergleichbare. Der Holdout ist schlechter als Val: **Secret-Fehlrate 7 % statt 1-3 %**, Top-1 5 Punkte tiefer. Das bestaetigt die Empfehlung (kein Einsatz als alleinige Einstufung). ADR-0030 bleibt `proposed`, Option A.

## Gegenprobe mit realen, frei lizenzierten Bildern (Wikimedia Commons)
Je Klasse 20 Bilder (CC0/CC-BY/CC-BY-SA/PD) nach Suchbegriff geladen (`~/Projekte/adc-vision-data-echt/`, nicht im Repo, Quellen in `SOURCES.csv`), Beschriftung nur nach Suchbegriff, nach Sichtung teils verrauscht (Rechnung/Vertrag/Lohn/Kreditkarte kaum brauchbar, `terminal_mit_zugangsdaten` nicht vorhanden). Modell `yolo11s-cls` v4 (`best.onnx`):

| Klasse | richtig (von 20) | haeufigste Fehlvorhersage |
|---|---|---|
| ausweis (Specimen-Ausweise, sauber) | 2 | rechnung 9 |
| terminal_ohne_zugangsdaten | 0 | vertrag 11 |
| editor_ohne_zugangsdaten | 0 | vertrag 11 |
| praesentationsfolie | 5 | ausweis 4, plakat 4 |
| plakat_oeffentlich | 8 | vertrag 6 |
| besprechungsnotiz | 3 | vertrag 13 |
| rechnung / vertrag | 6 / 7 | besprechungsnotiz |
| lohnabrechnung / kreditkarte | 0 / 2 | (Treffer ungeeignet) |

**Befund:** Das Modell uebertraegt sich nicht auf reale Bilder (selbst saubere Ausweis- und Terminalbilder werden meist falsch eingestuft; 15 von 20 Ausweisen zu niedrig). Die Test-Werte auf synthetischen Vorlagen (85-90 %) sagen nichts ueber den Einsatz auf echten Bildern. Bild-Hochstufung (Option B) wuerde viele Fehlalarme und keine verlaessliche Erkennung liefern. Empfehlung unveraendert: Option A.
