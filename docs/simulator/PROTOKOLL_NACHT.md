# Entscheidungssimulator: Protokoll (Nacht 2026-11-23)

Auftrag (Hakan): Unternehmen simulieren mit Monte-Carlo, Spieltheorie, Mehrfach-Entscheidungen; autonom aufbauen, nachvollziehbar dokumentieren. Quantum wurde vorab geprüft und verworfen (siehe `docs/quantum/QRS_ROUTING_QAOA_MESSBERICHT.md`).

## Was gebaut wurde (`services/sim/`)
| Teil | Inhalt |
|---|---|
| `sim.py` | Monte-Carlo, 20 000 Läufe × 12 Monate. Aufträge ~ Poisson, Wert ~ Lognormal, 5 % Ausfall, Zahlungsverzug 0–2 Monate, Fixkosten, Cloud-Kosten (5 % Spitzen ×5), Hardware-Ausfall 3 %/Monat. |
| `decide.py` | 3 Strategien × 3 Marktszenarien (niedrig/basis/hoch, Wahrscheinlichkeiten 0,3/0,5/0,2). Kriterien: Erwartungswert, Maximin, minimales Bedauern, Ruin-Risiko. Preisspiel 2×2 gegen Wettbewerber. |
| `game.py` | Reine und gemischte Nash-Gleichgewichte (2×2), selbst implementiert, keine neue Abhängigkeit. |
| `report.py` | Ein-Datei-HTML mit Fan-Chart, Histogramm, Tabellen. Beispiel: `docs/simulator/BERICHT_BEISPIEL.html` |
| `tests/` | 7 Tests: deterministischer Fall ohne Zufall, Zahlungsverzug, Seed-Reproduzierbarkeit, Monotonie, Gefangenendilemma, Matching Pennies, Kriterien. Alle grün. |

## Annahmen (alles Platzhalter in `params.json`)
Startkapital 10 000 €, Fixkosten 1 800 €/Monat, Auftragswert Median 1 500 €, Markt 3/6/9 Aufträge/Monat, Preissenkung −15 %, Marketing 300 €/Monat für +30 % Nachfrage. Marktanteil = 0,5 + Empfindlichkeit × Preisdifferenz (geklemmt 0,1–0,9). Wettbewerber-Auszahlung = Umsatz (vereinfacht).

## Ergebnisse (Platzhalter-Daten, nur Methodenbeleg)
- Erwartung: Marketing (≈ 50 k €) > Preis senken (≈ 44 k €) > Preis halten (≈ 38 k €). Marketing gewinnt per Konstruktion (günstiger Nachfrageeffekt), kein Befund.
- Ruin-Risiko (Kapital < 0 irgendwann): halten 1,6 %, senken 0,5 %, Marketing 1,0 %; fast nur im niedrigen Markt.
- Preisspiel: einziges Nash-Gleichgewicht (senken, senken). Für mich 33 k € gegenüber 41 k € bei (halten, halten): Gefangenendilemma.

## Grenzen
Keine Korrelationen außer Marktszenario, kein Steuer-/Zinsmodell, einfaches Wettbewerbermodell, nur 2×2-Spiele. Ergebnisse sind keine Prognose.

## Nächste Schritte (nicht getan)
1. Hakan ersetzt Platzhalter durch echte Zahlen. 2. Sensitivitätsanalyse (Tornado). 3. Größere Spiele / wiederholtes Spiel. 4. Optional Dashboard im Browser.

## Reproduzieren
`cd services/sim && .venv/bin/python -m pytest -q && .venv/bin/python report.py report.html`
