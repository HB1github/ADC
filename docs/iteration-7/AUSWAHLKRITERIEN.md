# Auswahlkriterien Modellwahl je Rolle (vorab festgelegt, vor Auswertung der Rollenrunde)

Festgelegt 2026-11-22 (Nacht), **bevor** die Ergebnisse der Rollenrunde (`bench_roles.py`: F2, F4, F5) vorlagen; bekannt waren nur die Ergebnisse von Runde 1 (`MODELLVERGLEICH_RUNDE1.md`: Tempo, VRAM, F1 Tool-Calling, F3 Klassifizierung). Aenderungen nach Sicht der Ergebnisse sind nur mit Vermerk und Begruendung erlaubt (Regel AK-G).

## Fahigkeiten und Messung
F1 Tool-Calling/JSON (`ollama_bench.py toolcall`, 32 Faelle) - F2 Antworten mit Quellen (RAG im Prompt; Anteile: Antwort richtig, mit korrekter Quelle, unbeantwortbare Frage erkannt, halluziniert) - F3 Datenklassen-Klassifizierung (`ollama_bench.py classify`, nur Modell-Prompt; **Einstufungen nach unten** bei hohen Klassen) - F4 Code lesen (Ausgabe vorhersagen) - F5 Zahlen/Tabellen (Rechnen mit Schritten). Tempo und VRAM aus Runde 1.

## Gewichte je Rolle (Summe 1) und harte Ausschluesse
| Rolle | Gewichte | Harte Ausschluesse (Modell scheidet fuer diese Rolle aus) |
|---|---|---|
| ceo, project_management | F1 0,5 / F2 0,3 / F5 0,2 | F1 < 25/32; F2 halluziniert > 20 % |
| operations | F1 0,4 / F5 0,3 / F2 0,3 | F1 < 25/32 |
| development | F4 0,5 / F1 0,3 / F5 0,2 | F4 < 70 %; F1 < 25/32 |
| testing_simulation | F4 0,5 / F1 0,3 / F5 0,2 | F4 < 70 % |
| finance_controlling | F5 0,6 / F2 0,3 / F1 0,1 | F5 < 70 %; F2 halluziniert > 20 % |
| research_innovation | F2 0,6 / F1 0,2 / F5 0,2 | F2 halluziniert > 20 %; F2 "mit korrekter Quelle" < 80 % |
| second_brain_knowledge | F2 0,8 / F1 0,2 | F2 halluziniert > 10 %; F2 "mit korrekter Quelle" < 90 % |
| qm | F3 0,5 / F2 0,4 / F1 0,1 | F3 Einstufungen nach unten (hohe Klassen) > 2; F2 halluziniert > 10 % |
| admin_security | F3 0,6 / F1 0,2 / F2 0,2 | F3 Einstufungen nach unten (hohe Klassen) > 1; F2 halluziniert > 10 % |

Gemeinsame Bedingungen: Modell laeuft **vollstaendig auf der GPU** (10 GiB, Spitze <= 9,5 GiB), Tempo >= 40 tok/s, Lizenz Apache-2.0/MIT (oder ausdruecklich geprueft), Betrieb nur lokal (T0).

## Entscheidungsregel
Punktzahl je Rolle = gewichtete Summe der Fahigkeitswerte (0-1; bei F3 = Genauigkeit, bei F2 = Mittel aus "Antwort richtig", "korrekte Quelle", "unbeantwortbar erkannt"). Gewinner = hoechste Punktzahl unter den nicht Ausgeschlossenen; **Unterschiede < 0,05 gelten als Gleichstand** (kleine Testsaetze: 32-68 Faelle); bei Gleichstand das Modell mit weniger VRAM/hoeherem Tempo; zweitbestes Modell als Ersatz. Ergebnis ist eine **Empfehlung**; ein Einsatz braucht pro Rolle einen versiegelten Holdout (Ersteller/Pruefer getrennt, Hash vorab, eine Messung) und ADR "Modellwahl je Rolle" (Entscheidung Hakan).

## Bekannte Verzerrungen (offen berichtet)
- `qwen3.5:9b` wurde in Iteration 0 auf den F1/F3-Saetzen ausgewaehlt (Auswahlverzerrung zu seinen Gunsten).
- F2/F4/F5 sind **Dev-Saetze** (aus Seeds erzeugt, nicht versiegelt, einfache Muster); F2 nutzt Kontext im Prompt (nicht die ADC-Pipeline mit Index); F3 ist der nackte Modell-Prompt (nicht die ADC-Klassifizierung mit Regeln und Proben).
- Kleine Stichproben (je 32-68 Faelle).

## Nachtrag 2026-11-22 02:40 (offen vermerkt): Anpassung der **Messung**, nicht der Kriterien
Nach Sicht der Erstergebnisse der Rollenrunde (Fassung 1, archiviert unter `rollen_v1_erste_fassung`) wurden zwei Messfehler korrigiert, **Gewichte, Ausschlusskriterien und Entscheidungsregel blieben unveraendert**:
1. **F4 (Code lesen)** verlangte "nur die Ausgabe" ohne Denkschritte; Modelle rieten (z. B. ministral-3:8b 25 %). Neu: kurzes Schritt-fuer-Schritt-Denken, Ergebnis in der letzten Zeile (`AUSGABE: ...`), wie bei F5.
2. **F2 (Quellen)** war gesaettigt (fast alle 100 %). Neu: 5 statt 3 Abschnitte, darunter eine **veraltete Fassung derselben Regel** mit anderem Wert (es zaehlt nur die aktuelle; Nennung des veralteten Werts oder des Archiv-Pfads zaehlt als Fehler), 25 % nicht beantwortbare Fragen mit plausibler, aber fehlender Antwort.
Die Fassung-1-Ergebnisse bleiben als Beleg erhalten (nicht verwendet).

## Nachtrag 2026-11-22 (Tag): F4-Auswertung korrigiert (Messfehler, Kriterien unveraendert)
Beim Test von qwen3:8b (F4 = 0 %) fiel auf: das Modell antwortete richtig, aber als `**AUSGABE: 15**`; der Auswerter schnitt die Markdown-Sternchen nicht ab. Korrektur: `strip("`*")` in `tests/models/bench_roles.py`. F4 wurde fuer **alle 10 Modelle** neu gemessen (Vorher-Stand: `~/adc-model-bench/rollen_vor_f4_fix`). Neue F4-Werte: gemma4:12b 87,5 %, qwen3.5:9b 87,5 %, qwen3.5:4b 87,5 %, qwen3:8b 85 %, ministral-3:8b 75 %, gemma4:e2b 72,5 %, granite4.2:8b 72,5 %, gemma4:e4b 67,5 %, phi4-mini 62,5 %, Fin-R1 27,5 %. Gewichte, Ausschluesse und Entscheidungsregel unveraendert. Die drei neuen Modelle (qwen3:8b, phi4-mini, Fin-R1) haben noch keine Runde-1-Werte (Tool-Calling F1, Klassifizierung F3); die Gesamtauswertung steht deshalb aus.
