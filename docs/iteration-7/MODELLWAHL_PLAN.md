# Modellwahl je Rolle - Plan (Entwurf, Iteration 7)

Stand 2026-11-21. Auftrag Hakan: je Rolle die besten kleinen, kostenlosen Modelle (Ollama, Hugging Face, weitere Quellen) finden und in einer Test-Instanz messen; 8 GPUs bei EVREN sind fuer **2026-11-23 12:00-14:00** reserviert (Status "Onaylandi", geschaetzt 288 CR). Kennzeichnung: [FAKT] / [ANNAHME] / [OFFEN].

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
2. **2026-11-23, 2 Stunden auf 8 GPUs [OFFEN: Uhrzeit ist vermutlich tuerkische Zeit UTC+3 = 10:00-12:00 MEZ]:** Sweep ueber alle Kandidaten und Referenzmodelle mit dem versiegelten Satz; Zeitplan strikt (Modelle vorab in Reihenfolge der Prioritaet laden). Nur Public/synthetisch.
3. **Danach lokal:** Top-3 je Rolle auf der RTX 3080 (Tempo, VRAM, Stabilitaet, Dauerlast), Entscheidungsvorlage (Matrix Rolle x Modell), ADR "Modellwahl je Rolle" (Hakan entscheidet). Optional spaeter: LoRA-Feinabstimmung nur auf Public/synthetischen Daten, Pilot AK-O (Restricted-Themen).

## [OFFEN] - Fragen an Hakan
1. Wie nutzt du die 8 GPUs bei EVREN: SSH/Jupyter/Container, fertiger Inferenz-Endpunkt (vLLM/Ollama, OpenAI-kompatibel), oder nur ueber die API/Opencode? Darf dort Software installiert und aus dem Internet (Hugging Face) geladen werden?
2. Gilt 12:00-14:00 in tuerkischer Zeit (= 10:00-12:00 MEZ)?
3. Bedingungen/Datenschutz von EVREN (Text oder Links); bis dahin nur Public/synthetisch.
4. Sollen neue Modelle ab sofort auf den Host-Ollama geladen werden (Plattenplatz/Quellen nach Freigabeplan)? Empfehlung: erst nach dem EVREN-Sweep nur die Top-3.
