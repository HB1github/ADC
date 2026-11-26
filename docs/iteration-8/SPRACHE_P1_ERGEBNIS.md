# Sprachschicht P1: lokal hören und sprechen (Ergebnis 2026-11-25)

Grundlage: [ADR-0034](../../DECISIONS/ADR-0034-sprachassistent-lokal.md) (angenommen am 2026-11-25:
lokal, keine Telefonie, nur intern, Transkripte 30 Tage). Dieses Dokument belegt, was **läuft** und
was **nicht** belegt ist.

## 1. Was gebaut ist

| Teil | Datei | Stand |
|---|---|---|
| STT (hören) | `tools/voice.py` `transcribe()` | faster-whisper 1.2.1, Modell `small`, int8 auf CPU, `vad_filter` gegen Stille |
| TTS (sprechen) | `tools/voice.py` `synthesize()` | Piper 1.8.0, Stimme `de_DE-thorsten-medium` (22050 Hz) |
| Ausgabe-Redaktion vor TTS | `tools/speech_redact.py` (P0.3) | Passwort/Token, IBAN, Konto-/Kartennummer, E-Mail → **ganze Antwort gesperrt** statt halb vorgelesen |
| Sprach-Vorverarbeitung | `tools/speech_preprocess.py` (P0.2) | Zahlwörter → Ziffern, Fülllaute, buchstabierte Namen |
| WER-Messung | `tools/voice_wer.py` | 20 Dummy-Fachsätze, Roundtrip Piper → whisper, WER + schlechteste Fälle |
| Offline-Beschaffung | `tools/voice-fetch.sh`, `tools/voice-install.sh` | Host mit Netz lädt, VM installiert ohne Netz |
| Tests | `tests/tools/test_voice.py`, `test_voice_wer.py` | 17 Tests, ohne Modelle lauffähig, `ruff` sauber |

## 2. Installation: die VM hat kein DNS

Ein `pip install` in der VM scheitert (`Temporary failure in name resolution`), und
`python3-venv` ist dort nicht installiert (`python3 -m venv` bricht ohne pip ab). Deshalb:

1. Host (mit Netz): `tools/voice-fetch.sh /tmp/adc-voice --push` — lädt Wheels (114 MB),
   Whisper-`small` (464 MB), Piper-Stimme (61 MB) und schiebt sie in die VM.
2. VM: `venv-voice` ohne pip anlegen, dann das **vorhandene** `~/venv-adc/bin/pip` mit `--python`
   verwenden und `--no-index` installieren. Kein apt, kein Netz.

Version, die zusammenspielt: `faster-whisper 1.2.1` braucht `av < 19` (mit 19 bricht
`metadata_errors`), deshalb ist `av==15.1.0` festgenagelt.

## 3. Belege

| Prüfung | Ergebnis |
|---|---|
| TTS 4,6 s Audio | 0,17 s Rechenzeit |
| STT 5,5 s Audio | 1,1 s (nach 0,5 s Modellladen) |
| Roundtrip „vierundzwanzigtausend Euro" | „24.000 Euro" — Zahl korrekt |
| **WER, 20 Fachsätze** | **7,0 %** (Ziel ≤ 12 % **erreicht**) |
| Secret-Text | wird nicht vorgelesen: nur „Diese Antwort enthält Daten, die ich nicht vorlesen darf." (Tests) |
| Zu langes Audio (> 120 s) | klarer Abbruch statt Teil-Transkript |
| Leere/fehlende Datei | klarer Fehler, kein stiller Erfolg |

Schlechteste Einzelfälle (ehrlich, nicht geglättet):

| Soll | Erkannt | WER |
|---|---|---|
| „die auf Confidential zugreifen dürfen" | „auf konfidential zu greifen dürfen" | 33,3 % |
| „Der Rahmenvertrag mit Werra Sensorik läuft noch sechs Monate" | „mit Werrasensorik leuft noch 6 Monate" | 33,3 % |
| „Der Lieferant Bergblick Systeme hat eine Reaktionszeit von vier Stunden" | „Der Lieferantbergblick Systeme hat 1 Reaktionszeit von 4 Stunden" | 18,2 % |
| **„Der Sicherheitsvorfall betraf achtzehn Konten"** | **„betraf 18 Kunden"** | 12,5 % |

