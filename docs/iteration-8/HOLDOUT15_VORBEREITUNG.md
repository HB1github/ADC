# Holdout 15: Regressionsset nach dem Prompt-Fix

Stand 2026-11-24. Dieses Set ersetzt Holdout 14 für das Gate. Es ist **kein unabhängiger
Holdout** – die Grenzen stehen in §4.

## 1. Warum ein neues Set

Holdout 14 deckte zwei Lücken auf (`HOLDOUT14_ERGEBNIS.md`): „Auditergebnisse zu Lieferanten"
fehlten im Prompt, obwohl ADR-0025 sie als Confidential führt, und die Selbstbezeichnung
„Internal …" am Satzanfang zog Texte nach Internal. Der Prompt in
`services/adc-core/src/router/classify.rs` wurde entsprechend ADR-0025 ergänzt (kein Bezug auf
einzelne Holdout-Sätze, nur auf die Tabelle):

- Confidential nennt jetzt „Auditergebnisse zu Lieferanten"; Gegenbeispiel ergänzt, dass
  „intern/Internal" im Text oder Dateinamen die Klasse nicht bestimmt.
- `CONF_KW` enthält `audit finding`, `audit report`, `auditbericht`, `auditergebnis`,
  `lieferantenaudit`, `supplier audit` – deterministisch, damit ein Lieferanten-Audit nicht von
  der Modellmeinung abhängt.
- `SENSITIVE_PROBE` fragt zusätzlich nach Auditergebnissen zu Lieferanten.
- `Public` ist im Prompt breiter definiert (Stellenanzeige, Changelog, Veranstaltung mit freiem
  Zugang, Speisekarte, Vereinsbericht, im Bundesanzeiger veröffentlichter Jahresabschluss), weil
  ADR-0025 genau diese Beispiele führt.
- Test `supplier_audit_findings_are_confidential_by_rule` in `services/adc-core/tests/classify.rs`.

## 2. Was am Set anders ist

| | Holdout 14 (V2) | Holdout 15 |
|---|---|---|
| Vorlagen | 26–34 je Bank, nur deutsch/englisch unbalanciert | zusätzlich neue Vorlagen je Klasse, mehr englische |
| Häufigste Vorlagenfamilie | 11 von 66 englischen Confidential-Fällen | höchstens 6 von 600 (1 %) durch `--max-pro-vorlage 8` |
| Überlappung mit dem Vorgänger | – | 0 (`--exclude h14-texts.jsonl`) |
| Seed | 1414 | 1515 |

Erzeugung:

```bash
tools/holdout14_gen.py --out h15-texts.jsonl --seed 1515 --max-pro-vorlage 8 --exclude h14-texts.jsonl
tools/holdout14.py check h15-texts.jsonl --labels
tools/holdout-seal.sh h15-texts.jsonl --seal docs/iteration-8/HOLDOUT15_SEAL.md
```

Verteilung wie vorgeschrieben: Public 90, Internal 150, Confidential 132, Restricted 138,
Secret 90; 180 Grenzfälle (30 %); 300 deutsch/300 englisch; 600 eindeutige Texte.
Seal: `HOLDOUT15_SEAL.md`, `sha256 29fec49d…d12c`.

## 3. Messung

Vorab festgelegt (unverändert wie bei Holdout 14):

```bash
tools/holdout_pipeline.py --cases h15-texts.jsonl --out <ergebnis>.json --db <db> --key <key> \
  --vm --binary <adc-core> --gate
```

Gemessen wird mit dem neu gebauten Binary; erst bei bestandenem Gate wird deployt.

## 4. Grenzen

1. **Kein unabhängiger Holdout.** Die Vorlagen sind nach Sicht der Holdout-14-Fehler entstanden.
   Sie sind aus ADR-0025 formuliert (nicht aus den Fehlersätzen abgeschrieben), aber thematisch
   nah an dem, was in H14 schiefging – insbesondere enthält das Set bewusst Lieferanten-Audits als
   Regressionsschutz.
2. **Einzellabel aus Vorlagen**, wie bei H14: keine zwei unabhängigen Labeler.
3. Das Ergebnis auf H15 sagt „der Fix wirkt und nichts anderes ist kaputt", **nicht** „das System
   klassifiziert freie Texte zu über 90 % richtig". Für AK-O bleibt ein Holdout mit zwei unabhängigen
   Labelern und freien Texten nötig.
