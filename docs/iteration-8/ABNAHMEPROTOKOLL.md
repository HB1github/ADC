# Abnahmeprotokoll Iteration 8 (Stand 2026-11-23 Nacht)

Ampel: erfuellt / teilweise / nicht erfuellt / zurueckgestellt. Befunde ehrlich, keine Schwellen veraendert.

| AK | Kriterium | Stand | Beleg |
|---|---|---|---|
| AK-P | ADR "Modellwahl je Rolle" mit Messbelegen, Dauerlast dokumentiert | **erfuellt** | `DECISIONS/ADR-0031-modellwahl-je-rolle.md` (`accepted`, Option B); Dauerlast 60 min fuer alle drei Modelle: `gemma4:e4b` 300 Anfragen/183 tok/s Median, `qwen3.5:4b` 300/142,0, `gemma4:12b` 300/122,1 – je 0 Fehler, kein Abfall ueber die Laufzeit (2026-11-24); `second_brain_knowledge` ohne Modell |
| AK-Q | Rollen-/Budgetgrenzen in Tests nachgewiesen | **teilweise** | Rollen im Betrieb nachgewiesen (`BETRIEB_BROKER.md`: unbekannt/inaktiv/ohne Rolle/ohne Tool/zu hohe Klasse abgelehnt, echte Paperclip-Laeufe `research`/`qm` ueber den Broker, Kette `OK: 155`); Budget zurueckgestellt (externe Tiers aus, keine Kostenerfassung) |
| AK-R | CI gruen auf `main`; offene Punkte aus Iteration 7 abgearbeitet oder entschieden | **erfuellt** (mit Rest) | CI `main`: letzte ausgefuehrte Runs `ci`/`secret-scan` success (vor dem Abrechnungslimit); Passkey/Aufraeumen/H6 erledigt; Rest: gitleaks-Fingerprint, npm-Lizenzen transitiv – beide am 2026-11-24 geschlossen (`.gitleaksignore` deckt die Altlast-Fingerprints exakt ab; npm-Aufnahme in `docs/iteration-8/NPM_LIZENZEN.md`). Lokal ist `gitleaks` nicht installiert; der letzte *ausgefuehrte* `secret-scan` auf `main` war gruen, seit 2026-11-23 23:10 brechen alle Runs nach 2-5 s am GitHub-Abrechnungslimit ab (kein Testlauf; Reset 2026-12-01). H6 am 2026-11-24 auf der Produktivkette bestaetigt: `hitl_request` seq 588 -> `hitl_approved` seq 591 (`h6-token-test`, `diff_hash` identisch, `method: passkey`); `demo-1` (seq 589) und `demo-2` (seq 590) ebenfalls aufgeraeumt. Terminal-Token-Notfallweg am 2026-11-24 ebenfalls abgenommen: seq 592 `hitl_request` `h6-token-test-2` -> seq 593 `hitl_approved` (gleicher `diff_hash`, `nonce`), Replay mit demselben Token `REJECTED: replay` (seq 594 nur als abgewiesener Versuch). Kette `OK: 594 entries verified`. |
| AK-S | Echtbetrieb: Aufgaben im Browser (Paperclip) werden lokal bearbeitet, Ergebnis als Kommentar | **erfuellt** (Prototyp) | Worker `adc-worker`, Aufgabentypen in `ERSTE_AUFGABE.md`; End-to-End mit ADC-3 bis ADC-25 (Nachrichten, Recherche-Bericht, Bitcoin/Gold mit Gegenpruefung, Wetter, eigene Links, Anhaenge/Projektpfade, freie Sprache, Rueckfragen); VM bleibt ohne Internet |
| AK-T | Fehlalarme der Klassifizierung ohne Schwaechung der Sicherheit behoben | **erfuellt** | `KLASSIFIZIERER_FEHLALARM.md`: 3 Korrekturen (Fettschrift, mehrwortige Fettschrift, "secretary"); Regression 1.070 Dev-Faelle 0 Abweichungen; 506 Zeilen oeffentlicher Text 0 Treffer; Tests |
| AK-O | nur falls WP3 | **nicht gewaehlt** | AK-O bleibt als Verfehlung akzeptiert; Holdout 14 gemessen, Sicherheits-Gate nicht bestanden ([Ergebnis](HOLDOUT14_ERGEBNIS.md)) |

## Umgesetzt (Nachtrag, 2026-11-23 abends/nachts)
Broker im Betrieb mit Rollenpruefung (`BETRIEB_BROKER.md`); Agenten research/qm/ceo/project_management; Host-Worker mit freier Sprache (lokales Modell, Whitelist), Nachrichten (RSS), Recherche (arXiv/Wikipedia), Bitcoin/Gold (offene Daten, rechnerisch, Szenario statt Prognose), Wetter (Open-Meteo), eigene Links, Anhaenge (Bild/PDF/Text) und Projektpfade (Sperrliste), Folgefragen/Rueckfragen; Allgemeine Websuche per Brave ist eingestellt. Recherche nutzt eigene Links und die dokumentierten Fachquellen.

