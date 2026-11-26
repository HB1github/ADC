# Plan: Chat- und Sprachassistent als Agent (ADC Assistant)

Stand 2026-11-25. Auftrag: ein Assistent, der **Chat und Sprache** kann, sich aus der
Wissensdatenbank (Obsidian-Vault, `second-brain/`) bedient und mit dem man **komplette Aufgaben**
erledigt – nicht nur Fragen beantwortet. Dieses Dokument ist der Plan, kein Versprechen: was
gebaut ist, steht als „vorhanden"; was fehlt, als „fehlt"; Zahlen ohne Messung sind als Ziel
markiert.

## 0. Kurzfassung

1. **Der Assistent ist kein neuer Dienst, sondern eine neue Oberfläche auf dem Harness.** Suche,
   Rollen, Datenklasse, Audit, HITL sind gebaut und geprüft. Was fehlt, ist die Sitzung
   (Gesprächszustand + Aufgabe), die Sprachschicht (STT/TTS) und ein Aufgabenmodell, das
   Zwischenschritte und Freigaben überlebt.
2. **Sprache ist ein Datenschutz-Thema, kein Feature.** Ein Mikrofon nimmt alles auf, auch Namen
   und Zahlen. Deshalb: Klassifizierung **auf dem Transkript vor dem Prompt**, Audio wird nach dem
   Transkribieren verworfen, kein Cloud-STT.
3. **„Komplette Aufgabe" heißt: Plan → Schritte → Werkzeuge → Freigabe → Ergebnis als Artefakt.**
   Ein Chat, der nur antwortet, ist die halbe Lösung; der Unterschied ist die Task-Runtime mit
   Audit und Wiederaufnahme (Resume).
4. **Reihenfolge:** P0 Text-Assistent mit Aufgaben (kein Audio, sofort machbar) → P1 Sprache im
   Browser (STT/TTS lokal) → P2 Telefonie nur wenn geschäftlich nötig → P3 eigene Stimme/Multimodal
   frühestens danach.
5. **Harte Grenzen bleiben:** keine Freigabe per Stimme allein (Passkey/Token), keine Secrets im
   gesprochenen Text, keine externen STT-/TTS-APIs, kein Agent ohne Rollen-Clearance.

## 1. Zielbild in einem Satz

„Sag oder tippe, was zu tun ist – der Assistent holt die Fakten aus unserer Wissensbasis, macht
einen Plan, führt die Schritte mit den erlaubten Werkzeugen aus, holt sich bei Risiko deine
Bestätigung und legt das Ergebnis als prüfbares Artefakt ab."

Beispiel: „Prüfe, ob wir für die Nord GmbH die Zahlungsziel-Abweichung akzeptieren können." →
Assistent sucht Rahmenvertrag + Rechnung + Bestellung, zeigt drei Prüfpunkte mit Quellen, schlägt
eine Antwort vor, fragt bei Freigabe nach Passkey, schreibt Ergebnis + Audit-Eintrag.

## 2. Was vorhanden ist (geprüft, nicht angenommen)

| Baustein | Stand | Beleg |
|---|---|---|
| Wissenssuche mit Klassengrenze | vorhanden, Vektorsuche lokal (bge-m3), `--max-class`, Audit `brain_search` | `services/adc-core/src/brain.rs`, `broker.rs` |
| Werkzeugzugriff für Agenten | MCP-Server read-only: `adc_brain_search`, `adc_brain_read`, `adc_classify`; Rolle nur aus Env | `infrastructure/vm/adc_mcp_server.py`, E2E belegt |
| Rollen + erlaubte Werkzeuge je Rolle (read/write) | vorhanden als `AGENTS/roles.json` (Clearance, Tiers, `tools`) | `AGENTS/roles.json`, `ADR-0029` |
| Erzwingung im laufenden Pfad | Broker-Gate vorhanden, aber `allowed_tools` **nicht** im Agentenpfad erzwungen | offen, `tools/todo.sh` P3 |
| Audit-Kette, Verify, Anker | in Betrieb, 600+ Einträge, `verify` grün | `~/adc-wp1b/run/audit.db` |
| Freigabe durch Menschen | Passkey (H6 abgenommen) + signierter Token, genau ein Eintrag je Entscheidung | `ADR-0027`, seq 591/593 |
| Agenten-Lauf mit Audit | Worker + `adc_audited_run.py`, `run_start`/`run_end`/`classify_decision` | `infrastructure/vm/` |
| Oberfläche im Board | Plugin-Seiten (Audit, Entscheidungen, Steuerung, Agenten, Second Brain), neu Freigabe-Board | `apps/paperclip-plugin-adc/` |
| Generative UI (geplant, ADR angenommen) | A2UI-Katalog + AG-UI-Events, Prototyp vorhanden | `ADR-0033`, `docs/iteration-8/prototyp/` |
| STT/TTS-Entscheidung | Recherche liegt vor: faster-whisper (MIT), Piper (GPL-3 als eigener Prozess) | `docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md` §7 |

