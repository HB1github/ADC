# Klassifizierung: Vorschlaege zu den offenen Punkten (zur Diskussion)

Stand 2026-11-21. Status: Entwurf, keine Entscheidung. Jeder Punkt: Problem, Optionen, Empfehlung. Recherche (Quellen am Ende) ist sekundaer (Anbieter-Blogs, Papers); sie stuetzt die Richtung, ersetzt aber keine eigene Messung.

## Kernbefund der Recherche

- Etablierte Praxis ist **hybrid**: guenstige deterministische Regeln zuerst, Modell nur fuer unklare Faelle, Ziel hoher Recall bei tragbarer Falsch-Positiv-Rate. Das entspricht `classify.rs`.
- Microsoft warnt ausdruecklich, dass benachbarte Stufen wie "Confidential"/"Restricted" Nutzer raten lassen; gute Schemata haben wenige, klar abgegrenzte Stufen mit Beispielen. Eine autoritative Grenze gibt es nicht, jede Organisation definiert sie selbst (ISO 27001 A.5.12 schreibt nur ein Schema vor, keine Namen). Das bestaetigt, dass ADR-0025 der richtige Hebel war.
- Fuer Modell-Unsicherheit sind **Konfidenz + Abstention/Eskalation** und **Einigkeit mehrerer Pruefer** (Ensemble-Agreement) als Deferral-Signal Stand der Technik; Schwellen werden auf einem Kalibrierset festgelegt und auf einem getrennten Testset bestaetigt. Selbstberichtete LLM-Konfidenz ist nicht kalibriert (Rang statt Absolutwert nutzen).

## 1. Messgroessen: "exakter Recall >= 95 %" ersetzen

Problem: Die Kennzahl mischt zwei Dinge: Sicherheit (nie zu niedrig) und Kosten (zu hoch eingestuft = unnoetig T0/HITL). Ueberhebung Confidential -> Restricted senkt den "exakten" Recall, ist aber fail-closed. Zudem ist "0 Fehlrouting" auf n ~ 200 nicht beweisbar: 0 von 201 heisst mit 95 % Sicherheit nur "Rate <= ca. 1,5 %" (Rule of three: 3/n).

Optionen:
- A: Status quo (exakt >= 95 %, 0 nach unten). Streng, aber vermischt und nicht statistisch sauber.
- B (Empfehlung): zwei getrennte Gates. **Sicherheits-Gate:** Anteil "nie unter Soll" bei C/R/S >= 99 %, obere 95-%-Schranke (Clopper-Pearson) der Unterschreitungsrate <= 2 % auf dem sealed Holdout, Secret-Unterschreitung = 0 (deterministisch pruefbar). **Qualitaets-Gate:** Ueberhebung (zu hoch) <= 20 % der C/R-Faelle und exakter Recall >= 85 %, nur als Kostenmetrik, nicht als Abnahmeblocker.
- C: Gates nach Datenklasse (Secret/Restricted strenger als Confidential).

Entscheidung Hakan: A, B oder C; Schwellenwerte.

## 2. Offene Fehler (Pentest-Befund, Ueberhebung Confidential -> Restricted)

- Pentest/Schwachstelle mit Ausnutzungspfad: Regel "Pentest/Schwachstelle/Exploit + prod/Kundenportal/konkrete Angabe" -> Restricted (ADR-0025 nennt es bereits). Klein, deterministisch. Empfehlung: umsetzen, ohne Anpassung an h5-080 selbst (generisch formulieren, danach Holdout 6).
- Ueberhebung durch das Modell (v2: 25 von 29 Abweichungen): Optionen (a) Prompt mit je 1-2 Gegenbeispielen je Klasse (Few-Shot, B2B-Zahlen ohne Person = Confidential), (b) Modell darf nur eine Stufe anheben (Regel gibt Basis, Modell max +1), (c) Ueberhebung hinnehmen (siehe Punkt 1B). Empfehlung: (a)+(c); (b) nur, wenn Gate-Kosten zu hoch.
- Falsch-Sicherheit durch Negation/Platzhalter bleibt Modellaufgabe; kein Regelausbau dafuer.

## 3. Altsets (v2, Holdout 1-4) relabeln

