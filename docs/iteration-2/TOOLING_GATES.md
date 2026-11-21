# Tooling-Gates G1-G4 (WP4, AK-D)

Stand 2026-11-21, VM `~/adc-wp4/repo` (Klon aus `git bundle`, Branch iteration-2 @ 56fedfc plus lokale Lintfixes). Installationsweg, Pruefsummen und Befehle: `infrastructure/vm/tooling-setup.md`.

| Gate | Befehl | Version | Ergebnis |
|---|---|---|---|
| ruff | `ruff check services/linear-bridge tests infrastructure/vm` | ruff 0.17.6 | Vorher 27 Funde, nachher 9 (siehe unten), kein Fund mit Funktionsrelevanz offen |
| pytest | `pytest -q services/linear-bridge tests/schema` | pytest 9.2.0, Python 3.13.5 | 16 passed, 5 skipped, 35 subtests passed |
| Wrapper-Test | `python3 infrastructure/vm/test_audited_run.py` (adc-core im PATH) | - | 3 Tests OK (ohne adc-core im PATH: FileNotFoundError, Umgebung) |
| pip-audit | `pip-audit -r req-freeze.txt --no-deps --disable-pip` (Host, siehe [OFFEN]) | pip-audit 2.10.1 | No known vulnerabilities found (37 Tool-/Testpakete); Projekt hat `dependencies = []` |
| gitleaks | `gitleaks git --redact --config .gitleaks.toml .` | 8.30.1 | 13 Commits, 1,12 MB, no leaks found; `git log --all --name-only \| grep -i env` leer |
| Mermaid | `mmdc -p pptr.json -i ARCHITECTURE.md -o arch.md -e svg` | mmdc 11.17.1, Chromium 156.0.8078.79 | 3 Diagramme gerendert (arch-1..3.svg), kein Syntaxfehler |
| cargo fmt | `cargo fmt --check` | cargo 1.100.0 | rc 0 |
| clippy | `cargo clippy --workspace --all-targets -- -D warnings` | clippy 0.1.100 | rc 0 |
| cargo test | `cargo test --workspace` | rustc 1.100.0 | 37 passed (8 anchor, 9 tamper, 12 hitl_selfapproval, 8 router_confidential), 1 ignored (live), 0 failed |
| cargo deny | `cargo deny check` | 0.22.0 | advisories/bans/licenses/sources ok; nur Warnungen `license-not-encountered` in `deny.toml` |
| cargo audit | `cargo audit` | 0.23.0 | rc 0, 62 Crates, Advisory-DB 1555 Eintraege, keine Vulnerabilities |

## ruff: behoben (nur Python, mechanisch, Tests nach Fix gruen)
- I001/F401/RUF100 per `ruff --fix`: `infrastructure/vm/adc_audited_run.py`, `adc_ollama_agent.py`, `test_audited_run.py` (unbenutztes `json`), `services/linear-bridge/tests/e2e_linear.py`, `test_bridge.py`, `tests/benchmark/ollama_bench.py`.
- PLW1510 (`check=False` explizit, Verhalten unveraendert): `adc_audited_run.py`, `test_audited_run.py`, `ollama_bench.py`.
- RUF046 `ollama_bench.py` (`int(round(x))` zu `round(x)`); RUF012 `tests/schema/test_schemas.py` (`ClassVar`).

## ruff: offen (bewusst nicht geaendert)
- EXE001 (Shebang ohne Exec-Bit, 6 Dateien): `infrastructure/vm/adc_audited_run.py`, `adc_ollama_agent.py`, `services/linear-bridge/bridge.py`, `setup_linear.py`, `tests/e2e_linear.py`, `tests/benchmark/ollama_bench.py` (Modus-Aenderung, Entscheidung Orchestrator/Hakan).
- SIM115 `services/linear-bridge/tests/e2e_linear.py:62`; BLE001 (breites `except Exception`) `tests/benchmark/ollama_bench.py:232,285`: Stilfunde, Absicht ungeklaert.
- Hinweis: ruff 0.17 aktiviert mehr Default-Regeln als die Projektkonfiguration (`pyproject.toml` nur line-length/target) erwarten laesst; ausserhalb `services/linear-bridge` gilt Zeilenlaenge 88 (kein E501 aktiv).

## Skips und Grenzen
- 5 pytest-Skips: Live-/E2E-Tests (Linear/Ollama), nicht ausgefuehrt (Egress-Grenze).
- Der mmdc-Lauf rendert nur; er prueft keine inhaltliche Korrektheit der Diagramme.
- Rust-Gates liefen auf dem committeten Stand 56fedfc (Bundle), nicht auf unversionierten Arbeitskopien anderer Pakete.

## [OFFEN]
- pip-audit in der VM: braucht Netz und venv-Erzeugung (ensurepip fehlt); stattdessen auf dem Host gegen die eingefrorene Paketliste ausgefuehrt (sendet nur Paketnamen/Versionen an PyPI). Gegen requirements/pyproject des Projekts gibt es nichts zu pruefen (keine Abhaengigkeiten, kein requirements.txt).
- VM-Egress ist netzseitig offen (pypi, npm, github, debian erreichbar); `cargo deny/audit` haben Netz genutzt. Empfehlung: Firewall-Regel im QEMU-Setup (Hakan).
- Lintfixes liegen unversioniert im Host-Arbeitsverzeichnis (7 Python-Dateien), Commit durch Orchestrator.
- CI (`ci.yml`) enthaelt weder ruff, pytest noch mmdc; gitleaks nur ueber Action.
