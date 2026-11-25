# Next-Concept Modeling (NCM): geprueft, fuer ADC nicht uebernommen

**Stand 2026-11-25. Entscheidung: nicht einsetzen.** Gemessen, nicht behauptet - Messwerkzeug
`tools/ncm_probe.py`, Rohdaten unten.

## 1. Was NCM ist

Next-Concept Modeling (Stanford Hazy Research + Together AI, arXiv 2610.14162, Oktober 2026, MIT):
zweistufige Textgenerierung. Ein mehrskaliger Residual-VQ-Tokenizer bildet Text als Hierarchie
diskreter Codes ab; ein Transformer sagt diese Hierarchie grob nach fein voraus und erzeugt alle
Positionen einer Ebene parallel. Ergebnis: 10-31x schneller als Diffusionsmodelle bei vergleichbarer
Qualitaet, 4-5x weniger Trainings-Token.

Wichtig fuer die Einordnung: NCM ist eine **Generierungsarchitektur** - eine Antwort auf "wie
erzeuge ich Text schnell", nicht auf "wie entscheide ich richtig" und nicht auf "wie antworte ich
belegt".

## 2. Wo laeuft was - und wo die GPU wirklich sitzt

**Korrektur (2026-11-25):** Die erste Fassung dieses Abschnitts sagte "keine GPU" und meinte damit
nur die VM. Das war irrefuehrend, denn das Projekt nutzt die GPU sehr wohl. Gemessener Aufbau:

| Ort | Befund |
|---|---|
| Host | NVIDIA GeForce RTX 3080, **10 GiB VRAM**, Treiber 595.112.07, CUDA 13.2 (GA102 = Ampere, BF16-faehig) |
| Host-Ollama | `127.0.0.1:11434`, laedt `gemma4:e4b` mit **`100% GPU`** (5.217 MiB belegt), 183 tok/s Median laut ADR-0031 |
| VM | 6 CPUs, 15 GB RAM, **kein GPU-Passthrough** (`keine /dev/nvidia*`), kein PyTorch; erreicht Host-Ollama ueber `guestfwd` auf `10.0.2.100:11434` (gemessen: HTTP 200 in 8 ms) |

Also: **jede** Modellantwort bei uns laeuft auf der GPU - nur eben auf dem Host, hinter Ollama, und
die VM sieht davon nichts. GPU-Passthrough in die VM ist in `docs/iteration-0/hardware_inventory.md`
als `[OFFEN]` vermerkt und war nie noetig.

**Was daraus fuer NCM folgt:** NCM laeuft nicht ueber Ollama, sondern braucht CUDA-PyTorch direkt
am Modell. In der VM gibt es weder GPU noch torch; auf dem Host gaebe es die GPU, aber torch ist
dort ebenfalls nicht installiert (`ModuleNotFoundError: torch`), und ein CUDA-PyTorch-Stack ist eine
mehrere GB grosse neue Abhaengigkeit - die braucht ohnehin Hakans Wort. Die **10 GiB** VRAM reichen
fuer die kleinen NCM-Pruefpunkte (Sudoku 103 MB, XSum 354 MB); die veroeffentlichten Benchmarks
liefen auf einer H100 80 GB, sind also fuer uns nicht direkt uebertragbar.

Die eigentlichen Blocker sind nicht die Hardware, sondern Modell und Aufgabe:

| Punkt | Befund |
|---|---|
| Veroeffentlichte Pruefpunkte | XSum (354 MB + 300 MB Tokenizer), WMT14 De-En (481 + 646 MB), Sudoku (103 + 60 MB), LM1B small/medium/large (390 MB - 2,9 GB), TinyStories, OpenWebText |
| Was die Pruefpunkte koennen | englische Zusammenfassung (XSum), Uebersetzung De-En (WMT14), Sudoku, unkonditionierte Textgenerierung |
| Was wir brauchen | deutschsprachige, anweisungsfolgende Antworten aus Belegen, plus Klassifikation |

Es gibt also **kein Modell zum Anstecken**: kein deutsches Chat-Modell, kein GGUF/Ollama-Pfad, und
ein Modell in der Groessenordnung "LM1B small" beantwortet keine Fragen aus dem Second Brain. Ein
Einbau waere zudem eine schwere neue Abhaengigkeit (torch + CUDA-Kernel) neben dem bestehenden
Ollama-Pfad - das braucht ohnehin Hakans Wort und passt nicht zu ADR-0031, das die Modellwahl ueber
Ollama festlegt.

