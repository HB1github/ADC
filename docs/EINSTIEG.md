# ADC – Einstieg (Stand 26.11.2026)

ADC ist deine lokale Agenten-Plattform: Agenten bearbeiten Aufgaben, du beobachtest, steuerst und gibst frei. Die Modelle laufen auf deinem Rechner (Ollama). Jede Freigabe und Steuerungsaktion wird in einer signierten Audit-Kette protokolliert.

Die Oberfläche ist **Paperclip** (läuft in der VM), die Seiten mit „ADC“ im Namen kommen vom ADC-Plugin.

## 1. Starten und anmelden

Alle Befehle im Projektordner `~/Dokumente/ADC`.

1. Starten (prüft Ollama, startet VM, Paperclip, Broker und Worker, prüft die Audit-Kette):
   ```bash
   infrastructure/vm/adc-up.sh
   ```
   Jeder Schritt meldet `[ok]` oder `[FEHLT]`. Läuft schon alles, schadet der Aufruf nicht.
2. Tunnel zur VM öffnen:
   ```bash
   tools/paperclip-tunnel.sh start
   ```
3. Browser: **http://localhost:3100**, anmelden mit `board@adc.invalid`. Das Passwort steht in deinem Passwortmanager unter „ADC Paperclip Board“.

> Immer `localhost` verwenden, nie `127.0.0.1`: Sonst funktioniert der Passkey nicht. `adc-up.sh` nennt am Ende noch die alte Adresse und einen eigenen Tunnel-Befehl; nimm stattdessen die Schritte 2 und 3.

Herunterfahren: `infrastructure/vm/adc-down.sh`

## 2. Die Seiten

Du findest sie im Menü links (eventuell unter „More“).

| Seite | Link | Wofür |
|---|---|---|
| ADC Agenten | http://localhost:3100/ADC/adc-agents | Zustand aller Agenten; deaktivieren und aktivieren |
| ADC Entscheidungen | http://localhost:3100/ADC/adc-decisions | Freigabe-Anfragen als Liste, mit Verlauf |
| ADC Freigaben | http://localhost:3100/ADC/adc-board | Dieselben Anfragen als Board mit Spalten |
| ADC Steuerung | http://localhost:3100/ADC/adc-control | Pausieren, Fortsetzen, Kill-Switch, Passkey einrichten |
| ADC Audit | http://localhost:3100/ADC/adc | Ist die Kette verifiziert? Letzte Läufe |
| ADC Assistent | http://localhost:3100/ADC/adc-chat | Chat, auf Wunsch per Sprache |
| ADC Second Brain | http://localhost:3100/ADC/adc-brain | Indexstand und Zugriffe der Agenten, nur lesend |

Agenten: `research`, `qm`, `ceo`, `project_management`.

## 3. Häufige Aufgaben

### Einem Agenten eine Aufgabe geben
1. In Paperclip **New task** wählen.
2. Titel und Beschreibung in normaler Sprache schreiben.
3. Bei **Assignee** den Agenten wählen. Die Zuweisung nicht in den Titel schreiben.
4. Der Worker prüft alle 30 Sekunden. Das Ergebnis erscheint als **Kommentar** in der Aufgabe.

| Du willst | Agent | Beispiel |
|---|---|---|
| Nachrichten, Recherche, Wetter, Kurse | `research` | „Wettervorhersage für morgen in Hamburg“ |
| Fragen zu bestimmten Webseiten | `research` | Frage als Titel, 1–6 Links in die Beschreibung |
| Text zusammenfassen | `research` | Text in die Beschreibung (ab 80 Zeichen) |
| Text prüfen | `qm` | ebenso |
| Entscheidungsvorlage | `ceo` | ebenso |
| Projektstatus | `project_management` | ebenso |

- Ergebnisse sind **Entwürfe**. Zahlen, Einordnungen und Quellen selbst prüfen.
- Ein Chat mit einem Agenten in Paperclip startet keinen Lauf. Nutze eine Aufgabe.
- Du kannst Dateien anhängen oder Pfade unter `~/Projekte`, `~/Dokumente`, `~/Downloads` nennen. **Vorsicht:** Der Worker liest, was dort genannt ist, und das Ergebnis kann Inhalte daraus im Kommentar zeigen.
- Wird das Ergebnis nicht zugestellt, versucht der Worker es höchstens dreimal. Ein neuer Kommentar startet einen neuen Anlauf.

Mehr Beispiele: [ERSTE_AUFGABE.md](iteration-8/ERSTE_AUFGABE.md)

### Eine Freigabe bearbeiten
Auf **ADC Entscheidungen** (oder **ADC Freigaben**). Zuerst Aktion, Agent, Datenklasse, Tier, Policy und Risiko lesen.

- **Freigeben ...** – entweder per **Passkey** (am Handy bestätigen) oder per signiertem Token: den im Dialog gezeigten Befehl ausführen und das Ergebnis in das Token-Feld einfügen. Terminal-Anleitung: [Gebrauchsanweisung, Abschnitt 6](GEBRAUCHSANWEISUNG.md). Ein Token gilt einmal.
- **Ablehnen ...** – Begründung eintragen (mindestens 5 Zeichen), kein Token nötig.

Auf dem Board ist Ziehen nur ein Vorschlag. Freigegeben wird erst mit Passkey oder Token.