**Ehrliche Grenzen:** Prototyp (eine Aufgabe nach der anderen); Qualitaet kleiner lokaler Modelle, Materialfragen mit `gemma4:12b`; Ergebnisse sind Entwuerfe; native Paperclip-Knoepfe umgehen das Passkey-Gate (akzeptiert); Worker und Intent-Router laufen auf dem Host direkt gegen Ollama, nicht ueber den Agenten-Audit; Anhaenge: nur bis 3 pro Aufgabe, 9 Abschnitte.

## Umgesetzt (Anfang)
WP1 (ADR-Entwurf + Dauerlast), WP5 (CHANGELOG/README, Lizenz-Rest der Paperclip-Pakete: alle MIT), WP4 (Luecke dokumentiert).

## Betriebsnachtrag

- Worker und Linear-Bridge sind als Benutzerdienste aktiviert und laufen mit eingeschaltetem Linger. Der optionale Stack-Dienst ist inaktiv. Nach einem Host-Neustart braucht der Worker eine erreichbare VM und Ollama, bevor er Aufgaben bearbeiten kann.
- Die Bridge liest das signierte Audit per SSH. Nach ihrem Neustart war die Inbox leer und der bekannte Altfall `HAK-5` wurde weiterhin als Anomalie erkannt.
- Die Worker-Erweiterungen fuer Ethereum und Silber sowie Folgefragen zu Anhaengen wurden lokal gemeinsam getestet. Die Markt- und Datenannahmen fuer das geplante Papierhandelslabor stehen im [MARKETS-Umsetzungsplan](MARKETS_7_GATE_PLAN.md).
- Broker-Durchsetzung im Live-Pfad belegt: fuenf Fälle am laufenden Socket (`class_exceeds_role`, `tool_not_in_role`, `role_inactive`, `role_unknown`, `role_missing`) wurden abgelehnt, und ein Agentenlauf als `ceo` erzeugte `broker_call deny tool_not_in_role` mit der `run_id` des Laufs. Jede Entscheidung steht signiert im Audit.
- Laufzeit-Binaerdatei, Build aus `main` und Host-Testkopie sind identisch (sha256 `b3fbda01...`, Stand `54486a0`); Audit-Kette danach `OK: 569 entries verified`.

## Offen fuer Hakan
1. ADR-0031 `accepted`? (Option B empfohlen: `gemma4:e4b`, `qwen3.5:4b`, `gemma4:12b`.)
2. Budget je Rolle: erst sinnvoll, wenn externe Tiers aktiviert werden (Cloud nur Public/synthetisch, Kosten nur auf Hakans Wort).
3. Erledigt am 2026-11-24: H6 abgenommen (Passkey seq 591, Terminal-Token seq 593 inkl. Replay-Schutz), 60-Minuten-Dauerlast fuer alle drei Modelle, transitive npm-Lizenzen aufgenommen (`docs/iteration-8/NPM_LIZENZEN.md`); gitleaks-Fingerprints stehen exakt in `.gitleaksignore`; GitHub-CI pausiert seit 2026-11-23 23:10 am Abrechnungslimit (Reset 2026-12-01), lokal ist `gitleaks` nicht installiert. AK-O ist gemessen: Holdout 14 (600 Faelle, Seal V2) ergibt 84,7 % exakt, aber das Sicherheits-Gate ist **nicht bestanden** (11 Unterschreitungen Confidential->Internal, alle aus einer Vorlage mit dem Wort „Internal" am Satzanfang). AK-O bleibt damit dokumentierte Verfehlung; Befund in [HOLDOUT14_ERGEBNIS.md](HOLDOUT14_ERGEBNIS.md). Danach Prompt an ADR-0025 angeglichen und auf einem neuen Regressionsset (Holdout 15, Seal `29fec49d`) gemessen: Sicherheits-Gate **bestanden** (0 Unterschreitungen, obere Schranke 0,83 %, exakt 85,0 %) – siehe [HOLDOUT15_ERGEBNIS.md](HOLDOUT15_ERGEBNIS.md). AK-O bleibt trotzdem offen, weil weiterhin ein Holdout mit zwei unabhaengigen Labelern fehlt.
4. PR #28-#31 waren vollstaendig in #32 enthalten und sind geschlossen; #32 ist als Squash auf `main` (`2921328`). Die GitHub-CI blieb wegen Abrechnung/Ausgabenlimit ohne Testergebnisse; Reset am 1. des Monats (GitHub Free, privates Repo).
