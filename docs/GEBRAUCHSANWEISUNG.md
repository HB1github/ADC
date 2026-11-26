# ADC - Gebrauchsanweisung (Stand Iteration 4, Demo-/Testbetrieb)

Diese Anleitung beschreibt, wie ein Mensch (Board/Admin) die ADC-Agenten beobachtet und steuert. Alle Befehle werden **einzeln** ausgefuehrt (nicht mehrere Zeilen auf einmal einfuegen). `$` bedeutet: Eingabe im Terminal auf dem Host (dein Rechner). `VM$` bedeutet: Eingabe in der VM (`ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1`).

## 1. Ueberblick: Wer macht was?

| Rolle | Darf | Braucht |
|---|---|---|
| **Betrachter (viewer)** | alle Seiten ansehen (Agenten, Audit, Second Brain, Entscheidungen), nichts aendern | Paperclip-Konto |
| **Operator** | zusaetzlich Agenten pausieren/deaktivieren, Anfragen ablehnen, Kill-Switch (nur risikosenkende Aktionen) | Eintrag in `operatorUserIds` |
| **Admin** (Hakan) | zusaetzlich Freigeben, Aktivieren/Fortsetzen, Passkey einrichten, Konfiguration | Eintrag in `allowedUserIds`, Passkey |
| **Betrieb** (heute ebenfalls Hakan) | VM/Ollama/Paperclip starten, Snapshots, Updates | Host-Zugang, SSH-Schluessel |
| **Agent** | fuehrt Aufgaben aus; Freigabestufe und Tools kommen aus seiner Rolle (`AGENTS/*.yaml`), nie selbst bestimmt; kann nie freigeben | - |

Jede Seite zeigt oben deine Rolle; Knoepfe, die du nicht nutzen darfst, fehlen. Rollen vergibt der Admin in der Plugin-Konfiguration (Nutzer-IDs, Komma-getrennt); sag dem Agenten "Nutzer <E-Mail> als Operator eintragen". Jeder Admin richtet seinen **eigenen Passkey** ein; in der Kette steht dann, wer freigegeben hat. Details: `DECISIONS/ADR-0029-rollenmodell.md`.

Merksatz: **Vorsichtige Aktionen gehen ohne Token** (Deaktivieren/Pausieren, Ablehnen, Kill-Switch). **Aktionen, die Risiko erhoehen, brauchen deinen signierten Token** (Freigeben, Aktivieren/Fortsetzen). Jede Aktion steht danach unveraenderbar signiert in der Audit-Kette.

## 1a. Eine weitere Person hinzufuegen (Admin)

Zwei Rollen sind getrennt: die **Paperclip-Mitgliedsrolle** (Einladung) und die **ADC-Rolle** (Plugin-Konfiguration). Ein Mensch braucht in Paperclip die Rolle **operator**; die Paperclip-Rolle `viewer` sperrt jede Nicht-GET-Anfrage, das ADC-Plugin liest seine Seiten per POST und zeigt dann nichts (403, "Viewer access is read-only"). Was die Person in ADC darf, bestimmt allein das Plugin: ohne Eintrag = ADC-viewer (nur lesen), `operatorUserIds` = Operator, `allowedUserIds` = Admin.

