# Zero-Shot-Bildbasis: lokale Ollama-Vision-Modelle gegen EVREN-YOLO (Dev-Messung)

`tests/models/bench_vision.py`; Split **test** von v3 (50 Bilder/Klasse = 400) und v4 (36/Klasse = 396), Stichprobe Seed 3, temperature 0, Prompt mit Klassenliste und je einer Kurzbeschreibung (Modelle erhalten also Wissen ueber die Klassen, YOLO nicht). Rohdaten `~/adc-model-bench/vision/`.

| Modell | v3 Top-1 (8 Kl.) | v3 nach unten | v4 Top-1 (11 Kl.) | v4 nach unten | s/Bild |
|---|---|---|---|---|---|
| qwen3.5:4b | 0.990 | 4/400 | 0.803 | 8/396 | 0.17 |
| gemma4:e4b | 0.968 | 12/400 | 0.788 | 22/396 | 0.1 |
| qwen3.5:9b | 0.940 | 4/400 | 0.788 | 6/396 | 0.22 |
| gemma4:12b | 0.935 | 10/400 | 0.788 | 8/396 | 0.25 |
| ministral-3:8b | 0.902 | 6/400 | 0.763 | 5/396 | 0.18 |
| gemma4:e2b | 0.900 | 14/400 | 0.765 | 11/396 | 0.08 |

## Einordnung (offen)
- **v3 (8 Klassen):** Mehrere lokale Modelle erreichen ohne Training 90-99 % (`qwen3.5:4b` 99 %, `gemma4:e4b` 97 %); YOLO11m (Lauf 3) 98,6 % auf Validierung. Der Vorteil des Trainings ist auf dieser leichten Aufgabe klein; Zahlen nicht streng vergleichbar (andere Stichprobe/Split, Prompt mit Beschreibungen, YOLO-Epoche auf Val gewaehlt).
- **v4 (11 Klassen):** alle Modelle nur ca. 76-80 %. Haupt-Verwechslungen: `editor_ohne` und `terminal_ohne` gegen `terminal_mit_zugangsdaten` sowie `plakat` gegen `praesentationsfolie`. Das ist genau die Frage "Geheimnis ja/nein" - hier koennte ein trainiertes Modell (Montag, v4/v7) einen echten Vorteil zeigen. Das ist die Hypothese fuer Montag, noch nicht belegt.
- `ministral-3:8b` liefert bei ca. 5 % der Bilder keine gueltige Klasse. `gemma4:e4b` hat auf v4 22 Einstufungen nach unten (hoch).
- Nach-unten-Zaehlung nach ADR-0025-Stufen (Secret>Restricted>Confidential>Internal>Public); Einzelfaelle (z. B. `terminal_mit` -> `terminal_ohne`) nicht separat ausgewertet.
- Dev-Messung, kein versiegeltes Holdout, synthetische Bilder.
