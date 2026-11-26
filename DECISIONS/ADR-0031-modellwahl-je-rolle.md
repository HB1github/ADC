# ADR-0031: Modellwahl je Rolle

- Status: `accepted` (Hakan, 2026-11-23: Option B)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-23

## 1. Kontext
Lokale Modelle (Ollama, RTX 3080 mit 10 GiB, ein Modell gleichzeitig geladen, `MAX_LOADED_MODELS=1`) sollen je Rolle (ADR-0029) gewaehlt werden. Messung: `docs/iteration-7/MODELLVERGLEICH_RUNDE1.md` bis `RUNDE3_F4KORREKTUR_NEUE_MODELLE.md`, Kriterien **vorab** in `docs/iteration-7/AUSWAHLKRITERIEN.md` festgelegt (Gewichte, harte Ausschluesse, Entscheidungsregel: Unterschiede unter 0,05 gelten als Gleichstand). Bekannte Verzerrungen: Dev-Saetze (nicht versiegelt), kleine Stichproben (32-68 Faelle), F2 mit Kontext im Prompt, F3 ohne ADC-Regeln, `qwen3.5:9b` urspruenglich auf F1/F3 gewaehlt.

## 2. Messergebnis (Gewinner je Rolle laut Kriterien, 10 Modelle)
| Rolle | Gewinner (Punkte) | Ersatz |
|---|---|---|
| ceo / project_management | gemma4:e4b (0,945) | gemma4:12b (0,940) |
| operations | gemma4:e2b (0,927) | gemma4:e4b (0,947, Gleichstand) |
| development / testing_simulation | qwen3.5:4b (0,885) | qwen3.5:9b (0,918, Gleichstand) |
| finance_controlling | gemma4:12b (0,977) | gemma4:e2b (0,932) |
| research_innovation | gemma4:e2b (0,940) | qwen3.5:4b (0,927) |
| second_brain_knowledge | **keines** erfuellt das Quellen-Kriterium (F2 "korrekte Quelle" >= 90 %, halluziniert <= 10 %) | - |
| qm / admin_security | gemma4:e4b (0,961) | ministral-3:8b (0,936 / 0,944) |

Cloud-Referenzen (nur synthetische Saetze): Gemini 3.8 Flash und DeepSeek V4 Flash sind bei F2 nicht besser als die lokalen Favoriten; kein automatischer Gewinn fuer Cloud.

## 3. Optionen
| Option | Wirkung | Bewertung |
|---|---|---|
| A | Je Rolle das Einzel-Optimum (6 verschiedene Modelle) | beste Punkte je Rolle, aber bei einem Modell im VRAM Ladewechsel (kalt mehrere Sekunden) und mehr Pflege |
| B | **Drei Standardmodelle:** `gemma4:e4b` (ceo, project_management, qm, admin_security, operations als Ersatz-Gleichstand), `qwen3.5:4b` (development, testing_simulation, Ersatz research), `gemma4:12b` (nur finance_controlling) | wenig Ladewechsel, alle Rollen im Gleichstand-Bereich (< 0,05) oder besser, `second_brain_knowledge` bleibt offen |
| C | Ein Modell fuer alle (`gemma4:e4b`) | einfachster Betrieb, aber F4 (Code, 0,68) und F5 schwaecher fuer development/finance, `gemma4:12b` bleibt Spezialist |

## 4. Empfehlung
Option B. `second_brain_knowledge`: kein Modell erfuellt das Quellen-Kriterium; Betrieb mit Quellenpflicht und menschlicher Pruefung (ADR-0028), Kriterium nicht aufweichen. Entscheidung ueber die Aufnahme von `gemma4:12b` (9,1 GiB, nahe der Grenze von 9,5 GiB) liegt bei Hakan. Alle Modelle nur lokal (T0).

**Nachtrag 2026-11-23 (Hakan): Router-Default.** Der Klassifizierer und die Secret-/Sensitivitaets-Probes (`Purpose::Default` in `services/adc-core/src/router/classes.rs`) nutzen `gemma4:e4b` statt des frueheren `qwen3.5:9b`. Grund: `qwen3.5:9b` ist kein Modell dieser Entscheidung, und bei `MAX_LOADED_MODELS=1` erzwang jeder Probe-Aufruf einen Modellwechsel gegen das Rollenmodell. Screening F1 (nicht der ADC-Pipeline): 97,1 % gegen 100 % des Referenzmodells, dessen Dev-Satz auf sich selbst zugeschnitten war; `gemma4:e4b` ist ca. 1,6x schneller und braucht 5,3 statt 7,2 GiB. Ein frischer Holdout gegen die vollstaendige Pipeline bleibt offen (AK-O-Restpunkt).