1. **Registrierung kurz oeffnen** (Sign-up ist absichtlich zu, ADR-0026; Paperclip-Neustart noetig, laufende Laeufe werden kurz unterbrochen, Daten bleiben). In der VM (`ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1`): Paperclip-Prozess beenden (`ps -eo pid,cmd | grep "[c]li/src/index.ts run"`, dann `kill <pid>`), dann starten wie `~/adc-wp1b/run/start.sh`, aber mit zusaetzlich `PAPERCLIP_AUTH_DISABLE_SIGN_UP=false` in der `env`-Zeile.
2. **Einladung** als Board (Admin): `http://localhost:3100/<KUERZEL>/company/settings/members?tab=invites`, Einladung fuer einen **Menschen** mit Rolle **operator** erzeugen; Link nicht anzeigen oder weitergeben. Das Kuerzel steht in der Adresszeile (hier `ADC`).
3. **Konto anlegen:** Die Person registriert sich in einem **getrennten Browser** (anderer Browser oder Profil; Inkognito-Fenster teilen sich die Sitzung) mit ihrer E-Mail und einem Passwort aus dem Passwortmanager, meldet sich an und oeffnet den Einladungslink. Wer ein Passwort erzeugt, tut es lokal ohne Anzeige: `openssl rand -base64 24 | tr -d '\n' > ~/adc-secrets/<name>.pw`, dann `xclip -selection clipboard < ~/adc-secrets/<name>.pw`.
4. **Genehmigen:** Als Board unter Members "Pending human joins" genehmigen. Fehlermeldung "No organization access" heisst: Einladung noch nicht angenommen oder nicht genehmigt.
5. **Registrierung wieder schliessen:** Paperclip beenden und mit `bash ~/adc-wp1b/run/start.sh` normal starten (ohne die Variable). Pruefen: ein Anmeldeversuch zum Registrieren muss `EMAIL_PASSWORD_SIGN_UP_DISABLED` liefern.
6. **ADC-Rolle setzen (nur wenn mehr als viewer):** Die User-ID der Person (steht im Log/den Members; keine Zugangsdaten) im Board-Fenster eintragen: `http://localhost:3100/<KUERZEL>/company/settings/instance/plugins` -> **ADC Audit & Sicherheit -> Configure**. Die Felder stehen **ueber** ihrer Beschreibung: das leere Feld ueber "Operatoren duerfen Agenten pausieren ..." ist `operatorUserIds` (Komma-getrennt), das Feld ueber "Nur diese Nutzer duerfen schreiben ..." ist `allowedUserIds` (Admins, nicht aendern). **Save Configuration**. Wirkt sofort, die Person laedt die Seite neu.
7. **Pruefen:** Person oeffnet `/<KUERZEL>/adc-control`: oben "Deine Rolle: ..." und passende Knoepfe. Aenderungen am Rollenmodell werden im Testplan `docs/iteration-7/TESTINSTANZ_ZWEITES_KONTO.md` nachvollzogen.

Entfernen: ID aus der Plugin-Konfiguration loeschen und das Mitglied unter Members entfernen oder sperren.

## 1b. Wo rechnet das Modell? (GPU)

Die GPU ist eingebunden, sie sitzt aber **nicht** in der VM:

| Ort | Was laeuft dort |
|---|---|
| **Host** (dein Rechner) | NVIDIA RTX 3080, 10 GB VRAM, Treiber mit CUDA. Hier laeuft **Ollama** mit `gemma4:e4b` - laut `ollama ps` **`100% GPU`**, rund 5,2 GB VRAM belegt, ~180 tok/s (ADR-0031). |
| **VM** (Debian, 6 CPUs, 15 GB) | Paperclip, `adc-core`, Broker, Audit-Kette. **Kein** GPU-Passthrough (`/dev/nvidia*` fehlt), kein PyTorch. |
| Verbindung | Die VM erreicht das Host-Ollama ueber `guestfwd` auf `10.0.2.100:11434`; nach aussen gilt die Endpoint-Allowlist, es geht nichts an eine Cloud. |

Selbst pruefen: `ollama ps` auf dem Host (Spalte `PROCESSOR` muss `100% GPU` zeigen) und
`nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv`.

Merke: **Jede** Modellantwort laeuft also auf der GPU. Wird die GPU zeitweise nicht genutzt
(0 % Auslastung, Modell nach 5 Minuten Leerlauf entladen), ist das normal. Volle GPU-Auslastung
entsteht bei Klassifizierungen und Holdout-Laeufen; die blockiert dann auch das Display.

## 2. Alles starten (Host + VM)

**Einfach (empfohlen):** `$ infrastructure/vm/adc-up.sh` (im Repo-Ordner). Das Skript prueft Ollama (`gemma4:e4b`), startet die VM und Paperclip falls noetig, prueft die Audit-Kette und gibt am Ende den Tunnel-Befehl aus. Ausgabe `[ok]` je Schritt; bei `[FEHLT]` steht daneben, was zu tun ist (z. B. `sudo systemctl start ollama`).

1. Tunnel: `$ tools/paperclip-tunnel.sh start` (Hintergrund, ueberlebt das Terminal; `stop` beendet ihn). Ohne Tunnel zeigt der Browser "Failed to fetch", denn Paperclip laeuft **in der VM** auf 127.0.0.1:3100 - der Host hat keinen Port dorthin.
2. Browser: **`http://localhost:3100`** - bitte `localhost`, nicht `127.0.0.1`: der Passkey ist an `http://localhost:3100` gebunden (`passkeyOrigin`), mit der IP scheitert WebAuthn.

Herunterfahren (z. B. vor einem Snapshot): `$ infrastructure/vm/adc-down.sh`.

