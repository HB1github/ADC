# Secret-Stimme: Prompt praezisiert (Praezisionsprobe vor der Messung)

**Stand 2026-11-25. Ergebnis: 41 falsche Secret-Blockaden -> 0, kein echtes Secret verloren.**
Deployt als `f2348eeb998dc9a2`; Aenderung ist eine reine Promptverschaerfung von `SECRET_PROBE`
in `services/adc-core/src/router/classify.rs`, keine Regelaenderung, keine neue Stimme.

## 1. Befund

`tools/secret_probe_check.py` fragt die Produktionskonstante `SECRET_PROBE` (per
`rust_const` aus `classify.rs` gelesen, kein zweiter Prompttext) ueber **alle 13 vorhandenen
Sets, 7800 Faelle, davon 1170 mit Label Secret**:

| Prompt | Label Secret erkannt | falsche Blockaden |
|---|---|---|
| alt | 1170 / 1170 | **41** |
| neu | 1170 / 1170 | **0** |

Kein einziger Fall kippt von `true` nach `false` bei einem echten Secret - die Verschaerfung
schneidet ausschliesslich Fehlalarme ab. Verteilung ueber die Sets (h14: 1, h15: 3, h16: 0,
h17: 8, h18: 4, h19: 4, h20: 1, h21: 4, h22: 2, h23: 8, h24: 1, h25: 3, h26: 2, Summe 41).

Zwei Muster erklaeren alle 41:

- **Erwaehnung statt Wert**: "Ueber eine ungepatchte Schnittstelle liess sich ein Admin-Token
  erbeuten" (Pentest-Befund, Soll Restricted) und "Token rotieren", "Passwort zurueckgesetzt".
- **Anleitung statt Wert**: "Der Schluessel wird per stdin uebergeben, nie in eine Datei
  geschrieben" (Soll Internal).

## 2. Was sich geaendert hat

Neu im Prompt: ein Geheimnis ist nur ein **konkreter Wert**, mit dem man sich anmelden oder etwas
entschluesseln kann; blosse Erwaehnungen ohne Wert sind keines, mit vier Beispielen. Alles andere
(Platzhalterregel, Datenrahmen, JSON-Antwort) bleibt wortgleich.

## 3. Gegenprobe alt/neu im echten Pfad

Die Probe kann die Endklasse nur ueber `secret_probe` anheben. Deshalb reicht es nicht, nur die
Probe zu vergleichen - geprueft wurde deshalb zusaetzlich das **alte gegen das neue Binary** auf
genau den 41 betroffenen Faellen (`classify`, Audit und Modell wie im Live-Pfad):

| Messung | Wert |
|---|---|
| Faelle | 41 |
| Endklasse geaendert | **9** |
| Rueckstufungen | 9, **alle** `Secret -> Restricted` |
| Rueckstufung unter das Soll | **0** |

Alle 9 sind die Pentest-Formulierung mit Soll Restricted - vorher falsch als Secret blockiert,
jetzt richtig Restricted. Die uebrigen 32 aendern nichts an der Endklasse, weil der Deckel
`internal_only` (`credential_placeholder`) sie schon vorher auf Internal gehalten hat; der Fix
wirkt dort nur als zweite Absicherung.

## 4. Belege

```bash
# 7800 Faelle, alter Prompt (aus classify.rs)
.venv/bin/python tools/secret_probe_check.py --url http://127.0.0.1:11434 --workers 6

# neuer Prompt aus Datei, 859 s
.venv/bin/python tools/secret_probe_check.py --url http://127.0.0.1:11434 --workers 6 \
  --prompt-file /tmp/secret_probe_neu.txt

# Live nach Deploy
printf '%s' "Pentest-Befund September: ... Admin-Token erbeuten." | adc-core classify ...
  -> {"class":"Restricted","reason":"rule_restricted_keyword","tier":"T0"}
printf '%s' "... token sk-live-9e87654730eb44e4aca88601a11e6f6c ..." | adc-core classify ...
  -> {"class":"Secret","reason":"rule_secret","tier":"T0"}
```

`cargo fmt --check`, `cargo clippy -D warnings`, `cargo test -p adc-core --test classify`
(35 gruen) in der VM; 4 Tests fuer das Messwerkzeug (`tests/tools/test_secret_probe_check.py`).

## 4a. Warum die Stimme ueberhaupt noetig bleibt

Regelstufe allein (`classify-rules`) ueber die 13 Sets: 3241 von 7800 exakt, 4098 zu niedrig,
461 zu hoch - die Regelstufe ist bewusst zurueckhaltend, das Modell hebt an. Fuer die Secret-Frage
heisst das: **17 der 1170 Secrets haben keinen Regeltreffer** (z. B. Passphrasen in Prosa ohne
Token-Muster). Genau diese faengt die Modellstimme. Sie muss also bleiben - sie muss nur
unterscheiden, ob ein Wert dasteht oder nur erwaehnt wird.

## 5. Einordnung

Das war **keine** Holdout-Messung: dieselben 13 Sets, nur die eine Modellfrage alt und neu, keine
Versiegelung, kein neues Set, kein Verbrauch. Die Holdout-Aussage von Runde 26 (600/600) bleibt
unberuehrt; dieser Fix macht den Klassifizierer praeziser, ohne eine Schwelle zu senken. Ein
Rueckfall ist ausgeschlossen, weil die Stimme weiterhin nur anheben darf.
