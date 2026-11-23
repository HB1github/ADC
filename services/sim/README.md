# Entscheidungssimulator (Monte-Carlo + Spieltheorie)

Klassisch (numpy), kein Quantum. Alle Zahlen in `params.json` sind **Platzhalter**.

- `sim.py`: Monte-Carlo, 12 Monate Kapitalverlauf (Aufträge, Ausfälle, Zahlungsverzug, Cloud-Kosten mit Spitzen, Hardware-Ausfall).
- `decide.py`: Strategien (Preis halten / senken / Marketing) × Marktszenarien; Kriterien Erwartung, Maximin, minimales Bedauern, Ruin-Risiko; 2×2-Preisspiel.
- `game.py`: reine und gemischte Nash-Gleichgewichte (2×2).
- `report.py`: HTML-Bericht mit Grafiken (eine Datei, offline lesbar).

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python report.py report.html
```