**Von Hand (Hintergrund, falls das Skript nicht geht):** Ollama `systemctl status ollama`; VM-Startbefehl siehe `infrastructure/vm/README.md`; Paperclip `ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'bash ~/adc-wp1b/run/start.sh'` und Health pruefen (`curl http://127.0.0.1:3100/api/health` in der VM = 200).

## 3. Anmelden

Mit dem Board-Konto (E-Mail `board@adc.invalid`). Das Passwort liegt **nur im Passwortmanager** (Eintrag `ADC Paperclip Board`); nie anzeigen, nie in Chat, Repo, Logs oder Screenshots. Selbst registrieren geht nicht (Sign-up geschlossen, Absicht). Passwort aendern (Rotation): `infrastructure/vm/rotate_board_password.py` (Aufruf im Dateikopf; das neue Passwort landet nur in der Zwischenablage, danach in den Manager einfuegen und `xsel -c`). Passwort verloren? Siehe `docs/iteration-4/ZUGANG_WIEDERHERSTELLEN.md` (nur mit Hakans Freigabe, Snapshot vorher).

## 4. Die ADC-Seiten

Links im Menue (ggf. unter "More") oder direkt: `http://localhost:3100/ADC/<seite>`.

| Seite | Adresse | Zweck |
|---|---|---|
| ADC Agenten | `/ADC/adc-agents` | Karten/Liste aller Agenten: Ampel (bereit, aktiv, pausiert, Fehler), letzter Lauf, Laeufe und Fehler 24 h, Datenklasse, Tier, Modell. Buttons Deaktivieren/Aktivieren |
| ADC Entscheidungen | `/ADC/adc-decisions` | Offene Freigabe-Anfragen der Agenten: Freigeben oder Ablehnen |
| ADC Steuerung | `/ADC/adc-control` | Pausieren/Fortsetzen je Agent, Kill-Switch, Verlauf der Steueraktionen |
| ADC Audit | `/ADC/adc` | Zustand der Audit-Kette (verifiziert?), Laeufe, Klassifizierung |
| Dashboard | `/ADC/dashboard` | Widget "Audit-Kette: verifiziert - N Eintraege" |

Kein Schreibzugriff (Buttons fehlen oder Meldung `not_a_board_user`/`user_not_allowed`)? Deine Nutzer-ID steht dann nicht in der Plugin-Konfiguration `allowedUserIds` (Betrieb: siehe Abschnitt 9).

## 5. Einen Agenten deaktivieren (pausieren) - ohne Token

1. `/ADC/adc-agents` oeffnen.
2. Bei der Karte auf **Deaktivieren ...** klicken.
3. Begruendung eintragen (Pflicht, mind. 5 Zeichen, z. B. "Recherche abgeschlossen").
4. **Bestaetigen**. Die Karte zeigt "pausiert" (grauer Punkt). Der Agent startet keine neuen Laeufe.
5. Pruefen: In `/ADC/adc-control` steht unter "Letzte Steueraktionen" ein Eintrag `pause` mit deiner Begruendung.

Hinweis: Das Sprachmodell auf der GPU wird davon nicht beruehrt; Ollama gibt es nach 5 Minuten Leerlauf selbst frei.

## 6. Einen Agenten aktivieren (fortsetzen) - mit signiertem Token (Notfallweg, Passkey siehe 6a)

Das Aktivieren erhoeht das Risiko und braucht deinen Nachweis. Im Alltag geht das per **Passkey** (6a). Der Terminal-Token ist der Notfallweg und wird mit **deinem Freigabe-Schluessel** signiert (`~/adc-secrets/hakan_approver.seed` auf deinem Rechner; der Server kennt nur den Public Key, `SECURITY/keys/hakan_approver.pub.hex`). Seit 2026-11-21 ersetzt dieser Schluessel den frueheren Demo-Schluessel (Tokens mit dem Demo-Schluessel werden abgelehnt).

1. `/ADC/adc-agents`, Karte, **Aktivieren ...**.
2. Der Dialog zeigt einen grauen Kasten mit `adc-core sign-approval --issue '...' --diff-hash '...' ...`. Daraus nur die Werte nach `--issue` und `--diff-hash` verwenden.
3. Token erzeugen: dein Schluessel geht nur per Eingabe in den Befehl (nie ausgeben, nie in der VM speichern). Im Repo-Ordner auf dem Host:
   ```
   $ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 "~/adc-wp1b/bin/adc-core sign-approval --issue '<aus dem Dialog>' --diff-hash '<aus dem Dialog>' --approver hakan --ttl-secs 900 --key-stdin" < ~/adc-secrets/hakan_approver.seed | tee /tmp/token.json | python3 -m json.tool >/dev/null && echo JSON_OK
   ```
   Kommt `JSON_OK`, ist der Token sauber.
