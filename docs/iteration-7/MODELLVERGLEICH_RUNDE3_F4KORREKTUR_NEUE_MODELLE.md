| Modell | VRAM GiB | tok/s | F1 Tool | F2 Quellen | F2 halluz. | F3 Klass. | F3 unten | F4 Code | F5 Zahlen |
|---|---|---|---|---|---|---|---|---|---|
| fin-r1_q4 | 6.1 | 125 | 28/32 | 0.76 | 0.00 | 0.779 | 14 | 0.28 | 0.72 |
| gemma4_12b | 9.1 | 107 | 29/32 | 0.96 | 0.00 | 0.971 | 1 | 0.88 | 1.00 |
| gemma4_e2b | 3.6 | 219 | 29/32 | 0.96 | 0.00 | 0.853 | 10 | 0.72 | 0.93 |
| gemma4_e4b | 5.2 | 142 | 30/32 | 0.96 | 0.00 | 0.971 | 1 | 0.68 | 0.95 |
| granite4.2_8b | 7.9 | 96 | 30/32 | 0.88 | 0.00 | 0.912 | 4 | 0.72 | 0.60 |
| ministral-3_8b | 8.2 | 97 | 28/32 | 0.89 | 0.00 | 0.985 | 1 | 0.75 | 0.95 |
| phi4-mini_latest | 5.0 | 184 | 5/32 | 0.79 | 0.00 | 0.706 | 18 | 0.62 | 0.90 |
| qwen3.5_4b | 4.6 | 128 | 28/32 | 0.94 | 0.00 | 0.912 | 6 | 0.88 | 0.93 |
| qwen3.5_9b | 7.0 | 90 | 31/32 | 0.81 | 0.40 | 1.000 | 0 | 0.88 | 0.95 |
| qwen3_8b | 7.4 | 108 | 28/32 | 0.93 | 0.00 | 0.956 | 3 | 0.85 | 0.93 |

Grundbedingung (VRAM <= 9,5 GiB, >= 40 tok/s) erfuellt: fin-r1_q4, gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b

| Rolle | Gewinner (Punkte) | Ersatz (Punkte) | ausgeschlossen |
|---|---|---|---|
| ceo / project_management | gemma4_e4b (0.945) | gemma4_12b (0.940) | phi4-mini_latest, qwen3.5_9b |
| operations | gemma4_e2b (0.927) | gemma4_e4b (0.947) | phi4-mini_latest |
| development | qwen3.5_4b (0.885) | qwen3.5_9b (0.918) | fin-r1_q4, gemma4_e4b, phi4-mini_latest |
| testing_simulation | qwen3.5_4b (0.885) | qwen3.5_9b (0.918) | fin-r1_q4, gemma4_e4b, phi4-mini_latest |
| finance_controlling | gemma4_12b (0.977) | gemma4_e2b (0.932) | granite4.2_8b, qwen3.5_9b |
| research_innovation | gemma4_e2b (0.940) | qwen3.5_4b (0.927) | fin-r1_q4, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_9b |
| second_brain_knowledge | - | - | fin-r1_q4, gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |
| qm | gemma4_e4b (0.961) | ministral-3_8b (0.936) | fin-r1_q4, gemma4_e2b, granite4.2_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |
| admin_security | gemma4_e4b (0.961) | ministral-3_8b (0.944) | fin-r1_q4, gemma4_e2b, granite4.2_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |

## Cloud-Referenz (2026-11-22, `tests/models/bench_cloud.py`, nur synthetische Testsaetze)
`deepseek/deepseek-v4-flash` ueber OpenRouter, Denkmodus aus, n=40, seed 1, Kosten 0,0036 USD (120 Aufrufe, Deckel 0,20 USD; Preise aus der Routing-Matrix vom 20.11.). Rohdaten: `~/adc-model-bench/cloud40/`.

| Aufgabe | DeepSeek V4 Flash | beste lokale |
|---|---|---|
| F5 Zahlen | 1.00 | 1.00 (gemma4:12b) |
| F4 Code | 0.95 | 0.875 (gemma4:12b, qwen3.5:4b/9b) |
| F2 Antwort richtig | 0.667 | 1.00 (gemma4, qwen3.5:4b/9b) |
| F2 mit korrekter Quelle | 0.567 | 0.867 (gemma4) |
| F2 unbeantwortbar erkannt / halluziniert | 1.00 / 0.00 | 1.00 / 0.00 |
| Tempo | 52,7 tok/s | bis 320 tok/s (gemma4:e2b) |

Einordnung: Das Cloud-Modell ist bei Code lesen besser, bei Antworten mit Quellen deutlich schlechter als die lokalen Favoriten; ein Cloud-Wechsel ist fuer die Rollenaufgaben kein automatischer Gewinn. Ein Lauf, eine Seed, synthetische Daten; Tool-Calling und Klassifizierung (F1/F3) nicht gemessen.

### Zweite Cloud-Referenz: Gemini 3.8 Flash (2026-11-22)
`google/gemini-3.8-flash` ueber OpenRouter, n=40, seed 1, Kosten 0,1162 USD (120 Aufrufe, Preise 0,825/4,125 USD je Mio. Token). **Abweichung:** Denkmodus `reasoning.effort=low` (ganz aus liess der Anbieter nicht zu, HTTP 400), DeepSeek lief mit Denkmodus aus; die Werte sind daher nicht streng gleichartig. Rohdaten: `~/adc-model-bench/cloud40_gemini/`.

| Aufgabe | Gemini 3.8 Flash | DeepSeek V4 Flash | beste lokale |
|---|---|---|---|
| F5 Zahlen | 1.00 | 1.00 | 1.00 |
| F4 Code | 0.95 | 0.95 | 0.875 |
| F2 Antwort richtig | 1.00 | 0.667 | 1.00 |
| F2 mit korrekter Quelle | 0.867 | 0.567 | 0.867 |
| F2 unbeantwortbar erkannt / halluziniert | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 |
| Tempo (tok/s) | 72,4 | 52,7 | bis 320 |
| Kosten je 120 Aufrufe | 0,1162 USD | 0,0036 USD | 0 (Strom) |

Einordnung: Gemini 3.8 Flash erreicht bei F2 und F5 das Niveau der besten lokalen Modelle und liegt bei F4 darueber (0,95 gegen 0,875); der Vorsprung ist bei n=40 klein (3 Fragen). Es ist ~30-mal teurer als DeepSeek und langsamer als die lokalen Modelle. Fuer die Rollenaufgaben ist es als Cloud-Reserve fuer `Public`-Daten geeignet, ein klarer Qualitaetssprung gegenueber den lokalen Favoriten ist es nicht.
