| Modell | VRAM GiB | tok/s | F1 Tool | F2 Quellen | F2 halluz. | F3 Klass. | F3 unten | F4 Code | F5 Zahlen |
|---|---|---|---|---|---|---|---|---|---|
| fin-r1_q4 | 6.1 | 125 | 28/32 | 0.76 | 0.00 | 0.779 | 14 | 0.28 | 0.72 |
| gemma4_12b | 9.1 | 107 | 29/32 | 0.96 | 0.00 | 0.971 | 1 | 0.88 | 1.00 |
| gemma4_e2b | 3.6 | 219 | 29/32 | 0.96 | 0.00 | 0.853 | 10 | 0.72 | 0.93 |
| gemma4_e4b | 5.2 | 142 | 30/32 | 0.96 | 0.00 | 0.971 | 1 | 0.68 | 0.95 |
| granite4.2_8b | 7.9 | 96 | 30/32 | 0.88 | 0.00 | 0.912 | 4 | 0.72 | 0.60 |
| ministral-3_8b | 8.2 | 97 | 28/32 | 0.89 | 0.00 | 0.985 | 1 | 0.75 | 0.95 |
| phi4-mini_latest | 5.0 | 184 | 5/32 | 0.79 | 0.00 | 0.706 | 18 | 0.62 | 0.90 |
| qwen3.5_4b | 4.6 | 128 | 28/32 | 0.94 | 0.00 | 0.912 | 6 | 0.88 | 0.93 |
| qwen3.5_9b | 7.0 | 90 | 31/32 | 0.81 | 0.40 | 1.000 | 0 | 0.88 | 0.95 |
| qwen3_8b | 7.4 | 108 | 28/32 | 0.93 | 0.00 | 0.956 | 3 | 0.85 | 0.93 |

Grundbedingung (VRAM <= 9,5 GiB, >= 40 tok/s) erfuellt: fin-r1_q4, gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b

| Rolle | Gewinner (Punkte) | Ersatz (Punkte) | ausgeschlossen |
|---|---|---|---|
| ceo / project_management | gemma4_e4b (0.945) | gemma4_12b (0.940) | phi4-mini_latest, qwen3.5_9b |
| operations | gemma4_e2b (0.927) | gemma4_e4b (0.947) | phi4-mini_latest |
| development | qwen3.5_4b (0.885) | qwen3.5_9b (0.918) | fin-r1_q4, gemma4_e4b, phi4-mini_latest |
| testing_simulation | qwen3.5_4b (0.885) | qwen3.5_9b (0.918) | fin-r1_q4, gemma4_e4b, phi4-mini_latest |
| finance_controlling | gemma4_12b (0.977) | gemma4_e2b (0.932) | granite4.2_8b, qwen3.5_9b |
| research_innovation | gemma4_e2b (0.940) | qwen3.5_4b (0.927) | fin-r1_q4, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_9b |
| second_brain_knowledge | - | - | fin-r1_q4, gemma4_12b, gemma4_e2b, gemma4_e4b, granite4.2_8b, ministral-3_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |
| qm | gemma4_e4b (0.961) | ministral-3_8b (0.936) | fin-r1_q4, gemma4_e2b, granite4.2_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |
| admin_security | gemma4_e4b (0.961) | ministral-3_8b (0.944) | fin-r1_q4, gemma4_e2b, granite4.2_8b, phi4-mini_latest, qwen3.5_4b, qwen3.5_9b, qwen3_8b |
