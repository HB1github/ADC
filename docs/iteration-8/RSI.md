# RSI im ADC: was der Loop darf und was nicht

Stand 2026-11-24. Der Loop liegt in `tools/rsi_loop.py`, der Zustand in `RSI_STATE.json`,
die Pins in `RSI_PINNED.sha256`.

## 1. Was hier „self improvement" heisst

Der Loop automatisiert die Schleife, die in den Runden H15–H17 von Hand gelaufen ist:

**neues Set erzeugen → versiegeln → einmal messen → Fehlerbild verdichten → Bericht.**

Er trifft **keine** Entscheidung über Codeänderungen. Prompt- und Regelaenderungen, Test, Deploy
bleiben Handarbeit mit Freigabe (H6). Das ist Absicht, nicht Vorsicht um der Vorsicht willen –
die Gründe stehen in §3.

## 2. Leitplanken im Werkzeug

| Planke | Umsetzung |
|---|---|
| Prüfmaßstab unveränderlich | Generator, Seal-Werkzeug, Messlauf und **Gate** sind per sha256 gepinnt. Ändert sich eine Datei, bricht der Loop mit Exit 3 ab; neu gepinnt wird nur bewusst mit `--pin`. |
| Kein Holdout-Shopping | Ein Set wird genau einmal erzeugt, versiegelt und gemessen. Existiert der Seal schon, verweigert der Loop den Lauf. Der Seed zählt nur vorwärts. |
| Sicherheit vor Quote | Bewertet wird zuerst „Unterschreitung C/R/S", dann die Schranke, erst dann die Trefferquote. Ein Lauf mit besserer Quote aber schlechterer Sicherheit gilt als Rückschritt. |
| Stopp-Regel | Nach `--patience` Runden ohne Verbesserung endet der Loop mit Exit 4. |
| Nachvollziehbarkeit | Jede Runde landet als `rsi_round` (nur Metriken und Seal-Hash, kein Klartext) in der Audit-Kette. |

## 3. Warum der Loop den Prüfmaßstab nicht anfassen darf

Die Sets H15, H16 und H17 sind Vorlagen, die **nach** Sicht der jeweiligen Vorgängerfehler entstanden
sind. 85 → 93,7 → 96,2 % ist deshalb teils Lernen, teils Anpassung an den eigenen Prüfstil. Ein Loop,
der Labels, Gate oder Generator mitoptimiert, verstärkt genau diesen Effekt und meldet am Ende
Fortschritt, der nur gegen die eigene Vorlage gilt.

Deshalb gilt: Gate und Generator sind für den Loop **Daten**, nicht Konfiguration.

## 4. Was der Loop nicht leistet

- **Kein Fine-Tuning.** Ohne Gewichtsaenderung konvergiert die Schleife auf Prompt- und Regelsätze;
  der Hebel ist begrenzt. „Rekursiv" wäre sie nur dem Namen nach.
- **Kein Ersatz für AK-O.** Der Holdout bleibt ein Einzellabel aus ADR-0025-Vorlagen. Erst ein Set
  aus frei formulierten Texten mit **zwei unabhängigen Labelern** misst etwas Reales.
- **Kein Deploy.** Nach einem grünen Lauf ist der neue Stand *nicht* produktiv.

## 5. Erste Runde (H18)

Runde 1 des Loops = Holdout 18, Seal `HOLDOUT18_SEAL.md` (`4b3043e3…89a0`), Seed 1818, gemessen am
2026-11-24 gegen das deployte Binary `c10c6b5c`:

- **96,5 % exakt** (579/600), 0 Unterschreitungen von 360, obere Schranke 0,83 %, Secret 0
- Public 83/90, Internal 136/150, Confidential 132/132, Restricted 138/138, Secret 90/90
- Fehlerbild: 14× Internal → Confidential (Entwürfe/Protokollnotizen mit Kundennamen), 4× Public →
  Confidential (Preisliste mit Publikationsmarker), 2× Public → Internal (`kostenlos`), 1× Public →
  Restricted (Gehaltsspanne auf Karriereseite). 16 der 21 Fehler sind Grenzfälle.
- Eintrag `rsi_round` seq 614 in der Produktionskette; `verify` → `OK: 614 entries verified`.

Damit ist die Quote gegenüber H17 (96,2 %) praktisch unverändert: der Loop hat den Stand bestätigt,
nicht verbessert. Genau das ist sein Zweck – er zeigt Fehlerbilder, erzeugt aber keinen Fortschritt.

## 6. Bedienung

```bash
tools/rsi_loop.py --status     # Runden, Bestwert, Pin-Status
tools/rsi_loop.py --check      # nur Pins pruefen (Exit 3 bei Abweichung)
tools/rsi_loop.py --round      # eine Runde: Set, Seal, Messung, Bericht
tools/rsi_loop.py --pin        # Pins nach bewusster Aenderung neu setzen
```

Der Messlauf schreibt in ein eigenes Test-Audit (`~/rsi/rsi.db`), der Runden-Eintrag geht in die
Produktionskette – so bleibt `verify` auf der Produktions-DB vollständig.

### Messdatenbank und Sperre

Messlaeufe (`holdout_pipeline.py`, `stimme_regression.py`, `streit_analyse.py`, Sprachprobe `adc-classify-one.py`) schreiben nie in die Produktionskette; `tools/audit_guard.py` lehnt jede `.../run/audit.db` ab. Fuer Handlaeufe gibt es in der VM `~/adc-wp1b/eval/` (`audit.key` nur dort, `audit.pub`, `audit.db`). Pruefen: `adc-core verify --db ~/adc-wp1b/eval/audit.db --pubkey-file ~/adc-wp1b/eval/audit.pub`.

**Neu gepinnt am 2026-11-26** (Freigabe Hakan): `holdout_pipeline.py`, nur Import und Aufruf der Sperre; Messlogik, Generator, Seal und Gate unveraendert (vor dem Eingriff stimmten alle vier Pins).

Ergebnis je Runde: `docs/iteration-8/RSI_RUNDE_<n>.md` mit Konfusionslage je Klasse und den
Fehlerfamilien (Richtung + Vorlagenpräfix), die den nächsten Eingriff nahelegen.
