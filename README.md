# ADC – Agentic Driven Company

Modellunabhängige, multi-agentische Unternehmensplattform mit Human-in-the-Loop (Owner: Hakan). Status: Iteration 8 weitgehend abgeschlossen und gemergt (Abnahme `docs/iteration-8/ABNAHMEPROTOKOLL.md`, Echtbetrieb: `docs/iteration-8/ERSTE_AUFGABE.md`; `adc-core`, Paperclip-Plugin mit Audit, Entscheidungen, Steuerung, Agenten und Second Brain, Credential-Broker, Passkey-Freigabe, Rollen, `linear-bridge`, Modellvergleich; Forschung: `services/qrs`, `services/sim`). Abnahmen: [Iteration 5](docs/iteration-5/ABNAHMEPROTOKOLL.md), [Iteration 6](docs/iteration-6/ABNAHMEPROTOKOLL.md), Rollentest [Iteration 7](docs/iteration-7/TESTINSTANZ_ZWEITES_KONTO.md). Lizenz: Apache-2.0.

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
| `infrastructure/` | Infrastruktur und Betrieb (VM, Agenten-Skripte) |
| `services/` | `adc-core` (Rust), `linear-bridge`, `qrs` und `sim` (Forschung) |
| `apps/` | Paperclip-Plugin `paperclip-plugin-adc` |
| `tests/` | Tests (Benchmarks, Schema, Vault-Check) |
| `second-brain/` | Obsidian-Vault (Markdown in Git, Dummy-Inhalte), siehe `second-brain/README.md` |
| `CODEOWNERS`, `LICENSE` | Zuständigkeit, Apache-2.0 |

## Quickstart (VM `adc-vm`, nur Dummy-Daten)

1. Host: Ollama-Dienst laeuft (`systemctl status ollama`), Modelle `gemma4:e4b`, `qwen3.5:4b`, `bge-m3` (ADR-0031 Option B).
2. VM starten (Befehl: `infrastructure/vm/README.md`, QEMU mit `restrict=on`; nur Host-Ollama erreichbar), SSH `-p 2223`.
3. In der VM: Rust (`. ~/.cargo/env`), `cargo build -p adc-core`; Paperclip mit Node 24 starten (Version: `infrastructure/vm/paperclip.pin`).
4. Tunnel vom Host: `ssh -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1`, Browser `http://127.0.0.1:3100`, Login als Board-Nutzer (Sign-up ist zu, siehe ADR-0026).
5. Plugin `apps/paperclip-plugin-adc` bauen/installieren und konfigurieren: `apps/paperclip-plugin-adc/README.md` (Seiten `/ADC/adc`, `/ADC/adc-decisions`, `/ADC/adc-control`).
6. Freigaben signiert Hakan lokal mit seinem Schluessel (`adc-core sign-approval ... --key-stdin`) und fuegt den Token in die Entscheidungsseite ein; der Server kennt nur den Public Key.

## Link-Index

- **Neu hier? [Einstieg](docs/EINSTIEG.md)**
- [Gebrauchsanweisung](docs/GEBRAUCHSANWEISUNG.md) · [Abnahme Iteration 5](docs/iteration-5/ABNAHMEPROTOKOLL.md) · [H6-Anleitung](docs/iteration-5/H6_ANLEITUNG.md) · [Abnahme Iteration 4](docs/iteration-4/ABNAHMEPROTOKOLL.md) · [Changelog](CHANGELOG.md) · [PR-Entwuerfe](docs/iteration-4/PR_ENTWUERFE.md)

- [Architektur](ARCHITECTURE.md)
- [ADR-0001 Adopt/Fork/Build](DECISIONS/ADR-0001-adopt-fork-build.md)
- [Hardware-Inventar](docs/iteration-0/hardware_inventory.md) · [Ollama-Freigabeplan](docs/iteration-0/OLLAMA_FREIGABEPLAN.md) · [Repo-Status](docs/iteration-0/ADC_repo_status.md)
- Recherche: [Adopt/Fork/Build](docs/iteration-0/research/00_ADOPT_FORK_BUILD_ANALYSE.md) · [Referenz-Repos](docs/iteration-0/research/01_REFERENZ_REPOS.md) · [Orchestrator](docs/iteration-0/research/02_ORCHESTRATOR_MATRIX.md) · [Modell-Routing](docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md) · [Linear](docs/iteration-0/research/04_LINEAR_EVALUIERUNG.md) · [Prozess-Engine/Second Brain](docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md) · [Sicherheit/Krypto](docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md)
