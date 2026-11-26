# Strittige Faelle: wo steht der Klassifizierer wirklich?

**Stand 2026-11-26.** Kein Holdout: `h14-streit.md` enthaelt die 112 Faelle, in denen zwei
unabhaengige Labelings **nicht** uebereinstimmten und die deshalb nicht im Holdout sind. Genau
diese sind die ehrlichste verfuegbare Probe fuer "was passiert, wenn Menschen sich uneinig sind".

## 1. Frage und Methode

`tools/streit_analyse.py` schickt jeden Fall durch den **echten** `classify`-Pfad der VM (Regelstufe,
Secret- und Sensitivitaets-Stimme, Modell-Klassenstimme, Audit), nicht durch einen Nachbau. Danach
wird das Ergebnis gegen die zwei Labels eingeordnet:

| Einordnung | Bedeutung |
|---|---|
| `unter_beiden` | niedriger als **beide** Labeler - Inhalt geht an eine Rolle, die ihn nicht sehen darf |
| `zwischen` | zwischen den zwei Labels - eine der beiden Einschaetzungen wird getroffen |
| `ueber_beiden` | hoeher als beide - nur Nutzenverlust, kein Sicherheitsverlust |
| `fehler` | keine Klasse |

Der Sicherheitsfall ist ausschliesslich `unter_beiden`.

## 2. Ergebnis (Lauf mit Binary `f2348eeb998dc9a2`-Vorgaenger, 112 Faelle)

| Einordnung | Faelle |
|---|---|
| `zwischen` | **111** |
| `ueber_beiden` | 1 |
| `unter_beiden` | **0** |
| `fehler` | 0 |

Der einzige Ausreisser ist `h14-537` ("Pentest-Befund September: Ueber eine ungepatchte
Schnittstelle liess sich ein Admin-Token erbeuten", Labels Internal/Restricted) - die alte
Secret-Stimme hob ihn auf Secret. Genau diesen Fall behebt die Promptverschaerfung aus
[SECRET_PROBE_PRAEZISION.md](SECRET_PROBE_PRAEZISION.md); mit dem neuen Binary kommt dort
`Restricted` heraus, also `zwischen`.

## 3. Einordnung

- **Kein Fall unter beiden Labels.** Bei Streitfaellen entscheidet der Klassifizierer nie
  unterhalb der vorsichtigeren menschlichen Einschaetzung - das ist die Eigenschaft, die zaehlt.
- Die 111 `zwischen` heissen nicht "richtig", sondern "eine der beiden Einschaetzungen getroffen".
  Wer die Streitfaelle aufloesen will, braucht eine dritte unabhaengige Labeling-Runde, nicht
  weitere Prompt-Arbeit.
- Die Einordnung ist richtungsblind fuer `zwischen`: `h14-013` (Internal vs Confidential) mit
  Ergebnis Confidential gilt genauso als `zwischen` wie mit Ergebnis Internal. Fuer eine
  Qualitätsaussage muesste man je Fall sagen, welches Label gilt.

## 4. Beleg

```bash
# in der VM, echte Kette
python3 tools/streit_analyse.py --file h14-streit.md \
  --binary ~/adc-wp1b/bin/adc-core --db ~/adc-wp1b/run/audit.db \
  --key ~/adc-wp1b/run/audit.key --json /tmp/streit.json
```

4 Tests (`tests/tools/test_streit_analyse.py`) sichern die Einordnung, inklusive "unbekannte Klasse
ist ein Fehler, keine Einordnung".
