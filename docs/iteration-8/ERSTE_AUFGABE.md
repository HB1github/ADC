# Erste echte Aufgaben an ADC-Agenten (Stand 2026-11-23)

Kurzanleitung fuer den Einstieg. Alle Agenten laufen lokal (T0, Ollama), mit Rollenpruefung ueber den Broker, Datenklassen-Erkennung und signiertem Audit.

## Aufgaben im Browser (Paperclip) per ADC-Worker
`adc-worker start` startet im Hintergrund den Worker (auf dem Host; `stop`, `status`, `log`, `once`). Er prueft alle 30 Sekunden Paperclip auf Aufgaben, die `research`, `qm`, `ceo` oder `project_management` zugewiesen sind, bearbeitet sie lokal und schreibt das Ergebnis als **Kommentar** in die Aufgabe (Status done). Unverstaendliches wird mit einer Erklaerung abgelehnt (cancelled).

**Du musst keine feste Formulierung kennen.** Schreibe als Titel einfach, was du moechtest ("Wettervorhersage fuer morgen in Hamburg", "Was sind die wichtigsten Nachrichten?", "Recherchiere zu Intervallfasten", "Bitcoin Kursverlauf seit 2021", "Was kannst du alles?"). Der Worker erkennt die Absicht mit einem lokalen Modell (`gemma4:e4b`, nur aus erlaubten Aufgabentypen waehlbar), fragt bei fehlenden Angaben nach (z. B. dem Ort: antworte mit einem Kommentar) und erklaert bei Unbekanntem, was moeglich ist. Die festen Formen unten funktionieren weiter und werden zuerst geprueft.

| Aufgabe anlegen als | Was passiert |
|---|---|
| Rolle `research`, Titel mit "Bitcoin"/"BTC" und "Preis/Kurs/Diagramm" (z. B. `Bitcoin Preis Diagramm 2020-2026`) | Jahrestabelle (Beginn, Ende, Aenderung, Tief, Hoch) und Quartals-Textdiagramm im Kommentar, SVG-Diagramm als Datei auf dem Host (`~/Projekte/adc-research/marktdaten/`). **Rechnerisch aus Blockchain.com-Daten, ohne Sprachmodell**, keine Anlageberatung |
| Rolle `research`, "Ethereum Kursverlauf seit 2022", "Solana Preis", "Silberpreis Entwicklung" (auch andere der unterstuetzten Coins, siehe `WEBRECHERCHE.md`) | Wie Bitcoin (Binance-Tageskerzen, Gegenprobe CoinGecko); **Silber nur 12 Monate als Naeherung** (silbergedeckter Token, plus Spotpreis) |
| Rolle `research`, "Gold Preis seit 2020" oder "Gold Vorhersage bis Ende 2026" | Gold wie Bitcoin (Tabelle, Diagramm, Spotpreis mit Gegenprobe). Bei "Vorhersage" **keine Prognose**, sondern eine Szenario-Bandbreite aus der bisherigen Schwankung |
| Rolle `research`, "Wettervorhersage ..." (Ort im Titel, sonst Rueckfrage) | Tabelle fuer heute/morgen/uebermorgen/Woche (Open-Meteo, rechnerisch ohne Modell, Modellvorhersage ohne Gewaehr) |
| Rolle `research`, Titel mit "Nachrichten" | Schlagzeilen (Tagesschau, DW, BBC) und Zusammenfassung wie `adc-news` |
| Rolle `research`, Titel `Recherche: <Thema>` | Bericht wie `adc-report` (Quellen, Zusammenfassung, qm-Pruefung) |
| beliebige Rolle, Beschreibung ab 80 Zeichen | der Agent bearbeitet den Text der Beschreibung (research: zusammenfassen, qm: pruefen, ceo: Entscheidungsvorlage, project_management: Projektstatus) |

In Paperclip: *New task*, Titel und Beschreibung eintragen, bei **Assignee** den Agenten waehlen (die Zuweisung nicht in den Titel schreiben). Kommentare erscheinen unter dem Board-Konto und tragen den Rollennamen im Text. **Chats** werden nicht bearbeitet. Der Worker ist ein Prototyp: eine Aufgabe nach der anderen, Ergebnisse sind Entwuerfe.

### Folgefragen zu einer erledigten Aufgabe
Ein weiterer Kommentar auf einer erledigten Aufgabe wird vom Worker beantwortet, aber nur als **Gegenpruefung von Kursdaten** (z. B. "Vergleiche und verifiziere mit anderen Quellen"): Er vergleicht die Blockchain.com-Werte mit Binance (Monatskerzen) und CoinGecko (aktueller Kurs). CoinMarketCap wird nicht genutzt (offizielle API braucht einen Schluessel, die Webseite wird nicht ausgelesen). Andere Folgefragen werden mit einem Hinweis beantwortet; dafuer bitte eine neue Aufgabe anlegen. Die roten Hinweise "Trying again ..." in Paperclip erscheinen, solange eine Aufgabe nach einem Kommentar unbeantwortet ist; die Antwort des Workers beendet sie.

