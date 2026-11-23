# Klassifizierer: Fehlalarm bei fett gesetzten IDs (2026-11-23)

**Befund:** Eine Literaturtabelle (Zeilen wie `| **2026i** | ... | Int. J. ... | 06, 03 | 29-59 |`) wurde als `Secret` (`rule_secret`) eingestuft, der Agentenlauf mit Exit-Code 3 (`blocked_secret`) beendet. Ursache: `password_shaped` (Passwortform ohne Schluesselwort) hielt das Token `**2026i**` fuer ein Passwort (>= 8 Zeichen, Buchstabe, Ziffer, Sonderzeichen `*`). Das `*` stammt aus der Markdown-Fettschrift.

**Korrektur** (`services/adc-core/src/router/classify.rs`, `strip_emphasis`): Paarweise gleich lange `*` (1 bis 3) um ein Token zaehlen nicht als Sonderzeichen. Ungleich lange Sterne und jedes andere Sonderzeichen bleiben wirksam (`**Tr0ub4dor&3x**`, `*Ab1234567` bleiben Secret). Keine Schwelle und keine Regel fuer Schluesselwoerter geaendert.

**Pruefung:**
- Neuer Test `markdown_bold_id_is_not_password_shaped_but_wrapped_password_stays_secret`; `cargo test`, `cargo fmt --check`, `cargo clippy -D warnings` gruen.
- Regression alt gegen neu, nur Regeln (`classify --no-model`), alle Dev-Saetze `tests/benchmark/cases_classify*.jsonl`: **1.070 Faelle, 0 Abweichungen**.
- Die zuvor blockierte Datei wird nicht mehr als Secret eingestuft.
- Kein neues Holdout noetig (kein Schwellenwert geaendert), Sicherheits-Gate unveraendert.

**Betrieb:** Neues `adc-core` in der VM installiert (altes: `~/adc-wp1b/bin/adc-core.pre-emphasis-20261123`), Broker neu gestartet, Kette `OK`.

**Grenze:** Andere Formen von Fehlalarmen (z. B. lange Tokens mit Ziffern in Literaturangaben oder Hashes) sind nicht untersucht. Weitere Faelle bitte melden.

## Nachtrag: Fettschrift ueber mehrere Woerter (2026-11-23)
Schlagzeilen im Nachrichtenueberblick (`**Livestream: Die Nachrichten auf tagesschau24**`) wurden wieder blockiert: Das schliessende `**` haengt am Wort `tagesschau24` (Ziffern, Buchstaben, Sonderzeichen). Korrektur (`strip_bold_edge`): Ein einzelnes `**` am Tokenrand zaehlt nicht, **wenn der Text paarweise `**` enthaelt** (gerade Anzahl). Allein stehendes `Tr0ub4dor**` oder ein Passwort neben echter Fettschrift (ungerade Anzahl) bleibt Secret. Test `multiword_bold_is_not_password_shaped_but_lone_trailing_stars_stay_secret`; fmt/clippy/test gruen; Regression alt/neu auf 1.070 Dev-Faellen: 0 Abweichungen. Altes Programm in der VM: `adc-core.pre-boldedge-20261123`.
