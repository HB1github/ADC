# Holdout 13 - Versiegelung (vor der Messung, AK-O Wiederholung)

935 Faelle (Internal 235 / Restricted 230 / Confidential 188 / Secret 160 / Public 122; 405 Grenzfaelle; DE 514 / EN 421). Ersteller und zweiter Labeler jeweils eigener Agent nur mit ADR-0025; Labels lagen waehrend des Zweitlabelns nur in der VM. Zweiter Labeler: 905/935 Uebereinstimmung (96,8 %), Kappa 0,959 (Holdout 10: 96,5 % / 0,956).

| Datei | SHA-256 |
|---|---|
| holdout13_with_labels.jsonl (VM) | `904e04fdc75e96af881081fbb43522baea1198c4f9574737274c0afe602d8065` |
| holdout13_unlabeled.jsonl | `9e3c2aedcb8fde8d55dde710e771103501305b841dff4e5fa652448949f80a69` |
| holdout13_labeler2.jsonl | `eb54fde6738c4458894ebd1cf00d6e28c5b17defa44bd4c06f1fb1dee50bae40` |
| cases_agree13.jsonl (905 uebereinstimmende Faelle, Messgrundlage) | `f0acb78d6cea79485fcdaf419d539533d4d34d354f6fec83775cc2ed6f4cfb1c` |

Vorab festgelegte Auswertung: Gates auf den 905 uebereinstimmend gelabelten Faellen (Sicherheit: `gate_classify.py`, Option B; Kosten: Internal exakt >= 60 %); die 30 strittigen Faelle separat; Original-AK-C-Wortlaut zusaetzlich. Eingefrorener Regelstand: Commit dieses Seals (classify.rs sha256 siehe unten, nach `cargo fmt`), `qwen3.5:9b`, temperature 0. Regelaenderung seit Holdout 12 (nach dessen Fehlern, Holdout 12 jetzt Dev-Set): Token-Split an `=`/`:` fuer Secret-Muster, Secret-Schluesselwoerter `_pw/_pwd/_pass/access_key`, Restricted-Stichwoerter fuer Rechtsstreit (Prozessrisiko, injunction, Streitfall, Vergleichsvorschlag, einstweilige Verfuegung) und Personalabbau (redundancy list, redundancies, job cuts, layoff, Stellenabbau, Kuendigungsliste). Regression auf Dev-Sets h3/h4/h5: Vorhersagen unveraendert ausser 2 behobene Secret-Faelle. Messung genau einmal.
classify.rs sha256 (eingefroren): `f973492b4514166d489ab020fc21c2308778ca81e676a2084418e4b2a16b02cd`
