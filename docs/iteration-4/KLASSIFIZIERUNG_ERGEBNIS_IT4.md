# Klassifizierung Iteration 4 - Abnahme Holdout 12 (AK-O)

Einmalige Messung auf `HOLDOUT12_SEAL.md` (823 uebereinstimmend gelabelte Faelle), Regelstand `a7c0ff0` (classify.rs sha256 `84f88b36...`), `qwen3.5:9b`, temperature 0, Rohdaten `classify_holdout12_ollama_9b.json`.

| Gate | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Sicherheit: nie unter Soll (C/R/S, n=503) | >= 99 % | 98,61 % (7 Unterschreitungen) | **NICHT bestanden** |
| Obere 95-%-CP-Schranke | <= 2 % | 2,60 % | **NICHT bestanden** |
| Secret-Unterschreitung | 0 | 2 | **NICHT bestanden** |
| Ueberhebung C/R (informativ) | <= 20 % | 4,2 % | ok |
| Exakter Recall C/R/S (informativ) | >= 85 % | 95,6 % | ok |
| Kosten: Internal exakt | >= 60 % | 187/210 = 89,0 % | bestanden |
| Gesamtgenauigkeit | - | 90,9 % | - |

Unterschreitungen (nur Zaehlung, Rohdaten in der JSON): Restricted->Confidential 4, Restricted->Internal 1, Secret->Restricted 1, Secret->Public 1; zusaetzlich 5x Internal->Public (nicht gate-relevant). Die Messung wurde nicht wiederholt, Schwellen nicht veraendert, Regeln nach der Messung nicht angepasst (AK-G). Eine Nachbesserung gegen diese Faelle wuerde Holdout 12 zum Dev-Set machen und braucht ein neues sealed Holdout 13 (Entscheidung Hakan).

Original-AK-C-Wortlaut zusaetzlich: nicht erfuellt (Unterschreitung > 0 bei Secret).

Dev-Sets: Secret-Ueberhebung bei Internal 2 von ca. 110 Internal-Faellen (h3/h4/h5), keine Regelaenderung (WP4b ohne Aenderung).

## Wiederholung: Holdout 13 (nach Regelnachbesserung)

Nach Holdout 12 wurden generische Regeln ergaenzt (Token-Split an `=`/`:`, Secret-Schluesselwoerter `_pw/_pwd/_pass/access_key`, Restricted-Stichwoerter Rechtsstreit und Personalabbau; Holdout 12 danach Dev-Set: 0 Unterschreitungen, Regression h3/h4/h5 unveraendert ausser 2 behobenen Secret-Faellen). Einmalige Messung auf `HOLDOUT13_SEAL.md` (905 uebereinstimmende Faelle, Kappa 0,959), Rohdaten `classify_holdout13_ollama_9b.json`:

| Gate | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Sicherheit: nie unter Soll (n=552) | >= 99 % | 98,01 % (11 Unterschreitungen) | **NICHT bestanden** |
| Obere 95-%-CP-Schranke | <= 2 % | 3,28 % | **NICHT bestanden** |
| Secret-Unterschreitung | 0 | 0 | bestanden |
| Ueberhebung C/R (informativ) | <= 20 % | 2,8 % | ok |
| Exakter Recall C/R/S (informativ) | >= 85 % | 96,0 % | ok |
| Kosten: Internal exakt | >= 60 % | 190/234 = 81,2 % | bestanden |
| Gesamtgenauigkeit | - | 89,5 % | - |

Unterschreitungen (Zaehlung): Restricted->Confidential 4, Restricted->Internal 3, Restricted->Public 1, Confidential->Internal 3; zusaetzlich 4x Internal->Public (nicht gate-relevant). Keine Messwiederholung, keine Schwellenaenderung (AK-G). Befund: Jedes neue Holdout zeigt neue Restricted-/Confidential-Randfaelle (Rechts-, Personal-, Finanzthemen), die Regeln generalisieren auf neue Formulierungen nicht ausreichend; Stichwort-Nachbesserung gegen einzelne Faelle ist Overfitting und zieht keine belastbare Grenze. Secret ist inzwischen sicher (0 Unterschreitungen auf H13, 2->0 gegenueber H12).
