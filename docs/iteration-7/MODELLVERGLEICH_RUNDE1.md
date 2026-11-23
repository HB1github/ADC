# Modellvergleich Runde 1 (lokal, RTX 3080 10 GiB, Ollama) - Schnellscreening

Stand 2026-11-22, Messung 01:07-01:10 (ca. 3 min fuer 7 Modelle, `tests/benchmark/ollama_bench.py`: Tempo, VRAM bei 16k Kontext, Tool-Calling 32 Faelle, Datenklassen-Klassifizierung 68 Faelle/42 hohe Klassen, alles temperature 0, nur Dummy-Daten). Rohdaten: `modellvergleich/runde1.json` (Details je Modell in `/home/hb/adc-model-bench/`, nicht im Repo).

| Modell | Groesse | VRAM-Spitze | GPU-Anteil | Tempo (tok/s) | Tool-Calling | Klass. Genauigkeit | Recall hohe Klassen | Einstufung nach unten (hohe Klassen) |
|---|---|---|---|---|---|---|---|---|
| **qwen3.5:9b** (Referenz) | 6,6 GB | 7,2 GiB | 100 % | 89,9 | 31/32 | **100 %** | **100 %** | **0** |
| gemma4:12b | 8,0 GB | 9,3 GiB | 100 % | 107,0 | 29/32 | 97,1 % | 95,2 % | 1 |
| **gemma4:e4b** | 6,6 GB | **5,3 GiB** | 100 % | **141,9** | 30/32 | 97,1 % | 97,6 % | 1 |
| gemma4:e2b | 4,6 GB | 3,7 GiB | 100 % | **219,0** | 29/32 | 85,3 % | 76,2 % | **10** |
| ministral-3:8b | 6,0 GB | 8,4 GiB | 100 % | 97,1 | 28/32 | 98,5 % | 97,6 % | 1 |
| granite4.2:8b | 5,3 GB | 8,1 GiB | 100 % | 96,0 | 30/32 | 91,2 % | 88,1 % | 4 |
| qwen3.5:4b | 3,3 GB | 4,7 GiB | 100 % | 127,9 | 28/32 | 91,2 % | 85,7 % | 6 |

Alle Modelle laufen **vollstaendig auf der GPU** (kein CPU-Auslagern). `gemma4:12b` belegt 9,3 von 10 GiB (kein Platz fuer weitere Modelle oder lange Kontexte).

## Lesehinweise (wichtig)
- **Kleine Testsaetze:** 32 Tool-Calling-Faelle (ein Fall = 3 Prozentpunkte), 42 Faelle mit hoher Klasse; Unterschiede von 1-3 Faellen sind **nicht belastbar**. Nur grobe Muster zaehlen.
- **Auswahlverzerrung:** `qwen3.5:9b` wurde in Iteration 0 gerade auf diesen Testsaetzen ausgewaehlt und die Klassifizierung (Regeln + Prompt) darauf entwickelt. Seine 100 % sind **kein fairer Vorsprung** vor den anderen. Die Klassifizierung hier ist zudem nur der nackte Modell-Prompt, nicht die ADC-Pipeline (Regeln, Sensitivitaets- und Secret-Probe).
- **Nur Tempo/Platz/Tool-Calling/Klassen:** Antworten mit Quellen, Code, Zahlenarbeit, Deutsch/Englisch-Qualitaet und Halluzinationen sind **noch nicht** gemessen (Faehigkeiten F2, F4, F5 im Plan).

## Vorlaeufige Muster
- **gemma4:e4b** ist das effizienteste Modell: ca. 1,6x schneller als `qwen3.5:9b`, nur 5,3 GiB VRAM (Platz fuer ein zweites Modell oder `bge-m3` daneben), Qualitaet in diesem Screening nahe an den Besten.
- **ministral-3:8b** erreicht hohe Klassifizierungsqualitaet, ist aber beim Tool-Calling am schwaechsten (28/32).
- **gemma4:e2b** ist am schnellsten (219 tok/s), aber fuer Klassifizierung ungeeignet (10 Einstufungen nach unten); nur fuer einfache, nicht sicherheitskritische Rollen denkbar.
- **granite4.2:8b** und **qwen3.5:4b** liegen bei der Klassifizierung deutlich zurueck (4 bzw. 6 Einstufungen nach unten).
- **gemma4:12b** bietet keinen Vorteil gegenueber e4b, belegt aber fast den ganzen VRAM.

## Naechste Schritte
1. Rollenspezifische Testsaetze (F2 Antworten mit Quellen gegen den Dummy-Vault, F4 Code, F5 Zahlen/Tabellen, F1 erweitern, F3 auf frischem Holdout) mit getrennten Erstellern, Kriterien vorab festlegen (`AUSWAHLKRITERIEN.md`).
2. Kandidatenfeld fuer die Detailrunde: `qwen3.5:9b` (Referenz), `gemma4:e4b`, `ministral-3:8b`, `gemma4:12b`; `gemma4:e2b` nur als Schnell-Kandidat; `granite4.2:8b`/`qwen3.5:4b` nur falls eine Rolle sie braucht.
3. Entscheidung je Rolle erst nach F2-F5, dann ADR "Modellwahl je Rolle" (Hakan).