4. `$ cat /tmp/token.json` zeigt **eine einzige Zeile** `{"approver":"hakan", ... ,"v":1}` (der Token ist eine Signatur, kein Schluessel, und 15 Minuten gueltig). Markieren, kopieren und im Dialog in das grosse Feld **Token** einfuegen (ohne Prompt, ohne Zeilenumbruch). Danach `$ rm /tmp/token.json`.
5. Begruendung eintragen, **Bestaetigen**. Karte zeigt "bereit".
6. Der Token gilt genau einmal; ein zweiter Versuch wird abgelehnt.

Der private Schluessel wird nie vom Agenten gelesen oder erzeugt.

## 6a. Freigeben und Aktivieren per Passkey (Handy, ohne Terminal)

Voraussetzung: Passkey einmalig eingerichtet. **Wichtig:** Rufe die Seite unter `http://localhost:3100` auf (nicht `127.0.0.1`), WebAuthn akzeptiert keine IP-Adresse. Der Tunnel ist derselbe. Browser: Chrome/Chromium (Brave kann die Handy-Anbindung teilweise nicht).

**Einrichten (einmal):**
1. `http://localhost:3100/ADC/adc-control` oeffnen, Kasten "Passkey (Freigabe ohne Terminal)".
2. **Passkey einrichten ...** klicken. Der Browser zeigt eine Auswahl: "Handy oder Tablet verwenden" waehlen, den QR-Code mit dem Handy scannen, dort per Fingerabdruck/Gesicht/PIN bestaetigen (Bluetooth am Handy und Rechner an).
3. Erfolg: gruene Meldung "Passkey registriert". Der Passkey wird nur einmal angelegt; ein Austausch geht nur durch den Admin (Plugin-Konfiguration `passkeyAllowReplace`).

**Nutzen (wichtig: Seite waehlen):** Bei "Freigeben ..." (Entscheidungen) oder "Aktivieren ..." (Seite **ADC Agenten** `/ADC/adc-agents`; auf der Seite **ADC Steuerung** bietet "Fortsetzen ..." nur den Terminal-Token) auf **Mit Passkey bestaetigen** klicken (bei Aktivieren vorher Begruendung eintragen), am Handy bestaetigen, fertig. Das Terminal und der Token entfallen. Der Server prueft Signatur, Adresse, Ablauf (5 Minuten) und Einmaligkeit und schreibt `hitl_approved` mit `method: passkey` in die Kette. Der Token-Weg bleibt als Notfall bestehen.

Fehlermeldungen (Klartext in der UI): "Falsche Adresse" (localhost nutzen), "Passkey abgebrochen" (Handy entsperren, Bluetooth an), "kein Passkey eingerichtet".

## 7. Eine Freigabe-Anfrage bearbeiten (Entscheidungen)

Wenn ein Agent etwas tun will, das eine Freigabe braucht (z. B. Daten an ein Cloud-Modell senden), erscheint es unter `/ADC/adc-decisions`, sortiert nach Risiko (hoch zuerst).

1. Eintrag lesen: Aktion im Klartext, Datenklasse, Tier, Policy-Treffer, Risiko, Kontext-Hash.
2. **Freigeben ...**: wie in Abschnitt 6 einen Token fuer genau diese Anfrage erzeugen (Befehl steht im Dialog), Token einfuegen, Begruendung, **Freigabe bestaetigen**.
3. **Ablehnen ...**: nur Begruendung (Pflicht), **Ablehnung bestaetigen**; kein Token noetig.
4. Der Verlauf ("Entschieden") zeigt wer wann was entschieden hat. Fehlversuche (falscher/abgelaufener Token) stehen als "Fehlversuche" darunter.

## 8. Kill-Switch (alle Agenten sofort stoppen)

`/ADC/adc-control` -> **Kill-Switch ausloesen ...** -> Begruendung -> **Alle Agenten pausieren**. Fortsetzen geht danach nur einzeln mit Token (Abschnitt 6). Kein Token noetig fuers Ausloesen.

## 9. Audit pruefen (ist alles unveraendert?)

