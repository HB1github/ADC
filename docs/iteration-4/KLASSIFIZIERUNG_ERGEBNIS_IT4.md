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
