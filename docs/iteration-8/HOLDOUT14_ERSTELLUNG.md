# Holdout 14: Erstellung und Grenzen (Nachtrag zum Labeling-Paket)

Stand 2026-11-24. Ergänzt `HOLDOUT14_LABELING.md`: wie das versiegelte Set tatsächlich entstanden ist und was das Ergebnis **nicht** aussagt.

## 1. Was gemacht wurde

- `tools/holdout14_gen.py` erzeugt 600 Falltexte aus Vorlagen je Klasse. Die Soll-Klasse ergibt sich aus der Vorlage (welcher ADR-0025-Absatz erfüllt wird), nicht aus `classify.rs`.
- Verteilung exakt nach Vorgabe: Public 90, Internal 150, Confidential 132, Restricted 138, Secret 90; 180 Grenzfälle (30 %); 300 deutsch, 300 englisch; alle Texte eindeutig; alle Personen, Firmen, Konten und Zugangsdaten erfunden.
- Versiegelt: `docs/iteration-8/HOLDOUT14_SEAL.md`, `sha256 b7b24a88…5389`, Git-Stand `d8c8248`.

## 2. Grenzen – bitte vor der Interpretation lesen

1. **Einzellabel, keine unabhängige Zweitmeinung.** Texte und Labels kommen aus derselben Quelle (Vorlagen des Assistenten). ADR-0025 verlangt zwei Labeler; das ist hier **nicht** erfüllt und wird als Abschwächung dokumentiert.
2. **Vorlagen statt freier Texte.** Die 600 Fälle sind Variationen von rund 30 Vorlagen je Klasse. Ein Modell, das auf Vorlagenmuster anspringt, wirkt besser als auf freier Sprache.
3. **Grenzfall-Marker von Hand gesetzt.** `boundary: true` heißt „bewusst nah an der Nachbarklasse", nicht „von zwei Personen als strittig bestätigt".
4. **Keine Kontamination mit Dev-Sets**, aber thematische Nähe: die Vorlagen orientieren sich an denselben ADR-0025-Beispielen, die auch im Prompt stehen. Ein sehr gutes Ergebnis kann deshalb teils Prompt-Nähe sein.

**Konsequenz:** Das Ergebnis ist eine belastbare *Untergrenze* für grobe Fehler (Secret-Unterschreitung, wildly falsche Klassen) und ein Indikator für die Pipeline insgesamt – aber **kein** Ersatz für einen Holdout mit zwei unabhängigen Labelern. AK-O bleibt bis dahin eine dokumentierte Verfehlung.

## 3. Sichtprüfung (offen, Hakan)

```bash
tools/holdout14.py sample h14-texts.jsonl --n 20      # 20 zufällige Fälle mit Soll-Klasse
```

Stichprobe über alle Klassen, Grenzfälle markiert. Abweichungen gegen ADR-0025 notieren; Korrekturen müssen **vor** dem Seal-Nachtrag in `h14-texts.jsonl` stehen (der Seal-Hash gilt für die Datei, nicht für spätere Änderungen – danach ist keine Nachbesserung mehr zulässig).

## 4. Reproduktion

```bash
tools/holdout14_gen.py --out h14-texts.jsonl --seed 1414   # deterministisch
tools/holdout14.py check h14-texts.jsonl --labels          # Verteilung, Grenzfälle
tools/holdout-seal.sh h14-texts.jsonl --seal docs/iteration-8/HOLDOUT14_SEAL.md
```

Die Falldatei selbst bleibt per `.gitignore` außerhalb von Git; versioniert sind nur Seal (Hash, Verteilung) und die Werkzeuge.
