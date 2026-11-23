# Kontrollierte Webrecherche fuer den Agenten `research` (2026-11-23)

Die VM hat kein Internet. Recherche laeuft deshalb in zwei getrennten Schritten: Der **Host** holt oeffentliche Quellen, der **Agent** fasst sie lokal zusammen.

```
adc-research "quantum machine learning" ["Wikipedia-Titel"]
```
1. `infrastructure/vm/adc_websource.py` holt ueber **offizielle Schnittstellen**: arXiv-API (bis 7 Abstracts je Anfrage) und Wikipedia-API (1 Artikel). Je Quelle eine Markdown-Datei mit Quelle, URL, Abrufdatum, Lizenzhinweis in `~/Projekte/adc-research/<thema>-<Zeit>/` (ausserhalb des Repos).
2. `adc-task research` fasst die Dateien lokal zusammen (Broker, Klassifizierer, Audit wie immer); Ergebnis `ergebnis.md` im selben Ordner.

## Kursdaten (Bitcoin)
`adc_marketdata.py btc [von] [bis]` (auch als Aufgabentyp im Worker): historische BTC/USD-Kurse von der offenen Blockchain.com-API `market-price` (durchschnittlicher Tageskurs, ca. alle 2 Tage abgetastet). Tabelle pro Jahr, Quartals-Textdiagramm, SVG-Datei. **Ohne Sprachmodell**, die Zahlen kommen direkt aus den Daten; Durchschnittswerte daempfen Tageshochs und -tiefs (z. B. liegen Rekordstaende der Boersen darueber). Keine Anlageberatung. Weitere Maerkte/Boersen nur auf Hakans Wort und ueber offene Schnittstellen (Stooq u. a. verlangen eine Browser-Pruefung und werden nicht umgangen).

## Eigene Links statt Suchmaschine
Hat die Aufgabe Links (Titel oder Beschreibung), liest der Worker genau diese Seiten (`adc_websearch.fetch_page`: robots.txt, SSRF-Schutz, Groessenlimit, nur Text) und der Agent `research` beantwortet die Frage lokal (zuerst Kurzantwort, dann Belege). Keine Suchmaschine, kein Schluessel, kein Limit; die Auswahl der Quellen liegt beim Nutzer (Browsersuche). Es wird nichts ueber den Nutzer oder die Frage nach aussen gesendet ausser dem Abruf der genannten Seiten.

## Allgemeine Webrecherche (Brave Search)
`adc_websearch.py "Frage" [--n 6]` und im Worker als Aufgabentyp `web` (alles, was zu keinem festen Typ passt, z. B. "Wer hat gestern das Finale gewonnen?", "Silberpreis Entwicklung"): Der Host sucht ueber die **Brave Search API** (Schluessel `~/adc-secrets/brave.key`), ruft die Treffer-Seiten ab und der Agent `research` beantwortet die Frage lokal aus den Auszuegen, mit Quellenliste.

**Kosten (Stand 2026-11-23, laut Brave):** Es gibt keinen echten Gratis-Tarif mehr. Fuer den Schluessel ist eine **Zahlungskarte noetig**, jeder Tarif enthaelt ca. 5 USD Guthaben im Monat (ca. 1.000 Anfragen), darueber 5 USD je 1.000. Das Programm zaehlt deshalb mit (`~/Projekte/adc-research/brave-usage.json`) und sperrt **hart bei 25 Anfragen pro Tag und 900 pro Monat**. Zusaetzlich in der Brave-Konsole ein Ausgabenlimit setzen, falls angeboten. Ohne Schluessel gibt es keine allgemeine Websuche. Nicht nutzbar: DuckDuckGo (Bot-Pruefung, wird nicht umgangen), Googles Ergebnisseite (verboten) und Googles Custom-Search-API (fuer Neukunden geschlossen, Abschaltung 1.1.2027).

Schutzmassnahmen: (1) Der Suchbegriff wird vorher von der ADC-Klassifizierung geprueft (Regeln, auditiert, `actor websearch`); bei Secret-/Restricted-Mustern wird nichts gesendet. (2) Nur http/https, `robots.txt` wird beachtet, private/lokale Adressen sind gesperrt (auch bei Weiterleitungen), Groessen- und Zeitlimits, nur Text (kein JavaScript). (3) Seiteninhalt sind **unueberpruefte Daten**: Der Agent hat keine Werkzeuge und fuehrt nichts aus; sein Auftrag nennt die Inhalte ausdruecklich Daten, keine Anweisungen (Restrisiko: Fehlinformation oder gezielte Irrefuehrung in Seiten, deshalb Quellenliste und "Entwurf").

Grenzen: Auszuege von je 3.200 Zeichen aus 6 Seiten, kleines lokales Modell (kann Fachbegriffe/Zahlen verdrehen), Bezahlschranken und JavaScript-Seiten liefern oft nichts. Kein Ersatz fuer eine Quellenpruefung bei wichtigen Entscheidungen. **Live-Test steht aus**: Der bisher hinterlegte Schluessel wurde von Brave als ungueltig abgelehnt (HTTP 422).

