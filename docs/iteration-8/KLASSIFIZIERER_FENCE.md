# Klassifizierer: Markdown-Fence macht jede Antwort unlesbar (2026-11-24)

**Befund (Nachtlauf):** Nach dem Router-Default-Wechsel auf `gemma4:e4b` (ADR-0031, `e11fed3`) antwortet das Modell im Klassenlauf als Markdown-Block:

````
```json
{
"class": "Public"
}
```
````

`parse_answer` versuchte zuerst `serde_json::from_str` auf der ganzen Antwort, fiel dann auf `trim_matches(nicht-alphanumerisch)` zurueck. Aus dem Fence-Text wurde so `json class Public`, also `model_unparsable`. Ergebnis: **jede** Klassifizierung mit Modell endete als `Restricted/model_unparsable` (fail-closed, aber unbrauchbar – alles wird blockiert, und der Fehlalarm aus `KLASSIFIZIERER_FEHLALARM.md` ist damit nur die Spitze).

Dasselbe galt fuer die Probes (`flag_probe` -> `None` -> fail-closed `Confidential`), weil dort `serde_json::from_str` direkt auf der Antwort lief.

**Beleg vor der Korrektur** (VM, echtes `gemma4:e4b`):

```
case 1: {"class":"Restricted","reason":"model_unparsable","tier":"T0"}
case 2: {"class":"Restricted","reason":"model_unparsable","tier":"T0"}
case 3: {"class":"Restricted","reason":"model_unparsable","tier":"T0"}
```

**Korrektur** (`services/adc-core/src/router/classify.rs`): neuer Helfer `json_object()`, der zuerst echtes JSON parst und sonst den Teil zwischen erstem `{` und letztem `}` nimmt. `parse_answer` und `flag_probe` nutzen ihn. Keine Regel, keine Schwelle, kein Prompt und kein Modell geaendert – nur die Auswertung der Modellantwort.

**Pruefung:**
- Neuer Test `markdown_fenced_json_answer_is_parsed` (Fence mit und ohne Vor-/Nachtext); `cargo test -p adc-core --test classify` -> **25 passed**, `fmt --check` und `clippy -D warnings` gruen.
- Live nach der Korrektur (VM, frisch gebautes Binary `~/adc-build-it8/target/debug/adc-core`, **nicht** deployt):

```
case 1: {"class":"Public","reason":"no_rule","tier":"T0"}
case 2: {"class":"Public","reason":"no_rule","tier":"T0"}
case 3: {"class":"Public","reason":"no_rule","tier":"T0"}
```

**Offen:** ~~Das Binary in `~/adc-wp1b/bin` ist noch der Stand ohne diese Korrektur.~~ **Erledigt 2026-11-24:** deployt nach Freigabe durch Hakan.

- Backup: `~/adc-wp1b/bin/adc-core.pre-sync-20261124`.
- Hash identisch an beiden Stellen: `2913adeea8343997` (`~/adc-wp1b/bin/adc-core` = VM-Build = Host-`target/debug/adc-core`).
- Audit-Kette danach `OK: 571 entries verified`, Broker neu gestartet (`pid 73620`).
- Live-Beleg mit dem deployten Binary (VM, Wegwerf-Key): Public-Fall -> `{"class":"Public","reason":"no_rule"}`, Passwortfall -> `{"class":"Secret","reason":"rule_secret"}`.
- Voller Agentenpfad (`adc_audited_run.py --role research`, 8 Audit-Eintraege, Kette `OK`): `classify_decision` mit `class: Internal`, `class_reason: model_raised`, `run_end exit 0`. Vor dem Fix waere hier `Restricted/model_unparsable` gestanden.

**Grenze:** Andere Antwortformate (Fließtext mit Klassenwort, mehrere JSON-Objekte) sind nicht abgedeckt; mehrere Objekte wuerden weiterhin als unparsbar gelten.
