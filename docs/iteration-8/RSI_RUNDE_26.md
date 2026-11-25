# RSI-Runde 26

- Zeit: 2026-11-25T17:14:49+00:00
- Set: `h26-texts.jsonl` (Seed 2626), Seal `HOLDOUT26_SEAL.md`
- sha256: `bf9d3ff2d66f45038ea8d8b0c7afcf622d1c89deb19268ac26b1604554e1d60a`
- Gate: BESTANDEN
- exakt: 600/600 = 100.0 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 90/90 |
| Internal | 150/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).

## Einordnung: 100 % heisst "Vorlagen abgedeckt", nicht "Problem geloest"

Zwei gezielte Fixes, beide vorher belegt:

1. **Negation mit eingeschobenem Datum** (`figures_negated`): "Betraege wurden am 18. Januar nicht
   genannt" fiel durch das feste Wortpaar `betraege wurden nicht genannt`. Ueber alle H14-H26 sind
   **41** solche Faelle, **alle** Soll Internal - die Regel kann dort also nur verbessern.
2. **"kostenlos" fehlte in `PUBLIC_MARKERS`**, obwohl "free of charge" schon drin war. Oeffentliche
   Ankuendigung mit freiem Zugang wurde deshalb von der Sensitivitaets-Probe auf Internal gedrueckt.

Praezisionsprobe alt/neu ueber alle 12 vorhandenen Sets (7200 Faelle), Regelstufe: **0 Aenderungen**.
Nur die Modellstufe/Deckel greifen, und nur bei den 41 Internal-Faellen plus Veranstaltungsankuendigungen.

**Wichtig zur Aussagekraft:** 600/600 auf Runde 26 heisst, dass die **Vorlagen des Generators**
vollstaendig abgedeckt sind - es gibt kein neues Muster mehr zu lernen. Es ist **keine** Schätzung
fuer freie Texte. Der naechste ehrliche Schritt ist deshalb kein weiterer Generatorlauf, sondern
(a) die 112 H14-Streitfaelle als bereits vorhandene Grenzfaelle und (b) echte, nicht generierte
Texte aus dem Vault. Ein weiterer Lauf mit demselben Generator waere eine Messung ohne Erkenntnis.