## 3. Was wir stattdessen geprueft haben: hilft das Prinzip?

Der uebertragbare Gedanke ist coarse-to-fine: erst grob entscheiden, dann fein. Das laesst sich
**ohne** NCM und ohne neue Abhaengigkeit messen - mit unserem Prompt (`SYSTEM` aus
`classify.rs`, zur Laufzeit gelesen, damit nichts auseinanderlaeuft) und unserem Modell
(`gemma4:e4b`), auf den 112 strittigen Faellen aus `h14-streit.md` (Entwicklungsmaterial,
ausdruecklich **nicht** im Holdout - es wurde kein Holdout verbraucht).

Zwei Reihenfolgen:

- `single`: Klassenprompt direkt (so arbeitet die Modellstimme heute)
- `coarse`: erst die vorhandene Ja/Nein-Frage (`SENSITIVE_PROBE`: Geschaeftszahlen/Kundenbezug/
  personenbezogene Daten?), dann der Klassenprompt mit dieser Grobantwort als Hinweis

| Messung | single | coarse |
|---|---|---|
| Faelle | 112 | 112 |
| Antwort im strittigen Paar | 108 | 108 |
| "unsicher" (keine Klasse) | 0 | 0 |
| Median-Latenz | 105 ms | **259 ms** |
| Verteilung | P 39 / I 7 / C 16 / R 49 / S 1 | P 38 / I 8 / C 16 / R 49 / S 1 |

**110 von 112 Faellen identisch**, zwei Aenderungen: `h14-106` Confidential -> Internal (in die
niedrigere Klasse, gegen unsere Regel "bei Zweifel gewinnt die hoehere") und `h14-291` Public ->
Confidential (Sprung ueber zwei Stufen). Kein Gewinn bei der Trefferquote, dafuer 2,5x Latenz -
jeder Aufruf verdoppelt sich, weil die Grobstufe ein eigener Modellaufruf ist.

## 4. Was das ueber unsere Lage sagt

Unser Klassifizierer **ist** bereits coarse-to-fine, nur auf der Entscheidungsebene und in Regeln
statt in Codes: Regelstufe -> Klassenstimme -> gezielte Secret-Stimme -> gezielte
Sensitive-Stimme, jede Stimme darf nur anheben. Das ist mit den Holdouts 14-26 belegt (zuletzt
600/600). Wo die Modellstimme unsicher war, hat nicht eine zweite Modellstufe geholfen, sondern
eine **Regel** - genau deshalb steht in `assistant.py` die deterministische Antwort auf Metafragen
statt einer zweiten Modellrunde.

## 5. Wo NCM fuer ADC spaeter interessant waere

Nicht bei "eine Antwort auf eine Frage" (Latenz ist mit ~0,1-1,8 s kein Engpass), sondern bei
**Massenarbeit**: 600 Testfaelle erzeugen, den ganzen Vault neu klassifizieren, viele Notizen
zusammenfassen. Dort zaehlt Durchsatz, und 10-31x waere relevant. Bedingung: ein
deutschsprachiger, anweisungsfolgender NCM-Pruefpunkt. Den gibt es heute nicht.

## 6. Wiederaufnahme-Kriterien

Erneut pruefen, wenn alle drei Punkte erfuellt sind:

1. ein deutschsprachiges, anweisungsfolgendes NCM-Modell ist veroeffentlicht (oder ein
   NCM-Tokenizer passt nachweislich auf ein bestehendes deutsches Modell),
2. es laeuft auf der Host-GPU (10 GiB, kein Passthrough in die VM noetig) oder als Ollama-GGUF -
   ohne dass eine neue CUDA-PyTorch-Abhaengigkeit daneben installiert werden muss,
3. es gibt eine Massenaufgabe, bei der Durchsatz der Engpass ist.

Dann zuerst `tools/ncm_probe.py` erweitern und auf Entwicklungsmaterial messen - kein Holdout,
keine Produktionsaenderung vor der Messung.

## 7. Belege

```bash
# in der VM, 112 Faelle, beide Modi
python3 tools/ncm_probe.py --mode single --json
python3 tools/ncm_probe.py --mode coarse --json
```

4 Tests (`tests/tools/test_ncm_probe.py`) sichern Parser und Fallformat; die Prompts werden aus
`classify.rs` gelesen und geprueft (Startwort, alle fuenf Klassen) - laeuft der Produktionsprompt
weg, bricht das Werkzeug ab, statt still etwas anderes zu messen.