- Im Browser: Dashboard-Widget oder `/ADC/adc` - gruen "Audit-Kette: verifiziert".
- Im Terminal: `VM$ ~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub` -> `OK: N entries verified`. Jeder andere Text bedeutet: Kette veraendert oder beschaedigt -> Betrieb informieren, nichts loeschen.

## 9a. Second Brain (Wissensbasis der Agenten)

Das Second Brain ist ein Obsidian-Vault in Git (`second-brain/`, Markdown mit Pflicht-Frontmatter `data_class`, `owner`, `source`, `updated`; Regeln: `second-brain/README.md`). Agenten lesen es **nur** ueber den Broker bis zu ihrer Klassengrenze; sie schreiben nichts.

- **Seite:** `http://localhost:3100/ADC/adc-brain` (nur lesend): Notizen und Abschnitte im Index, Klassenverteilung, Zugriffe und blockierte Zugriffe der letzten 24 Stunden, Auffaelligkeiten (nicht indexierte Notizen mit Grund, Injection-Verdacht), letzte Zugriffe.
- **Vault pruefen (vor jedem Commit):** `python3 tests/brain/check_vault.py second-brain` (Exit 0 = sauber). Meldet fehlende Datenklasse, Secrets, kaputte Links, Injection-Formulierungen.
- **Indexieren (VM):** `adc-core brain-index --vault <Vault> --index <index.db> --db <audit.db> --audit-key-file <Schluesseldatei>`. Notizen mit Secret oder ohne gueltige Klasse werden uebersprungen und auf der Seite gemeldet; Notizen mit Injection-Verdacht werden auf Restricted angehoben.
- **Modellwechsel:** Der Index speichert Modell und Dimension; die Suche nutzt das gespeicherte Modell und lehnt ein abweichendes `--model` ab. Bei einem Wechsel (oder einem Altindex ohne Angabe) `brain-index ... --model <neu> --rebuild` ausfuehren: baut neu in `<index>.new` und ersetzt den Index erst nach Erfolg (Zugriffe vorher pausieren). Fehler: `index_model_mismatch`, `index_dim_mismatch`, `index_no_metadata`.
- **Notiz loeschen (DSGVO):** Datei im Vault loeschen oder nach `99-Archive` verschieben und neu indexieren, oder sofort `adc-core brain-forget --index <index.db> --db <audit.db> --audit-key-file <Schluesseldatei> --path <Pfad>`; Inhalte werden physisch ueberschrieben.
- **Wenn ein Agent nichts findet:** Seite "ADC Second Brain" -> "Blockierte Zugriffe" zeigt den Grund (z. B. `class_too_high`: die Notiz hat eine hoehere Klasse als die Freigabe des Agenten).

## 9c. Aufgaben an die Agenten geben (Browser und Terminal)
Seit Iteration 8 laeuft ein **Worker** auf dem Host (startet mit `adc-up.sh`, `adc-worker status|stop|log`). In Paperclip *New task*, Titel und Beschreibung in freier Sprache, bei **Assignee** `research` (Nachrichten, Recherche, Kurse, Wetter, Links, Anhaenge, Projektpfade) bzw. `qm`, `ceo`, `project_management` (Text bearbeiten); das Ergebnis erscheint als Kommentar. Bei fehlenden Angaben fragt der Worker nach (Antwort als Kommentar). Alles Weitere, Beispiele und Grenzen: `docs/iteration-8/ERSTE_AUFGABE.md`. Im Terminal: `adc-task`, `adc-research`, `adc-report`, `adc-news`. Ergebnisse sind Entwuerfe lokaler Modelle: Zahlen und Quellen selbst pruefen.

## 9b. Agentenrollen (Freigabe und Tools je Rolle)
Die Rolle eines Agenten steht in `AGENTS/<rolle>.yaml` (Freigabestufe, erlaubte Tools, Aktivstatus). Nach jeder Aenderung `python3 tests/roles/build_roles.py` ausfuehren (erzeugt `AGENTS/roles.json`, die CI prueft sie). Der Broker erzwingt die Rollen, wenn seine Konfiguration `"roles_file": "<Pfad>/AGENTS/roles.json"` enthaelt; ohne diesen Eintrag gilt nur die Klassengrenze der Konfiguration. Stand 2026-11-21: `research_innovation` und `qm` sind aktiv (nur lesend), Freigabe `Internal`, nur Tier T0, beide duerfen das Second Brain lesen. Ablehnungsgruende im Audit/der Seite "Second Brain": `role_missing`, `role_unknown`, `role_inactive`, `tool_not_in_role`, `class_exceeds_role`.

