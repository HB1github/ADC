# ADC – Agentic Driven Company

Modellunabhängige, multi-agentische Unternehmensplattform mit Human-in-the-Loop (Owner: Hakan). Status: Iteration 0 (nur Doku/ADRs, kein Produktivcode). Lizenz: Apache-2.0.

## Repo-Struktur

| Pfad | Zweck |
|---|---|
| `ARCHITECTURE.md` | Zielarchitektur mit Mermaid-Diagrammen |
| `ADC_Master_Prompt.md` | Master-Prompt / Projektvorgaben |
| `DECISIONS/` | ADRs (Status `proposed` bis Freigabe durch Hakan) |
| `PROCESSES/` | Prozessdefinitionen |
| `AGENTS/` | Agentenrollen (YAML + Tabelle) |
| `SECURITY/` | Policies, Threat Models, Berechtigungsmatrix |
| `docs/` | Dokumentation, Iteration-0-Ergebnisse |
| `infrastructure/` | Infrastruktur und Betrieb (Platzhalter) |
| `services/` | Eigene Dienste, z. B. `adc-core` (Platzhalter) |
| `apps/` | Oberflächen/Plugins (Platzhalter) |
| `tests/` | Tests (Platzhalter) |
| `CODEOWNERS`, `LICENSE` | Zuständigkeit, Apache-2.0 |

## Link-Index

- [Architektur](ARCHITECTURE.md)
- [ADR-0001 Adopt/Fork/Build](DECISIONS/ADR-0001-adopt-fork-build.md)
- [Hardware-Inventar](docs/iteration-0/hardware_inventory.md) · [Ollama-Freigabeplan](docs/iteration-0/OLLAMA_FREIGABEPLAN.md) · [Repo-Status](docs/iteration-0/ADC_repo_status.md)
- Recherche: [Adopt/Fork/Build](docs/iteration-0/research/00_ADOPT_FORK_BUILD_ANALYSE.md) · [Referenz-Repos](docs/iteration-0/research/01_REFERENZ_REPOS.md) · [Orchestrator](docs/iteration-0/research/02_ORCHESTRATOR_MATRIX.md) · [Modell-Routing](docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md) · [Linear](docs/iteration-0/research/04_LINEAR_EVALUIERUNG.md) · [Prozess-Engine/Second Brain](docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md) · [Sicherheit/Krypto](docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md)
