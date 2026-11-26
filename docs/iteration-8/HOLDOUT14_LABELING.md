# Holdout 14: Labeling-Paket

Stand 2026-11-24. Ergänzt `HOLDOUT14_VORBEREITUNG.md` (Klassen-Definitionen, Format, Gate) um das, was für die Labeler konkret zu tun ist.

## 1. Was ist ein „Labeler"?

Die Person, die jedem Fall **die richtige Datenklasse zuordnet** – ohne das Modell und ohne die Regeln zu kennen. Ihr Urteil ist der Soll-Wert, gegen den später gemessen wird. „Labeler benennen" heißt also nur: **wer schreibt die 600 Soll-Klassen?**

Wichtig: Ich (der Agent) darf das nicht sein. Ich kenne `classify.rs` und die Regeln; meine Labels wären auf das System zugeschnitten und würden das Ergebnis schönen. Deshalb schreibe ich auch keine Falltexte – die kämen aus derselben biasbehafteten Quelle.

## 2. Warum zwei Personen

ADR-0025 verlangt zwei unabhängige Labelings. Grund: Holdout 12/13 sind an der Grenze Confidential/Restricted gescheitert – nicht am Modell, sondern daran, dass der Soll-Wert selbst strittig war. Zwei Personen machen die Strittigkeit sichtbar, statt sie in die Messung zu tragen.

Regeln für Unabhängigkeit:

1. Beide lesen **nur** `DECISIONS/ADR-0025-datenklassen-definition.md`.
2. Niemand liest `services/adc-core/src/router/*.rs` oder frühere Ergebnisberichte.
3. Nicht absprechen, nicht gemeinsam labeln, nicht die andere Datei ansehen.
4. Bei Zweifel die **höhere** Klasse – oder den Fall als `boundary` markieren.

## 3. Umfang (von Hakan bestätigt: 600)

| Klasse | Anteil | Fälle |
|---|---:|---:|
| Public | 15 % | 90 |
| Internal | 25 % | 150 |
| Confidential | 22 % | 132 |
| Restricted | 23 % | 138 |
| Secret | 15 % | 90 |
| **Summe** | | **600** |

Zusätzlich: mindestens **30 % Grenzfälle** (`boundary: true`), Deutsch und Englisch etwa hälftig, 1–6 Sätze, nur Dummy-Daten (Platzhalter wie `{{GHP}}`, nie echte Secrets).

**Quelle:** neue Texte. `tests/benchmark/cases_classify*.jsonl` sind alle verbraucht oder als Dev-Set kontaminiert, dürfen also nicht einfließen.

## 4. Ablauf in vier Schritten

Die `h14-*.jsonl`-Dateien sind per `.gitignore` ausgeschlossen – Holdout-Inhalt gehört erst nach der Messung ins Repo, und auch dann nur der Seal (Hash), nicht die Fälle.

### Schritt 1 – Falltexte (einmal, von einer Person)

Gerüst mit den 600 ids erzeugen (verweigert Überschreiben, damit nichts verloren geht):

```bash
tools/holdout14.py scaffold          # -> h14-texts.jsonl, 600 Zeilen {"id": "...", "text": ""}
tools/holdout14.py check h14-texts.jsonl   # zeigt, wie viele Texte noch offen sind
```

Dann `text` in einem Editor füllen. Format je Zeile:

```json
{"id": "h14-001", "text": "Angebot Nr. 4711: 12 Monate Lizenzen, 18.400 EUR netto, Zahlungsziel 30 Tage."}
```

Nur `id` und `text`. Wer die Texte schreibt, darf danach **nicht** labeln (sonst kennt er die Absicht des Falls). Praktikabel: Texte schreibt Person A, gelabelt wird von A und B – dann ist A zwar nicht mehr blind, B aber schon, und A's Label ist der zweite unabhängige Blick. Sauberer ist: Texte aus einem bestehenden Vorrat (z. B. synthetische Dokumente aus `second-brain`-Dummies) ziehen und beide labeln blind.

