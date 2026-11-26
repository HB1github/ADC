# ADC Arbeitskontext

Lies beim Wiedereinstieg zuerst [WIEDEREINSTIEG.md](docs/iteration-8/WIEDEREINSTIEG.md). Prüfe danach `git status --short --branch`, `git log -3 --oneline` und `gh pr list --state open`. Ein reiner Wiedereinstieg bleibt lesend.

`second-brain/09-Research/QuantumAI.pdf` ist eine lokale, unversionierte Nutzerdatei. Beim Staging Pfade gezielt angeben und die PDF aus ADC-Commits und Pull Requests heraushalten.

- Rust läuft in der VM. Lade vor Rust-, Deploy- oder Audit-Arbeit den Skill [adc-betrieb](.opencode/skills/adc-betrieb/SKILL.md). Prüfe gebündelt mit `tools/ci-local.sh` oder `tools/ci-local.sh python` für die Prüfungen ohne Rust-Lauf.
- Suche gezielt mit `rg` (`git grep` für versionierte Dateien, falls `rg` fehlt). Commits und Pushes nur auf ausdrücklichen Auftrag. Melde nach Änderungen `git diff --stat`, neue Dateien, Prüfergebnisse und offene Punkte.
- Nutze für Reviews [adc-review](.codex/agents/adc-review.toml). Setze Subagenten sonst gezielt für breite Analysen ein. `ADC_Master_Prompt.md` dokumentiert Iteration 0.
