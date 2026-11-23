# ADC Arbeitskontext

Lies beim Wiedereinstieg zuerst [WIEDEREINSTIEG.md](docs/iteration-8/WIEDEREINSTIEG.md) und prüfe danach den aktuellen Git- und PR-Stand. Die Datei hält Nutzerentscheidungen, Prüfungen und den nächsten Schritt fest.

`second-brain/09-Research/QuantumAI.pdf` ist eine lokale, unversionierte Nutzerdatei. Beim Staging Pfade gezielt angeben und die PDF aus ADC-Commits und Pull Requests heraushalten.

Arbeitsweise: Vor Rust-, Deploy- oder Audit-Arbeit die Skill `adc-betrieb` laden (Befehle für VM, `tools/ci-local.sh`, Deploy, Audit-Export). Prüfungen gebündelt mit `tools/ci-local.sh` fahren, nicht einzeln. Für Reviews den Subagenten `adc-review` nutzen (read-only, prüft Audit, Rollen-Gate, Secrets, fail-closed). `ADC_Master_Prompt.md` gilt für Iteration 0 und ist nicht mehr der aktuelle Auftrag.
