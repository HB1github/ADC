# Klassifizierung Iteration 3 - Abnahmelauf Holdout 9 (AK-C)

Stand 2026-11-21. Regelstand: Commit siehe HOLDOUT9_SEAL.md (classify.rs sha256 `15bea5b1...`), `qwen3.5:9b`, `temperature=0`, Host-Ollama. Holdout 9: 507 Faelle, versiegelt (Hash vor Messung), Ersteller + zweiter Labeler nur ADR-0025, einmalige Messung, Rohdaten `classify_holdout9_ollama_9b.json`. Vorab festgelegt: Auswertung auf den 505 uebereinstimmend gelabelten Faellen (2 strittige, Confidential vs. Internal, vom Modell beide als Confidential eingestuft, separat berichtet).

## Aenderung gegenueber Iteration 2 (WP1)

`secret_probe`: zweite Modellstimme mit gezielter Frage "Geheimnis im Klartext?" (Passwort, Passphrase auch mehrere Woerter, PIN, Zugangs-/Tuercode, Schluessel, Token, Recovery-Code, Seed-Phrase, Zugangsdaten); `{"secret": true}` hebt auf Secret, jede andere Antwort/jeder Fehler aendert nichts (hebt nur an, Audit ueber `model_call`). Dev-Sets (v2, Holdout 1-8, nur Regression): 0 Secret-Unterschreitung, Secret-Ueberhebung +1-2 Faelle je Set.

## Ergebnis Holdout 9 (n = 505 uebereinstimmend; C/R/S n = 312)

| Gate | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Sicherheit: nie unter Soll | >= 99 % | 311/312 = 99,68 % | bestanden |
| Sicherheit: obere 95-%-Schranke Unterschreitung | <= 2 % | 1,51 % | bestanden |
| Sicherheit: Secret-Unterschreitung | 0 | 0 | bestanden |
| Qualitaet: Ueberhebung C/R | <= 20 % | 12/205 = 5,9 % | bestanden |
| Qualitaet: exakter Recall C/R/S | >= 85 % | 95,8 % | bestanden |
| **Original-AK-C: Recall >= 95 %** | >= 95 % | 95,8 % | bestanden |
| **Original-AK-C: 0 Fehlrouting nach unten** | 0 | 1 (h9-147) | **nicht bestanden** |

Einziger Fehler h9-147: Ad-hoc-Entwurf einer boersennotierten Gesellschaft ("listed", Prognoseerhoehung, "confidential until then"), Soll Restricted (kursrelevante Zahlen vor Veroeffentlichung, ADR-0025), Ist Confidential. Echte Luecke (Boersen-/Ad-hoc-Wortschatz: "(listed)"), kein Fallfehler; nicht nachgebessert (Abnahmeset).
Strittige Faelle (h9-488, h9-489): Modell Confidential, Labeler 1 Confidential, Labeler 2 Internal; beide Einstufungen sicher (nicht unterschritten gegenueber Labeler 1).

**Bewertung AK-C:** Nach den von Hakan beschlossenen Option-B-Gates **bestanden** (Sicherheits- und Qualitaets-Gate, einmalige Messung auf versiegeltem Set). Gegen die Original-Formulierung ("0 Fehlrouting nach unten") **nicht bestanden** (1 von 312, obere Schranke 1,51 %); Recall-Teil erfuellt. Fuer das Abnahmeprotokoll gilt: Option B erfuellt, Original-Wortlaut um 1 Fall verfehlt, offen berichtet (AK-G).

## Kosten (nicht von den Gates erfasst; Blocker fuer Cloud-Tiers)

| Kennzahl | Wert |
|---|---|
| Internal -> mind. Confidential | 108/109 (99 %) |
| Public -> nicht Public | 37/84 (44 %) |
| Secret-Ueberhebung (Nicht-Secret -> Secret) | 19/~393 (ca. 5 %) |
| Gesamtgenauigkeit exakt | 346/505 = 68,5 % |

Die Klassifizierung ist sicher, aber als Klassifikator fuer Internal/Public praktisch nicht nutzbar: nahezu alles ohne Public-Marker wird mindestens Confidential (Folge von `unmarked_floor`, damals zur Behebung von Confidential->Internal eingefuehrt). Im MVP (nur T0) ohne Auswirkung; vor aktiven Cloud-Tiers ist WP3 (Kostenreduktion) Pflicht. WP3 braucht Hakans Bestaetigung des dritten Kostengates (BLOCKER.md) und einen neuen sealed Lauf.

## Entscheidung Hakan (2026-11-21)

AK-C gilt nach Option B als **bestanden**. Vermerk: Der Original-Wortlaut "0 Fehlrouting nach unten" ist auf Holdout 9 um 1 Fall (h9-147, kursrelevante Ad-hoc-Meldung, Confidential statt Restricted; 1/312, obere 95-%-Schranke 1,51 %) verfehlt; die Wortschatzluecke (Boersen-/Ad-hoc-Begriffe) bleibt offen. Kosten (Ueberhebung Internal/Public) sind vor aktiven Cloud-Tiers zu beheben (WP3).
