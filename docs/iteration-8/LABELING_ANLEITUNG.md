# Holdout 14: Anleitung für die Zweitlabelung (CEO)

Stand 2026-11-24. Ziel: **AK-O erfüllen** – ein freies Set, das zwei unabhängige Personen
gelabelt haben. Das ist die letzte offene Abnahme aus Iteration 8. Aufwand für dich: etwa
**2–3 Stunden**, verteilbar auf Blöcke von 100 Fällen. Kein Modell, kein Login, kein Netzzugang.

## Warum zwei Personen

ADR-0025 verlangt zwei unabhängige Soll-Werte. Bisher gibt es nur einen (Einzellabel, aus
Vorlagen des Assistenten). Damit ist die gemessene Quote eine Untergrenze, kein Nachweis.
Mit deinem Label wird aus „Einzellabel" ein echtes Zwei-Personen-Holdout.

**Unabhängigkeit heißt konkret:** nur ADR-0025 lesen, nicht in `classify.rs` schauen, nicht in
frühere Ergebnisberichte, nicht mit mir über einzelne Fälle sprechen, bis beide Dateien
abgegeben sind. Bei Zweifel die **höhere** Klasse oder „Grenzfall" markieren.

## Was du bekommst

`h14-blind.jsonl` liegt bereit (600 Fälle, nur `id`, `text`, `lang` – keine Labels, keine
Vorhersage). Datei ist per `.gitignore` ausgeschlossen und gehört nicht ins Repo.

## Ablauf (10 Minuten Einrichtung, dann labeln)

1. Terminal im Projektordner öffnen und einen lokalen Server starten (nur Loopback):
   ```bash
   cd /home/hb/Dokumente/ADC
   python3 -m http.server 8765 --bind 127.0.0.1
   ```
2. Im Browser öffnen: `http://127.0.0.1:8765/docs/iteration-8/prototyp/labeling.html`
3. `h14-blind.jsonl` in die Dropzone ziehen (oder klicken und auswählen). Der Fortschritt
   erscheint oben, gespeichert wird lokal im Browser – du kannst jederzeit schließen und
   weitermachen.
4. Labeln: Buchstaben **1–5** = Public, Internal, Confidential, Restricted, Secret;
   **G** = Grenzfall; **S** = überspringen; **←** = zurück. Alles auch per Maus klickbar.
   Der Entscheidungsbaum steht unten auf der Seite.
5. Am Ende **Export JSONL** → speichert `h14-labels.jsonl` in deinen Downloads.
6. Datei mir geben (oder nach `~/Dokumente/ADC/` legen). Fertig.

Wenn du nach einem Block aufhörst: einfach Tab schließen, später dieselbe Datei wieder laden –
der Fortschritt kommt zurück.

## Was danach passiert (ich, ohne dich)

```bash
# 1. dein Label + das bestehende Label zusammenführen
tools/holdout-merge-labels.py h14-labels.jsonl h14-texts.jsonl \
  --out h14-agreed.jsonl --report h14-streit.md

# 2. versiegeln und genau einmal messen (neues Set, neuer Seal)
tools/holdout-seal.sh h14-agreed.jsonl --seal docs/iteration-8/HOLDOUT14_SEAL_V3.md
tools/holdout_pipeline.py --cases h14-agreed.jsonl --out /tmp/h14-v3.json \
  --db /home/deb/h14/audit.db --key /home/deb/h14/key.hex \
  --vm --binary /home/deb/adc-wp1b/bin/adc-core --gate
```

- Nur **übereinstimmende** Fälle kommen ins Set; Streitfälle stehen im Bericht und werden
  **nicht** weggeredet. Unter 80 % Übereinstimmung oder unter 300 Fällen bricht das Skript ab –
  dann wird das Briefing geschärft, nicht das Ergebnis.
- Gemessen wird **einmal**. Anschließend ist das Set verbraucht, wie H14–H18.
- Ergebnis geht in `NACHTLAUF.md` und in den Seal-Nachtrag, mit Fallzahl, Quote und
  Übereinstimmungsrate.

## Was ich NICHT brauche

- Keine Freigabe für Commits auf `nachtlauf/2026-11-24` (S0).
- Keine Freigabe für den Deploy (S1) – der Stand bleibt unverändert, es wird nur gemessen.
- Kein `main`, kein Merge (S2 bleibt gesperrt).

## Wenn du keine Zeit hast

Dann bleibt AK-O dokumentiert offen (`docs/iteration-8/HOLDOUT14_ERSTELLUNG.md`) und die
gemessenen Quoten gelten weiter als Untergrenze. Das ist ehrlich, aber schwächer – dein Label
ist der einzige Weg, den Punkt zu schließen.