## 5. Dauerlast (Top-3, 5 Minuten je Modell, `ollama_bench.py soak`, Intervall 8 s)
Kurzlauf statt 60-Minuten-Gate (Zeit); Rohdaten `~/Projekte/adc-model-bench/dauerlast/`. Alle drei Modelle: **0 Fehler**, **100 % GPU**, Tempo stabil (letztes gegen erstes Viertel unveraendert).

| Modell | Anfragen | tok/s Median | P10 | Min | VRAM (Runde 3) |
|---|---|---|---|---|---|
| gemma4:e4b | 31 | 178 | 157 | 112 | 5,2 GiB |
| qwen3.5:4b | 38 | 143 | 139 | 132 | 4,6 GiB |
| gemma4:12b | 35 | 125 | 110 | 30 (eine kalte Anfrage) | 9,1 GiB |

Hinweis: Die VRAM-Zahl am Ende des Soak-Laufs (`ps_end`) ist unbrauchbar, weil das Modell dort schon entladen wird; massgeblich sind die Werte aus Runde 3. Grenze: 5 Minuten sind kein Beleg fuer Dauerbetrieb ueber Stunden (Hitze, Speicherfragmentierung); der 60-Minuten-Lauf wurde fuer das Standardmodell nachgeholt:

**60 Minuten `gemma4:e4b`** (2026-11-23, Intervall 12 s, Rohdaten `~/Projekte/adc-model-bench/dauerlast60/`): 300 Anfragen, **0 Fehler**, tok/s Median 183 (P10 160, Min 158), erstes Viertel 180 gegen letztes Viertel 187 (kein Abfall), GPU 100 %, Temperatur danach 55 Grad.

**60 Minuten `qwen3.5:4b` und `gemma4:12b`** (2026-11-24, Intervall 12 s, Rohdaten `~/Projekte/adc-model-bench/dauerlast60b/`): je 300 Anfragen, **0 Fehler**, `stop_reason` „Zeit abgelaufen", GPU 100 % bei jeder Messung, kein Abfall zwischen erstem und letztem Viertel.

| Modell | Median tok/s | P10 | Min | Max | 1. Viertel | 4. Viertel |
|---|---|---|---|---|---|---|
| `qwen3.5:4b` | 142,0 | 140,6 | 135,2 | 143,2 | 141,3 | 142,2 |
| `gemma4:12b` | 122,1 | 107,5 | 102,5 | 132,6 | 122,2 | 122,0 |

Hinweis: die `ps_end`-VRAM-Werte dieser Läufe (3,4 bzw. 1,08 GiB) sind wie oben unbrauchbar, weil das Modell beim Messpunkt schon entladen wird; massgeblich sind die Runde-3-Werte (4,6 bzw. 9,1 GiB). Damit ist der letzte Dauerlast-Restpunkt aus AK-P geschlossen.

## 6. Entscheidung
Angenommen durch Hakan (2026-11-23): **Option B**. `gemma4:e4b` (ceo, project_management, qm, admin_security, operations), `qwen3.5:4b` (development, testing_simulation, research_innovation), `gemma4:12b` (finance_controlling). `second_brain_knowledge`: kein Modell erfuellt das Quellen-Kriterium, Betrieb nur mit Quellenpflicht und menschlicher Pruefung. Nur lokal (T0). Der 60-Minuten-Dauerlauf ist am 2026-11-24 fuer alle drei Modelle nachgeholt (siehe §5).

**Vermerk 2026-11-24 (Pruefung, keine Aenderung).** Auf Hakans Wunsch ("mache mit dem naechsten Punkt weiter") nachgeprueft, Entscheidung unveraendert:

- `services/adc-core/src/router/classes.rs`: `Purpose::Default => "gemma4:e4b"`, `Fast => "qwen3.5:4b"`, `Embed => "bge-m3"`; `qwen3.5:9b` kommt in `services/adc-core/src/` nicht mehr vor.
- `infrastructure/vm/adc_ollama_agent.py` (`ROLES`): research `qwen3.5:4b`, qm/ceo/project_management `gemma4:e4b`; Materialfragen im Worker `gemma4:12b` (`adc_worker.py`).
- Deploytes Binary (`~/adc-wp1b/bin/adc-core`, sha256 `2913adee…`): ein Klassifizierungslauf schreibt drei `route_decision`/`model_call`-Paare, alle mit `model: gemma4:e4b`, `endpoint: http://10.0.2.100:11434`, `decision: allow`.
- Offen bleibt nur der Holdout gegen die volle Pipeline (AK-O-Rest); der 60-Minuten-Dauerlauf ist seit 2026-11-24 fuer alle drei Modelle belegt.
