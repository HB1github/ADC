# Umsetzungsplan für das 7-Gate-Lab in MARKETS

MARKETS kann Datenabruf, Indikatoren und einen ersten BTC-Spot-Rücktest beisteuern. Neu entstehen eine reproduzierbare Forschungsstrecke, die sieben Prüfungen als ausführbare Regeln und ein separates simuliertes Handelskonto. Der Pilot umfasst BTC/USDT Spot auf abgeschlossenen UTC-Tageskerzen, zunächst mit SMA 20/50 als Kontrollstrategie. ETH/USDT eignet sich als zweiter Markt für die Robustheitsprüfung, sobald die Daten geprüft sind. Alle Ausführungen sind simuliert, ohne Börsenkonto, Schlüssel oder Order-Schnittstelle.

## Phase 1 · Mandat und Datenbasis · 2–3 Tage

- Vor dem Start mit Hakan Markt und Quelle, Papierkapital, Risiko pro Trade, Tagesverlust und maximalen Drawdown, Zeitzone, Freigabefenster und Berichtskanal festlegen. Für den Pilot Long/Cash ohne Hebel vorsehen. Änderungen am Risiko oder am Markt brauchen eine Freigabe.
- Den öffentlichen BTC-Abruf und die Lückenprüfung aus `app/backtest.py` sowie Fristen und gemeinsame Limits aus `app/sources.py` und `app/deadlines.py` wiederverwenden. Neu sind ein versioniertes Datenmanifest und unveränderliche UTC-Snapshots mit Quelle, Abrufzeit, Zeitraum und Hash. Prüfen auf offene Kerzen, Lücken, Duplikate, nicht plausible Preise und fehlendes Volumen. Korrekturen protokollieren.
- **Abnahme** Ein Snapshot deckt mindestens vier Jahre einschließlich 2022 ab. Zwei Läufe mit demselben Snapshot liefern denselben Hash. Für einen beschädigten Snapshot schlägt die Freigabe zum Test fehl.
- **Risiko** Kurse, historische Spreads und Delisting-Daten können lückenhaft sein. Für ein späteres größeres Universum müssen auch ausgeschiedene Symbole abgedeckt sein. Funding ist erst bei einem ausdrücklich vereinbarten Futures-Pilot relevant.

## Phase 2 · Reproduzierbarer Rücktest · 3–4 Tage

- `app/backtest.py` und `app/indicators.py` behalten ihre heutigen Einstiegspunkte. Für das Lab einen separaten Runner mit Strategie-, Daten-, Kosten- und Ausführungsparametern sowie Trade- und Equity-Protokoll bauen. Das Verhalten des bisherigen SMA-Rücktests auf gleichem Datensatz als Referenz festhalten.
- Signale aus bestätigten Schlusskerzen erst beim nächsten verfügbaren Open ausführen. Gebühren, Spread und Slippage je Seite erfassen. Kostenannahmen mit Quelle und Datum festhalten. Brutto- und Nettoergebnis sowie Drawdown und Trades ausweisen.
- **Abnahme** Ein kurzer, von Hand nachvollziehbarer Datensatz stimmt bei Signal, Fill, Kosten und Drawdown. Änderungen an späteren Kerzen verändern frühere Entscheidungen nicht. Dieselben Parameter erzeugen denselben Ergebnisbericht.
- **Risiko** Unvollständiger Warm-up, Grenzfehler bei Zeitfenstern und zu günstige Fills können das Ergebnis verfälschen.

## Phase 3 · Sieben Gates · 5–7 Tage

Ein neues Modul bewertet jeden Kandidaten und speichert pro Gate Ergebnis, Kennzahl, Grenzwert und Beleg. Fehlende Daten führen zu einem offenen Gate. Kandidaten erreichen den Paper-Betrieb erst nach sieben bestandenen Gates und Freigabe.

| Gate | Umsetzung und Abnahme |
|---|---|
| 1. Hypothese | Vor dem ersten Lauf Edge, Gegenpartei und Falsifikationskriterium erfassen. Ein Testlauf ohne vorab erfasste Hypothese bleibt gesperrt. |
| 2. Kosten | Basiskosten und doppelte Kosten je Seite rechnen. Die Nettorendite bei doppelten Kosten muss positiv bleiben. |
| 3. Out of Sample | Je Fenster zwölf Monate zur Auswahl, anschließend drei Monate zum Test. Nur die verketteten, überlappungsfreien Testfenster zählen. Die kombinierte Nettorendite muss positiv sein. |
| 4. Robustheit | Benachbarte Parameter, weitere vorab definierte Märkte und Bullen-, Bären- und Seitwärtsphasen prüfen. Grenzen für Leistungseinbrüche vor dem Lauf festschreiben. |
| 5. Zufall | Handelsergebnisse mit festen Zufallsseeds simulieren und alle getesteten Varianten für die Deflated Sharpe Ratio zählen. Das 95. Perzentil des maximalen Drawdowns muss innerhalb des Mandats liegen. |
| 6. Baselines | Gegen Kaufen und Halten sowie Zufallseinstiege mit denselben Ausstiegen und Kosten testen. Vergleichskennzahl und Mindestvorsprung vor dem Lauf festschreiben. |
| 7. Stichprobe | Mindestens 100 geschlossene Out-of-Sample-Trades, bei vorab als langsam definierten Swing-Systemen mindestens 50. |

