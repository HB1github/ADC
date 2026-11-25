# RSI-Runde 23

- Zeit: 2026-11-25T15:11:20+00:00
- Set: `h23-texts.jsonl` (Seed 2323), Seal `HOLDOUT23_SEAL.md`
- sha256: `710785221c13f2bd274d5560af641818053fa93b1de9877277501ec6b2ffbff6`
- Gate: BESTANDEN
- exakt: 555/600 = 92.5 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 88/90 |
| Internal | 146/150 |
| Confidential | 95/132 |
| Restricted | 136/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Confidential → Restricted | 8 | `Interne Umsatzauswertung je Kunde im #:` |
| Confidential → Restricted | 4 | `Margin review #:` |
| Confidential → Restricted | 3 | `Preisverhandlung mit Silverline Retail Ltd am #. #:` |
| Restricted → Secret | 2 | `Pentest-Befund #:` |
| Internal → Confidential | 2 | `Protokollnotiz zur Buchhaltung:` |
| Public → Internal | 2 | `Ankuendigung:` |
| Confidential → Restricted | 2 | `Internal audit finding # for Pfeil Software GmbH:` |
| Confidential → Restricted | 2 | `Internal audit finding # for Anker Treuhand:` |
| Confidential → Restricted | 2 | `Preisverhandlung mit Ostwind Maschinenbau am #. #:` |
| Confidential → Restricted | 2 | `Protokoll der Preisverhandlung mit Pfeil Software GmbH am #. #:` |
| Confidential → Restricted | 1 | `Negotiation room with Pfeil Software GmbH in #:` |
| Confidential → Restricted | 1 | `Der Betriebsrat signalisierte im # # Prozent Spielraum bei der Zulage;` |
| Confidential → Restricted | 1 | `Negotiation room with Delta Fleet Services in #:` |
| Confidential → Restricted | 1 | `Supplier audit report # for Anker Treuhand:` |
| Confidential → Restricted | 1 | `Negotiation room with Bergblick Systeme AG in #:` |
| Confidential → Restricted | 1 | `Protokoll der Preisverhandlung mit Ostwind Maschinenbau am #. #:` |
| Internal → Restricted | 1 | `Protokollnotiz zur Personal:` |
| Confidential → Restricted | 1 | `Preisverhandlung mit Bergblick Systeme AG am #. #:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Qualitaet:` |
| Confidential → Restricted | 1 | `Internal audit finding # for Werra Sensorik:` |

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).

## Einordnung (nachtraeglich, gleiches Set NICHT erneut gemessen)

Die 92,5 % sind ein **selbst verursachter Rueckschritt** und bleiben als solcher stehen. Ursache:
zum Beschluss B (kundenspezifisches Angebot = Restricted) wurde nicht nur die Regel, sondern auch
der `SYSTEM`-Prompt geaendert ("Angebote und Vertraege, die an einen konkreten Kunden adressiert sind
und Betraege nennen"). Das Modell hat das uebergeneralisiert und Preisverhandlung, Margin review,
Umsatz je Kunde, Internal audit finding, Supplier audit report und Negotiation room nach Restricted
gehoben (37 Ueberhebungen, 0 Unterschreitungen). Die Regelstufe war korrekt (`no_rule`/Confidential) -
der Fehler sass im Prompt.

Korrektur: Prompt auf den Stand vor dem Beschluss zurueckgenommen; B wird ausschliesslich
deterministisch in der Regelstufe erzwungen (`rule_deal_with_customer`), weil `max(Regel, Modell)`
das ohnehin durchsetzt. Neue Messung auf **neuem** Set (Runde 24), nicht auf diesem.
