# Modellwahl je Rolle - Plan (Entwurf, Iteration 7)

Stand 2026-11-21. Auftrag Hakan: je Rolle die besten kleinen, kostenlosen Modelle (Ollama, Hugging Face, weitere Quellen) finden und in einer Test-Instanz messen; 8 GPUs bei EVREN sind fuer **2026-11-23 12:00-14:00** reserviert (Status "Onaylandi", geschaetzt 288 CR). **Korrektur (Hakan, EVREN-Hinweistext):** Die Reservierung sperrt nur GPU-Kapazitaet, es gibt **keinen SSH-/Serverzugang**; genutzt wird sie ueber einen Trainingsjob (Menue Egitim -> Yeni Egitim), Konsolenausgabe und Prozessverfolgung nur im Browser der Job-Detailseite. Der Slot ist also ein **Trainings**-Slot, kein freier Rechner, und laut Formular nur fuer **Bildmodelle** (siehe Ablauf 2). Kennzeichnung: [FAKT] / [ANNAHME] / [OFFEN].

## Ziel
Fuer jede der 10 Rollen (`AGENTS/*.yaml`) ein belegtes Modell (und ein Ersatz) bestimmen: nachweislich gut genug fuer die Aufgaben der Rolle, lizenzfrei nutzbar, lokal im Tier T0 lauffaehig. Entscheidung per Messung auf ungesehenen Testsaetzen, nicht per Bauchgefuehl oder Leaderboard.

## Grenzen (unveraendert, hart)
- **Auf EVREN (Cloud, Drittland) nur oeffentliche oder synthetische Daten.** Keine Firmendaten, keine Notizen aus dem Second Brain, keine Zugangsdaten, kein Personenbezug. Anbieterbedingungen (Datenspeicherung, Training mit Eingaben, Standort) sind [OFFEN] (Seite nicht ohne Browser lesbar); bis zur Klaerung gilt das erst recht.
- API-Schluessel/Zugangsdaten nie im Repo, nie in Logs, nie bei Agenten (Hakan hinterlegt sie selbst).
- Ergebnis-Modelle laufen **lokal (T0)**; Cloud-Tiers bleiben aus, bis AK-O bestanden ist.
- Lizenz: Apache-2.0/MIT bevorzugt; andere (Community-Lizenzen, Nutzungseinschraenkungen) nur mit ausdruecklicher Pruefung. Nur sichere Gewichtsformate (`safetensors`/GGUF), Hash notieren.
- Neue Modelle auf dem Host nur nach `docs/iteration-0/OLLAMA_FREIGABEPLAN.md` und Hakans Wort (Plattenplatz, Quelle).
- Kosten/Credits sind Hakans Entscheidung; die Reservierung hat er selbst gebucht.
- Lokale Hardware [FAKT]: RTX 3080, 10 GiB VRAM -> praktisch bis ca. 9-10 Mrd. Parameter (Q4); `qwen3.5:9b` braucht ca. 7 GiB.

## Kandidaten (aus Web-Recherche 2026-11-21, [OFFEN] Tags/Lizenzen/Groessen je Modellkarte pruefen; Quellen widersprechen sich teils)
Qwen3.5 / 3.6 (Apache-2.0, im Einsatz: `qwen3.5:9b`, `4b`), Gemma 4 (E2B/E4B/12B, laut Quellen Apache-2.0; groessere MoE-Varianten als Referenz), Ministral 3 (3B/8B/14B, Apache-2.0), Granite 4.2 8B (Apache-2.0; dazu Granite Guardian als Pruef-/Judge-Modell), Phi-4 (14B, MIT), SmolLM3-3B (Apache-2.0), MiniCPM5-2B, weitere Fundstuecke (glm-4.7-flash, nemotron-3.5-lightning) nur mit geprueften Lizenzen. **Referenzdecke** (nur im EVREN-Lauf, nicht fuer den Betrieb): einige groessere offene Modelle (z. B. 30B+), um zu sehen, was Kleine verlieren.

## Rollen -> Faehigkeitsprofile
Statt 10 getrennter Tests messen wir 5 Faehigkeiten (Testsaetze synthetisch/oeffentlich) und gewichten sie je Rolle:

| Faehigkeit | Messung | Rollen (Schwerpunkt) |
|---|---|---|
| F1 Tool-Calling/JSON | Trefferquote, gueltiges JSON (`cases_toolcall.jsonl` erweitern) | ceo, project_management, operations, development |
| F2 Antwort mit Quellen (RAG gegen Dummy-Vault) | Quellenangabe korrekt, Halluzinationsrate, "weiss nicht" bei fehlender Quelle | second_brain_knowledge, research_innovation, qm |
| F3 Klassifizieren/Pruefen | Datenklasse (ADR-0025, auch Restricted-Themen), Luecken/Widersprueche finden | qm, admin_security (auch AK-O-Pilot) |
| F4 Code/Tests | kleine Aufgaben mit automatischer Pruefung (Tests laufen) | development, testing_simulation |
| F5 Zahlen/Tabellen | Auswertung/Rechnen aus Tabellen, Kostenbericht | finance_controlling, operations |

