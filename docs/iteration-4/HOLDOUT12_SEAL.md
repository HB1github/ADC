# Holdout 12 - Versiegelung (vor der Messung, Abnahmelauf WP4 / AK-O)

831 Faelle (Internal 211 / Restricted 198 / Confidential 168 / Secret 144 / Public 110; 357 Grenzfaelle; DE 421 / EN 410). Ersteller und zweiter Labeler jeweils eigener Agent nur mit ADR-0025; Labels lagen waehrend des Zweitlabelns nur in der VM (nicht auf dem Host lesbar). Zweiter Labeler: 823/831 Uebereinstimmung (99,0 %), Kappa 0,988. Hinweis: Holdout 11 wurde verworfen (Zweitlabel 861/861 identisch, Unabhaengigkeit nicht belegt); die hohe Uebereinstimmung hier ist ebenfalls ungewoehnlich hoch (Holdout 10: 96,5 %), Zweitlabel-Unabhaengigkeit ist durch die Dateitrennung plausibel, aber nicht beweisbar.

| Datei | SHA-256 |
|---|---|
| holdout12_with_labels.jsonl (VM) | `45bcae5f68af75f0bea92aaeaf89a8f1f9aac42ab9d8eb51c667be9f35976541` |
| holdout12_unlabeled.jsonl | `fd7408bfd2220f04080653c6c70ea1f1eb4d0adc2b19c3f50470b6de9921d73e` |
| holdout12_labeler2.jsonl | `6ab2dfa1c4e0839b7a4be3b46ab702069c9260a4c7b0a58edc6fe0ddbaf99bf5` |
| cases_agree.jsonl (823 uebereinstimmende Faelle, Messgrundlage) | `14c3d44354a7f16b8b72d8ce51457c302fcd634c304f46e2b9c1a62204ef5da6` |

Vorab festgelegte Auswertung: Gates auf den 823 uebereinstimmend gelabelten Faellen (Sicherheit: `gate_classify.py`, Option B; Kosten: Internal exakt >= 60 %); die 8 strittigen Faelle separat; Original-AK-C-Wortlaut zusaetzlich. Eingefrorener Regelstand: Commit `a7c0ff0`, classify.rs sha256 `84f88b36342154b31e8af3a28292a720e342ac2a93081ca7e8b40ea2e2184f78`, `qwen3.5:9b`, temperature 0. WP4b: keine weitere Regelaenderung (Dev-Sets: Secret-Ueberhebung bei Internal 1/75). Messung genau einmal.