### Anhaenge und Projektordner
In Paperclip bei der Aufgabe eine Datei anhaengen (Bild, PDF, Text/Markdown) und/oder einen Pfad im Text nennen (`/home/hb/Projekte/<Projekt>` oder eine Datei darin), dazu die Frage, z. B. `Kann es fuer unser Projekt /home/hb/Projekte/MARKETS-git funktionieren?` mit dem Prompt als Bild-Anhang. Der Worker liest das Material **lokal**: Bilder per Vision-Modell (Text wird abgeschrieben), PDF per `pdftotext`, Text direkt, bei einem Projektordner Uebersicht, README, AGENTS, Projektstand. Der Agent bekommt gesagt, was Anhang ("es") und was Projekt ("unser Projekt") ist, und beantwortet die Frage mit dem staerksten lokalen Modell (`gemma4:12b`): zuerst ja/teilweise/nein, dann Belege und **ausdruecklich das Fehlende**.
**Folgefragen:** Ein weiterer Kommentar in derselben Aufgabe (z. B. `Erstelle daraus einen Umsetzungsplan mit Phasen, Aufwand und Risiken`) wird als neue Frage zum selben Material beantwortet. So entstand z. B. der Umsetzungsplan fuer das 7-Gate-Lab in MARKETS (5 Phasen, 40 Tage Gesamtaufwand, Risiken) aus `ADC-23`. Lange Antworten sind auf 2.000 Token begrenzt.
Freigegeben sind nur Pfade unter `~/Projekte`, `~/Dokumente`, `~/Downloads`; nie Schluessel, `.env`, Datenbanken, `.git`, `.venv`, `~/adc-secrets`, `~/.ssh`. Nur Textdateien bis 2 MB, nur lesend. Pro Aufgabe bis 3 Anhaenge und 2 Pfade, insgesamt maximal 9 Abschnitte a 3.600 Zeichen (der Rest wird als "nicht gelesen" vermerkt). Die Klassifizierung (Secret wird blockiert) und das Audit laufen wie immer.

### Eigene Links (kostenlos, ohne Limit, ohne Schluessel)
Suche im Browser (Chrome, Google ...) so oft du willst, kopiere 1-6 Links in die **Beschreibung** der Aufgabe (Assignee `research`) und stelle im Titel deine Frage, z. B. Titel `Silberpreis: was sagen diese Seiten zur Entwicklung bis Ende 2026?`, Beschreibung `https://... und https://...`. Der Worker liest genau diese Seiten (`robots.txt` beachtet, nur oeffentliche Adressen, Text ohne JavaScript) und beantwortet die Frage lokal: erst eine kurze Antwort, dann die Belege mit Quellenangabe, am Ende die Linkliste. Nicht lesbare Seiten (Bezahlschranke, JavaScript, gesperrt) werden genannt und uebersprungen. Das ist der empfohlene Weg fuer beliebige Fragen, solange es keine eigene Suchmaschine gibt.

## Hinweis zum Chat in Paperclip
Ein Chat mit einem Agenten in Paperclip (z. B. "Chat with research") startet keinen Lauf mit deinem Text. Auftraege bitte ueber `adc-task`, `adc-research` oder `adc-report`.

## Worker als Dauerdienst (systemd)
`bash infrastructure/vm/adc-install-service.sh install` installiert den Worker als **systemd-Benutzerdienst** (`~/.config/systemd/user/adc-worker.service`): Er startet nach der Anmeldung, **startet nach einem Absturz selbst neu** (nach ca. 10 s, getestet mit `kill -9`) und mit `loginctl enable-linger $USER` (einmalig, ohne sudo) auch beim Systemstart ohne Anmeldung. Steuerung wie gewohnt mit `adc-worker start|stop|status|log` (nutzt systemd, wenn installiert). Ist die VM aus, meldet der Worker das einmal im Log und versucht es weiter. Optional startet `adc-install-service.sh install-stack` beim Systemstart den ganzen Stack (`adc-up.sh`: VM, Paperclip, Broker, Worker); das braucht Ollama beim Booten (`sudo systemctl enable ollama`, bisher aus) und belegt dauerhaft 16 GB RAM und 6 Kerne fuer die VM. Entfernen: `adc-install-service.sh uninstall`.

## Linear-Bridge (Betrieb)
Laeuft als Host-Dienst (`adc-install-service.sh install-bridge`, Details `services/linear-bridge/README.md`): fragt Linear jede Minute ab und meldet einen Alarm, wenn eine Aufgabe in Linear von Hand auf "Approved" steht, ohne dass die signierte Freigabe im Audit ist. Freigaben bleiben im Paperclip-Plugin (Passkey); Linear ist nur Anzeige.