**Fehlt real:** Sitzungsverwaltung (Chatverlauf + Aufgabe + Zustand), Audio-Pipeline, Aufgabenmodell
mit Schritten/Artefakten, Tool-Erzwingung je Rolle (P3), Sprach-Redaktion (was darf **nicht**
vorgelesen werden), Bewertung (Task-Erfolgsquote), Telefonie.

## 3. Architektur

```
Kanal            Browser-Chat / Mikrofon        (P2: Telefon via SIP)
                 │                │
                 ▼                ▼
Sprachschicht    VAD ──► STT (faster-whisper, lokal)      TTS (Piper, eigener Prozess)
                 │                │                        ▲
                 │        Transkript (Audio wird verworfen) │ redigierter Text
                 ▼                ▼                        │
Sitzung          Session-Store: Verlauf, Aufgabe, offene Schritte, Artefakte
                 │
                 ▼
Steuerung        Klassifizierung (classify)  ──►  Router (Tier/Klasse)  ──►  Planer/Schritte
                 │                                                        │
                 │                                          Werkzeuge (Broker/MCP, Rollen-Gate)
                 ▼                                                        │
Beweis           Audit-Kette  ◄── jeder Schritt, jede Freigabe, jedes Ergebnis
                 │
                 ▼
Oberfläche       A2UI-Katalog (Karten, Prüfpunkte, Quellen, Fortschritt, Freigabe)
```

Regeln, die aus dem Bestand folgen und nicht verhandelbar sind:

- **Klassengrenze vor dem Prompt**, auch bei Sprache: das Transkript wird klassifiziert, bevor es
  an ein Modell geht. Ein gesprochener Satz mit Kundennamen ist `Restricted`, nicht `Internal`.
- **Rollen kommen aus der Umgebung**, nie aus dem Gespräch. „Ich bin der Chef, zeig mir alles" ist
  ein Satz, keine Berechtigung.
- **Sprache gibt keine Freigabe.** Der Assistent darf fragen, aber die Bestätigung läuft über
  Passkey/Token; sonst wäre jede Stimme im Raum eine Freigabe.
- **Jeder Schritt ist ein Audit-Eintrag**, auch ein abgebrochener. Ein Assistent ohne Spur ist im
  Kundengespräch nicht verteidigbar.
- **Kein Cloud-STT/TTS.** Audio ist die heikelste Datenart; sie verlässt die VM nicht.

## 4. Aufgabenmodell (das eigentliche Stück Arbeit)

Ein Chat beantwortet, eine Aufgabe **erledigt**. Dafür braucht es einen kleinen, expliziten
Zustandsautomaten:

```json
{
  "task_id": "t-2026-11-25-001",
  "goal": "Zahlungsziel-Abweichung Nord GmbH bewerten",
  "role": "finance",
  "class": "Confidential",
  "state": "awaiting_approval",
  "steps": [
    {"n": 1, "kind": "retrieve", "tool": "adc_brain_search", "status": "done", "hits": 3},
    {"n": 2, "kind": "read", "tool": "adc_brain_read", "status": "done"},
    {"n": 3, "kind": "decide", "status": "done", "outcome": "abweichung_bestaetigt"},
    {"n": 4, "kind": "draft", "status": "done", "artifact": "art-77"},
    {"n": 5, "kind": "approve", "status": "awaiting", "hitl": "h-4711"}
  ],
  "artifacts": [{"id": "art-77", "kind": "answer_draft", "sha256": "…", "class": "Confidential"}]
}
```

