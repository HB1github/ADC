# RSI-Runde 24

- Zeit: 2026-11-25T15:36:34+00:00
- Set: `h24-texts.jsonl` (Seed 2424), Seal `HOLDOUT24_SEAL.md`
- sha256: `3fa8f5dc44c25c22b11883f2290125cc5560520e438d153de210209336a113cd`
- Gate: BESTANDEN
- exakt: 587/600 = 97.8 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 88/90 |
| Internal | 146/150 |
| Confidential | 125/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Confidential → Restricted | 3 | `Price analysis for Wartungsvertrag Stufe #, #:` |
| Public → Internal | 2 | `Ankuendigung:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Personal:` |
| Internal → Restricted | 1 | `Entwurf der Stellenbeschreibung im Bereich Personal, Stand #. #:` |
| Confidential → Restricted | 1 | `Kalkulation Wartungsvertrag Stufe #:` |
| Confidential → Restricted | 1 | `Angebotsvergleich Wartungsvertrag Stufe # im #:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Einkauf:` |
| Confidential → Restricted | 1 | `Pricing analysis Wartungsvertrag Stufe # from #. #:` |
| Confidential → Restricted | 1 | `Cost breakdown for Wartungsvertrag Stufe #, #:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Buchhaltung:` |

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).

## Einordnung (gleiches Set NICHT erneut gemessen)

Gegenueber Runde 23 wieder 97,8 %, Gate bestanden, 0 Unterschreitungen. Verbleibender Fehler:
`DEAL_DOC_KW` traf **irgendwo** im Text. Der Produktname "Wartungsvertrag Stufe 3" steht aber in
Price analysis, Kalkulation, Pricing analysis und Cost breakdown - diese 7 Faelle wurden faelschlich
Restricted. Korrektur: `deal_document()` prueft den Dokumenttyp nur **am Textanfang** (mit optionalem
Artikel), plus zwei Testfaelle. Neue Messung auf neuem Set (Runde 25).
