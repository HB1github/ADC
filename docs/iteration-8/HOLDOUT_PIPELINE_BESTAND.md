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
2. ~~Ein Runner~~ – **erledigt 2026-11-24**: `tools/holdout_pipeline.py`.

## Zwei Befunde, die den Lauf vorher unbrauchbar gemacht haetten

1. **Endpoint-Allowlist:** `Router::default()` erlaubt nur `http://10.0.2.100:11434` (`HOST_OLLAMA`). Vom Host aus ist die Adresse nicht erreichbar; ein Host-Lauf endet **still** mit `Restricted` (`endpoint_not_allowlisted` bzw. Timeout). Die volle Pipeline laeuft deshalb nur in der VM – der Runner erzwingt das mit `--vm`.
2. **Markdown-Fence:** `gemma4:e4b` antwortet als ` ```json `-Block, der alte Parser machte daraus `model_unparsable` -> jeder Fall `Restricted`. Behoben in `services/adc-core/src/router/classify.rs`, Beleg in [KLASSIFIZIERER_FENCE.md](KLASSIFIZIERER_FENCE.md).

## Runner

`tools/holdout_pipeline.py` schickt jede Zeile eines Fallsets `{id,label,text}` durch `adc-core` und schreibt `[{id,label,pred}]` im Format von `gate_classify.py`.

```bash
# Regellauf ohne Audit und Modell (zum Einfahren, jedes Dev-Set)
tools/holdout_pipeline.py --cases tests/benchmark/cases_classify.jsonl --out /tmp/rules.json --rules

# Volle Pipeline (Regeln + Probes + Router-Modell), Wegwerf-DB und -Key, in der VM
tools/holdout_pipeline.py --cases <HOLDOUT14>.jsonl --out /tmp/h14.json \
  --db /home/deb/h14/audit.db --key /home/deb/h14/key.hex \
  --vm --binary /home/deb/adc-wp1b/bin/adc-core --gate
```

Eigenschaften, die den einmaligen Lauf schuetzen:

- **VM-Pflicht:** die volle Pipeline laeuft nur mit `--vm`, weil der Router ausschliesslich `http://10.0.2.100:11434` erlaubt. Ohne `--vm` bricht der Runner mit Begruendung ab, statt still lauter `Restricted` zu schreiben.
- **Abbruch bei Fehler:** ein fehlgeschlagener Fall beendet den Lauf mit Exit 2, statt ein Teilergebnis zu schreiben. Ein Holdout wird einmal gemessen.
- **Schutz vor verbrauchten Sets:** die fuenf vorhandenen `tests/benchmark/cases_classify_holdout*.jsonl` werden abgelehnt (bereits gemessen bzw. Dev-Set); `--allow-consumed` nur fuer bewusste Regressionslaeufe. Ein neuer Name wie `holdout14.jsonl` laeuft mit Hinweis durch.
- **Warnung bei Totalausfall:** sind alle Vorhersagen `Restricted`, warnt der Runner (typisch fuer `model_failed`/`model_unparsable`).
- `--gate` haengt `gate_classify.py` an und reicht dessen Exit-Code durch.
- Audit je Fall: `classify` schreibt `classify_decision`/`route_decision`/`model_call` mit `run_id holdout-<id>` in die Wegwerf-Kette.

Beleg in dieser Nacht: Regellauf auf `tests/benchmark/cases_classify.jsonl` (68 Faelle, Dev-Set), 3-Fall-Smoke der vollen Pipeline mit `gemma4:e4b` und ein Dev-Lauf mit Gate; Details im [Nachtlauf-Log](NACHTLAUF.md).

## Aufwand und Risiko

- **Laufzeit:** `adc-core classify` mit Modell braucht pro Fall einen Regelschritt + bis zu zwei Probe-Aufrufe + ggf. einen Modellaufruf. Bei `gemma4:e4b` (~180 tok/s, 5,2 GiB) und 500-900 Faellen ist mit **20-60 Minuten** zu rechnen; bei `MAX_LOADED_MODELS=1` laedt das Modell einmal, danach bleibt es im VRAM.
- **Kosten:** null (nur lokal, Tier 0).
- **Risiko:** Ein Holdout ist nur einmal auswertbar. Wird er ohne vorab festgelegte Schwellen und ohne versiegelten Hash gemessen, ist er als Gate wertlos. Deshalb startet der Lauf erst mit Hakans Entscheidung.

## Empfehlung

1. Hakan legt Umfang und Labeler fuer Holdout 14 fest (Vorschlag: 500-800 Faelle, gleiche Verteilung wie Holdout 13).
2. Set versiegeln: `tools/holdout-seal.sh <faelle.jsonl> --seal docs/iteration-8/HOLDOUT14_SEAL.md` (verweigert einen zweiten Seal, prueft Pflichtfelder, Labels, eindeutige IDs).
3. Vor dem versiegelten Lauf: `tools/todo.sh` pruefen – Binaries muessen identisch sein und die Audit-Kette `OK` zeigen.
4. Lauf einmalig: `tools/holdout_pipeline.py … --vm --gate`; Ergebnis und Gate-Ausgabe in den Seal-Nachtrag.