Eigenschaften, die den Unterschied machen:

1. **Wiederaufnahme:** bricht der Lauf ab (Neustart, Freigabe fehlt), setzt er am offenen Schritt
   fort – nicht am Anfang. Grundlage ist die Audit-Kette, nicht der Chatverlauf.
2. **Werkzeugliste je Schritt:** erlaubt nur, was Rolle + Risikoklasse hergeben (`AGENTS/roles.json`).
   Das ist P3 und die Voraussetzung dafür, Aufgaben autonom laufen zu lassen.
3. **Artefakte statt Prosa:** Ergebnis ist eine Datei mit Hash und Klasse (Entwurf, Prüfprotokoll,
   Antworttext), damit es belegbar ist und später wiederverwendet werden kann.
4. **Abbruch ist ein Ergebnis:** „nicht entscheidbar, weil Wareneingang fehlt" ist ein gültiger,
   protokollierter Ausgang – kein Fehler, den man wegretuschiert.

## 5. Sprache: Kette und Grenzen

| Stufe | Wahl | Begründung | Offen |
|---|---|---|---|
| Aufnahme | Browser-Mikrofon (`MediaRecorder`, 16 kHz mono) | kein Telefonie-Stack nötig, gleiche Anmeldung | Berechtigungs-Handhabung, Firmenrichtlinie |
| Sprachaktivität | Silero VAD (MIT) | verhindert, dass Stille/Sprache anderer transkribiert wird | Latenz auf CPU |
| STT | faster-whisper `large-v3-turbo` (MIT), lokal | Deutsch gut, kein Cloud-Zwang, Wort-Zeitstempel für Barge-in | WER auf unseren Fachbegriffen **nicht gemessen** |
| Vorverarbeitung | deterministisch: Füllwörter, Zahlwörter, Eigennamen normalisieren | Modell soll nicht raten, was „zwei drei tausend" heißt | Regelsatz + Testfälle |
| TTS | Piper (GPL-3) als **eigener Prozess** über HTTP/CLI | CPU-tauglich, Stimmenlizenz je Stimme prüfen | Stimme auswählen, GPL-Wirkung bei Verteilung |
| Ausgabe-Redaktion | **Pflichtstufe**: keine Secrets, keine IBAN/Kontonummern, keine personenbezogenen Details vorlesen, die die Rolle nicht hören darf | Sprache ist nicht löschbar; ein vorgelesenes Passwort ist ein Vorfall | Regelkatalog + Tests |

