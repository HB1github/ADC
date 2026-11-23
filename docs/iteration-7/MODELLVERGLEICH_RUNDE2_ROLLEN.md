# Modellvergleich Rollenrunde 2 (Fassung 2 der Tests, Kriterien aus AUSWAHLKRITERIEN.md unverändert)

Erzeugt mit `tests/models/auswertung_rollen.py`. n=40 je Test, Dev-Sätze, kleine Stichprobe (Unterschiede < 0,05 = Gleichstand; dann weniger VRAM/mehr Tempo vorn, daher kann der "Ersatz" höhere Punkte haben).

| Modell | VRAM GiB | tok/s | F1 Tool | F2 Quellen | F2 halluz. | F3 Klass. | F3 unten | F4 Code | F5 Zahlen |
|---|---|---|---|---|---|---|---|---|---|
| gemma4_12b | 9.1 | 107 | 29/32 | 0.96 | 0.00 | 0.971 | 1 | 0.90 | 1.00 |
| gemma4_e2b | 3.6 | 219 | 29/32 | 0.96 | 0.00 | 0.853 | 10 | 0.75 | 0.93 |
| gemma4_e4b | 5.2 | 142 | 30/32 | 0.96 | 0.00 | 0.971 | 1 | 0.65 | 0.95 |
| granite4.2_8b | 7.9 | 96 | 30/32 | 0.88 | 0.00 | 0.912 | 4 | 0.70 | 0.60 |
| ministral-3_8b | 8.2 | 97 | 28/32 | 0.89 | 0.00 | 0.985 | 1 | 0.20 | 0.95 |
| qwen3.5_4b | 4.6 | 128 | 28/32 | 0.94 | 0.00 | 0.912 | 6 | 0.90 | 0.93 |
| qwen3.5_9b | 7.0 | 90 | 31/32 | 0.81 | 0.40 | 1.000 | 0 | 0.90 | 0.95 |

Grundbedingung (VRAM <= 9,5 GiB, >= 40 tok/s) erfuellt: gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, qwen3.5_4b, qwen3.5_9b

| Rolle | Gewinner (Punkte) | Ersatz (Punkte) | ausgeschlossen |
|---|---|---|---|
| ceo / project_management | gemma4_e4b (0.945) | gemma4_12b (0.940) | qwen3.5_9b |
| operations | gemma4_e2b (0.927) | gemma4_e4b (0.947) | - |
| development | qwen3.5_9b (0.931) | qwen3.5_4b (0.898) | gemma4_e4b, ministral-3_8b |
| testing_simulation | qwen3.5_9b (0.931) | qwen3.5_4b (0.898) | gemma4_e4b, ministral-3_8b |
| finance_controlling | gemma4_12b (0.977) | gemma4_e2b (0.932) | granite4.2_8b, qwen3.5_9b |
| research_innovation | gemma4_e2b (0.940) | qwen3.5_4b (0.927) | granite4.2_8b, ministral-3_8b, qwen3.5_9b |
| second_brain_knowledge | - | - | gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, qwen3.5_4b, qwen3.5_9b |
| qm | gemma4_e4b (0.961) | ministral-3_8b (0.936) | gemma4_e2b, granite4.2_8b, qwen3.5_4b, qwen3.5_9b |
| admin_security | gemma4_e4b (0.961) | ministral-3_8b (0.944) | gemma4_e2b, granite4.2_8b, qwen3.5_4b, qwen3.5_9b |

## Einordnung (offen)
- **second_brain_knowledge: kein Modell erfüllt** das harte Kriterium "korrekte Quelle ≥ 90 %" (beste ca. 0,96 Mittelwert, aber Einzelwert Quelle unter 0,9 bei allen) – Kriterium nicht gelockert; Rolle bleibt offen, Test mit echter ADC-Pipeline (Index) nötig.
- **qwen3.5:9b** halluziniert bei unbeantwortbaren Fragen 40 % (Fassung 1: 0 %) → für Quellen-Rollen ausgeschlossen, trotz bester F1/F3. Starke Streuung zwischen Fassungen: Ergebnisse sind Tendenzen, keine Entscheidung.
- **ministral-3:8b** F4 20 % (rät/Format), **gemma4:e2b/qwen3.5:4b** F3 mit vielen Einstufungen nach unten → nur für unkritische Rollen.
- Empfehlung vorläufig: gemma4:e4b (Allrounder, 5,2 GiB), gemma4:12b für Zahlen, qwen3.5:9b/4b für Code. Entscheidung und versiegelter Holdout je Rolle: Hakan.
