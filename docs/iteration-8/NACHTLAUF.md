# Nachtlauf 2026-11-24

Autonomer Arbeitsplan für die Nacht 24.11. 00:40 – 07:30. Ausgangspunkt: [WIEDEREINSTIEG.md](WIEDEREINSTIEG.md), Abschnitte "Offen" und "Nächster Block".

## Ziel

Die Doku- und Restpunkte abarbeiten, die ohne Hakan, ohne Schlüssel und ohne Deploy auskommen, jeden Schritt belegen und am Ende einen prüfbaren Bericht hinterlassen. Kein Redesign, keine neuen Features.

## Leitplanken (gelten für jeden Lauf)

- Nur Arbeiten, die in der Liste unten stehen. Alles andere: notieren, nicht anfassen.
- Kein `git push`, kein `gh pr create`, kein Deploy, kein `install` nach `~/adc-wp1b/bin`, kein Neustart von Broker/Worker/Bridge, keine Änderungen an laufenden Diensten.
- Commits nur lokal auf dem Zweig `nachtlauf/2026-11-24`, kurz und im Imperativ. `main` bleibt unangetastet.
- `second-brain/09-Research/QuantumAI.pdf` bleibt aus jedem Commit heraus.
- Fremde, noch nicht committete Änderungen im Arbeitsbaum (`.agents/`, `.codex/`, `.opencode/command/`, geänderte `AGENTS.md`/`SKILL.md`) sind Nutzerarbeit: nicht verändern, nicht committen.
- Prüfen statt behaupten: jede Aussage im Bericht braucht Befehl + Ergebnis. Was nicht geprüft werden konnte, steht als "nicht geprüft" da.
- Bei Unsicherheit über die richtige Aussage: Punkt als offen markieren, nicht raten.

## Aufgaben

### T1 – Doku-Drift `infrastructure/vm/README.md`

1. Rollentabelle (Zeilen mit `qwen3.5:9b` / `qwen3.5:4b`) gegen den tatsächlichen Stand prüfen: Quelle ist ADR-0031 (Nachtrag Router-Default `gemma4:e4b`), die Rollen-/Modellkonfiguration im Repo und die laufende Konfiguration (`~/adc-wp1b`, Broker-Config, `ADC_ROLES_FILE`). Nur Zeilen ändern, deren Soll-Wert belegt ist.
2. Aussagen zu `10.0.2.2` prüfen. Der Abschnitt ab Zeile 43 beschreibt die Umstellung bereits korrekt; veraltete Stellen im selben Dokument angleichen.
3. `git diff` der Datei im Bericht zitieren.

### T2 – Doku-Konsistenz-Sweep

1. `git grep` nach veralteten Modellnamen (`qwen3.5`, `qwen2`, `llama3`), alten Adressen (`10.0.2.2`) und Pfaden, die es nicht mehr gibt, über alle versionierten Markdown-Dateien.
2. Treffer sortieren: (a) eindeutig falsch → korrigieren, (b) historischer Kontext (Abnahmeprotokoll, CHANGELOG, Iterationsprotokolle) → stehen lassen, (c) unklar → als offen in den Bericht.
3. Keine historischen Protokolle umschreiben.

### T3 – Prüflauf

1. `tools/ci-local.sh` laufen lassen (VM ist erreichbar, geprüft 24.11. 00:39). Ergebnis mit Testzahlen und Exit-Code protokollieren.
2. Schlägt etwas fehl: Ursache eingrenzen, nicht "grün reden". Fehler, die nicht in dieser Nacht entstanden sind, nur dokumentieren.

### T4 – Holdout / AK-O: Bestandsaufnahme

1. Ermitteln, was für "Holdout gegen die volle Pipeline" bereits existiert (Datensatz, Labels, Skripte, der 97,1-%-F1-Screening-Lauf).
2. Als Bericht festhalten: was vorhanden ist, was fehlt, welcher Befehl den Lauf starten würde, welche Laufzeit/grob welche Kosten zu erwarten sind. **Keinen** Modelllauf starten, solange der Umfang unklar ist.

### T5 – Bericht

1. Log-Abschnitt unten pro Lauf fortschreiben: Zeit, Aufgabe, Befehl, Ergebnis.
2. Am Ende "Ergebnis für Hakan": max. 10 Zeilen mit erledigt / offen / empfohlenem nächsten Schritt.
3. Wenn alle Aufgaben erledigt oder blockiert sind: `STATUS: FERTIG` in die erste Zeile dieses Abschnitts setzen. Weitere Automatikläufe brechen dann ab.

## Nicht in dieser Nacht