- **Abnahme** Kontrollfälle scheitern jeweils am vorgesehenen Gate. Ein SMA-Lauf kann mit dem Ergebnis „Kein Setup“ vollständig abgeschlossen werden.
- **Risiko** Eine langsame Strategie kann trotz mehrjähriger Historie an der Stichprobe scheitern. Nachträglich geänderte Parameter oder Schwellen verzerren den Test.

## Phase 4 · Paper-Konto und Dauerbetrieb · 4–6 Tage

- Ein eigenes Paper-Ledger unter einem separaten Datenpfad anlegen. `app/portfolio.py` liefert Muster für Währungsbewertung. Paper-Buchungen, Fill-Simulation, Gebühren, Cash, Positionen und Risikostand brauchen eigene Datenmodelle. Der Scanner kann Ideen liefern, das Ledger übernimmt ausschließlich freigegebene Strategien.
- Beobachtete Kerze und Ausführung persistent identifizieren, damit Neustarts keine Doppelbuchung erzeugen. Bei veralteten Daten, Tagesverlust oder Drawdown den Handel anhalten. Freigabe für Strategiewechsel, neue Märkte und Risikoerhöhungen dokumentieren. Für den Laborlauf einen Benutzerdienst mit Wiederanlauf nach dem ADC-Muster einrichten.
- **Abnahme** Wiederholte Kerze und Neustart erzeugen genau einen Fill. Erzwungener Datenstillstand und Limitüberschreitung blockieren Öffnungen und erscheinen im Bericht. Das bestehende MARKETS-Portfolio bleibt unabhängig vom simulierten Kontostand.
- **Risiko** Doppelte Fills und verspätete Daten können das Ledger verfälschen. Ein Tageswechsel muss auch beim Neustart eindeutig behandelt werden.

## Phase 5 · Berichte und Pilotabnahme · 2–3 Tage

- Einen Morgenbericht im vereinbarten Kanal erzeugen. Datenstand, Störungen, Kosten, P&L in Geld und R, Drawdown und Test-/Fill-IDs ausgeben. Belege, schwächste Phase und Abbruchgrund pro Kandidat sichtbar machen. Der Bericht meldet „Kein Setup“, wenn kein Kandidat alle Gates erfüllt. Vor einer Rangliste die A+-Skala klären. Die belegten Gewichte ergeben neun Punkte, obwohl der Prompt eine Zehnerskala nennt.
- Den Pilot sieben Kalendertage laufen lassen und mindestens einen Neustart und einen absichtlichen Datenfehler prüfen. Ergebnisse und Freigaben in einem festen Laufprotokoll ablegen.
- **Abnahme** Sieben auswertbare Tagesprotokolle, reproduzierbare Kennzahlen, überprüfter Wiederanlauf und dokumentierte Entscheidung zur Fortsetzung. Die Pilotdauer beurteilt den Betrieb und ist kein Nachweis für eine Handelsstrategie.
- **Risiko** Ein kurzer Pilot kann geringe Aktivität zeigen. Den Betrieb mit reproduzierbaren Testfällen prüfen, auch wenn keine Strategie zugelassen wird.

**Gesamtaufwand** 16–23 Arbeitstage einschließlich Aufbau und Abnahme, zuzüglich Kalenderzeit für den siebentägigen Beobachtungslauf, soweit er nicht parallel läuft. Größte Risiken sind unzureichende historische Daten, Überanpassung bei kleiner Stichprobe und ein unzuverlässiger Wiederanlauf der Paper-Buchungen. Die Aufwandsschätzung setzt einen einzigen Spot-Pilot und einen lokalen Bericht voraus.

Grundlage sind der vorhandene MARKETS-Rücktest, die lokale Projektstandsdatei und die verfügbaren Abschnitte 1–9 des Anhangs. Die im Prompt erwähnten Abschnitte 15 und 17 liegen im erfassten Material nicht vor. Dateiliste und Abfolge des Kickoffs sind deshalb Vorschläge.
