# Vereinfachung der Bedienung (Konzept, Entwurf zur Entscheidung durch Hakan)

Befund (Hakan 2026-11-21): Freigeben/Aktivieren mit Token per Terminal ist fuer normale Benutzer zu kompliziert; unklar, wer administriert.

## Wer macht was (Zielbild)
- **Normale Benutzer** (Fachanwender): nur Paperclip-Aufgaben/Chat. Sehen nichts von Token, Terminal, VM.
- **Freigeber** (Board, wenige Personen): Entscheidungen und Agenten-Steuerung im Browser, ohne Terminal.
- **Betrieb/Admin** (1 Person oder Dienstleister): Start, Backup/Snapshots, Updates, Schluesselverwaltung; Terminal erlaubt.

## Wo es heute kompliziert ist und der Vorschlag
| Schmerzpunkt | Vorschlag | Aufwand |
|---|---|---|
| Token per Terminal erzeugen und kopieren | **Passkey/WebAuthn im Browser** (Fingerabdruck/Sicherheitsschluessel statt Terminal): Klick auf "Freigeben", Geraet bestaetigen, fertig; Server prueft nur den Public Key (bestehende Pruefung bleibt, Signaturformat wird um WebAuthn erweitert). Braucht eigenen ADR (Variante B aus WP1) | 3-4 PT |
| Zu viele Freigaben | **Stufen** (in der Policy angelegt): niedrige Risiken automatisch/nur informieren, Batch-Freigabe gleichartiger Anfragen, nur hohes Risiko einzeln signiert | 2 PT |
| Aktivieren braucht Token, Pausieren nicht (verwirrend) | In der UI erklaeren ("Sicherheitsfreigabe noetig, weil Risiko steigt"); mit Passkey ein Klick | 0,5 PT |
| Start: mehrere Befehle (Ollama, VM, Paperclip, Tunnel) | **Ein Startskript** `adc-up`/`adc-down` mit Selbsttest; spaeter Dienste (systemd) und Zugang ohne SSH-Tunnel (TLS, Reverse Proxy) | 1-2 PT |
| Login-/Passwort-Verwaltung | Passwortmanager-Vorgabe, MFA/Passkey fuer Board-Konten (ADR-0026), Einladungen statt Sign-up | 1 PT |
| Fehlermeldungen technisch | Klartext-Meldungen in der UI (statt `malformed_token`), Hinweis "Was tun?" | 1 PT |

## Empfehlung
1. Zuerst Stufen + Klartext-Meldungen + Startskript (schnell, wenig Risiko).
2. Dann Passkey/WebAuthn-Freigabe per ADR (grosser Gewinn fuer Freigeber).
3. Hakans echter Freigabeschluessel wird in H6 festgelegt (Hardware-Schluessel/Passkey bevorzugt, nie auf dem Server).
Bis dahin gilt `docs/GEBRAUCHSANWEISUNG.md`.

## Umsetzungsstand (2026-11-21)
Erledigt: Startskripte `infrastructure/vm/adc-up.sh`/`adc-down.sh`, Klartext-Fehlermeldungen in der Plugin-UI, ADR-0027 (Passkey, `proposed`). Offen: Stufen/Batch-Freigabe, Passkey-Umsetzung (nach ADR-Entscheid durch Hakan).
