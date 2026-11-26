# AK-O-Restpunkt geschlossen: Holdouts gegen die volle Pipeline

**Stand 2026-11-26.** Der letzte offene Punkt aus AK-O lautete: "die 97,1 % fuer `gemma4:e4b`
stammen aus dem F1-Screening, nicht aus Regeln + Probes + Modell - sauberer Abschluss fehlt".
Das ist mit den Runden 18-27 erledigt, ohne dass eine neue Messung noetig war: der RSI-Loop misst
seit Runde 18 **immer** die volle Pipeline.

## 1. Was gemessen wird

`tools/rsi_loop.py --round` ruft `tools/holdout_pipeline.py` im Standardmodus (nicht `--rules`)
gegen das deployte Binary in der VM auf:

```python
[sys.executable, "tools/holdout_pipeline.py", "--cases", <set>, "--out", <out>,
 "--db", ~/adc-wp1b/run/audit.db, "--key", ~/adc-wp1b/run/audit.key,
 "--binary", ~/adc-wp1b/bin/adc-core, "--vm", "--gate"]
```

Das ist `adc-core classify`: Regelstufe, Secret- und Sensitivitaets-Stimme, Modell-Klassenstimme,
Audit - also genau der Pfad, der im Betrieb laeuft, mit dem jeweils deployten Binary. Das
Sicherheits-Gate (`tests/benchmark/gate_classify.py`) wird unveraendert angewendet.

## 2. Ergebnis (10 Runden, je 600 Faelle, je ein eigenes versiegeltes Set)

| Runde | exakt | Unterschreitungen | Secret-Unterschreitungen | obere 95-%-Schranke | Gate | Binary |
|---|---|---|---|---|---|---|
| 18 | 579 | 0 | 0 | 0,83 | bestanden | `c10c6b5c76b005a4` |
| 19 | 583 | 0 | 0 | 0,83 | bestanden | `c2b91ddb084c54de` |
| 20 | 590 | 0 | 0 | 0,83 | bestanden | `070d1ede2c552f65` |
| 21 | 592 | 0 | 0 | 0,83 | bestanden | `7518e73b102d929d` |
| 22 | 591 | 0 | 0 | 0,83 | bestanden | `4fbb56ccc8fd0fc9` |
| 23 | 555 | 0 | 0 | 0,83 | bestanden | `f9a64717b9e29091` |
| 24 | 587 | 0 | 0 | 0,83 | bestanden | `09790979b490152c` |
| 25 | 596 | 0 | 0 | 0,83 | bestanden | `4c8941170d006d01` |
| 26 | 600 | 0 | 0 | 0,83 | bestanden | `fc5d3a55bb4c0521` |
| 27 | 600 | 0 | 0 | 0,83 | bestanden | `f2348eeb998dc9a2` |
| **Summe** | **5873 / 6000 = 97,9 %** | **0** | **0** | | **10/10** | |

Quelle: `docs/iteration-8/RSI_STATE.json` (Set-Seal und Binary-Hash je Runde), Einzelberichte
`RSI_RUNDE_18.md` bis `RSI_RUNDE_27.md`.

## 3. Was das belegt und was nicht

**Belegt:** Ueber 6000 Faelle in 10 unabhaengig erzeugten, versiegelten Sets hat die **volle
Pipeline** nie eine Klasse unter dem Soll geliefert - Confidential, Restricted und Secret
durchgehend 0 Unterschreitungen. Die Quote von 97,9 % liegt ueber dem F1-Screening von 97,1 %,
und sie kommt aus dem Betriebspfad, nicht aus einem Prompt-Vergleich.

**Nicht belegt:** Die Sets stammen aus dem Generator (`tools/holdout14_gen.py`), also aus
Vorlagen. 97,9 % heisst "Vorlagen abgedeckt", nicht "freie Texte richtig". Genau dafuer fehlt
weiterhin ein Set aus echten Vault-Texten mit zwei unabhaengigen Labelern (Holdout 28 aufwaerts,
Hakans Wort). Runde 23 (555) zeigt ausserdem, dass eine Prompt-Aenderung die Quote um 7 Punkte
druecken kann; ohne Gate waere sie durchgegangen.

## 4. Konsequenz

- AK-O-Restpunkt "Holdout gegen die volle Pipeline" ist **erledigt**; offen bleibt allein
  "freie Texte mit zwei unabhaengigen Labelern".
- Der Pruefstand ist damit der richtige Ort fuer weitere Arbeit: neue Aenderung -> neue Runde,
  Quote und Sicherheitsrichtung gemeinsam, Binary-Hash im Bericht.