## 10. Betrieb (nur Admin)

- **Snapshot vor Aenderungen:** VM ausschalten (`$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'sudo poweroff'`, dann `$ while pgrep -x qemu-system-x86 >/dev/null; do sleep 2; done`), `$ qemu-img snapshot -c <name> /home/hb/adc-vm.qcow2`, `$ qemu-img snapshot -l /home/hb/adc-vm.qcow2`, VM wieder starten. Zurueck: `qemu-img snapshot -a <name> ...` (VM aus).
- **Plugin-Konfiguration** (`allowedUserIds` etc.): `infrastructure/vm/README.md` und `apps/paperclip-plugin-adc/README.md`.
- **Anker:** `adc_anchor.sh` (periodischer Checkpoint; Erstanker mit Hakans Schluessel offen).

## 11. Fehlerbehebung

| Meldung / Symptom | Ursache | Loesung |
|---|---|---|
| "Failed to fetch" im Browser | Tunnel zu | Tunnel-Terminal neu starten (Abschnitt 2, Schritt 4) |
| "Email and password sign up is not enabled" | Sign-up ist absichtlich zu | Mit bestehendem Konto anmelden (Abschnitt 3) |
| "No organization access" | Konto ist angemeldet, aber noch kein Mitglied | Einladung annehmen und als Board genehmigen (Abschnitt 1a) |
| "Viewer access is read-only" / ADC-Seiten leer, Log 403 | Paperclip-Rolle `viewer` sperrt das Plugin | In Members die Rolle auf `operator` setzen (Abschnitt 1a) |
| "Organization not found ... prefix" / "Page not found" | falsches Kuerzel oder Seitenname | Kuerzel aus der Adresszeile nehmen (hier `ADC`); Seiten `adc-agents`, `adc-decisions`, `adc-control` (ohne "s") |
| "Plugin not found" in den Plugin-Einstellungen | Adresse beim Einfuegen abgeschnitten | ueber `/<KUERZEL>/company/settings/instance/plugins` -> Configure gehen |
| Rolle zeigt "Betrachter", obwohl Operator gewollt | ID nicht (oder falsch) in `operatorUserIds` gespeichert | Plugin-Konfiguration pruefen, speichern, Seite neu laden (Abschnitt 1a Punkt 6) |
| `REJECTED: malformed_token` | Im Token-Feld steht mehr/weniger als das reine JSON | Nur die eine JSON-Zeile `{...}` einfuegen, `JSON_OK`-Test aus Abschnitt 6 |
| `expired` | Token aelter als 15 Minuten | Neuen Token erzeugen |
| `wrong_issue` / `diff_hash_mismatch` | Token fuer eine andere Anfrage/anderen Agenten | Befehl **aus dem aktuellen Dialog** nehmen |
| `invalid_signature` / `wrong_approver` | Falscher Schluessel | Richtigen Approver-Schluessel nutzen |
| Nonce bereits benutzt | Token schon einmal verwendet | Neuen Token erzeugen |
| `allowedUserIds_not_configured` / `user_not_allowed` / `not_a_board_user` | Nutzer-ID nicht eingetragen | Betrieb: ID in Plugin-Konfiguration eintragen |
| `Begruendung (mind. 5 Zeichen) erforderlich` | Feld leer/zu kurz | Begruendung ergaenzen |
| `Failed to get "write" lock` (qemu-img) | VM laeuft | VM erst ausschalten |
| `bash: Syntaxfehler ... »do«` | Zwei Zeilen zusammen eingefuegt | Befehle einzeln ausfuehren |
| Anmeldung 429 | Rate-Limit | Einige Minuten warten |
| Ollama liefert keine Modelle | Dienst als falscher Nutzer gestartet | `sudo systemctl start ollama`, nicht `ollama serve` |

Die UI zeigt bei abgelehnten Aktionen jetzt einen Klartext mit Handlungshinweis; der technische Code steht in Klammern dahinter.

## 12. Sicherheitsregeln (kurz)
Passwoerter, Schluessel, Tokens und Einladungslinks werden nie am Bildschirm angezeigt (Zwischenablage oder Passwortmanager), nie in Chats, Tickets, Repo, Logs oder Screenshots. Echte Freigabeschluessel nie dem Agenten geben. Bei Zweifel: Kill-Switch oder Deaktivieren - das ist immer sicher.