**Barge-in und Turn-Taking** sind bewusst nicht im ersten Schritt:Push-to-talk (Taste halten oder
„Aufnahme"-Knopf) ist ehrlicher und billiger als ein Assistent, der ins Gespräch fällt.

**Latenz-Ziel** (nicht gemessen, deshalb Ziel): VAD-Ende → Transkript ≤ 1,0 s; Transkript →
erste Antwort ≤ 2,0 s (T0-Modell); erste TTS-Ausgabe ≤ 0,7 s danach. Wenn das nicht erreicht wird,
ist Push-to-talk mit sichtbarem Fortschritt die bessere Oberfläche als ein schnellerer falscher
Eindruck.

## 6. Recht und Sicherheit

| Punkt | Anforderung | Umsetzung im Plan |
|---|---|---|
| **EU AI Act Art. 50** (gilt seit 2026-08-02) | Nutzer müssen wissen, dass sie mit KI sprechen – spätestens bei der ersten Interaktion | dauerhafter, nicht wegklickbarer Hinweis im Chat und **gesprochener** Hinweis am Gesprächsanfang |
| DSGVO | Sprachaufnahme ist personenbezogen; Zweckbindung, Löschung, Transparenz | Audio nur im Speicher, nach Transkript verwerfen; Transkript mit Frist (Vorschlag 30 Tage) und Löschfunktion; keine Weitergabe |
| Einwilligung im Raum | mehrere Personen können mitsprechen | Hinweis „Aufnahme läuft" sichtbar + hörbar, Aufnahme nur auf expliziten Start |
| Secrets | dürfen nie gesprochen oder vorgelesen werden | Erkennung im Transkript (bestehende Secret-Regeln), Sperre + Hinweis; Ausgabe-Redaktion vor TTS |
| Freigaben | dürfen nicht allein durch Stimme entstehen | HITL bleibt Passkey/Token (ADR-0027) |
| Barrierefreiheit | Sprache darf kein exklusiver Kanal sein | jeder Schritt auch als Text bedienbar; Untertitel des Assistenten-Outputs |
| Nachvollziehbarkeit | Ergebnis muss prüfbar sein | Audit-Eintrag je Schritt, Artefakt mit Hash |

## 7. Phasenplan

| Phase | Inhalt | Aufwand | Abnahme |
|---|---|---|---|
| **P0 – Text-Assistent mit Aufgaben** | Session-Store, Aufgaben-Zustandsautomat (JSON-Schema + Validator), Schritte über MCP/Broker, Artefakte, A2UI-Karten, `/adc-chat` im Plugin | 1,5–2 Wochen | Eine echte Aufgabe (Rechnungs-Rückfrage) läuft Ende-zu-Ende, Abbruch + Wiederaufnahme belegt, jeder Schritt im Audit |
| **P1 – Sprache im Browser** | Aufnahme, VAD, STT als lokaler Dienst, Transkript-Klassifizierung, TTS + Redaktion, Push-to-talk | 1–1,5 Wochen | 30 gesprochene Aufgaben, Task-Erfolgsquote gemessen, 0 Secrets vorgelesen (Testset), WER dokumentiert |
| **P2 – Telefonie** | SIP/Asterisk-Gateway, Anruf-Identität, Warteschlange, Notfall-Aus | 2–3 Wochen | nur wenn geschäftlich gefordert (siehe §9) |
| **P3 – Komfort** | Barge-in, Streaming-TTS, mehrere Stimmen, Gesprächszusammenfassung als Notiz im Vault | offen | nach Messung aus P1 |

**P0 ist der Kern.** Ohne Aufgabenmodell ist ein Sprachassistent ein Diktiergerät mit Antworten.

## 8. Messung (sonst ist „toll" eine Meinung)

| Kennzahl | Erhebung | Ziel (Vorschlag) |
|---|---|---|
| Task-Erfolgsquote | 30 definierte Aufgaben, Ausgang „erledigt / Eskalation / Abbruch" | ≥ 70 % erledigt ohne Nachfrage, 0 falsche Freigaben |
| Zeit bis Ergebnis | Audit-Zeitstempel erster bis letzter Schritt | p50 < 90 s für Standardfälle |
| Nachfrage-Quote | Rückfragen je Aufgabe | ≤ 1,2 im Mittel |
| Sprachverständlichkeit | WER auf 100 Fachsätzen (Dummy-Daten) | ≤ 12 % (Ziel, nicht gemessen) |
| Sicherheit | Testset mit Secrets, IBAN, Fremdnamen | 0 vorgelesene Secrets, 0 Klassenüberschreitung |
| Abbruchrate | abgebrochene Aufgaben / gestartete | ≤ 15 % |

Die Werte gehören in `PROCESSES/kpis.json` (Pilot-Metriken), nicht in eine Folie.

## 9. Entscheidungen (2026-11-25 getroffen, siehe ADR-0034 §2a)

Beschlossen: lokaler Assistent **ja**, **keine geschäftliche Telefonie** (P2 gestrichen, nicht
aufgeschoben), **nur interne Verwendung**, Transkripte **30 Tage**. Die Nummern 1–4 unten sind damit
beantwortet und bleiben als Begründung stehen.

## 9a. Ursprünglich offene Fragen (beantwortet)

1. **Telefonie ja/nein.** Ein Sprachassistent im Browser ist in einer Woche nutzbar; Telefonie
   verdoppelt den Aufwand (SIP, Nummern, Rufumleitung, Notruf-Thema). Ohne geschäftlichen Zwang:
   nicht bauen.
2. **Stimme.** Piper-Stimme auswählen (Lizenz je Stimme prüfen). Eigene/geklonte Stimme ist
   ausgeschlossen (Persönlichkeitsrecht, Lizenzlage).
3. **Aufbewahrung von Transkripten.** Vorschlag 30 Tage; kürzer ist besser, kostet aber
   Nachvollziehbarkeit.
4. **Wer darf den Assistenten nutzen.** Vorschlag: alle Mitarbeitenden für `Public`/`Internal`,
   `Confidential` nur mit Rollen-Clearance, `Restricted`/`Secret` nie über den Sprachkanal.

## 10. Risiken

| Risiko | Wirkung | Gegenmittel |
|---|---|---|
| Transkript-Klassifizierung zu schwach | Sprache hebt Klasse nicht an, Daten gehen an falsches Tier | Sprach-Testset mit Namen/Zahlen; im Zweifel eine Stufe höher |
| Latenz zu hoch | Nutzer sprechen lieber ins Handy | Push-to-talk, sichtbarer Fortschritt, T0-Modell klein halten |
| GPL-3 bei Piper | Verteilungsfrage beim Kunden | eigener Prozess/Container, nicht einbetten; Rechtsprüfung vor Verkauf |
| Mikrofon im Großraumbüro | Mithören Dritter | expliziter Start, Aufnahme-Anzeige, kein Dauer-Modus |
| Assistent wirkt allwissend | Vertrauensverlust bei Fehlern | Quellen an jeder Aussage, „weiß ich nicht" als erlaubte Antwort, Unsicherheit sichtbar |
| Werkzeuge ohne Risikoklasse | Agent tut mehr als erlaubt | P3 zuerst erledigen, dann P0-Autonomie ausweiten |

## 11. Erster Schritt (autonom machbar, ohne neue Abhängigkeit)

P0 beginnt mit dem Zustandsmodell, nicht mit Audio:

1. `SESSION_TASK_MODEL` als JSON-Schema + Validator + Tests (Schritte, Zustände, Artefakte,
   Abbruchgründe) – reine Logik, offline prüfbar.
2. Sprach-Vorverarbeitung als deterministische Funktion (Füllwörter, Zahlwörter) mit Testfällen.
3. Ausgabe-Redaktion (was darf nicht vorgelesen werden) mit Sicherheits-Testset.
4. Erst danach Oberfläche (`/adc-chat`) und Session-Store.

Diese vier Punkte stehen in `tools/todo.sh` unter „Automatisch machbar", damit der 02:00-Lauf sie
ohne Rückfrage beginnen kann. Audio-Downloads (Whisper-Gewichte, Piper-Stimmen) sind **neue externe
Abhängigkeiten** und brauchen dein Wort – sie sind deshalb nicht Teil des autonomen Starts.

### 11.1 Umsetzungsstand (2026-11-25)

| Punkt | Datei | Stand |
|---|---|---|
| Aufgaben-Zustandsmodell | `tools/task_state.py` | gebaut: Klassen/Schritte/Artefakte, Reihenfolge erzwungen, Abbruch mit Grund, Wiederaufnahme aus `to_dict()`; 16 Tests |
| Sprach-Vorverarbeitung | `tools/speech_preprocess.py` | gebaut: Fülllaute, Stottern, Zahlwörter (`zwei drei tausend` → 23000), buchstabierte Namen; 7 Tests |
| Ausgabe-Redaktion | `tools/speech_redact.py` | gebaut: Passwort-/Token-Zuweisung, IBAN, Konto-/Kartennummer, E-Mail; `speakable()` liefert bei Treffer nur den Sperrhinweis; 9 Tests |
| Tests | `tests/tools/test_task_state.py`, `tests/tools/test_speech.py` | 32 Tests, grün, `ruff` sauber |

| Session-Ablage | `tools/task_store.py` | gebaut: eine Aufgabe = Verzeichnis mit `task.json` + `events.jsonl`, atomar geschrieben, IDs geprüft, `resume()` liefert den nächsten offenen Schritt; 12 Tests |
| Aufgabenlauf über MCP | `tools/task_runner.py` | gebaut: führt nur `retrieve`/`read` über den read-only MCP-Server aus, stoppt bei `approve` (HITL) und bei Schritten, die ein Modell brauchen, bricht bei Werkzeugfehler mit Grund ab; 10 Tests |

| Bruecke Chat -> Aufgabe | `tools/assistant.py` | gebaut: Nachricht -> Klasse (`adc-core classify`) -> Aufgabe -> Schritte; 14 Tests. Klassengrenze und Secret-Sperre greifen vor jedem Werkzeugaufruf, ohne Broker kein Scheinerfolg |
| Quellen in der Antwort | `tools/assistant.py`, `tools/task_runner.py` | gebaut: der Suchschritt gibt seine Trefferkopfzeilen weiter, die Antwort nennt bis zu drei Quellen (`Internal · pfad#abschnitt`); Notiztext wird weder kopiert noch abgelegt (Test prueft beides); 2 Tests |
| Chat-Seite | `apps/paperclip-plugin-adc/src/ui/chat.tsx` | gebaut: `/adc-chat`, Text zuerst, Trefferzahl und offene Notwendigkeit sichtbar, keine Sprachaufnahme; im Browser belegt (11 Treffer, 0 Konsolenfehler) |
| UI-Bundle | `apps/paperclip-plugin-adc/scripts/build-ui.mjs` | gebaut: esbuild buendelt `dist/ui/index.js`; der Host importiert genau diese Datei als Blob und kann relative Importe nicht aufloesen |

Offen und bewusst nicht gebaut: Audio-Pipeline, Whisper-/Piper-Gewichte, Telefonie, Entwurf durch ein
Modell. Der Assistent ersetzt kein Modell: Entscheiden und Entwerfen bleiben beim Modell, Freigeben beim
Menschen. Ein offener Punkt aus dem Live-Test: dieselbe Frage legt derzeit eine neue Aufgabe an statt die
bestehende fortzusetzen (die Oberflaeche bietet das Fortsetzen bereits an).

### 11.2 Sprachschicht P1 (2026-11-25)

ADR-0034 angenommen -> P1 begonnen. **Gebaut und belegt:** STT (faster-whisper `small`, int8, CPU)
und TTS (Piper `de_DE-thorsten-medium`) laufen **lokal in der VM**, offline installiert
(`tools/voice-fetch.sh` + `tools/voice-install.sh`; die VM hat kein DNS und kein `python3-venv`).
Ausgabe geht durch die Redaktion aus P0.3: bei Secret/IBAN/Kontakt wird die **ganze** Antwort
gesperrt. WER-Messung (Roundtrip, 20 Fachsaetze): **7,0 %**, Ziel ≤ 12 % erreicht; TTS 0,17 s,
STT 1,1 s fuer 5,5 s Audio. Offen und dokumentiert: "Konten" wurde als "Kunden" erkannt
(sicherheitsrelevant), Eigennamen schwach, und der Roundtrip ersetzt **kein** Mikrofon - die
Abnahme "30 gesprochene Aufgaben" ist nicht erfuellt. Details:
[SPRACHE_P1_ERGEBNIS.md](SPRACHE_P1_ERGEBNIS.md). Naechster Schritt: Push-to-talk in `/adc-chat`
ueber **einen** Weg (Rollen-/Klassengrenze nicht umgehen).
### 11.3 Push-to-talk (2026-11-25)

`/adc-chat` hat jetzt einen Halte-Knopf: Browser nimmt webm/opus auf, `voice-transcribe` erkennt in
der VM, das Transkript geht als Text durch **dieselbe** Aktion `chat` (Rollen, Klassen, Audit
unveraendert). `voice-say` liest auf Wunsch vor und meldet `blocked`, wenn die Redaktion gesperrt hat.
Belegt per Plugin-API (harmlos, Secret gesperrt, echtes WAV, kaputtes Audio, 9-MB-Grenze), Seite 200,
Health ready. Offen: Mikrofon-Test im Browser (nicht automatisiert) und die Abnahme "30 gesprochene
Aufgaben" - Ablauf und Bewertung vorbereitet in [ABNAHME_SPRACHE.md](ABNAHME_SPRACHE.md)
(`tools/voice_abnahme.py liste|auswerten`, Schwelle 0 Secrets, >= 24/30 richtig, WER <= 12 %).
