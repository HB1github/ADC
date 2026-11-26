# ADR-0034: Sprach- und Chat-Assistent lokal, Sprache als eigener Kanal mit eigener Grenze

- Status: `accepted` (Hakan, 2026-11-25)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-25, angenommen 2026-11-25

## 1. Kontext
Der Assistent soll Chat **und** Sprache können, sich aus der Wissensdatenbank (Obsidian-Vault)
bedienen und komplette Aufgaben erledigen. Der Harness (Rollen, Klassengrenze, Broker, Audit,
HITL) ist gebaut und geprüft; die Sprachschicht fehlt. Damit stehen zwei Entscheidungen an, die
sich nicht nachträglich billig korrigieren lassen: **wo läuft die Spracherkennung** und **welche
Rechte hat der Sprachkanal**.

## 2. Entscheidung
1. **STT und TTS laufen lokal in der VM.** faster-whisper (MIT) für Erkennung, Piper (GPL-3) als
   eigener Prozess für Ausgabe. Keine Cloud-STT/TTS-API, auch nicht „nur für Qualität".
2. **Das Transkript ist der Eingabetext, nicht das Audio.** Audio wird nach dem Transkribieren
   verworfen; gespeichert werden Transkript (mit Frist), Klasse, Schritte und Artefakte.
3. **Sprache ist ein Kanal mit denselben Rechten wie Text – und zwei zusätzlichen Sperren:**
   - Ausgabe-Redaktion vor dem Vorlesen (keine Secrets, keine IBAN/Kontonummern, keine
     personenbezogenen Details über der Rollen-Clearance).
   - Keine Freigabe durch Sprache allein; HITL bleibt Passkey/Token (`ADR-0027`).
4. **„Komplette Aufgabe" ist ein Zustandsautomat mit Audit-Bindung**, kein längerer Chatverlauf:
   Ziel, Rolle, Klasse, Schritte, Werkzeuge je Schritt, Artefakte, Abbruchgrund, Wiederaufnahme aus
   der Kette.

## 3. Begründung
1. **Audio ist die heikelste Datenart.** Ein Mikrofon nimmt Namen, Beträge und im Zweifel Secrets
   auf, ohne dass jemand sie als „Daten" wahrnimmt. Eine Cloud-API würde genau das an einen Dritten
   übertragen – unvereinbar mit `ADR-0025` und mit dem Versprechen „T0 bleibt lokal".
2. **Sprache ist nicht löschbar.** Ein vorgelesenes Passwort ist ein Vorfall, kein Bug. Deshalb
   Redaktion **vor** der Ausgabe und Secret-Erkennung im Transkript, beides deterministisch und
   testbar.
3. **Freigabe per Stimme wäre ein Sicherheitsloch.** Jede Person im Raum könnte „ja" sagen; die
   Bindung an Person und Aktion geht verloren. Passkey bleibt der einzige Weg.
4. **Aufgaben brauchen Zustand, keine Konversation.** Abbruch, Freigabe und Neustart sind nur
   belegbar, wenn Schritte explizit sind. Die Audit-Kette ist dafür die Quelle, nicht der Chat.
5. **Die Lizenzlage ist geklärt und günstig:** faster-whisper MIT, Piper GPL-3 nur bei Einbettung –
   als eigener Prozess/Container unkritisch; XTTS-v2 (CPML) und F5-TTS (CC-BY-NC) bleiben
   ausgeschlossen.

## 4. Konsequenzen
- **Positiv:** Sprache ohne Datenabfluss; ein Aufgabenmodell, das auch für Text und Telefonie
  trägt; jede Aussage mit Quelle und Klasse; keine neuen Lizenzen im Kern.
- **Negativ:** mehr Eigenbau (Session-Store, VAD, Turn-Taking) als bei einem Cloud-SDK; GPU/CPU
  muss STT und Modell gleichzeitig tragen (zeitliche Trennung oder CPU für STT).
- **Risiko:** Transkript-Klassifizierung unterschätzt gesprochene Namen/Zahlen. Gegenmittel:
  Sprach-Testset, im Zweifel eine Klasse höher, Sicherheits-Gate wie bei Text.
- **Risiko:** Piper-GPL bei Auslieferung an Kunden. Gegenmittel: eigener Prozess, Rechtsprüfung vor
  Verkauf, notfalls Alternative mit MIT/Apache-Stimme.
- **Nicht Teil der Entscheidung:** Telefonie (SIP), Stimmklonen, Barge-in, multimodale Kamerabilder.

## 5. Beleg / Stand
Plan mit Phasen, Grenzen und Messgrößen: `docs/iteration-8/PLAN_CHAT_VOICE_ASSISTANT.md`.
Vorhandene Grundlagen: `ADR-0025` (Klassen), `ADR-0027` (Passkey), `ADR-0029` (Rollen,
`AGENTS/roles.json`), `ADR-0033` (Experience-Schicht), `infrastructure/vm/adc_mcp_server.py`
(read-only Werkzeuge), `docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md` §7 (STT/TTS-Lizenzen).
Nicht geprüft: WER auf unseren Fachbegriffen, Latenz auf dieser Hardware, Piper-Stimmlizenzen im
Einzelnen.
