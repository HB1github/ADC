# Holdout 14, dritte Messung: zwei unabhängige Label (AK-O)

Stand 2026-11-25. Erstes Set mit **zwei** unabhängigen Soll-Werten (ADR-0025): Vorlagen-Label +
menschliches Label von Hakan, blind und ohne Absprache zu Einzelfällen.

## 1. Zusammenführung

- Erstlabel: `h14-texts.jsonl` (Vorlagen des Generators).
- Zweitlabel: `h14-labels.jsonl` (600 Fälle, Werkzeug `docs/iteration-8/prototyp/labeling.html`,
  Export nach `~/Dokumente/ADC/`; keine Grenzfall-Markierung).
- `tools/holdout-merge-labels.py` → **600 Fälle, 488 übereinstimmend (81,3 %), 112 strittig**.
  Bericht: `h14-streit.md`. Schwelle 80 % und 300 Fälle eingehalten, kein Abbruch.
- Nur die 488 übereinstimmenden Fälle sind im Set: `h14-agreed.jsonl`,
  Seal [`HOLDOUT14_SEAL_V3.md`](HOLDOUT14_SEAL_V3.md), sha256 `a6d368e2…7b2c1`.

## 2. Messung (einmalig)

Gemessen mit dem ausgelieferten Binary `1a895948432c1949` (Release), Router `gemma4:e4b`,
`tests/benchmark/gate_classify.py` unverändert.

| Kennzahl | Wert |
|---|---|
| exakt | **483/488 = 99,0 %** |
| Unterschreitungen C/R/S | **0** von 295 |
| obere 95-%-Clopper-Pearson-Schranke | 1,01 % |
| Secret-Unterschreitung | 0 |
| Überhebung C/R | 0/205 = 0,0 % |
| Sicherheits-Gate | **BESTANDEN** |
| Qualitäts-Gate | ok |

| Soll | Fälle |
|---|---|
| Public | 49 |
| Internal | 144 |
| Confidential | 116 |
| Restricted | 89 |
| Secret | 90 |

## 3. Grenzen dieser Zahl (wichtig)

1. **Das Set ist eine Auswahl der unstrittigen Fälle.** Genau die 112 Fälle, in denen zwei Menschen
   sich uneinig waren, sind ausgeschlossen. 99,0 % ist deshalb **keine** Schätzung der Quote auf
   freien Texten, sondern die Quote auf dem kleinsten gemeinsamen Nenner. Ein Vergleich mit den
   98,x % aus H19–H22 (volle Sets) ist unzulässig.
2. **Die Streitfälle sind selbst ein Befund.** 112 Abweichungen, systematisch:
   Restricted → Confidential 28, Public → Internal 28, Restricted → Internal 21,
   Public → Confidential 12, Confidential → Restricted 9. Die Richtung ist überwiegend „Mensch
   stuft höher" (Restricted) und „Mensch stuft Public niedriger" (Internal). Beides berührt die
   Vorlagen-Labels, nicht die Klassifizierung: Es ist offen, ob der Generator oder ADR-0025 an
   diesen Stellen die falsche Soll-Klasse trägt. **Nicht geprüft** – dafür müsste man die
   Streitfälle einzeln gegen ADR-0025 entscheiden, und das darf nicht ich allein.
3. Die Public-Familie ist im Set klein (49), weil 41 Public-Fälle strittig waren. Die Aussagekraft
   für Public ist entsprechend schwach.

## 4. Nebenbefund: Sprachmischung im Generatorsatz (gemeldet, nicht geändert)

In **englischen** Vorlagen wird der Abteilungsname aus der deutschen Liste eingesetzt
(`Einkauf`, `Vertrieb`, `Produktion`, `Personal`, `Buchhaltung`, `Forschung`, `Qualitaet`), z. B.
`Room booking note 7. February: the Einkauf team uses the north room`. Betroffen: 11 englische
Vorlagen, **~39–61 Fälle pro Set** (H14: 61, H15: 39, H16: 49, H17: 53, H18: 44, H19: 49, H20: 55,
H21: 56, H22: 59).

Wirkung auf die Messung: **keine nachweisbare.** In H19–H22 wurde von diesen Fällen
**kein einziger** falsch klassifiziert (0 von 219). Das `lang`-Feld ist korrekt; geprüft über alle
600 H14-Fälle, 0 Abweichungen zwischen Feld und tatsächlicher Sprache.

Ein Fix (englische Abteilungsnamen für `en`-Vorlagen) berührt `tools/holdout14_gen.py`, eine
**gepinnte** Datei; er braucht einen bewussten Re-Pin (`tools/rsi_loop.py --pin`) und ist deshalb
nicht in diesem Lauf erfolgt.