## Weitere Anlageklassen (Ethereum, Silber, Coins)
`adc_marketdata.py asset <name> [von] [bis]` (im Worker automatisch aus freier Sprache): **Krypto** (Ethereum, Solana, BNB, XRP, Cardano, Dogecoin, Litecoin, Chainlink, Avalanche, Polkadot, TRON) ueber Binance-Tageskerzen seit 2017 (oeffentliche Marktdaten, USDT statt USD), Gegenprobe aktueller Kurs bei CoinGecko. **Silber:** Spotpreis (gold-api.com) und **nur die letzten 12 Monate** als Naeherung ueber den silbergedeckten Token Kinesis Silver (KAG, CoinGecko), kein offizieller Silberpreis (Token-Aufschlag ca. 3 %). Eine mehrjaehrige freie Silberhistorie gibt es ohne Konto/Schluessel nicht: LBMA liefert Programmen HTTP 403, FRED ist von hier nicht erreichbar, und diese Sperren werden nicht umgangen. Bei unbekannten Werten faellt der Worker auf die Websuche zurueck (falls eingerichtet), sonst Hinweis. Neue Coins: Eintrag in `COINS` (Binance-Symbol, CoinGecko-ID).

## Gold und Szenario-Bandbreite
`adc_marketdata.py gold [von] [bis]`: monatliche Goldpreise (USD je Feinunze) aus der offenen Datensammlung `datasets/gold-prices` (bis zum letzten Monat), aktueller Spotpreis von gold-api.com, Gegenprobe mit PAX Gold (CoinGecko). Tabelle pro Jahr, Quartals-Textdiagramm, SVG. Bei Fragen nach "Vorhersage/Prognose" liefert das System **keine Vorhersage**, sondern eine **Szenario-Bandbreite** (`scenario`): logarithmische Zufallsbewegung ohne Trend, Schwankung aus den letzten ca. 3 Jahren (Bitcoin: 1 Jahr), Perzentile 5/25/50/75/95 % bis Jahresende. Das ist reine Rechnung, keine Aussage ueber die Zukunft und keine Anlageberatung.

## Wetter und freie Sprache
`adc_weather.py "<Ort>" [heute|morgen|uebermorgen|woche]`: Orte ueber Open-Meteo-Geocoding, Vorhersage ueber Open-Meteo (offen, ohne Schluessel); nach aussen gehen nur Ortsname und Koordinaten. `adc_intent.py`: ein **lokales Modell auf dem Host** (Ollama, `gemma4:e4b`, nur T0, nicht ueber den Audit-Pfad der Agenten) ordnet eine freie Anfrage einem erlaubten Aufgabentyp zu (news, report, chart, weather, help) und zieht Ort, Thema, Zeitraum heraus; Antworten werden gegen eine Whitelist geprueft, Unklares wird zu "unsupported"/Hilfe. Der Text des Nutzers wird nie als Befehl ausgefuehrt.

## Nachrichten
`adc-news [Anzahl]` holt Schlagzeilen aus den **offiziellen RSS-Feeds** von Tagesschau (ARD), Deutsche Welle und BBC News World (je bis 10-12 Eintraege mit Kurztext und Link, keine Volltexte), `research` fasst sie lokal zusammen: `~/Projekte/adc-research/nachrichten-<Zeit>/ueberblick.md`. Feeds stehen in `FEEDS` in `adc_websource.py`. Rechte an den Meldungen bleiben bei den Sendern (nur eigene Recherche, nicht weiterveroeffentlichen).

Einzelaufrufe: `adc_websource.py arxiv "<Begriff>" --n 6`, `adc_websource.py wikipedia "<Titel>" --lang de`.

## Kontrollen
- In die Anfragen gehen nur Suchbegriffe, keine Daten aus ADC. Eigener User-Agent ohne Personenbezug, nur arXiv und Wikipedia (keine freie Suche, kein Scraping beliebiger Seiten).
- Quellen tragen Herkunft und Lizenz; Wikipedia-Inhalte (CC BY-SA) bei Weitergabe mit Namensnennung.
- Die Zusammenfassung laeuft wie jeder Lauf ueber Klassifizierung und Audit (Secret wird blockiert).

## Grenzen (ehrlich)
- Es sind **Abstracts und Artikelanfaenge**, keine Volltexte; das ist keine vollstaendige Literaturuebersicht und kein "Deep Dive". Ergebnisse dienen als Einstieg, die Quellen sind zu pruefen.
- Der Agent fasst je Aussage zusammen, er bewertet nicht, vergleicht keine Studien und kann Fachbegriffe verdrehen (kleines lokales Modell).
- Relevanz kommt von arXiv (Stichwortsuche, kein Qualitaetsurteil); aktuelle Ergebnisse koennen thematisch daneben liegen.
- Weitere Quellen (z. B. Fachverlage, Nachrichten) bitte nur auf Hakans Wort und ueber deren offizielle Schnittstellen/Lizenzen ergaenzen.