**Eine leere Liste ist derzeit normal.** Weder Agenten noch Worker erzeugen bisher selbst Freigabe-Anfragen, auch nicht durch eine Aufgabe in Paperclip. Anfragen entstehen nur durch den Befehl `adc-core hitl-request` (von Hand oder durch Tests). Am 26.11. wurde zum Ausprobieren die Anfrage `ui-test-1` angelegt (ohne Wirkung). Die Knöpfe „Aktivieren“ und „Fortsetzen“ für angehaltene Agenten funktionieren unabhängig davon.

### Passkey einrichten (einmalig, nur Admin)
**ADC Steuerung** → **Passkey einrichten ...** → „Handy oder Tablet verwenden“ → QR-Code scannen und am Handy bestätigen. Bluetooth muss an Handy und Rechner aktiv sein. Empfohlen: Chrome oder Chromium. Ist der Passkey schon eingerichtet, zeigt die Seite das an.

### Agenten anhalten und fortsetzen
| Aktion | Wo | Was du brauchst |
|---|---|---|
| Anhalten | Agenten: **Deaktivieren ...** · Steuerung: **Pausieren ...** | Begründung |
| Fortsetzen | Agenten: **Aktivieren ...** · Steuerung: **Fortsetzen ...** | Begründung und Passkey oder Token |
| Alle anhalten | Steuerung: **Kill-Switch ausloesen ...** | Begründung |

Anhalten ist ab der Rolle Operator möglich, Fortsetzen nur als Admin. **Im Zweifel anhalten.**

### Den Assistenten nutzen
**ADC Assistent**: Nachricht schreiben und **Senden**, oder per Sprechtaste sprechen. **Neue Aufgabe** beginnt ein neues Thema. Er arbeitet derzeit mit der Rolle `qm` bis zur Datenklasse `Internal`. Über Chat oder Stimme kann nichts freigegeben werden.

### Prüfen, ob die Audit-Kette unverändert ist
**ADC Audit** zeigt den Prüfstatus. Im Terminal:
```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  '~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub'
```
Erwartet: `OK: N entries verified`. Bei jeder anderen Ausgabe **nichts löschen** und die Ursache klären. Zu den Grenzen dieser Prüfung siehe Abschnitt 6.

## 4. Rollen

| Rolle | Darf |
|---|---|
| Betrachter | Seiten ansehen, Assistent nutzen |
| Operator | zusätzlich anhalten, ablehnen, Kill-Switch |
| Admin | zusätzlich freigeben, fortsetzen, Passkey einrichten |

Fehlen Knöpfe, hat dein Konto nicht die nötige Rolle. Weitere Personen hinzufügen: [Gebrauchsanweisung, Abschnitt 1a](GEBRAUCHSANWEISUNG.md).

## 5. Wenn etwas nicht geht

| Problem | Das hilft |
|---|---|
| „Failed to fetch“ oder Seite lädt nicht | `tools/paperclip-tunnel.sh status`, dann `start`; läuft die VM? `infrastructure/vm/adc-up.sh` |
| Seite verhält sich nach einem Update seltsam | Browser-Tab neu laden |
| Passkey: „Falsche Adresse“ | `localhost` statt `127.0.0.1` verwenden |
| Aufgabe bleibt ohne Antwort | `adc-worker status`, dann `adc-worker log`; ist ein Agent zugewiesen? |
| Linear-Abgleich hakt | `systemctl --user status adc-bridge`; Log: `~/Projekte/adc-research/bridge.log` |
| `user_not_allowed`, `not_a_board_user` | Rolle fehlt (Abschnitt 4) |
| Token abgelehnt (`expired`, `diff_hash_mismatch`) | Neuen Token mit dem Befehl aus dem aktuellen Dialog erzeugen |

Weitere Meldungen: [Gebrauchsanweisung, Abschnitt 11](GEBRAUCHSANWEISUNG.md).

## 6. Bekannte Einschränkungen

- **ADC Agenten:** „Läufe 24 h“, „Fehler“ und „letzter Lauf“ stammen aus den letzten 1.000 Audit-Einträgen und können unvollständig sein.
- **ADC Audit:** zeigt nur einen Ausschnitt der jüngsten Einträge.
- **Audit-Anker:** Seit 26.11. setzt der Host stündlich eigene Anker (`tools/audit_anchor_host.py status`, Log `~/adc-anchor/anchor.log`; `ALARM` heißt: nichts löschen, untersuchen). Einträge seit dem letzten Anker sind noch ungeschützt, und die Anker liegen nur auf diesem Rechner. Details: [Anker-Doku](../SECURITY/anchors/README.md)
- **Rollen und Second Brain:** `ceo` und `project_management` dürfen das Second Brain nicht durchsuchen. Eine Ablehnung im Audit ist dort erwartet.

## 7. Sicherheitsregeln

- Passwörter, Schlüssel, Tokens und Einladungslinks nie in Chats, Aufgaben, Repo, Logs oder Screenshots.
- Deinen Freigabe-Schlüssel nie einem Agenten geben und nie in die VM kopieren.
- Nur Material verwenden, das die Agenten lesen dürfen.

Ausführliche, teils ältere Referenz: [GEBRAUCHSANWEISUNG.md](GEBRAUCHSANWEISUNG.md). Wo sie dieser Seite widerspricht: Beim Freigeben gibt es kein Begründungsfeld, und „Fortsetzen“ auf der Steuerungsseite bietet auch den Passkey.