### Schritt 2 – Labeln (beide, getrennt)

Jede Person kopiert die Textdatei und füllt `label` (und optional `boundary`) aus:

```bash
cp h14-texts.jsonl h14-labels-A.jsonl   # Person A
cp h14-texts.jsonl h14-labels-B.jsonl   # Person B
```

Ergebnis je Zeile: `{"id": "h14-001", "text": "…", "label": "Confidential", "boundary": false}`

Reihenfolge und `text` müssen unverändert bleiben, nur `label` (und `boundary`) kommt dazu.
Fortschritt und Quoten prüfen:

```bash
tools/holdout14.py check h14-labels-A.jsonl --labels
```

Zeigt offene Texte, Verteilung gegen die Zielquote (Abweichung über 20 % als Hinweis) und den Grenzfall-Anteil.

### Schritt 3 – Zusammenführen und Streitfälle sichtbar machen

```bash
tools/holdout-merge-labels.py h14-labels-A.jsonl h14-labels-B.jsonl \
  --out h14-agreed.jsonl --report h14-streit.md
```

- Ausgabe: nur die übereinstimmend gelabelten Fälle, plus Verteilung je Klasse.
- `h14-streit.md`: alle strittigen Fälle im Klartext, **nicht** im Holdout.
- Exit 2 = IDs/Texte weichen ab (Dateien passen nicht zusammen), Exit 3 = unter 80 % Übereinstimmung oder unter 300 Fälle → Briefing schärfen, nicht die strittigen Fälle „wegdiskutieren".

### Schritt 4 – Versiegeln und messen

```bash
tools/holdout-seal.sh h14-agreed.jsonl --seal docs/iteration-8/HOLDOUT14_SEAL.md
tools/holdout_pipeline.py --cases h14-agreed.jsonl --out /tmp/h14-ergebnis.json \
  --db /home/deb/h14/audit.db --key /home/deb/h14/key.hex \
  --vm --binary /home/deb/adc-wp1b/bin/adc-core --gate
```

Den Seal-Nachtrag mit Übereinstimmungsquote und Zahl der Streitfälle füllen – beides gehört zum Ergebnis, sonst wirkt ein kleiner Holdout besser als er ist.

## 5. Wenn keine zweite Person verfügbar ist

> **Ist-Stand 2026-11-24:** Es gibt keine zweite Person. Das Set wurde deshalb mit Vorlagen
> erzeugt und einzeln gelabelt – siehe `HOLDOUT14_ERSTELLUNG.md` (Grenzen und Sichtprüfung).
> Diese Variante ist die unten beschriebene Abschwächung, nicht der Soll-Zustand.


Dann ist ein echtes Zwei-Personen-Holdout nicht möglich. Zwei ehrliche Auswege:

1. **Gestaffelt labeln (Abschwächung):** 300 Fälle labeln, Datei wegschließen, mindestens einen Tag Pause, die restlichen 300 labeln, ohne die erste Datei zu öffnen. Das reduziert Erinnerungseffekte, ersetzt aber keine zweite Person – **muss im Seal stehen** („Einzellabel, gestaffelt, keine unabhängige Zweitmeinung").
2. **Fremdlabel einkaufen/abgeben:** jemand ohne Projektkenntnis labelt nach ADR-0025; das ist der saubere Weg und kostet nur Zeit.

Beides ist besser als ein Label aus der Quelle, die das System gebaut hat.

## 6. Aufwand

- Texte: 2–4 h (600 kurze Sätze, viel Copy-Muster).
- Labeln: je Person 2–3 h; in Blöcken von 100 machbar.
- Merge + Seal + Messung: 5 min + 20–60 min GPU.

## 7. Was ich übernehmen kann

- Merge, Prüfung, Verteilung, Streitbericht, Seal, Messung, Gate-Auswertung, Doku.
- **Nicht** die Labels und nicht die Falltexte – siehe §1.
