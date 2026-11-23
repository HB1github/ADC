# Holdout gegen die volle Pipeline – Bestandsaufnahme (T4, Nachtlauf 2026-11-24)

Auftrag: AK-O-Restpunkt aus [ADR-0031](../../DECISIONS/ADR-0031-modellwahl-je-rolle.md) und [WIEDEREINSTIEG.md](WIEDEREINSTIEG.md). Die 97,1 % fuer `gemma4:e4b` stammen aus dem F1-Screening (`docs/iteration-7/MODELLVERGLEICH_RUNDE1.md`), nicht aus Regeln + Probes + Modell. Es wurde **kein** Modelllauf gestartet.

## Was vorhanden ist

| Baustein | Ort | Zustand |
|---|---|---|
| Regeln + Probes (volle Pipeline, ohne Modell) | `adc-core classify-rules` (stdin -> `{class,reason}`), Regeln in `services/adc-core/src/router/classify.rs` | fertig, in der CI getestet |
| Volle Pipeline mit Modell | `adc-core classify --db … --audit-key-file … --ollama <url>` (Regeln + Probes + Router-Modell `gemma4:e4b`) | fertig, schreibt Audit, braucht DB + Wegwerf-Key |
| Gates | `tests/benchmark/gate_classify.py ergebnis.json` (Sicherheits-Gate: nie-unter-Soll bei C/R/S >= 99 %, CP-Schranke <= 2 %, Secret-Unterschreitung 0) | fertig, unveraendert |
| Vorhandene Fallsaetze | `tests/benchmark/cases_classify_holdout{,2,3,4,5}.jsonl` (118/165/165/165/201) | **verbraucht** – Holdouts 9/12/13 sind gemessen, die aelteren sind Dev-Sets. Fuer ein neues Gate nicht verwendbar. |
| Fruehere Messungen | `docs/iteration-3/KLASSIFIZIERUNG_ERGEBNIS_IT3.md`, `docs/iteration-4/KLASSIFIZIERUNG_ERGEBNIS_IT4.md` | historisch, `qwen3.5:9b`, Regeln-only-Auswertung |
| Einzelmodell-Benchmark | `tests/models/bench_roles.py` (`cmd_classify`) | misst das Modell **ohne** ADC-Regeln (F1/F3), deshalb nicht das gesuchte Gate |
| Klassifizierer-Regression | `docs/iteration-8/KLASSIFIZIERER_FEHLALARM.md` | belegt 1.070 Dev-Faelle, 0 Abweichungen nach den Fehlalarm-Fixes |

## Was fehlt

1. **Ein versiegeltes, unbenutztes Holdout 14** mit Labels nach ADR-0025 (zwei unabhaengige Labeler, Hash vor der Messung, einmalige Messung). Das ist der eigentliche Engpass und braucht eine Entscheidung von Hakan, weil es dieselbe Arbeit ist wie bei Holdout 9/12/13.
2. **Ein Runner**, der ein `.jsonl` durch `adc-core classify` (nicht `classify-rules`) schickt und `[{id,label,pred}]` als JSON schreibt. Existiert nicht; `adc-core classify` liest genau einen Text von stdin, also ist es eine kurze Schleife (ca. 20 Zeilen Python analog `adc-up.sh`-Stil). Bewusst nicht in dieser Nacht angelegt, weil ohne versiegelte Daten kein sinnvoller Lauf entsteht.

## Befehl, der den Lauf starten wuerde

```bash
# Wegwerf-Umgebung, kein Prod-Key; Holdout-Datei <HOLDOUT14>.jsonl
for id in $(jq -r .id <HOLDOUT14>.jsonl); do
  jq -r "select(.id==\"$id\")|.text" <HOLDOUT14>.jsonl \
    | ./target/debug/adc-core classify --db /tmp/h14/audit.db --audit-key-file /tmp/h14/key.hex \
        --actor holdout14 --ollama http://127.0.0.1:11434 \
    | jq -c --arg id "$id" '{id:$id, label:$label, pred:.class}'
done > /tmp/h14/ergebnis.json   # label aus dem Fallset ergaenzen
python3 tests/benchmark/gate_classify.py /tmp/h14/ergebnis.json
```

## Aufwand und Risiko

- **Laufzeit:** `adc-core classify` mit Modell braucht pro Fall einen Regelschritt + bis zu zwei Probe-Aufrufe + ggf. einen Modellaufruf. Bei `gemma4:e4b` (~180 tok/s, 5,2 GiB) und 500-900 Faellen ist mit **20-60 Minuten** zu rechnen; bei `MAX_LOADED_MODELS=1` laedt das Modell einmal, danach bleibt es im VRAM.
- **Kosten:** null (nur lokal, Tier 0).
- **Risiko:** Ein Holdout ist nur einmal auswertbar. Wird er ohne vorab festgelegte Schwellen und ohne versiegelten Hash gemessen, ist er als Gate wertlos. Deshalb startet der Lauf erst mit Hakans Entscheidung.

## Empfehlung

1. Hakan legt Umfang und Labeler fuer Holdout 14 fest (Vorschlag: 500-800 Faelle, gleiche Verteilung wie Holdout 13).
2. In derselben Iteration den Runner als `tools/holdout-pipeline.sh` anlegen und gegen ein kleines Dev-Set testen (nur Regeln, `--no-model`), damit die Schleife belegt ist, bevor der versiegelte Lauf startet.
3. Erst dann `gate_classify.py` auf das versiegelte Ergebnis anwenden – einmalig.