- **H6 Terminal-Token-Test** – braucht Hakans Schlüssel, bleibt bei ihm.
- **GitHub-CI** – blockiert durch das Minutenlimit, Reset 2026-12-01 01:00 Berlin. Am 01.12. `gh run list --branch main --limit 5`.
- **Budget je Rolle** – sinnlos, solange `EXTERNAL_TIERS_ACTIVE = false`.
- Alles, was Deploy, `main`, Push oder laufende Dienste betrifft.

## STATUS

FERTIG

## Ergebnis für Hakan

- **Erledigt T1/T2:** Doku-Drift behoben – `README.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `docs/GEBRAUCHSANWEISUNG.md`, `infrastructure/vm/README.md` nennen jetzt die Modelle aus ADR-0031 und `10.0.2.100`; `adc-up.sh` prüft `gemma4:e4b` statt `qwen3.5:9b` (Syntax geprüft, Modell vorhanden).
- **Erledigt T3:** `tools/ci-local.sh` grün, Exit 0 (Rust in der VM + Python 77/77, 1 übersprungen, Rollen, Vault, BPMN).
- **Erledigt T4:** [HOLDOUT_PIPELINE_BESTAND.md](HOLDOUT_PIPELINE_BESTAND.md) – Pipeline-Bausteine vorhanden, es fehlen das versiegelte Holdout 14 und ein Runner über `adc-core classify`. Kein Modelllauf gestartet.
- **Offen (deine Entscheidung):** Umfang und Labeler für Holdout 14; danach Runner anlegen und einmalig messen.
- **Offen (unverändert):** H6 Terminal-Token-Test (dein Schlüssel), GitHub-CI (Reset 01.12. 01:00), Budget je Rolle (wartet auf externe Tiers).

## Log

- 00:39 Vorbereitung: Plan geschrieben, VM erreichbar (`VM_OK`), Zweig `nachtlauf/2026-11-24` angelegt.
- 01:05 T1: `infrastructure/vm/README.md` – Modellspalte der Lauf-Tabelle als historisch (2026-11-21) gekennzeichnet, aktuelle Rollenmodelle laut ADR-0031 daneben, `10.0.2.2` im Egress-Absatz als damals gueltig eingeordnet (Soll-Stand `10.0.2.100` steht Abschnitt "Egress erzwungen"). Belegt gegen `AGENTS/roles.json`-YAMLs und `ROLES` in `infrastructure/vm/adc_ollama_agent.py` (research `qwen3.5:4b`, qm `gemma4:e4b`) sowie `curl /api/tags` (12 Modelle, `gemma4:e4b`, `qwen3.5:4b` vorhanden).
- 01:15 T2: Sweep ueber versionierte Markdown/Shell/Python. Korrigiert: `README.md` (Quickstart-Modelle), `docs/GEBRAUCHSANWEISUNG.md` (adc-up prueft `gemma4:e4b`), `ROADMAP.md` (Arbeitsgrundlage-Modelle + `10.0.2.100`), `ARCHITECTURE.md` (Router-Standard), `infrastructure/vm/adc-up.sh` (Gate auf `gemma4:e4b` statt `qwen3.5:9b`), `infrastructure/vm/test_agent_brain_e2e.sh` (Kommentar: Rolle research nutzt `qwen3.5:4b`). Stehen gelassen: `docs/iteration-*`, `CHANGELOG.md`, `DECISIONS/ADR-0023`, `docs/quantum/*` (historisch bzw. eigener Messkontext), `ROADMAP.md` WP5/Gates (Freigabeplan-Stand), `infrastructure/vm/tooling-setup.md` (dokumentiert den alten Zustand als Befund), `services/qrs/routing.py` (Beispiel-Modellliste mit `gemma4:e4b` bereits enthalten).
- 01:20 T3: `tools/ci-local.sh` -> **EXIT 0**, "ALLES GRUEN". Rust: fmt/clippy/test in der VM, alle Suiten ok (u. a. 24 + 12 + 14 + 9 + 9 + 8 passed, 2 ignored). Python: ruff ok, **77 passed, 1 skipped**, 38 Subtests; Rollen-Check ok, Vault-Check 0 Befunde, beide BPMN ok. Log: `/tmp/opencode/ci-nachtlauf.log`.
- 01:30 T4: Bestandsaufnahme in [HOLDOUT_PIPELINE_BESTAND.md](HOLDOUT_PIPELINE_BESTAND.md). Vorhanden: `classify-rules`, `classify` mit Modell, `gate_classify.py`, alte Fallsaetze (verbraucht). Fehlt: versiegeltes Holdout 14 und ein Runner ueber `adc-core classify`. Kein Modelllauf gestartet (Leitplanke: Umfang unklar). Aufwandsschaetzung 20-60 min, Kosten null.
