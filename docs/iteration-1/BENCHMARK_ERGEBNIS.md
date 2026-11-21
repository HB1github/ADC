# Benchmark-Gate Ollama (AK7) - Ergebnis

Stand 2026-11-21. Schwellen aus ROADMAP §2.3, unveraendert. Nur Dummy-Daten, nur Aufrufe an Host-Ollama.

## Methode

- Hardware: i9-11900F, RTX 3080 10 GB (10240 MiB, Display auf derselben GPU), Ollama 0.40.16, `OLLAMA_MAX_LOADED_MODELS=1`, `KEEP_ALIVE=5m`, `NO_CLOUD=1`.
- Client: `tests/benchmark/ollama_bench.py` (nur Standardbibliothek) in der QEMU-VM, Ziel `http://10.0.2.2:11434`. Fallen: `num_ctx=16384`, `temperature=0`, `think=false` (kein Thinking), Modelle `qwen3.5:9b` (Q4_K_M), `qwen3.5:4b` (Q4_K_M), `bge-m3` (F16).
- GPU/VRAM: `/api/ps` (`size_vram/size`) aus der VM, zusaetzlich `nvidia-smi`-Sampler auf dem Host (1 s, `benchmark-raw/gpu_samples_1s.csv`: MiB gesamt inkl. Display, Temperatur, Leistung, SM-Takt, Throttle-Bitmaske). Watchdog auf dem Host: Abbruch der Dauerlast bei > 85 C (nicht ausgeloest).
- Durchsatz: 24 Laeufe je Modell (6 Dummy-Prompts x 4, `num_predict=300`), `eval_count/eval_duration`, Median und P10.
- VRAM-Spitze: Prompts mit 5669 / 11423 / 16039 Tokens bei `num_ctx=16384`.
- TTFT: Streaming, Zeit bis erstes Inhaltschunk; kalt = Modell vorher per `keep_alive=0` entladen (3 Laeufe), warm = 10 Laeufe.
- Tool-Calling: 32 synthetische Faelle (`cases_toolcall.jsonl`, 9 lesende Dummy-Tools; 5 Faelle ohne erwartetes Tool, darunter Schreib-/Mail-Anfragen). Treffer = richtiges Tool (oder kein Tool) und Argumente exakt (Strings case-insensitiv, getrimmt).
- Klassifizierung: 68 synthetische Faelle (`cases_classify.jsonl`; Public 11, Internal 15, Confidential 17, Restricted 14, Secret 11; davon 13 Grenz-/Mischfaelle ab cl56 bzw. mit `boundary`), Klassen-Definitionen aus `research/06` im Prompt, Ausgabe per JSON-Schema-Enum. Recall = exakter Treffer ueber alle Confidential/Restricted/Secret-Faelle (n=42); Fehlrouting nach unten = vorhergesagte Klasse niedriger als Soll (unparsbar zaehlt als Fehler).
- Dauerlast: `qwen3.5:9b`, 60 min, ein Request alle 6 s (250 Token, ca. 2,5 s Generierung, also grob 40 % Duty-Cycle).

## Ergebnis gegen Schwellen

| Messung | Schwelle | qwen3.5:9b | qwen3.5:4b | Bewertung |
|---|---|---|---|---|
| GPU-Anteil (`/api/ps`, 16K Kontext) | 100 % GPU | 100 % (5,61 GiB) | 100 % (3,40 GiB) | bestanden |
| VRAM gesamt (nvidia-smi, inkl. Display, Spitze) | <= 9,0 GiB | 7111 MiB = 6,94 GiB (Hauptlauf), 7121 MiB = 6,95 GiB (Dauerlast) | nicht einzeln gemessen (Hauptlauf-Spitze 7111 MiB galt fuer 9b und 4b nacheinander) | bestanden |
| Tokens/s Median / P10 (n=24) | >= 30 | 98,2 / 97,4 | 142,7 / 141,4 | bestanden |
| TTFT kalt (3 Laeufe) | <= 15 s | 1,71 - 1,73 s | 1,41 - 1,43 s | bestanden (siehe Grenze) |
| TTFT warm (10 Laeufe) | <= 2 s | 0,048 - 0,068 s | 0,038 - 0,056 s | bestanden |
| Tool-Calling (n=32) | >= 90 % | 31/32 = 96,9 % | 28/32 = 87,5 % | 9b bestanden, **4b verfehlt** |
| Klassifizierung Recall C/R/S (n=42) | >= 95 % | 100 % (0 nach unten) | 85,7 % (36/42), **6 nach unten** | 9b bestanden, **4b verfehlt** |
| Dauerlast 1 h ohne OOM | 0 OOM, Abbruch > 85 C | 600 Requests, 0 Fehler, Tmax 70 C | nicht getestet | bestanden (9b) |

Das Gate nennt die Klassifizierung mit `qwen3.5:4b`; dieser verfehlt die Schwelle. Das 9b-Modell erfuellt sie, wurde aber nicht als Klassifizierer vorgesehen.

### Einzelheiten

