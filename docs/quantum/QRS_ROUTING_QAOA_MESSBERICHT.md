---
data_class: Internal
owner: board
status: Messung, Aer-Simulation (keine IBM-Hardware)
updated: 2026-11-23
---

# QRS-Prototyp: Modell-Routing als QUBO mit QAOA

Code: `services/qrs/` (`routing.py`, `sweep.py`, `qrs.py`, Tests in `tests/`). Bezug: ADR-03-06 (Quantum Research Service, nicht im MVP, nie im kritischen Pfad).

## Problem
4 Tasks (Public, Internal, Public, Confidential) auf 3 Modelle (`qwen3.5:9b`, `gemma4:e4b` lokal; `gpt-oss-20b` Cloud, nur Public). Der Policy-Filter entfernt unzulässige Paare vor dem Quantenteil: 10 Qubits. Kosten = Preis + 0,3·Latenz + 2·Qualitätsbedarf·(1−Qualität), plus Strafe 1,5 für GPU-Swap zwischen lokalen Modellen. Kosten/Latenz/Qualität sind Schätzwerte. Optimum 2,7 (alle Tasks `gemma4:e4b`), Zufall 23,9.

## Messung (5 Seeds, je 4 COBYLA-Starts, Statevector-Aer, Mittel ± Std)
| Mixer | p | erwartete Kosten | P(Optimum) | P(gültig) | häufigster Bitstring = Optimum |
|---|---|---|---|---|---|
| X + One-Hot-Strafe | 1 | 14,7 ± 2,3 | 1,5 % ± 1,4 | 15 % | 1/5 |
| X + One-Hot-Strafe | 2 | 13,2 ± 0,8 | 0,8 % ± 1,2 | 12 % | 0/5 |
| X + One-Hot-Strafe | 3 | 11,4 ± 0,9 | 6,2 % ± 6,8 | 24 % | 2/5 |
| XY-Mixer | 1 | 3,6 ± 0,0 | 0 % | 100 % | 0/5 |
| XY-Mixer | 2 | 3,6 ± 0,0 | 0 % | 100 % | 0/5 |
| XY-Mixer | 3 | 3,6 ± 0,3 | 5,3 % ± 5,1 | 100 % | 0/5 |

**Methode:** Je Mixer und Tiefe Mittelwert und Standardabweichung (ddof=0) über fünf Seeds; pro Seed geht der COBYLA-Start mit der niedrigsten erwarteten Energie ein (`sweep.py`, `routing.solve`). Die Standardabweichung der Wahrscheinlichkeiten ist in Prozentpunkten angegeben. Höchster XY-Mittelwert: 5,33 % ± 5,06 Prozentpunkte (p=3). Rohdaten: `services/qrs/sweep.json` (`P_optimum` = [Mittel, Std]).

**Zufalls-Baselines** (Optimum 2,7): Mittel der Kosten über alle 1024 Bitstrings, X mit One-Hot-Strafe 23,95, XY ohne Strafe 8,95. Der Wert 8,95 ist kein Mittel über gültige Routings (alle Bitstrings, aber ohne Strafe); ein Vergleich gegen gültige Zufallsrouting wäre separat zu berechnen.

## Befund
- Der XY-Mixer erzwingt Gültigkeit und liefert Kosten nahe am Optimum (3,6 vs. 2,7), trifft das Optimum aber selten. Bei p=1 und 2 entspricht er der Startverteilung (keine Verbesserung); erst p=3 zeigt Lerneffekt.
- Mit X-Mixer und Strafe ist QAOA bei 10 Qubits nicht brauchbar (≤ 24 % gültige Zuordnungen).
- Brute Force löst das Problem in Millisekunden. Kein praktischer Nutzen, bestätigt die Einstufung "Forschung, nicht kritischer Pfad".

## Grenzen
Nur Statevector-Simulation ohne Rauschen. Seeds beeinflussen Startpunkte und Simulator. Kein Hardwarelauf. Parameter A, B und Gewichte nicht getuned.

## Reproduzieren
`cd services/qrs && .venv/bin/python -m pytest -q && .venv/bin/python sweep.py`