Der letzte Fall ist der wichtigste: **„Konten" wird zu „Kunden"** — inhaltlich falsch, und bei einem
Sicherheitsvorfall nicht harmlos. Eigennamen und englische Fachbegriffe (`Confidential`) sind
schwach. Beides ist mit dem Aussprache-Wörterbuch bzw. `initial_prompt` angehbar, aber **nicht**
in diesem Schritt gelöst.

## 4. Grenzen dieser Messung (wichtig)

1. **Roundtrip, nicht Mikrofon.** Gemessen wurde Piper-Stimme → Whisper. Das prüft die Kette, aber
   nicht Raumhall, Mikrofonqualität, Nuscheln oder Dialekt. Die Abnahme aus dem Plan („30 gesprochene
   Aufgaben") ist damit **nicht** erfüllt. Dafür ist der Ablauf vorbereitet:
   [ABNAHME_SPRACHE.md](ABNAHME_SPRACHE.md) (30 Sätze, Bewertung, Grenzwerte,
   `tools/voice_abnahme.py`) - 15 Minuten mit Mikrofon.
2. Die Sätze sind Vorlagen mit Fachbegriffen, keine freie Rede. 7,0 % ist eine Untergrenze für
   sauberes Audio, keine Erwartung für echte Nutzung.
3. Kein Streaming, kein Barge-in, keine Sprechertrennung — laut ADR-0034 P3, nicht Teil von P1.
4. **Keine Freigabe per Sprache.** Der Kanal endet vor jeder HITL-Entscheidung; das bleibt so.
5. Transkripte werden noch **nicht** nach 30 Tagen gelöscht, weil noch nichts persistiert wird
   (die Chat-Seite hält die Sitzung im Speicher). Die Frist greift, sobald Transkripte abgelegt
   werden — das ist der nächste Schritt und braucht dieselbe Sorgfalt wie die Audit-Kette.

## 5. Selbst testen

```bash
cd ~/Dokumente/ADC
bash tools/voice-test.sh geraete                       # Geräte + Pegel (2 s, bitte sprechen)
bash tools/voice-test.sh sag "Bitte prüfe die Rechnung von Nordwind."   # vorlesen
bash tools/voice-test.sh hoer 6                         # 6 s aufnehmen und erkennen
bash tools/voice-test.sh klassifiziere "Text"           # nur die Klasse
bash tools/voice-test.sh runde 8                        # alles zusammen
bash tools/voice-test.sh datei ~/Aufnahmen/test.webm    # vorhandene Datei
```

Rechenlast liegt in der VM, Aufnahme und Wiedergabe auf dem Host (die VM hat kein Audiogerät).
Audio wird nur durchgereicht und sofort gelöscht.

**Befund beim ersten Test:** das Standardmikrofon (Logitech BRIO über PipeWire) liefert im
Leerlauf Pegel 29–63 von 32767, also fast Stille — stilles Mikrofon oder falsches Gerät. `voice-test.sh`
warnt jetzt ausdrücklich, statt das als „keine Sprache erkannt" zu verstecken. `hw:CARD=BRIO,DEV=0`
scheitert, solange PipeWire das Gerät hält; das Standardgerät bzw. `ADC_MIC=plughw:CARD=PCH,DEV=0`
ist der richtige Weg.

Belegt mit echten Aufrufen: `sag` (TTS 0,17 s), `datei` (3,2 s Audio → „Der Betrag liegt bei
24.000 € netto."), `klassifiziere` („Internal", `internal_confirmed`), Sperre („Passwort …" →
`blocked: true`, vorgelesen wird nur der Sperrhinweis).

## 6. Push-to-talk in `/adc-chat` (2026-11-25)

Gebaut, deployt und über die Plugin-API belegt:

| Teil | Umsetzung |
|---|---|
| Aufnahme | Browser, `MediaRecorder` (webm/opus, Fallback ogg), **nur solange die Taste gedrückt ist**; loslassen sendet |
| Weg | Transkript geht als Text in die **bestehende** Aktion `chat` – gleiche Rollenprüfung (`voice` = Mindestrolle viewer), gleiche Klassengrenze, gleiches Audit. Kein zweiter Weg. |
| Aktion `voice-transcribe` | base64 → temporäre Datei → `voice.py stt` → Audio im `finally` gelöscht; Grenze 8 MB (≈ 2 Minuten) gegen Riesen-Uploads |
| Aktion `voice-say` | Text → `voice.py tts`; `blocked` wird an die Seite zurückgegeben, WAV nur im Speicher |
| Vorlesen | Schalter „Antwort vorlesen" (Standard an), Browser spielt das WAV; Autoplay-Sperre ist kein Fehler |
| Konfiguration | `voiceScript`, `voicePython`, `whisperModel`, `piperVoice` im Plugin-Config (VM-Pfade) |

Belegt über `POST /api/plugins/<id>/actions/...` in der VM:

| Prüfung | Ergebnis |
|---|---|
| `voice-say` harmlos | `ok true`, `blocked false` |
| `voice-say` mit Passwort | `ok true`, **`blocked true`** – gesprochen wird nur der Sperrhinweis |
| `voice-transcribe` echtes WAV | „Bitte präufe die Rechnung von NordwindLogistik, Zahlungsziel 30 Tage." (4,35 s) |
| kaputtes Audio | klare Meldung „Audio nicht lesbar (InvalidDataError)", **kein Traceback** mehr zum Nutzer |
| 9 MB base64 | „Audio zu gross (max. 2 Minuten)" |
| Seite + Plugin | `/adc-chat` 200, Health `ready/healthy`, `chat.js` enthält `voice-transcribe` |

Grenzen: Der Mikrofon-Test im Browser ist **nicht** automatisiert (Login/Passwort nicht im Repo); belegt ist
die Kette ab der Aktion. Die Abnahme „30 gesprochene Aufgaben" bleibt offen. Ferner: Ein Treffer der
Redaktion sperrt die **ganze** Antwort (bewusst), und Transkripte werden weiterhin nicht persistiert –
die 30-Tage-Frist greift erst, wenn sie abgelegt werden.

## 7. Was der Assistent kann und wo die Freigaben sind

**Fähigkeitsfragen** („Was kannst Du für mich tun?", „Hilfe") werden vor der Klassifizierung aus
einer statischen, datenfreien Liste beantwortet — vorher hat das Klassenmodell genau diese kurzen
Fragen als unsicher eingestuft und der Assistent wies sie mit `class_exceeds_role` ab.

**Antworten aus Treffern** formuliert jetzt das lokale Modell (`ADC_OLLAMA_URL`, nur
`http://10.0.2.100:11434`). Es darf nichts hinzuerfinden: reicht die Grundlage nicht, sagt es das
ehrlich. Steht ein Secret im Ergebnis, wird geschwiegen statt vorgelesen.

**Wo die Freigaben sind:** eigene Seite **ADC Freigaben** unter
`http://localhost:3100/ADC/adc-board` (Menü „ADC Freigaben"). Dort liegen drei Spalten (Offen,
Freigabe, Ablehnung); Ziehen ist nur ein Vorschlag und öffnet die Passkey-Bestätigung. Ist die
Audit-Kette nicht verifiziert, ist das Board gesperrt. Derzeit ist die Liste **leer**, weil keine
Entscheidung offen ist (Stand: Kette verifiziert, 20.932 Einträge).

## 8. Nächster Schritt

Aufnahme-Knopf in `/adc-chat` (Push-to-talk): Browser nimmt auf, schickt `webm/opus` an einen
lokalen Endpunkt, der `voice.py` aufruft; Antwort geht durch die Redaktion und wird auf Wunsch
vorgelesen. Vorher zu klären: **wo** der Endpunkt läuft (eigener Dienst in der VM oder über den
bestehenden Worker), damit kein zweiter Weg an Rollen- und Klassengrenze vorbei entsteht.