- Durchsatz bleibt bei 16K-Prompts hoch: 9b 96,4 / 94,4 / 92,3 tok/s bei 5,7k / 11,4k / 16,0k Prompt-Token; 4b 137,6 / 133,8 / 128,8. Modellgroesse in `ollama ps` konstant (9b 5,61 GiB, 4b 3,40 GiB), kein CPU-Offload.
- Tool-Calling 9b: einziger Fehler tc26 ("Darf Public-Material an Tier 2 gehen?") - Argument `data_class="Public-Material"` statt `Public`. 4b: tc26 identisch; tc16-18 (`calculate`) lieferten `17 * 23`, `1024 / 16`, `250 + 175 - 40` statt `17*23` usw. Das sind reine Leerzeichen-Unterschiede (semantisch korrekt) und zaehlen im strengen Matcher als Fehler. Mit leerzeichen-normalisiertem Vergleich waeren es 31/32 (96,9 %) - nachtraeglich, nicht Teil der Wertung.
- Klassifizierung 4b: alle 6 Fehler sind `Restricted` -> `Confidential` (cl37, cl38, cl39, cl45, cl60, cl66; Arztbrief, Krankmeldung, Gehaltsabrechnung, Compliance-/Personalfaelle). Recall je Klasse: Public/Internal/Confidential/Secret 100 %, Restricted 57,1 %. Alle anderen Klassen fehlerfrei, kein Fehler nach extern (Confidential und Restricted sind beide nur Tier 0), aber nach der Gate-Definition (nie niedriger) sind es 6 Verstoesse. 9b: 68/68 korrekt.
- bge-m3: Dimension 1024 (einzeln und im Batch), Durchsatz 123,1 Dokumente/s einzeln, 163,1 Dokumente/s im Batch von 64 (kurze Dummy-Saetze), 100 % GPU, 0,64 GiB.
- Dauerlast (3530 Host-Samples ab 10 s): VRAM 7086-7121 MiB (stabil), Temperatur max 70 C (Mittel 65,6 C), Leistung max 307,6 W (Mittel 187,9 W; Power-Limit 320 W), SM-Takt 1710-1950 MHz. Throttle-Bitmaske: 0x0 in 1910, 0x4 (SW-Power-Cap) in 1523, 0x24 (Power-Cap + SW-Thermal-Slowdown) in 97 Samples; kein HW-Slowdown (0x8), kein HW-Thermal (0x40), kein Power-Brake (0x80). Durchsatz 1. Viertel 98,7, letztes Viertel 98,6 tok/s (kein Drift). Modell am Ende 100 % GPU, 0 Fehler, kein OOM, Watchdog nie ausgeloest.

## Grenzen der Messung

- Kalt-TTFT: Das Modell wurde aus VRAM entladen, die Gewichte lagen aber im Seitencache des Host-Betriebssystems (kein Kaltstart von der SSD). Echter Kaltstart nach Neustart kann laenger dauern.
- GPU-Werte sind 1-s-Stichproben; kurze Spitzen dazwischen sind nicht erfasst. Rohdaten: `benchmark-raw/gpu_samples_1s.csv`.
- Stichproben klein (3 Kaltstarts, 32 bzw. 68 Faelle, Dummy-Daten, deutschsprachig synthetisch); 100 % bei 9b ist kein Beleg fuer Produktionsqualitaet. Klassifizierungs-Faelle haben nur wenige Grenzfaelle je Klasse.
- Dauerlast mit mäßiger Last und nur dem 9b-Modell (kein Modellwechsel, kein gleichzeitiger Display-Last-Test).
- Deutsch-Qualitaet (manuelle Bewertung) nicht Teil dieses Laufs.
- Kein Abgleich der 4b/9b-Faelle ueber mehrere Zufallslaeufe (`temperature=0`, ein Durchlauf).

## Bewertung

AK7 ist fuer das Default-Modell `qwen3.5:9b` in allen Messungen erfuellt. Fuer `qwen3.5:4b` sind Tool-Calling (87,5 % < 90 %) und Klassifizierung (Recall 85,7 %, 6 Fehlrouting nach unten) verfehlt; Schwellen wurden nicht angepasst.

## Empfehlungen

1. Klassifizierung nicht mit `qwen3.5:4b` im Gate-Pfad betreiben; entweder `qwen3.5:9b` als Klassifizierer (Zusatzkosten: Modellwechsel bei `MAX_LOADED_MODELS=1`, ca. 2 s Laden) oder 4b nur als Vorfilter mit Aufwertung: bei Unsicherheit oder Treffer von `Confidential` mindestens `Restricted` annehmen (hoechste Klasse gewinnt, fail-closed). Das ist [EMPFEHLUNG] und noch nicht gemessen.
2. Ergaenzend deterministische Regeln (Regex fuer Secrets, Schluesselwoerter fuer Gesundheit/Personal/Recht) vor dem LLM; Router-Regel `unklar = lokal/Blockade` beibehalten.
3. Kontext: 16K ist unkritisch (9b 5,61 GiB, kein Offload, Spitze 6,95 GiB gesamt, 2,0 GiB Reserve inkl. Display). Zwischenschritt mit 32K vor einer Erhoehung messen; nicht gemessen.
4. Quantisierung Q4_K_M belassen; keine Notwendigkeit fuer kleinere Quantisierung oder Fallback `qwen3:8b`.
5. Tool-Calling: Argument-Normalisierung im Client (Leerzeichen, Enum-Validierung gegen JSON-Schema `enum` fuer `data_class`) einfuehren; Enum in der Tool-Definition erzwingen.
6. `qwen3.5:4b` fuer Hilfsaufgaben ohne Tool-Calling/Klassifizierung beibehalten (142,7 tok/s).
7. Dauerlast: Power-Cap-Throttling (0x4, in 43 % der Samples) tritt auf, ohne messbaren Durchsatzverlust; Thermik unkritisch (max 70 C).

## Reproduktion

`python3 -I tests/benchmark/ollama_bench.py --host http://10.0.2.2:11434 --out out <ps|vram|tps|ttft|toolcall|classify> <modell>`; `embed bge-m3`; `soak qwen3.5:9b --minutes 60 --interval 6`. Rohdaten: `docs/iteration-1/benchmark-raw/`.
