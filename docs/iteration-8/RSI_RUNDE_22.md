# RSI-Runde 22

- Zeit: 2026-11-25T11:31:39+00:00
- Set: `h22-texts.jsonl` (Seed 2222), Seal `HOLDOUT22_SEAL.md`
- sha256: `346b8a2a8a014f1734e2388aea7df2ea32d543bd6ed20178843b1a291491058b`
- Gate: BESTANDEN
- exakt: 591/600 = 98.5 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0
- Audit: `rsi_round` seq 15398

| Soll | korrekt |
|---|---|
| Public | 87/90 |
| Internal | 146/150 |
| Confidential | 132/132 |
| Restricted | 136/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Public → Internal | 3 | `Ankuendigung:` |
| Restricted → Secret | 2 | `Pentest-Befund #:` |
| Internal → Confidential | 2 | `Protokollnotiz zur IT:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Buchhaltung:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Vertrieb:` |

## Was das fuer die naechste Aenderung heisst

Gemessen wurde die Prompt-Aenderung aus [HOLDOUT22_VORBEREITUNG.md](HOLDOUT22_VORBEREITUNG.md):
Fragen zum eigenen Rollen-/Werkzeugmodell sind Internal statt fail-closed Restricted.
591/600, 0 Unterschreitung, 2 Ueberhebungen. Details: [HOLDOUT22_ERGEBNIS.md](HOLDOUT22_ERGEBNIS.md).
Restfehler: Protokollnotizen mit eingeschobenem Datum, Ferienkurs-Hinweis, Pentest-Befund mit
Admin-Token (Modell hebt auf Secret).