Je Rolle: Gewichtung der Faehigkeiten + harte Ausschlusskriterien (z. B. Halluzinationsrate, Secret-Leak 0, Speed >= 20 tok/s lokal), **vor der Messung festgelegt** (Datei `AUSWAHLKRITERIEN.md`, committed).

## Testsaetze (Holdout-Disziplin wie bei der Klassifizierung)
- Ersteller und Pruefer getrennte Agenten, nur Aufgabenbeschreibung; Dev-Satz (zum Entwickeln) und versiegelter Satz (Hash vorab, eine Messung). >= 100 Faelle je Faehigkeit, DE und EN, ein Teil Grenzfaelle. Automatische Bewertung wo moeglich (JSON-Schema, Quellenabgleich, Tests, Rechenergebnis); sonst Rubrik mit lokalem Judge (Granite Guardian/qwen3.5:9b) plus Stichprobe von Hakan.
- Keine echten Daten; Secrets nur per Platzhalter.

## Ablauf
1. **Bis 2026-11-22 (lokal, kein Cloud-Zugriff):** Harness `tests/models/bench.py` (Ollama-API und OpenAI-kompatible Endpunkte, gleiche Testsaetze, JSON-Ergebnis), Testsaetze F1-F5, Auswahlkriterien, Kandidaten-Check (Lizenz, Groesse, Tags), Download-/Startskript fuer die EVREN-Instanz. Test-Instanz = diese Messumgebung (lokal in der VM gegen Host-Ollama, gleiches Skript spaeter auf EVREN).
2. **EVREN-Reservierung 2026-11-23 (8 GPUs, 2 h): fuer Sprachmodelle nicht nutzbar [FAKT, Screenshot 2026-11-21 23:26].** Das Formular "Egitim Baslat" bietet nur **Bildmodelle**: Aufgaben Nesne Tespiti (Objekterkennung), Segmentasyon, Siniflandirma (Bildklassifizierung), Poz Tahmini, Dondurulmus Kutu; Modellfamilien YOLO26/11/v10/v9/v8, RT-DETR, RF-DETR, D-FINE; Projekt -> Veri Seti (Datensatz) -> Version. Kein LLM-Fine-Tuning und keine Textklassifizierung sichtbar; der Slot kann weder die Rollenmodelle noch den AK-O-Pilot trainieren. Optionen: (a) Reservierung nicht nutzen bzw. wenn moeglich stornieren/erstatten lassen (Hakan, Bedingungen unbekannt), (b) nur falls ADC einen Bild-Anwendungsfall bekommt (z. B. Dokument-/Screenshot-Erkennung), (c) im Menue pruefen, ob es einen LLM-Bereich gibt (laut Berichten: Inferenz ueber 11 offene LLMs per Credits, kein Training).
   **Modellwahl und Training laufen deshalb ohne EVREN-GPUs:** Vergleich lokal auf der RTX 3080 (Kandidaten bis ca. 9-10 Mrd. Parameter, Ollama) und fuer groessere Referenzmodelle ggf. ueber die EVREN-LLM-API (nur Public/synthetisch, Bedingungen vorher klaeren). Feinabstimmung (LoRA/QLoRA) fuer AK-O: lokal auf der RTX 3080 nur fuer kleine Modelle (<= ca. 4B) praktikabel, oder bei einem Anbieter mit LLM-Training (EU-Standort, Auftragsverarbeitung) - Entscheidung Hakan; ohne neue Pakete geht es in der offline VM nicht (Abhaengigkeits-ADR noetig).
3. **Danach lokal:** Top-3 je Rolle auf der RTX 3080 (Tempo, VRAM, Stabilitaet, Dauerlast), Entscheidungsvorlage (Matrix Rolle x Modell), ADR "Modellwahl je Rolle" (Hakan entscheidet). Optional spaeter: LoRA-Feinabstimmung nur auf Public/synthetischen Daten, Pilot AK-O (Restricted-Themen).

## [OFFEN] - Fragen an Hakan
1. EVREN-Reservierung: stornieren/erstatten lassen oder anders nutzen? Gibt es im linken Menue einen LLM-Bereich (Training oder nur Inferenz)? Bedingungen/Datenschutz (Text oder Links)?
2. Modelle fuer den lokalen Vergleich auf den Host-Ollama laden (Plattenplatz/Quellen nach `OLLAMA_FREIGABEPLAN.md`)? Empfehlung: die 3-4 vielversprechendsten Kandidaten (Gemma 4 E4B/12B, Ministral 3 8B, Granite 4.2 8B, Phi-4) neben `qwen3.5:9b`.
3. LLM-Training (AK-O-Pilot, Rollen-Adapter): bei einem Anbieter mit LLM-Training oder lokal klein? Oder zuerst nur die Modellwahl ohne Training.