Problem: vor ADR-0025 gelabelt; ein Teil der "Fehler" sind Labelfehler nach neuer Definition.
Optionen: (A) ich relabele selbst (befangen, kenne Regeln); (B, Empfehlung) ein unabhaengiger Agent labelt ohne Einsicht in Vorhersagen/Regeln strikt nach ADR-0025, Abweichungen vom Altlabel werden als Feld `label_v1` bewahrt und nur bei klarem ADR-Bezug uebernommen, Hakan prueft eine Stichprobe (z. B. 30 Faelle); (C) Altsets nur noch als Entwicklungsset ohne Abnahmewert.
Empfehlung: B, danach die Altsets (688 Faelle) als Dev/Regressionssuite, nicht als Beleg.

## 4. Holdout 6 / Abnahmeprozess

Regel: Jedes Holdout zaehlt nur einmal; danach Dev-Set. Verbesserung: **sealed Holdout** - Datei wird von einem Agenten erstellt, SHA-256 in `docs/iteration-2/` committet, Datei selbst erst zur Messung ins Repo; Messung nur einmal je Regelstand (Regelstand-Hash/Commit im Ergebnis). Groesse >= 300 Faelle (obere 95-%-Schranke bei 0 Fehlern ca. 1 %); Labeler bekommt nur ADR-0025, zwei unabhaengige Labeler fuer Grenzfaelle (Cohen's Kappa als Mass der Definitionsschaerfe, Ziel >= 0,8; darunter ist die ADR unscharf, nicht das Modell).
Entscheidung Hakan: Aufwand (zwei Labeler) ok?

## 5. Modellseitige Staerkung (optional, nach 1-4)

- Zweite Stimme: 9b mit zweitem Prompt/Seed oder zweitem Modell; bei Uneinigkeit hoehere Klasse (Ensemble-Agreement als Eskalation). Kosten: doppelte Latenz (aktuell ca. 0,1 s/Fall auf Host-GPU, vertretbar).
- Konfidenz aus Token-Logprobs (Ollama) statt Selbstauskunft, Schwelle auf Kalibrierset festlegen, Abstention -> Restricted (existiert als `Unknown`).
- Groesseres Modell nur, wenn VRAM-Budget es erlaubt (9b belegt ca. 7 GiB; Modelle nur nach Benchmark/ADR, nie 4b fuer Klassifizierung).
Empfehlung: erst Punkte 1-4; zweite Stimme nur, wenn das Sicherheits-Gate sonst nicht haelt.

## 6. Verdrahtung in `Router::route`

Optionen: (A, Empfehlung) `route` ruft `classify` Pflicht auf, `effective = max(declared, classify)`; Restricted/Secret -> nur T0, Confidential -> T0 ausser Freigabe, bei Klassifizierungsfehler Restricted (existiert). Audit `classify_decision` verknuepft mit `model_call` (run_id). (B) nur beratend (Warnung, kein Block) - nicht empfohlen, da Sicherheitsfunktion. (C) Flag je Agent, Default an.
Risiko: Ueberhebung kostet Cloud-Faelle; deshalb erst nach Entscheidung Punkt 1. Aufwand klein (ein Aufruf, Tests).

## 7. ADR-0025 formal beschliessen

Offen: Tier je Klasse, B2C-Pauschal-Restricted, B2B-Kontakt. Namensfrage: Microsoft-Hinweis zu "Confidential/Restricted" -> optional umbenennen ("Restricted" -> "Highly Confidential" oder Stufen nummerieren C1/C2), Aenderung ist rein kosmetisch, aber reduziert Nutzer-Verwechslung. Empfehlung: Namen behalten (Code/Tests/Audit nutzen sie), Tabelle + Beispiele im Prompt und in Nutzerdoku.

## Vorgeschlagene Reihenfolge

1. Entscheidung Punkt 1 + 7 (Hakan). 2. Pentest-Regel + Prompt-Gegenbeispiele (Punkt 2). 3. Relabeling unabhaengig (3). 4. Sealed Holdout 6 (4), einmalige Messung. 5. Verdrahtung (6). 6. Optional zweite Stimme (5).

## Quellen

- https://learn.microsoft.com/compliance/assurance/assurance-data-classification-and-labels (Taxonomie, Hinweis Confidential/Restricted)
- https://globalmicro.co.za/controls/a-5-12/ (ISO 27001 A.5.12, Beraterseite)
- https://www.paloaltonetworks.com/blog/cloud-security/data-classification-ai-era/ , https://www.proofpoint.com/us/blog/dspm/improving-accuracy-a-smarter-approach-to-data-classification (hybride Pipelines, Vendor)
- https://arxiv.org/pdf/2407.18370 (Trust or Escalate, kalibrierte Schwellen), https://arxiv.org/html/2502.19335v3 (Cascades/Konfidenz), https://arxiv.org/pdf/2610.31657 (Abstention bei Klassifikation)