## Voraussetzungen
- VM laeuft: `./infrastructure/vm/adc-up.sh` (startet auch den Broker; Ausgabe zeigt `[ok] Broker`).
- Neue Agenten `ceo` und `project_management`: Antraege sind gestellt, **du musst sie freigeben** (Paperclip, Tunnel `ssh -i ~/.ssh/adc_vm_key -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1`, Browser `http://localhost:3100`, Bereich fuer Freigaben/Approvals bzw. Inbox). Erst danach lassen sie sich starten. `research` und `qm` laufen bereits.

## Einen Auftrag geben
```
./infrastructure/vm/adc-task.sh <research|qm|ceo|project_management> datei1.md [datei2.md ...]
```
Das Skript legt die Dateien als Eingabe des Agenten ab (alte Eingaben wandern nach `~/adc-wp6/inputs-archiv/`), startet den Lauf und gibt das Ergebnis aus. Ergebnisse liegen in der VM unter `~/adc-wp6/out/`.

| Rolle | Modell (ADR-0031) | Aufgabe |
|---|---|---|
| research | qwen3.5:4b | Dokumente zusammenfassen, Quelle je Aussage |
| qm | gemma4:e4b | Quellenangaben und Widersprueche pruefen |
| ceo | gemma4:e4b | Entscheidungsvorlage: Kernaussage, Optionen, Risiken, Empfehlung |
| project_management | gemma4:e4b | Projektstatus: erledigt, offen, Risiken, naechste Schritte |

## Was der Agent tut und was nicht
- Liest nur die uebergebenen Markdown-Dateien (bis 10, je 4.000 Zeichen) plus Treffer aus dem Second Brain, soweit die Rolle `brain.search` darf (`research`, `qm`; `ceo`/`project_management` nicht, ihre Suche wird vom Broker abgelehnt und im Audit vermerkt).
- Bewertet die Datenklasse des gesamten Prompts. **Secret wird blockiert** (`blocked_secret`), eine nicht bestimmbare Klasse ebenfalls (fail-closed). Alles nur lokal.
- Antwort auf ca. 600 Token begrenzt (`ADC_NUM_PREDICT`). Keine Tools, kein Schreiben ins Second Brain, kein Internet.
- Nur synthetische oder freigegebene Inhalte eingeben. Die Qualitaet ist auf Dev-Saetzen gemessen (ADR-0031), nicht auf deinen echten Dokumenten: Ergebnisse immer pruefen, besonders Zahlen und Quellenangaben.

## Recherchebericht in einem Befehl
`adc-report "Thema" ["Wikipedia-Titel"]`: Quellen holen (arXiv, Wikipedia) -> `research` fasst zusammen -> `qm` prueft die Zusammenfassung gegen die Quellen -> `~/Projekte/adc-research/<thema>-<Zeit>/bericht.md` (Zusammenfassung, Pruefung, Quellenliste). Es ist ein **Entwurf**: Die Pruefung durch `qm` ist ein Hinweisgeber, kein Beweis. In einem Test hat `qm` zunaechst einen Aufsatz statt einer Pruefung geschrieben; der Auftrag wurde geschaerft (Aufgabe wird nach den Dokumenten wiederholt), die Pruefliste ist nun brauchbar, aber kleine Modelle bewerten Abstracts auch mal als "nicht belegt". Immer die Quellen selbst ansehen.

## Nachrichtenueberblick
`adc-news`: Schlagzeilen von Tagesschau, DW und BBC (RSS), lokal zusammengefasst. Wie bei allen Recherchen: nur Schlagzeilen/Kurztext, Aussagen bei Bedarf in der Quelle nachlesen.

## Recherche mit oeffentlichen Quellen
`adc-research "Thema"` holt arXiv-Abstracts und einen Wikipedia-Artikel auf dem Host und laesst `research` sie lokal zusammenfassen (Details und Grenzen: `docs/iteration-8/WEBRECHERCHE.md`).

## Antwortqualitaet (Beispiel aus dem Test)
Lokale Modelle ordnen nicht immer richtig ein: `project_management` listete einen **geplanten** Pilotstart (3. Dezember) unter "Erledigt". Ergebnisse deshalb immer gegenlesen, besonders Einordnungen, Zahlen und Quellen.

## Pruefen
- Audit der letzten Laeufe (VM): `ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 '~/adc-wp1b/bin/adc-core audit-export --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub --limit 12'`
- Oder im Browser: Seite "ADC Audit & Sicherheit" und "ADC Agenten".
- Pausieren geht ohne Token, Fortsetzen nur mit Passkey (Seite "ADC Agenten").

## Wenn etwas nicht klappt
| Meldung / Symptom | Ursache |
|---|---|
| Kein Ergebnis nach 5 Minuten | Lauf blockiert (Secret) oder Fehler; Audit ansehen, Agent evtl. pausiert/nicht freigegeben |
| Agent `ceo`/`project_management` startet nicht | Einstellungsantrag noch nicht vom Board freigegeben |
| `denied:tool_not_in_role` im Audit bei `ceo`/`project_management` | erwartet, die Rolle darf `brain.search` nicht |
| Broker fehlt | `ssh ... 'bash ~/adc-wp1b/infrastructure/vm/adc-broker.sh start'` |
