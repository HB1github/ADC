# INDEX Iteration 0

Stand 2026-11-20 · Status: `proposed` · Verantwortlicher: Hakan

Abschnitt 5 (Selbstprüfung) wurde am Ende der Stufe 0c ausgeführt.

## 1. Dateiliste

| Pfad | Inhalt |
|---|---|
| [AGENTS/README.md](../../AGENTS/README.md) | AGENTS |
| [AGENTS/admin_security.yaml](../../AGENTS/admin_security.yaml) | Rollen-/Agentendefinition |
| [AGENTS/ceo.yaml](../../AGENTS/ceo.yaml) | Rollen-/Agentendefinition |
| [AGENTS/development.yaml](../../AGENTS/development.yaml) | Rollen-/Agentendefinition |
| [AGENTS/finance_controlling.yaml](../../AGENTS/finance_controlling.yaml) | Rollen-/Agentendefinition |
| [AGENTS/operations.yaml](../../AGENTS/operations.yaml) | Rollen-/Agentendefinition |
| [AGENTS/project_management.yaml](../../AGENTS/project_management.yaml) | Rollen-/Agentendefinition |
| [AGENTS/qm.yaml](../../AGENTS/qm.yaml) | Rollen-/Agentendefinition |
| [AGENTS/research_innovation.yaml](../../AGENTS/research_innovation.yaml) | Rollen-/Agentendefinition |
| [AGENTS/schema/agent.schema.json](../../AGENTS/schema/agent.schema.json) | JSON-Schema |
| [AGENTS/second_brain_knowledge.yaml](../../AGENTS/second_brain_knowledge.yaml) | Rollen-/Agentendefinition |
| [AGENTS/testing_simulation.yaml](../../AGENTS/testing_simulation.yaml) | Rollen-/Agentendefinition |
| [ARCHITECTURE.md](../../ARCHITECTURE.md) | ADC – Zielarchitektur (Iteration 0, Entwurf) |
| [DECISIONS/ADR-0001-adopt-fork-build.md](../../DECISIONS/ADR-0001-adopt-fork-build.md) | ADR-0001: Adopt / Fork / Build der Control Plane |
| [PROCESSES/README.md](../../PROCESSES/README.md) | PROCESSES: BPMN-Prozesslandkarte |
| [PROCESSES/adc_master_process.bpmn](../../PROCESSES/adc_master_process.bpmn) | BPMN-Prozess |
| [PROCESSES/hitl_approval.bpmn](../../PROCESSES/hitl_approval.bpmn) | BPMN-Prozess |
| [PROCESSES/validate_bpmn.py](../../PROCESSES/validate_bpmn.py) | Validierungsskript |
| [README.md](../../README.md) | ADC – Agentic Driven Company |
| [ROADMAP.md](../../ROADMAP.md) | ROADMAP ADC |
| [SECURITY/README.md](../../SECURITY/README.md) | SECURITY |
| [apps/README.md](../../apps/README.md) | apps |
| [docs/iteration-0/ADC_repo_status.md](../../docs/iteration-0/ADC_repo_status.md) | ADC-Repo Ist-Stand (2026-11-20, `gh repo view`) |
| [docs/iteration-0/DASHBOARD_KONZEPT.md](../../docs/iteration-0/DASHBOARD_KONZEPT.md) | Dashboard-Konzept (Wireframes, kein Code) |
| [docs/iteration-0/OLLAMA_FREIGABEPLAN.md](../../docs/iteration-0/OLLAMA_FREIGABEPLAN.md) | Freigabeplan: Ollama auf dem Host (Tier 0) |
| [docs/iteration-0/hardware_inventory.md](../../docs/iteration-0/hardware_inventory.md) | Hardware-Inventur (Stand 2026-11-20, nur lesende Befehle) |
| [docs/iteration-0/inputs/FAC_ideas.md](../../docs/iteration-0/inputs/FAC_ideas.md) | FAC_origin – Ideen, Tool-Wünsche, offene Punkte (Stufe 0a, Punkt 4) |
| [docs/iteration-0/references/PAPERCLIP_FIRST_LOOK.md](../../docs/iteration-0/references/PAPERCLIP_FIRST_LOOK.md) | Paperclip – Erstanalyse (Stufe 0a) |
| [docs/iteration-0/references/PAPERCLIP_TEST.md](../../docs/iteration-0/references/PAPERCLIP_TEST.md) | Paperclip – Testlauf in der QEMU-VM (Stufe 0b) |
| [docs/iteration-0/references/TRINITY_FIRST_LOOK.md](../../docs/iteration-0/references/TRINITY_FIRST_LOOK.md) | Trinity (Abilityai/trinity) – Schnellanalyse (Stufe 0a) |
| [docs/iteration-0/references/TRINITY_TEST.md](../../docs/iteration-0/references/TRINITY_TEST.md) | Trinity v1.0.5 – Testbetrieb in der QEMU-VM |
| [docs/iteration-0/research/00_ADOPT_FORK_BUILD_ANALYSE.md](../../docs/iteration-0/research/00_ADOPT_FORK_BUILD_ANALYSE.md) | 00 – Adopt/Fork/Build-Analyse (Trinity, Paperclip, Eigenbau) |
| [docs/iteration-0/research/01_REFERENZ_REPOS.md](../../docs/iteration-0/research/01_REFERENZ_REPOS.md) | 01 Referenz-Repo-Analyse (Stufe 0b, Punkt 1) |
| [docs/iteration-0/research/02_ORCHESTRATOR_MATRIX.md](../../docs/iteration-0/research/02_ORCHESTRATOR_MATRIX.md) | 02 Orchestrator-Matrix + MCP/A2A-Bewertung (Stufe 0b, Punkt 2) |
| [docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md](../../docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md) | 03 – Modell-/Routing-Matrix (Stufe 0b, Punkt 3) |
| [docs/iteration-0/research/04_LINEAR_EVALUIERUNG.md](../../docs/iteration-0/research/04_LINEAR_EVALUIERUNG.md) | 04 – Linear-Evaluierung & Projektmodell (Stufe 0b, Punkt 4) |
| [docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md](../../docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md) | 05 – Prozess-Engine-ADR und Second-Brain-Stack |
| [docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md](../../docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md) | 06 – Sicherheits-/Krypto-/Berechtigungsmatrix (Stufe 0b, Punkt 6) |
| [infrastructure/README.md](../../infrastructure/README.md) | infrastructure |
| [services/README.md](../../services/README.md) | services |
| [tests/README.md](../../tests/README.md) | tests |
| [docs/iteration-0/inputs/FAC_origin.sha256](inputs/FAC_origin.sha256) | Prüfsummen FAC_origin (Vorher-Stand) |
| [docs/iteration-0/ITERATION_1_PROMPT.md](ITERATION_1_PROMPT.md) | Master-Implementierungs-Prompt Iteration 1 |
| [docs/iteration-0/INDEX.md](INDEX.md) | diese Datei |
| ADC_Master_Prompt.md, README.md, LICENSE, CODEOWNERS, .gitignore, `*/README.md` | Vorgabe bzw. Repo-Gerüst (Stufe 0c) |

## 2. Quellenverzeichnis

[FAKT] 164 eindeutige Links, aus den Dateien zusammengezogen. Abrufdatum laut Dateivorgabe 2026-11-20 (Stand der Recherche), Detailkontext und Abrufdatum je Quelle in der jeweils genannten Datei. Preise/Limits/Versionen/Sterne [VERALTET-RISIKO]. Die Auflösung der Links wurde in dieser Stufe nicht erneut geprüft; maßgeblich ist die Prüfung der Ursprungsdatei.

| Link | Abruf | Genannt in |
|---|---|---|
| http://10.0.2.2:11434 | 2026-11-20 | OLLAMA_FREIGABEPLAN.md |
| http://10.0.2.2:11434/api/tags | 2026-11-20 | OLLAMA_FREIGABEPLAN.md |
| http://127.0.0.1:11434 | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| http://127.0.0.1:3100 | 2026-11-20 | ref/PAPERCLIP_TEST.md |
| http://backend:8000/health | 2026-11-20 | ref/TRINITY_TEST.md |
| http://www.omg.org/spec/BPMN/20100524/DI | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| http://www.omg.org/spec/BPMN/20100524/DI} | 2026-11-20 | PROCESSES/validate_bpmn.py |
| http://www.omg.org/spec/BPMN/20100524/MODEL | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| http://www.omg.org/spec/BPMN/20100524/MODEL} | 2026-11-20 | PROCESSES/validate_bpmn.py |
| http://www.omg.org/spec/DD/20100524/DC | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| http://www.omg.org/spec/DD/20100524/DI | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| http://www.w3.org/2001/XMLSchema-instance | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| https://a2a-protocol.org/latest/specification/ | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://adc.local/bpmn | 2026-11-20 | PROCESSES/adc_master_process.bpmn, PROCESSES/hitl_approval.bpmn |
| https://api.github.com/repos/Abilityai/trinity | 2026-11-20 | DECISIONS/ADR-0001-adopt-fork-build.md, ref/TRINITY_FIRST_LOOK.md, r/00_ADOPT_FORK_BUILD_ANALYSE.md |
| https://api.github.com/repos/paperclipai/paperclip | 2026-11-20 | DECISIONS/ADR-0001-adopt-fork-build.md, r/00_ADOPT_FORK_BUILD_ANALYSE.md |
| https://bpmn.io/license | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://camunda.com/blog/2024/10/camunda-licensing-what-you-need-to-know/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://camunda.com/blog/2025/02/camunda-7-community-edition-end-of-life/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://cloudsecurityalliance.org/blog/2026/10/21/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://code.claude.com/docs/en/data-usage | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://code.claude.com/docs/en/monitoring-usage | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://crates.io/api/v1/crates/<name | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://crates.io/api/v1/crates/{ml-kem | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://csrc.nist.gov/projects/post-quantum-cryptography | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://csrc.nist.gov/pubs/fips/203/final | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://csrc.nist.gov/pubs/fips/204/final | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://csrc.nist.gov/pubs/fips/206/ipd | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://cycode.com/blog/owasp-top-10-agentic-applications/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://datatracker.ietf.org/doc/html/rfc8446 | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://docs.camunda.io/docs/self-managed/quickstart/developer-quickstart/docker-compose/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://docs.camunda.io/docs/self-managed/reference-architecture/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/data-residency | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://docs.litellm.ai/blog/security-update-march-2026 | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://docs.litellm.ai/docs/proxy/users | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://docs.modulos.ai/frameworks/owasp-top-10-agentic | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://docs.n8n.io/hosting/community-edition-features/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://docs.n8n.io/sustainable-use-license/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://docs.nextcloud.com/server/latest/admin_manual/installation/system_requirements.html | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://docs.ollama.com/faq | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://docs.podman.io/en/latest/markdown/podman-run.1.html | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://eur-lex.europa.eu/eli/reg/2016/679/oj | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://eur-lex.europa.eu/eli/reg/2024/1689/oj | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://example.com | 2026-11-20 | ref/PAPERCLIP_TEST.md, ref/TRINITY_TEST.md |
| https://firecracker-microvm.github.io/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://forum.camunda.io/t/camunda-7-community-end-of-life-eol-clarification/60208 | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://forum.camunda.io/t/camunda-8-self-managed-free-edition-in-production-and-enterprise-feature-differences/68245 | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://genai.owasp.org/llm-top-10/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/Abilityai/trinity | 2026-11-20 | DECISIONS/ADR-0001-adopt-fork-build.md, ref/TRINITY_TEST.md, r/00_ADOPT_FORK_BUILD_ANALYSE.md |
| https://github.com/NousResearch/hermes-agent | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/NousResearch/hermes-agent/security/advisories | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/RustCrypto/KEMs | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/RustCrypto/signatures | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/a2aproject/A2A | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/a2aproject/A2A/blob/main/docs/topics/a2a-and-mcp.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/a2aproject/A2A/blob/main/docs/topics/life-of-a-task.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/a2aproject/A2A/blob/main/docs/whats-new-v1.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/a2aproject/a2a-rs | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/anomalyco/opencode | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/anthropics/claude-code | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/ardyadipta/gemini_agentic_ai | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/aws/aws-lc-rs | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/camunda/camunda | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/camunda/camunda#license | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/camunda/camunda-bpm-platform | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/camunda/camunda-modeler | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/camunda/camunda-modeler/blob/develop/LICENSE | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/camunda/camunda/blob/main/licenses/CAMUNDA-LICENSE-1.0.txt | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/codecrafters-io/build-your-own-x | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/deepseek-ai/deepseek-harness | 2026-11-20 | r/01_REFERENZ_REPOS.md, r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google-research/google-research | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/google/adk-docs/blob/main/docs/a2a/intro.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/agents/models/ollama.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/deploy/agent-runtime/index.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/integrations/temporal.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/observability/traces.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/runtime/resume.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/blob/main/docs/sessions/index.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-docs/tree/main/docs/integrations | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-go | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-java | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-js | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/google/adk-python | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/integritychain/fips205 | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/keycloak/keycloak | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/latticearc/latticearc | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/mattpocock/skills | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/modelcontextprotocol/rust-sdk | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/n8n-io/n8n-docs/blob/main/docs/n8n-community-license/README.md | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/n8n-io/n8n-docs/blob/main/docs/n8n-community-license/license-faq.md | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/n8n-io/n8n/blob/master/LICENSE.md | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/n8n-io/n8n/blob/master/LICENSE_EE.md | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/nextcloud/server | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/obra/superpowers | 2026-11-20 | r/01_REFERENZ_REPOS.md |
| https://github.com/obsidianmd/obsidian-releases | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/ollama/ollama | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/open-telemetry/semantic-conventions/blob/main/docs/gen-ai/gen-ai-agent-spans.md | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/openai/codex | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://github.com/openbao/openbao | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://github.com/operaton/operaton | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/operaton/operaton/blob/main/LICENSE | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/paperclipai/paperclip | 2026-11-20 | DECISIONS/ADR-0001-adopt-fork-build.md, r/00_ADOPT_FORK_BUILD_ANALYSE.md |
| https://github.com/pgvector/pgvector | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md, r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/pgvector/pgvector/blob/master/LICENSE | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://github.com/pornin/rust-fn-dsa | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://gvisor.dev/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://huggingface.co/api/models/Qwen/Qwen3.5-9B | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://huggingface.co/coqui/XTTS-v2 | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://json-schema.org/draft/2020-12/schema | 2026-11-20 | AGENTS/schema/agent.schema.json |
| https://katacontainers.io/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://labs.cloudsecurityalliance.org/research/csa-research-note-owasp-genai-top10-2026-agent-control-stand/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://learn.chatgpt.com/docs/config-file/config-advanced | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://linear.app/.well-known/appspecific/app.linear.ips.json | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/blog/how-we-built-multi-region-support-for-linear | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/developers/agents | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/developers/oauth-2-0-authentication | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/developers/rate-limiting | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/developers/webhooks | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/audit-log | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/conceptual-model | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/exporting-data | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/github | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/mcp | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/security | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/docs/workspace-region | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/dpa | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://linear.app/pricing | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://mcp.linear.app/mcp | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://mcp.linear.app/mcp/readonly | 2026-11-20 | r/04_LINEAR_EVALUIERUNG.md |
| https://modelcontextprotocol.io/specification/2026-07-28 | 2026-11-20 | r/02_ORCHESTRATOR_MATRIX.md |
| https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://obsidian.md/license | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://ollama.com/library/bge-m3 | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library/gemma4/tags | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library/gpt-oss/tags | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library/qwen3-embedding/tags | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library/qwen3.5/tags | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library/qwen3/tags | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://ollama.com/library?sort=popular | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openbao.org/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://opencode.ai/docs/providers/ | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openrouter.ai/api/v1/endpoints/zdr | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openrouter.ai/api/v1/models | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openrouter.ai/docs/api/reference/limits | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openrouter.ai/docs/faq | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://openrouter.ai/docs/guides/features/zdr | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://operaton.org/ | 2026-11-20 | r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md |
| https://pypi.org/pypi/qiskit/json | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://quantum.cloud.ibm.com/docs/en/guides/plans-overview | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://socket.dev/blog/litellm-compromise | 2026-11-20 | r/03_MODELL_ROUTING_MATRIX.md |
| https://usercentrics.com/knowledge-hub/eu-ai-act-high-risk-delay-article-50-transparency-consent/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.bsi.bund.de/DE/Service-Navi/Presse/Pressemitteilungen/Presse2025/250310_Aktualisierung_TR-02102.html | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Standards-und-Zertifizierung/Technische-Richtlinien/TR-nach-Thema-sortiert/tr02102/tr02102_node.html | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.enisa.europa.eu/publications/multilayer-framework-for-good-cybersecurity-practices-for-ai | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.keycloak.org/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.nist.gov/itl/ai-risk-management-framework | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.rfc-editor.org/rfc/rfc9162 | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |
| https://www.w3.org/TR/webauthn-3/ | 2026-11-20 | r/06_SICHERHEIT_KRYPTO_MATRIX.md |

## 3. [OFFEN]-Punkte (gruppiert, dedupliziert)

[FAKT] 356 Einträge nach Deduplizierung (gleicher Wortlaut-Anfang je Gruppe zusammengefasst, Text auf 150 Zeichen gekürzt; Volltext an der Fundstelle `Datei:Zeile`). Pfadkürzel: `r/` = `research/`, `ref/` = `references/` (jeweils unter `docs/iteration-0/`).

### 3.1 Plattformen & Vorbilder (Trinity, Paperclip, Referenz-Repos, Orchestrator, Adopt/Fork/Build)

- Paperclip), Pflege nur Security-Backports, keine Feature-Merges. (DECISIONS/ADR-0001-adopt-fork-build.md:120)
- Isolation-Spike: Paperclip-Agent läuft über ADC-Launcher (rootless Podman, Egress-Allowlist); Nachweis: kein Zugriff auf Host-Home/Docker-Socket/Crede (DECISIONS/ADR-0001-adopt-fork-build.md:137)
- Broker-Spike: Seiteneffekt-Tool nur über adc-core, ohne Token blockiert, mit Hakans Token durchgelassen, Aufruf im signierten Audit. [OFFEN] (DECISIONS/ADR-0001-adopt-fork-build.md:138)
- Paperclip-Rest-Tests (aus Q4 §11): authenticated-Modus, Cross-Tenant mit zweiter Company, Skill-Import-Verhalten, DNS-Rebinding mit echtem Rebinding-A (DECISIONS/ADR-0001-adopt-fork-build.md:139)
- Ollama-Spike: ein Agent über opencode/http/process-Adapter gegen lokalen Ollama (Modell < 10 GB VRAM, Wahl im Modelldokument) ohne externen Aufruf. [O (DECISIONS/ADR-0001-adopt-fork-build.md:140)
- Export/Rollback-Test: Tickets/Runs als JSON exportiert, Snapshot-Rollback erfolgreich. [OFFEN] (DECISIONS/ADR-0001-adopt-fork-build.md:141)
- Telemetrie/Egress: Paperclip-Telemetrie aus, VM-Egress protokolliert, keine unerwarteten Ziele. [OFFEN] (DECISIONS/ADR-0001-adopt-fork-build.md:142)
- Lizenz-Rest: Teil-Lizenzen (skills//LICENSE, packages/adapters/hermes/LICENSE, ui/public/brands/adapters/LICENSE, packages/shared/src/cliplab/LICENSE) (DECISIONS/ADR-0001-adopt-fork-build.md:143)
- Trinity-Enterprise-Preise/Vertragsbedingungen (nicht benötigt, nur falls Fallback D1 relevant wird). (DECISIONS/ADR-0001-adopt-fork-build.md:149)
- Namens-/Markenrechte beider Projekte für einen Fork. (DECISIONS/ADR-0001-adopt-fork-build.md:150)
- Telemetrie-Default Paperclip; Telemetrie-Payload Trinity. (DECISIONS/ADR-0001-adopt-fork-build.md:151)
- Gesamtzahl/Struktur der Paperclip-Contributors (nur erste API-Seite), Gesamt-Commitzahl. (DECISIONS/ADR-0001-adopt-fork-build.md:152)
- Durchsetzung von Trinity-Gate/Kosten/Kill-Switch und Paperclip-Budgets unter echter Last (ohne Modell-Key nicht testbar). (DECISIONS/ADR-0001-adopt-fork-build.md:153)
- Fähigkeiten Better Auth (MFA/Passkeys) in Paperclip. (DECISIONS/ADR-0001-adopt-fork-build.md:154)
- ); stattdessen docs/ im Repo. (ref/PAPERCLIP_FIRST_LOOK.md:3)
- Plugins/Subpakete einzeln nicht geprüft; docker/tailscale.LICENSE ist separate Fremdlizenz für Tailscale-Binaries). (ref/PAPERCLIP_FIRST_LOOK.md:10)
- Details in doc/agent-permission-defaults.md nicht gelesen). (ref/PAPERCLIP_FIRST_LOOK.md:23)
- ob DB-seitig Update/Delete gesperrt. (ref/PAPERCLIP_FIRST_LOOK.md:28)
- [FAKT] Node >=24.11.0, pnpm 9.15.4 (package.json engines/packageManager). Dockerfile-Basis node:24-trixie-slim (Dockerfile). Debian 13 (trixie) hat la (ref/PAPERCLIP_FIRST_LOOK.md:32)
- [FAKT] Native Module: sharp, ssh2, embedded-postgres (plattformspezifische Binaries), esbuild (server/package.json). Build-Toolchain-Bedarf [OFFEN] (n (ref/PAPERCLIP_FIRST_LOOK.md:36)
- [FAKT] Kein GPU/CUDA-Bedarf in Docs/README (Grep cudagpu: kein Treffer). Modelle laufen extern/CLI-seitig; lokale LLMs/Ollama nicht Kern [OFFEN]. (ref/PAPERCLIP_FIRST_LOOK.md:37)
- [FAKT] Ohne Sandbox-Environment laufen Agenten somit mit den Rechten des Paperclip-Serverprozess-Users (Host-Dateisystem, Env, ~/.claude/~/.codex-Logi (ref/PAPERCLIP_FIRST_LOOK.md:44)
- [FAKT] Secrets: eigener Store mit Versionen/Bindings/Provider-Configs, env unterstützt Secret-Refs (schema/company_secrets.ts, docs/deploy/secrets.md; (ref/PAPERCLIP_FIRST_LOOK.md:47)
- [FAKT] Security-Advisories (API, abgerufen 2026-11-20), alle am 2026-04-16 veröffentlicht, Status „published“ (Fix-Stand im Klon nicht verifiziert -> (ref/PAPERCLIP_FIRST_LOOK.md:48)
- , nur erste Einträge gelesen). (ref/PAPERCLIP_FIRST_LOOK.md:54)
- Approval/HITL-Gates teilweise approvals + Execution-Policy (Review/Approval) vorhanden; kryptografische Signatur-Freigabe, Risiko-Score, Rollback-Plan (ref/PAPERCLIP_FIRST_LOOK.md:65)
- Kill-Switch teilweise Agent pausieren/stoppen, automatic_run_brakes; globaler Not-Aus [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:68)
- Datenklassifizierung (Public/Confidential) & Modell-Tier-Routing fehlt ai_connection_routing existiert, Klassifizierungs-Gate nicht gefunden [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:70)
- Lokale Modelle/Ollama teilweise opencode/pi/process-Adapter möglich; kein First-Class [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:71)
- Secret Store + Rotation, Vault teilweise Eigener Store; Rotation/OpenBao-Anbindung [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:72)
- SSO/MFA/Passkeys teilweise Better Auth (Fähigkeiten [OFFEN]) (ref/PAPERCLIP_FIRST_LOOK.md:74)
- ; MCP-Server-Paket packages/mcp-server vorhanden (ref/PAPERCLIP_FIRST_LOOK.md:75)
- Memory/Second Brain teilweise Plugin plugin-llm-wiki, Dokumente; Obsidian/Nextcloud/pgvector [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:77)
- OpenTelemetry/Observability teilweise agent-observability.md, company_observability [OFFEN] (ref/PAPERCLIP_FIRST_LOOK.md:78)
- oben; zusätzlich: Verhältnis zu Trinity (separate Analyse), paperclip.ing/docs Online-Abgleich, Gesamt-Commitzahl, Ressourcenbedarf (RAM/CPU) im Betri (ref/PAPERCLIP_FIRST_LOOK.md:91)
- ob der Code-Pfad selbst gefixt ist, siehe Abschnitt 6. (ref/PAPERCLIP_TEST.md:14)
- [FAKT] Server-Hauptprozess (Node, tsx-Loader) nach ~1:40 Laufzeit: RSS ≈ 2,16 GB, CPU 24 % (Momentaufnahme, inkl. Vite-Dev-Middleware-Bundling im Hint (ref/PAPERCLIP_TEST.md:27)
- [EMPFEHLUNG] Für einen Dauerbetrieb realistischere RAM-Schätzung: Server + Postgres zusammen ca. 3 GB RSS bei einer aktiven Testfirma mit 2 Agents und (ref/PAPERCLIP_TEST.md:30)
- für einen Folgetest mit Sandbox-Adapter. (ref/PAPERCLIP_TEST.md:48)
- Ob diese konkrete Isolationsschicht (Ancestry-Check) umgehbar ist, bleibt ungeprüft – weder bestätigt noch widerlegt. (ref/PAPERCLIP_TEST.md:52)
- GHSA-47wq-cj9q-wpmp / GHSA-3xx2-mqjm-hg9x kritisch Cross-Tenant Agent-API-Key-IDOR/-Minting via fehlendes assertCompanyAccess v2026.416.0 [FAKT] agent (ref/PAPERCLIP_TEST.md:68)
- nicht getestet (nur local_trusted geprüft, nicht authenticated-Modus) (ref/PAPERCLIP_TEST.md:70)
- GHSA-68qg-g8mg-6pr7 kritisch Unauthenticated RCE via Import Authorization Bypass 2026.416.0 [OFFEN] nicht getestet (ref/PAPERCLIP_TEST.md:71)
- nicht getestet (kein Skill-Import durchgeführt) (ref/PAPERCLIP_TEST.md:73)
- GHSA-3pw3-v88x-xj24 medium Arbitrary File Read via adapterConfig.instructionsFilePath 2026.416.0 [OFFEN] nicht gezielt getestet (ref/PAPERCLIP_TEST.md:74)
- in dieser VM nicht reproduzierbar (keine Host-Logins vorhanden, s. Abschnitt 0); Fix-Stand im Code nicht separat verifiziert (ref/PAPERCLIP_TEST.md:76)
- Kryptografische Signatur, Risiko-Score, Rollback-Plan bei Approval – wie im First-Look vermerkt, weiterhin nicht vorhanden. (ref/PAPERCLIP_TEST.md:83)
- Anzahl der 685 offenen Items, die Bugs vs. PRs sind (Stichprobe: überwiegend interne fix/feat-PRs und Bugs). (ref/TRINITY_FIRST_LOOK.md:14)
- ob Reporting-Linien als Tabelle existieren (README behauptet Linien/Edges: agent_peer_skill_grants, agent_capability_grants) (ref/TRINITY_FIRST_LOOK.md:29)
- Signatur (kein ML-DSA/Ed25519 gefunden – nur Hash-Kette) (ref/TRINITY_FIRST_LOOK.md:32)
- Gegenprüfung in docker_service/lifecycle.py.) (ref/TRINITY_FIRST_LOOK.md:40)
- Ollama/lokale Modelle: README nennt sie nicht; Eignung über OpenCode/Router prüfen (0b). Quelle: Grep, AGENTS.md:40. (ref/TRINITY_FIRST_LOOK.md:42)
- Attestation-PDF nicht geprüft (Selbstangabe, Scope unklar; Web-Pentest ≠ Agenten-Sandbox-Audit). (ref/TRINITY_FIRST_LOOK.md:52)
- [FAKT] Kein PQC (keine ML-DSA/ML-KEM-Treffer geprüft per Doku, nicht per Code-Grep). [OFFEN] Code-Grep in 0b. (ref/TRINITY_FIRST_LOOK.md:55)
- vollständige Injection-Sichtung in 0b. Hinweis: README ermutigt „agent installs from remote runbook“, ein Supply-Chain-/Injection-relevantes Muster (k (ref/TRINITY_FIRST_LOOK.md:56)
- Preise/Vertragsbedingungen (nur mailto:hello@ability.ai). [EMPFEHLUNG] Nicht auf Enterprise-Features bauen; fehlende Teile (SSO, Vault, RBAC, Audit-Ex (ref/TRINITY_FIRST_LOOK.md:62)
- Keine Marken-/Namensregeln geprüft („Trinity“, „Cornelius“); Fork müsste umbenennen? Prüfen in 0b. (ref/TRINITY_FIRST_LOOK.md:63)
- Abteilungen/Reporting-Linien teilweise Tags/Grid-Zonen; Fleet-Permissions-Matrix ist Enterprise [OFFEN] (ref/TRINITY_FIRST_LOOK.md:70)
- Kosten-/Risikoscore, kryptografische Signatur-Freigabe: fehlt (ref/TRINITY_FIRST_LOOK.md:71)
- nicht belegt; Model-Router fehlt (ref/TRINITY_FIRST_LOOK.md:76)
- A2A-Protokoll (Linux Foundation v1.0) teilweise/kommerziell A2A-Management Enterprise; OSS-A2A-Umfang [OFFEN] (ref/TRINITY_FIRST_LOOK.md:80)
- Second Brain (Obsidian/Nextcloud, pgvector-Suche) teilweise Memory-Facts, Cornelius; kein Obsidian/Nextcloud [OFFEN] (ref/TRINITY_FIRST_LOOK.md:83)
- PQC (Hybrid-KEM, ML-DSA-Signaturen) fehlt [OFFEN] Code-Grep (ref/TRINITY_FIRST_LOOK.md:84)
- STT/TTS lokal teilweise Voice vorhanden (Anbieter extern?) [OFFEN] (ref/TRINITY_FIRST_LOOK.md:86)
- Vollständige Sichtung AGENTS.md, CLAUDE.md, llms.txt, MULTI_AGENT_SYSTEM_GUIDE.md (nur Struktur/Grep gelesen) inkl. Injection-Prüfung. (ref/TRINITY_FIRST_LOOK.md:107)
- Code-Verifikation: keine privileged/DinD/GPU in lifecycle.py, docker_service.py; Agent-Container-Netz-Egress-Regeln. (ref/TRINITY_FIRST_LOOK.md:108)
- Pentest-PDF/CSO-Reports lesen; pip-audit/npm audit (nur lesend) und Lockfile-Stand. (ref/TRINITY_FIRST_LOOK.md:109)
- Ollama-/OpenCode-Fähigkeit, Datenklassen, PQC im Code. (ref/TRINITY_FIRST_LOOK.md:110)
- Abteilungs-/Reporting-Modell in OSS tatsächlich vorhanden? Enterprise-Preise/Lizenztext, Namensrechte bei Fork. (ref/TRINITY_FIRST_LOOK.md:111)
- Issue-Mix (Bugs vs. PRs) der 685 offenen Items; Bus-Faktor (Contributor-Verteilung). (ref/TRINITY_FIRST_LOOK.md:112)
- Punkten in TRINITY_FIRST_LOOK.md. (ref/TRINITY_TEST.md:3)
- Defaults in .env.example sind dagegen an (OPERATOR_INTAKE_, TELEMETRY_SHARING_ -> intake.abilityai.dev, BUG_REPORTING, TEMPLATE_REGISTRY -> raw.github (ref/TRINITY_TEST.md:11)
- ; ohne Modell-Key keine echte Agentenlast möglich). (ref/TRINITY_TEST.md:37)
- ob ein erneuter Seed per UI/API möglich ist). (ref/TRINITY_TEST.md:41)
- ob Template-Default 512m über die UI erzeugbar ist (Doku-/Validierungs-Inkonsistenz möglich). (ref/TRINITY_TEST.md:42)
- Verhalten von Gate-Hook, Inbox-Asks durch Agent, Kosten-Tracking, Subscription-Rotation). (ref/TRINITY_TEST.md:54)
- aus FIRST_LOOK Z. 32 (Code nicht auf ML-DSA/Ed25519 gegrepped). (ref/TRINITY_TEST.md:59)
- Durchsetzung (Blockieren + Wartezeit + Inbox-Eintrag) nicht ausgelöst, da ohne Modell kein Skill-Aufruf. [FAKT] Kein allgemeines Gate für „Aktion X mi (ref/TRINITY_TEST.md:63)
- [FAKT] Backend/Frontend/MCP hängen alle am trinity-agent-network (172.28.0.0/16), d. h. Agenten erreichen das Backend und das MCP direkt; Redis/Postgr (ref/TRINITY_TEST.md:82)
- [FAKT] Fehlende Teile ohne Modell-Key nicht testbar: Cornelius/Default-Seed, Chat, Execution-Audit-Details, Slack/Telegram/Voice, A2A, Skills-Source ( (ref/TRINITY_TEST.md:90)
- Zahlen zu Sternen, Commits, Issues, Releases, Versionen sind [VERALTET-RISIKO]. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:4)
- [FAKT] Repo-Lizenz Apache-2.0 (Q7, Q11 LICENSE, NOTICE: "Copyright 2025-2026 Ability AI"). Kommerzielle Nutzung, Fork und Patentgrant erlaubt; §6 schl (r/00_ADOPT_FORK_BUILD_ANALYSE.md:28)
- Preise, Vertragsbedingungen, Wettbewerbsklauseln der Enterprise-Lizenz (nur mailto:hello@ability.ai). (r/00_ADOPT_FORK_BUILD_ANALYSE.md:33)
- , vor Nutzung je Teilpaket prüfen). (r/00_ADOPT_FORK_BUILD_ANALYSE.md:37)
- [FAKT] Keine kommerzielle Parallelversion im Repo erkennbar; Geschäftsmodell [OFFEN]. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:38)
- ) -> Fork sollte ebenfalls umbenannt werden. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:39)
- Ob die Sternzahlen organisch sind (115k in 8 Monaten ist ungewöhnlich); für die Entscheidung unerheblich, solange das Design nicht auf Community-Suppo (r/00_ADOPT_FORK_BUILD_ANALYSE.md:57)
- (README nennt keine) nur indirekt über opencode-local/process/http-Adapter; nicht first-class [OFFEN] (r/00_ADOPT_FORK_BUILD_ANALYSE.md:76)
- Lokale Modelle (Ollama) nicht belegt [OFFEN] (README nennt keine) nur indirekt über opencode-local/process/http-Adapter; nicht first-class [OFFEN] (r/00_ADOPT_FORK_BUILD_ANALYSE.md:76)
- Telemetrie-Default .env.example: TELEMETRY_SHARING_ENABLED=true, OPERATOR_INTAKE_ENABLED=true -> intake.abilityai.dev (muss abgeschaltet werden) anony (r/00_ADOPT_FORK_BUILD_ANALYSE.md:78)
- [FAKT] Paperclip-Isolation im Default unzureichend -> D2 ist nur sicher, wenn ADC-Sandbox-Launcher und Tool-Broker wirklich der einzige Pfad zu Seiten (r/00_ADOPT_FORK_BUILD_ANALYSE.md:163)
- Ungetestete Paperclip-Flächen: authenticated-Modus, Skill-Import (GHSA-w8hx), Cross-Tenant, echter DNS-Rebinding-Test, Ancestry-Check-Umgehung (dieser (r/00_ADOPT_FORK_BUILD_ANALYSE.md:164)
- Telemetrie-Default Paperclip ungeklärt; im Betrieb per Env abschalten und Egress der VM filtern. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:167)
- Trinity/Paperclip: siehe Punkt 0 (references/_FIRST_LOOK.md), hier nicht behandelt. Eine npm audit/pip-audit/cargo deny-Prüfung wurde nicht ausgeführt (r/01_REFERENZ_REPOS.md:4)
- und für die Entscheidung irrelevant (Hype ≠ Reife). "0 Advisories" heißt nur: keine veröffentlichten GHSA, nicht "sicher". (r/01_REFERENZ_REPOS.md:18)
- [ANNAHME] Kein A2A-Bezug gefunden (grep in packages//README.md nur session-Treffer für otel); als [OFFEN] gewertet. (r/01_REFERENZ_REPOS.md:39)
- [FAKT] Keine Lizenz (/license → 404); Linksammlung, daher keine Code-Übernahme möglich/nötig. Aktiv gepflegt (Push 2026-11-19), 637 offene Issues/PRs. (r/01_REFERENZ_REPOS.md:129)
- TimesX/dataset_agent "DatasetAgent": baut web-gestützten Textkontext für multimodale Zeitreihen-Prognose-Evaluation (ICML 2026), orchestrator.py, even (r/01_REFERENZ_REPOS.md:144)
- ); schmale Kern-Abhängigkeiten, Provider-spezifisches in Extras. [EMPFEHLUNG] Übernehmen als ADC-Dependency-Policy (Pins + Lockfile + Extras). (r/01_REFERENZ_REPOS.md:170)
- Lehre: Rückkanäle Sandbox → Host sind die reale Angriffsfläche. (r/01_REFERENZ_REPOS.md:175)
- [FAKT] Superpowers listet Hermes als unterstützte Harness (README). Kein A2A-Beleg gefunden [OFFEN]. (r/01_REFERENZ_REPOS.md:178)
- ). Kein Gesamtklon (≈1,2 GB), nur Sparse/gh api. (r/01_REFERENZ_REPOS.md:230)
- Entscheidung [EMPFEHLUNG]: B, MVP-Umfang klein: (1) Rollen-Kernmemory mit festem Token-Budget als Snapshot je Sitzung; (2) Einträge mit Pflichtfeldern (r/01_REFERENZ_REPOS.md:236)
- Advisory-/Lizenz-Scan der Lockfiles (pnpm-lock.yaml, uv.lock) – nur in Sandbox-Stufe, nicht auf dem Host. (r/01_REFERENZ_REPOS.md:240)
- Ob GHSA-p22p-9ph6-gmrh in hermes v0.23.3 behoben ist. (r/01_REFERENZ_REPOS.md:241)
- deepseek-harness: A2A-Unterstützung, Ergebnis eines unabhängigen Audits. (r/01_REFERENZ_REPOS.md:242)
- Juristische Bewertung des fehlenden LICENSE bei gemini_agentic_ai (irrelevant bei Nichtnutzung). (r/01_REFERENZ_REPOS.md:243)
- Detailanalyse google-research-Unterordner (erst nach MVP). (r/01_REFERENZ_REPOS.md:244)
- Debian-13-Python-Version vs. hermes >=3.14-Pins. (r/01_REFERENZ_REPOS.md:245)
- [FAKT] Apache-2.0, Python/TypeScript/Go/Java: adk-python v2.15.0 (2026-11-19), adk-go v2.8.0, adk-java v1.15.0, adk-js integrations-v2.5.0 (Release-Ta (r/02_ORCHESTRATOR_MATRIX.md:16)
- [ANNAHME] Gute Bibliothek für Python-Prototypen; keine Org-/Rollen-/Budget-/Approval-Plattform (das ist Control-Plane-Aufgabe). Nicht geprüft: Aufwand (r/02_ORCHESTRATOR_MATRIX.md:22)
- (Preisseite überschreitet Abruflimit; nur Preisseite-Link bestätigt). (r/02_ORCHESTRATOR_MATRIX.md:26)
- Auftragsverarbeitungsvertrag/SCC/Drittlandtransfer-Bewertung (DSGVO), tatsächliche Preise, EU-Regionenliste der Agent Runtime. (r/02_ORCHESTRATOR_MATRIX.md:30)
- A2A-Unterstützung (nicht belegt), Betrieb gegen lokales Ollama (nicht belegt, daher nicht annehmen), Rust-SDK. (r/02_ORCHESTRATOR_MATRIX.md:42)
- ). codex exec = nicht-interaktiv [S13b]. Es gibt app-server-Crates im Repo (Protokoll für Client-Integration, Inhalt nicht geprüft [OFFEN]) [S13]. (r/02_ORCHESTRATOR_MATRIX.md:47)
- [FAKT] Lokale Modelle: --oss, oss_provider = "ollama""lmstudio", eigene [model_providers.<id>] mit base_url [S13b]. Sandbox/Approvals dokumentiert (De (r/02_ORCHESTRATOR_MATRIX.md:47)
- A2A, native Crash-Recovery über Session-Resume (nicht verifiziert). (r/02_ORCHESTRATOR_MATRIX.md:48)
- [FAKT] MIT, deepseek-ai/deepseek-harness, angelegt 2026-08-13, Developer Preview, README: "THERE WILL BE COMPATIBILITY-BREAKING CHANGES"; SAFETY.md: " (r/02_ORCHESTRATOR_MATRIX.md:51)
- [FAKT] Paketstruktur (Repo-Tree): packages/{mcp,acp,sandbox,schedule,jobs,session,subagent,telemetry,llm,credentials,...}; kein a2a-Paket gefunden [S1 (r/02_ORCHESTRATOR_MATRIX.md:52)
- [FAKT] Das frühere Experiment openTelemetry ist in V1-Migration als entfernt gelistet; ein nativer OTel-Export ist daher nicht belegt [OFFEN] [S14]. (r/02_ORCHESTRATOR_MATRIX.md:58)
- A2A, Crash-Recovery über Neustart des Servers (Sessions persistent, Wiederaufnahme laufender Läufe unklar). (r/02_ORCHESTRATOR_MATRIX.md:59)
- [TRI-FL]. Lokale Modelle/Ollama nicht belegt; keine GPU-Nutzung [TRI-FL]. (r/02_ORCHESTRATOR_MATRIX.md:65)
- ); A2A: nicht belegt; Ollama: kein First-Class, über opencode/process-Adapter [OFFEN] [PAP-FL]. (r/02_ORCHESTRATOR_MATRIX.md:72)
- [FAKT] OTel nur "teilweise" (agent-observability.md, Details [OFFEN]); A2A: nicht belegt; Ollama: kein First-Class, über opencode/process-Adapter [OFF (r/02_ORCHESTRATOR_MATRIX.md:72)
- Bewertung ist [ANNAHME]-basiert auf den Befunden oben; Zellen mit "?" nicht belegt. (r/02_ORCHESTRATOR_MATRIX.md:76)
- ) + (nur Entwicklung + Strom) o (Abo/API) o (Abo/API) + (Lizenz frei; Modell-API) + (Lizenz frei) + (Lizenz frei, Enterprise-Preise [OFFEN]) + (Lizenz (r/02_ORCHESTRATOR_MATRIX.md:82)
- Kosten ++ (Lizenz frei; Modellkosten) - (pay-per-use, Preise [OFFEN]) + (nur Entwicklung + Strom) o (Abo/API) o (Abo/API) + (Lizenz frei; Modell-API) (r/02_ORCHESTRATOR_MATRIX.md:82)
- ) ++ (alles lokal) o (US-Anbieter; ZDR nur Enterprise; Telemetrie-Opt-out nötig) o (OpenAI-Cloud oder lokal via --oss) - (Preview, nicht auditiert; De (r/02_ORCHESTRATOR_MATRIX.md:83)
- ) + (lokal mit Ollama; Cloud-Provider optional) + (self-hosted; Default-.env sendet nach außen, abschaltbar) + (self-hosted; Telemetrie per Env abscha (r/02_ORCHESTRATOR_MATRIX.md:83)
- ) o (selbst bauen; Postgres-Zustand + Idempotenz) o (lokale Transkripte/Resume) ? o (session/jobs-Pakete, Verhalten [OFFEN]) o (persistente Sessions, (r/02_ORCHESTRATOR_MATRIX.md:86)
- ) o (persistente Sessions, Run-Recovery [OFFEN]) + (Scheduler, Idempotency, Canary) + (Startup-Recovery, Heartbeat-Runs) (r/02_ORCHESTRATOR_MATRIX.md:86)
- ) + (Scheduler, Idempotency, Canary) + (Startup-Recovery, Heartbeat-Runs) (r/02_ORCHESTRATOR_MATRIX.md:86)
- [ANNAHME] Client-Bibliotheken (Claude Code, Codex, OpenCode, ADK) unterstützen nicht alle sofort Spec 2026-07-28; Kompatibilität je Client vor Festleg (r/02_ORCHESTRATOR_MATRIX.md:112)
- ModelPort: ausschließlich OpenAI-kompatible Endpunkte (Ollama, LiteLLM/OpenRouter); Datenklassen-Routing in der Control Plane, nicht in Worker-Konfigu (r/02_ORCHESTRATOR_MATRIX.md:167)
- (für spätere Verifikation) (r/02_ORCHESTRATOR_MATRIX.md:184)
- [S19] https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx ; Spec-Seite https://modelcon (r/02_ORCHESTRATOR_MATRIX.md:212)
- [S21] https://github.com/a2aproject/A2A (Releases v1.0.0/v1.0.1) ; https://a2a-protocol.org/latest/specification/ (aus Master-Prompt, hier nicht neu a (r/02_ORCHESTRATOR_MATRIX.md:214)

### 3.2 Modell-Routing & Ollama

- Branch Protection, Secret Scanning, Dependabot, 2FA, Issues/PRs/Workflows: bei leerem Repo nicht prüfbar bzw. nicht erhoben (ADC_repo_status.md:4)
- Ob Ollama die GPU tatsächlich nutzt: erst nach dem ersten Modell-Load prüfbar (ollama ps, nvidia-smi). Das Journal ist für hb nicht lesbar (keine Grup (OLLAMA_FREIGABEPLAN.md:10)
- Gilt CUDA 12.4 (nvidia-smi) mit cuda_v13-Runnern? Ollama wählt den passenden Runner selbst. Zu prüfen. (OLLAMA_FREIGABEPLAN.md:11)
- Namen/Größen laut Matrix, vor dem Pull mit ollama pull real aufzulösen; Lizenzen prüfen. (OLLAMA_FREIGABEPLAN.md:26)
- IOMMU/VFIO-Gruppen (GPU-Passthrough) nicht geprüft; User hb nicht in Gruppen kvm/libvirt (hardware_inventory.md:10)
- Preise, Limits, Versionen, Sterne, Modell-Listen sind [VERALTET-RISIKO]. Alle Web-Quellen abgerufen am 2026-11-20 (Quellenliste am Ende, Kürzel Q1…). (r/03_MODELL_ROUTING_MATRIX.md:4)
- Tatsächlicher VRAM-Verbrauch bei 16K/32K-Kontext, Tokens/s und Time-to-first-token sind nicht gemessen. Benchmark-Gate in Iteration 1 (siehe 2.4). (r/03_MODELL_ROUTING_MATRIX.md:36)
- bis Messung; Kosten = Strom + Abschreibung, keine API-Kosten. Datenschutzklasse: alle bis Restricted lokal zulässig (Daten verlassen den Host nicht), (r/03_MODELL_ROUTING_MATRIX.md:40)
- qwen3.5:9b (= 9b-q4_K_M) Standard-Allrounder, Tool-Calling/Agenten-Rolle, Text+Bild 6,6 GB, Q4_K_M ~7–8 GiB inkl. KV bei 16K [ANNAHME] 256K laut Tag ( (r/03_MODELL_ROUTING_MATRIX.md:44)
- ) Nur mit KV_CACHE_TYPE=q8_0 und Kontext ≤ 16K empfohlen; Display-VRAM kann knapp werden (r/03_MODELL_ROUTING_MATRIX.md:45)
- ) Nicht „stabil auf GPU“; Latenz hoch [ANNAHME]; nur Option (r/03_MODELL_ROUTING_MATRIX.md:49)
- [EMPFEHLUNG] MVP-Konfiguration: qwen3.5:9b als Default, qwen3.5:4b oder gemma4:e4b-it-qat als Fast-Lane; nicht beide gleichzeitig mit großem Kontext i (r/03_MODELL_ROUTING_MATRIX.md:53)
- OLLAMA_KEEP_ALIVE [FAKT] Default 5 Minuten; Dauer-String, Sekunden, negativ = unbegrenzt, 0 = sofort entladen; keep_alive im Request überschreibt (Q1) (r/03_MODELL_ROUTING_MATRIX.md:60)
- Netzbindung [FAKT] Default bindet 127.0.0.1:11434; OLLAMA_HOST öffnet das Netz (Q1). [ANNAHME] Ollama hat keine eingebaute Authentifizierung (in den g (r/03_MODELL_ROUTING_MATRIX.md:63)
- (Inventur: nicht geprüft) gut isoliert, aber Host verliert GPU/Display (einzige GPU, treibt vermutlich Display) riskant (Reset-Bugs, Display weg) nich (r/03_MODELL_ROUTING_MATRIX.md:72)
- je Endpoint in Logging-Tabelle prüfen. (r/03_MODELL_ROUTING_MATRIX.md:91)
- Telemetrie-/Datenschutzverhalten von OpenCode (Doku-Auszug enthält keine Aussage) → vor Einsatz im Code der Policy prüfen. (r/03_MODELL_ROUTING_MATRIX.md:96)
- offizielle Stellungnahme zu (b) nicht abgerufen; nur Sekundärquelle. (r/03_MODELL_ROUTING_MATRIX.md:102)
- (nicht gemessen; stark providerabhängig). Lizenz: bei gehosteten Frontier-Modellen proprietär/ToS, Nutzung nach OpenRouter-/Anbieter-Terms; Open-Weigh (r/03_MODELL_ROUTING_MATRIX.md:127)
- ) 50/Tag bzw. 1000/Tag, 20/min; ggf. Training auf Daten (ANNAHME); kein SLA (r/03_MODELL_ROUTING_MATRIX.md:133)
- nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free Reasoning-Versuche 256k 0 / 0 [OFFEN] wie oben (r/03_MODELL_ROUTING_MATRIX.md:134)
- (nicht geprüft) Herkunft/Provider-Jurisdiktion (siehe Abschnitt 6); nur Public (r/03_MODELL_ROUTING_MATRIX.md:136)
- openai/gpt-5.6-sol Failover 1 1,05M 4,0 / 20,0 Modellname/Tier-Semantik [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:146)
- mistralai/mistral-medium-3-5 EU-Anbieter-Alternative (Mistral) 262k 1,5 / 7,5 EU-Hosting je Endpoint [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:148)
- deepseek/deepseek-v4-pro Kostengünstiger Reasoning-Fallback, nur Public 1,05M 0,9 / 1,5 Lizenz/Jurisdiktion [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:149)
- [ANNAHME] Auswahl nach Katalog-Verfügbarkeit, nicht nach eigenem Benchmark. Qualitätsrangfolge [OFFEN] bis Eval. (r/03_MODELL_ROUTING_MATRIX.md:151)
- Prepaid-Guthaben klein halten (Verlustbegrenzung), OpenRouter-Key mit expires_at, Management-Key getrennt aufbewahrt (Q9). Konkrete EUR-Caps = Entsche (r/03_MODELL_ROUTING_MATRIX.md:157)
- (nicht auf der Seite). Nur wählen, wenn bge-m3 im Eval unterliegt. (r/03_MODELL_ROUTING_MATRIX.md:163)
- [ANNAHME] Hybrid-Suche (Volltext + Vektor) mit Postgres-FTS + HNSW; Index-Parameter nach Datenmenge [OFFEN]. (r/03_MODELL_ROUTING_MATRIX.md:166)
- Keine Rechtsberatung; Prüfung durch Hakan/Datenschutzberater [OFFEN]. (r/03_MODELL_ROUTING_MATRIX.md:170)
- Rollen OpenRouter verarbeitet Prompt-Inhalte als Auftragsverarbeiter (DPA mit SCCs verfügbar, Q10) [ANNAHME zur Rollenverteilung]; zusätzlich die Endp (r/03_MODELL_ROUTING_MATRIX.md:174)
- in separater Datei (Stufe 0b, Compliance) – (r/03_MODELL_ROUTING_MATRIX.md:181)
- Alle laufen lokal, Datenschutzklasse bis Restricted zulässig. VRAM-Konflikt mit LLM: STT/TTS entweder CPU oder zeitlich getrennt (Whisper large ca. 3– (r/03_MODELL_ROUTING_MATRIX.md:186)
- openai/whisper-large-v3-turbo MIT (Q7) ~0,8 Mrd. Parameter [ANNAHME] multilingual Quelle der Turbo-Gewichte; CT2-Konvertierung mobiuslabsgmbh/faster-w (r/03_MODELL_ROUTING_MATRIX.md:193)
- ) [EMPFEHLUNG] Standard für lokale Sprachausgabe; GPL-3 nur relevant bei Linking/Verteilung → als eigener Prozess/Container ansprechen (HTTP/CLI), nic (r/03_MODELL_ROUTING_MATRIX.md:204)
- Piper rhasspy/piper: MIT, aber archiviert (letzter Push 2025-08-26; README: „Development has moved“ nach OHF-Voice/piper1-gpl). OHF-Voice/piper1-gpl: (r/03_MODELL_ROUTING_MATRIX.md:204)
- Volltext lesen) nicht empfohlen (Lizenzrisiko für Unternehmensplattform); Stimmklonen zusätzlich datenschutz-/persönlichkeitsrechtlich heikel (r/03_MODELL_ROUTING_MATRIX.md:205)
- ; Kandidat falls Deutsch fehlt → nicht nutzbar (r/03_MODELL_ROUTING_MATRIX.md:206)
- Chatterbox (Resemble AI) MIT (Q7/Q8), 28k Sterne Klonfähig, mit Wasserzeichen [ANNAHME] Eval-Kandidat; Mehrsprachigkeit/Deutsch [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:207)
- CosyVoice2-0.5B Apache-2.0 (Q7) Streaming Deutsch-Unterstützung [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:208)
- Neuere SOTA-TTS-Modelle (2026) wurden hier nicht systematisch gescannt; Quartals-Radar (Rolle Research & Innovation). (r/03_MODELL_ROUTING_MATRIX.md:212)
- Abruf nicht geprüft); IBM-Hardware nur nach HITL-Freigabe je Job-Batch. (r/03_MODELL_ROUTING_MATRIX.md:221)
- Konkreter Nutzen für ADC; IBM-Vertragsbedingungen/Datenverarbeitung; Pay-as-you-go-Preise. (r/03_MODELL_ROUTING_MATRIX.md:225)
- Messwerte VRAM/Tokens/s/TTFT/Idle-Verbrauch (Benchmark-Gate; Ollama installiert, aber noch kein belastbarer Benchmark). (r/03_MODELL_ROUTING_MATRIX.md:266)
- Lizenz-Tag gemma-4-12B-it/26B/31B einzeln; Lizenz nemotron, deepseek-v4-. (r/03_MODELL_ROUTING_MATRIX.md:267)
- CPML-Volltext (XTTS); Piper-Stimmenlizenzen für gewünschte deutsche Stimmen; GPL-3-Wirkung von piper1-gpl. (r/03_MODELL_ROUTING_MATRIX.md:268)
- Ollama-Authentifizierung/Reverse-Proxy-Optionen; OpenCode-Telemetrie. (r/03_MODELL_ROUTING_MATRIX.md:269)
- Offizielle LiteLLM-Stellungnahme zu 1.107.0 (nur Socket, Sekundärquelle). (r/03_MODELL_ROUTING_MATRIX.md:270)
- DPA/SCC-Details und Unterauftragnehmer von OpenRouter; juristische Bewertung (Hakan). (r/03_MODELL_ROUTING_MATRIX.md:271)
- Dimension bge-m3 (1024 angenommen) und Qwen3-Embedding; Qualität auf deutschen Dokumenten. (r/03_MODELL_ROUTING_MATRIX.md:272)
- Konkrete Monats-/Run-Caps in EUR (Entscheidung Hakan). (r/03_MODELL_ROUTING_MATRIX.md:273)
- IOMMU/VFIO-Gruppen nicht geprüft (nur für Option B relevant). (r/03_MODELL_ROUTING_MATRIX.md:274)

### 3.3 Linear, Prozess-Engine, Second Brain, Dashboard

- `adc_master_process.bpmn` im Camunda Modeler 5.42.0 geprüft (Hakan, 2026-11-20): lädt, kleine Beschriftungsüberlappungen; `hitl_approval.bpmn` nicht geprüft (PROCESSES/README.md:33)
- isExecutable="false"; Zeitwerte (48 h, 24 h, 7 Tage, Wochenzyklus) sind [ANNAHME], keine Engine-Anbindung festgelegt. (PROCESSES/README.md:34)
- Escalation-Codes (ADC-HITL-OVERDUE, ADC-INCIDENT) und Signatur-Algorithmus (PQC) sind Platzhalter bis zum jeweiligen ADR. (PROCESSES/README.md:35)
- Mermaid-Syntax nicht mit mmdc validiert. (PROCESSES/README.md:76)
- (nicht getestet).</bpmn:documentation> (PROCESSES/adc_master_process.bpmn:9)
- <bpmn:documentation>Wiederverwendbarer Freigabeprozess, aufgerufen per callActivity aus adc_master_process.bpmn. Camunda-Modeler-Kompatibilität [OFFEN (PROCESSES/hitl_approval.bpmn:9)
- (UI nur per HTTP geprüft, nicht Seite für Seite). (DASHBOARD_KONZEPT.md:11)
- Linear-Milestones/Cycles, Nextcloud-CalDAV nein P3 (DASHBOARD_KONZEPT.md:19)
- Chat, lokale STT/TTS (Modelle: research/03) nein P4 (DASHBOARD_KONZEPT.md:25)
- Nextcloud noch nicht entschieden) (DASHBOARD_KONZEPT.md:83)
- bis Crate-Auswahl (research/06) umgesetzt. (DASHBOARD_KONZEPT.md:117)
- [FAKT] Freigabe nur von Hakan, signiertes Token an Hash des Diffs gebunden (ADR-0001 §3). Signieren: lokaler Schlüssel/Hardware-Token, [OFFEN] Auswahl (DASHBOARD_KONZEPT.md:143)
- Messung) TTS: lokal ([OFFEN] Lizenzprüfung) (DASHBOARD_KONZEPT.md:152)
- STT: lokal (whisper-Klasse, Modell [OFFEN] Messung) TTS: lokal ([OFFEN] Lizenzprüfung) (DASHBOARD_KONZEPT.md:152)
- [OFFEN] / [ANNAHME] (DASHBOARD_KONZEPT.md:165)
- Konkrete Paperclip-UI-Seiten und Plugin-SDK-UI-Slots (UI-Erweiterbarkeit) im Spike prüfen; Fallback: eigene schlanke React-Seite neben Paperclip. (DASHBOARD_KONZEPT.md:167)
- Nextcloud/Obsidian-Anbindung (Module 3, 7) noch ohne ADR. (DASHBOARD_KONZEPT.md:168)
- Nicht aufgelöst (404): linear.app/docs/{priority,labels,issue-labels,select-issue-priority,workspace-region}, /developers/agents-Details zu Plan. → si (r/04_LINEAR_EVALUIERUNG.md:27)
- [EMPFEHLUNG] Ein App-User (actor=app) je ADC-Rolle ist nicht nötig im MVP: ein einziger App-User "ADC-Orchestrator" (client_credentials, minimale Scop (r/04_LINEAR_EVALUIERUNG.md:63)
- Webhook-Zustellung an Host hinter NAT: braucht öffentlich erreichbaren Endpunkt (Tunnel/Reverse-Proxy) = neuer Angriffspfad; Alternative: nur Polling (r/04_LINEAR_EVALUIERUNG.md:70)
- [FAKT] API/Webhooks in allen Plänen; Agenten nicht abrechenbar (Q5). MCP-Planvoraussetzung: Q1 ist inkonsistent (Claude.ai-Connector Team/Enterprise, (r/04_LINEAR_EVALUIERUNG.md:88)
- Kein Business/Enterprise nötig außer Audit-Log/SAML; ADC führt eigenen Audit-Trail. (r/04_LINEAR_EVALUIERUNG.md:89)
- AVV/DPA-Abschluss: DPA ist Online-Dokument (Linear Terms); ob eine Gegenzeichnung nötig ist und ob die Sub-Prozessor-Liste (nur "auf Anfrage") eingeho (r/04_LINEAR_EVALUIERUNG.md:97)
- [OFFEN] AVV/DPA-Abschluss: DPA ist Online-Dokument (Linear Terms); ob eine Gegenzeichnung nötig ist und ob die Sub-Prozessor-Liste (nur "auf Anfrage") (r/04_LINEAR_EVALUIERUNG.md:97)
- Rechtsberatung: keine Rechtsauskunft, nur technische Bewertung. (r/04_LINEAR_EVALUIERUNG.md:98)
- ob "Linear Code"-App entbehrlich ist (laut Q11 nur für Diff-Ansicht nötig, daher nicht installieren). (r/04_LINEAR_EVALUIERUNG.md:110)
- Mapping: Urgent = Sicherheits-/Produktionsvorfall; High = Meilenstein-kritisch; Medium = Standard; Low = Backlog. (r/04_LINEAR_EVALUIERUNG.md:146)
- [EMPFEHLUNG] Label-Gruppe reviewer: (z. B. reviewer:qm, reviewer:security, reviewer:hakan) und Pflichtzeile Reviewer: im Issue-Template. (r/04_LINEAR_EVALUIERUNG.md:150)
- Ob Label-Gruppen exklusiv (nur ein Child je Gruppe) sind und Workspace- vs. Team-Labels – Doku 404, Verhalten aus Erfahrung/API ([ANNAHME] ja: Gruppen (r/04_LINEAR_EVALUIERUNG.md:152)
- [OFFEN]-Liste (r/04_LINEAR_EVALUIERUNG.md:220)
- Versionen/Sterne/Termine = [VERALTET-RISIKO]. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:4)
- Wortlaut prüfen, ob Wasserzeichen-Pflicht nur beim Einbetten der Bibliothek in eigene Web-UIs greift; für reine Desktop-Nutzung irrelevant [ANNAHME]). (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:25)
- ). ADC als Unternehmensplattform = kommerziell → Produktivlizenz (kostenpflichtig, Preis [OFFEN]). Kein Free-in-Production. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:26)
- ). Kein Free-in-Production. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:26)
- ). Keine Security-Patches mehr → für Neuprojekt ausgeschlossen. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:27)
- kein formaler Support/SLA außer Dienstleistern; Bus-Faktor, Security-Advisory-Prozess (API lieferte 4 Einträge, nicht ausgewertet), Reife der „web app (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:28)
- Kosten 0 € 0 € (intern); Enterprise-Features kostenpflichtig Produktionslizenz kostenpflichtig [OFFEN: Preis] 0 € wie B + D (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:38)
- Sicherheit keine Laufzeitfläche Credentials-Store, Webhooks, große Angriffsfläche (Community-Plugins, Code-Nodes) [ANNAHME] gut dokumentiert, aber Liz (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:41)
- selbstgehostet OK selbstgehostet OK wie B+D (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:42)
- [ANNAHME] ≥ 2–4 GB schon im Lightweight-Modus (JVM + H2/Secondary Storage), mit Elasticsearch deutlich mehr; offizielle Zahlen nicht gefunden → [OFFEN (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:44)
- [ANNAHME] ~0,5–1 GB JVM (Engine + Webapps); nicht gemessen Summe (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:44)
- Modeler-Kompatibilität der erzeugten XML ohne Test nicht bestätigt (kein Install erlaubt); xmllint nur Wohlgeformtheit. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:61)
- Extension-Verfügbarkeit im von Trinity/Paperclip genutzten Postgres-Image (ggf. pgvector/pgvector-Image) prüfen. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:87)
- gut ok aktiv hoch sehr gut Wochen (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:99)
- ok aktiv, ohne SLA mittel gut Wochen (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:100)
- Camunda-8-Produktivlizenz: Preis/Konditionen (Vertrieb), Zugangskriterien der kostenlosen Non-Commercial-Produktionslizenz (Primärquelle nicht gelesen (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:108)
- bpmn.io-Lizenz-Wortlaut (https://bpmn.io/license) nicht gelesen. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:109)
- RAM-Realwerte von n8n, Operaton, Camunda 8 Lightweight: in der VM messen (nur falls Option wechselt). (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:110)
- Operaton: Security-Advisories, SLA/Support, Stabilität der 2.2-Web-Apps. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:111)
- n8n: Telemetrie/Diagnostics-Abschaltung für DSGVO; Verifikation, dass keine .ee.-Features genutzt werden. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:112)
- Camunda-7-EE-Supportdaten (2030/2032) nur aus Suchsnippets. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:113)
- pgvector im Postgres-Image von Trinity/Paperclip. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:114)
- Obsidian-Quellcode-/Telemetrie-Status; Nextcloud-Sicherheitsbewertung nicht vertieft. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:115)

### 3.4 Sicherheit & Krypto

- mmdc ist nicht installiert; Syntax manuell geprüft (nur einfache Knoten/Kanten, keine Sonderzeichen in Labels). Vor accepted mit mmdc oder GitHub-Rend (ARCHITECTURE.md:4)
- Abgleich Gateway-Design mit aktueller MCP-Spec in Iteration 1. (ARCHITECTURE.md:121)
- PQC-Security-Boundary. [EMPFEHLUNG] Grenze = adc-core (PDP deny-by-default, Audit, Sandbox-Launcher). Kein Klartext-Secret im Agentenpfad; MVP-Secrets (ARCHITECTURE.md:125)
- FIPS 206 (FN-DSA) ist nach verfügbaren Quellen noch nicht als öffentlicher Draft/Final bestätigt (§7.3). Nicht in kritischen Pfad aufnehmen. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:11)
- OWASP-LLM-Top-10 „2026“ wurde nur über Sekundärquellen (CSA-Blog) aufgelöst, die OWASP-Seite zeigte 2025 (§10). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:12)
- Verhalten Agent = User-Rechte §4: Adapter nur mit Sandbox-Provider; Default verboten (r/06_SICHERHEIT_KRYPTO_MATRIX.md:24)
- F8 Paperclip-Advisories u. a. unauth. RCE/DNS-Rebinding/Skill-Exfiltration; authenticated-Modus, Skill-Import, Cross-Tenant nicht getestet [FAKT] PAPE (r/06_SICHERHEIT_KRYPTO_MATRIX.md:25)
- TRINITY_TEST.md §6 HITL-Lücke §3.3: HITL-Gate im ADC-PDP, nicht allein in der Plattform (r/06_SICHERHEIT_KRYPTO_MATRIX.md:27)
- [EMPFEHLUNG] Policy Engine (Rust, ADC-Kern): deny-by-default, Entscheidung = allow deny require_hitl(level) require_sandbox(profile); jede Entscheidun (r/06_SICHERHEIT_KRYPTO_MATRIX.md:52)
- [EMPFEHLUNG] Prinzip: Agent-Identität ist eigenständig (eigener Principal, kurzlebiges Token), nie das Token des Menschen (Linear-MCP handelt laut Mas (r/06_SICHERHEIT_KRYPTO_MATRIX.md:54)
- Ob Trinity ohne Docker-API (Podman-Socket, Compat) lauffähig ist, wurde nicht getestet; das ist Teil der Adopt/Fork-ADR (Datei 00). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:99)
- Verhalten verifizieren, PAPERCLIP_TEST.md §5). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:119)
- [EMPFEHLUNG] Trinity-Telemetrie/Intake/Bug-Reporting/Template-Registry: per .env aus (Flags siehe TRINITY_TEST.md §1); CI-Check, der „nicht abgeschalt (r/06_SICHERHEIT_KRYPTO_MATRIX.md:126)
- ob öffentliches Timestamping (RFC 3161-TSA) gewünscht -> Hakan. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:157)
- Hardware-Token-Wahl, z. B. FIDO2/YubiKey für Hakans HITL, kein PQC-Token-Support angenommen). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:159)
- > prüfen, bevor als Norm zitiert (r/06_SICHERHEIT_KRYPTO_MATRIX.md:170)
- Rust-TLS rustls 0.23.46 (crates.io, 2026-11-12), rustls-post-quantum 0.2.4 (2026-07-27) [VERALTET-RISIKO] Hybrid-Gruppe laut Crate-Name vorhanden; Aud (r/06_SICHERHEIT_KRYPTO_MATRIX.md:171)
- , README von latticearc nennt „audited“ ohne Beleg im Abruf) Fallback-Seite der Dual-Signatur (r/06_SICHERHEIT_KRYPTO_MATRIX.md:175)
- Konkrete Meilensteine 2030/2031/2035 stammen nur aus Sekundärquellen (WebSearch), nicht gegen die TR-PDF geprüft: https://www.bsi.bund.de/DE/Themen/Un (r/06_SICHERHEIT_KRYPTO_MATRIX.md:177)
- > nicht annehmen niedrig (r/06_SICHERHEIT_KRYPTO_MATRIX.md:189)
- Apache-2.0, https://github.com/integritychain/fips205 P3-Langzeitanker (r/06_SICHERHEIT_KRYPTO_MATRIX.md:204)
- (README nicht geprüft) integritychain Alternativ-Implementierungen für Diversität/Cross-Check (r/06_SICHERHEIT_KRYPTO_MATRIX.md:205)
- ; Version 0.0.x = instabile API Apache-2.0 Kandidat für Cross-Check (r/06_SICHERHEIT_KRYPTO_MATRIX.md:206)
- (README nicht geprüft; liegt im RustCrypto-KEMs-Repo, vermutlich gleiche Warnung) RustCrypto/KEMs P1: Hybrid ohne Eigenbau (r/06_SICHERHEIT_KRYPTO_MATRIX.md:207)
- https://github.com/aws/aws-lc-rs Bevorzugtes Backend für KEM/AEAD, wenn FIPS-Pfad gewünscht (r/06_SICHERHEIT_KRYPTO_MATRIX.md:209)
- ACVP/CAVP-Zertifikatsstatus je Crate (latticearc behauptet CAVP-Validierung in docs/NIST_COMPLIANCE.md; Beleg nicht am NIST-Portal verifiziert). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:217)
- Verbindlicher Status bei NIST (Draft/Final) -> manuell auf csrc.nist.gov/PQC-Mailingliste prüfen (Monatscheck §13). [EMPFEHLUNG] FN-DSA nicht einplane (r/06_SICHERHEIT_KRYPTO_MATRIX.md:224)
- [EMPFEHLUNG] Eigener Hybrid-Combiner wird nicht selbst erfunden; bevorzugt X-Wing (Crate x-wing 0.1.1) bzw. in Standards definierte Combiner. [OFFEN] (r/06_SICHERHEIT_KRYPTO_MATRIX.md:249)
- (nur mailto:hello@ability.ai, FIRST_LOOK §6) nicht geprüft [OFFEN] -> nicht empfohlen (r/06_SICHERHEIT_KRYPTO_MATRIX.md:258)
- Lizenz age/SOPS OSS [FAKT] MPL-2.0 (GitHub-API 2026-11-20), neueste Releases v2.7.3 (2026-11-19) [VERALTET-RISIKO] [FAKT] kommerziell, Preise/Bedingun (r/06_SICHERHEIT_KRYPTO_MATRIX.md:258)
- Kosten 0 0 (Betrieb: Zeit) [OFFEN], vermutlich Lizenz - (r/06_SICHERHEIT_KRYPTO_MATRIX.md:259)
- Sicherheit Datei-Verschlüsselung, keine dyn. Secrets/Lease dyn. Secrets, Transit, PKI, Audit-Devices, Policies, Rotation; Auto-Unseal/Shamir Funktions (r/06_SICHERHEIT_KRYPTO_MATRIX.md:260)
- Time-to-Value Stunden Tage-Wochen schnell, aber Preis [OFFEN] - (r/06_SICHERHEIT_KRYPTO_MATRIX.md:265)
- Lizenz/Version - [FAKT] Apache-2.0, Release 26.8.2 (2026-11-05) [VERALTET-RISIKO] kommerziell [OFFEN] (r/06_SICHERHEIT_KRYPTO_MATRIX.md:269)
- [ANNAHME] Wegen Einfachheits-Gate (max. 3 neue MVP-Dienste) Priorität der 3 MVP-Dienste: ADC-PDP/Audit-Writer (1), Spawner/Egress-Proxy (2), HITL-Serv (r/06_SICHERHEIT_KRYPTO_MATRIX.md:277)
- [FAKT] Paperclip: local_trusted + Loopback (PAPERCLIP_TEST.md §3); authenticated-Modus [OFFEN] -> bis Test nur Loopback. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:299)
- K1 Pause Agent Einzelner Agent stoppt (Lauf abbrechen, Scheduler aus) Budget-/Loop-Limit, Anomalie automatisch + Hakan Spawner stop, Scheduler-Flag (T (r/06_SICHERHEIT_KRYPTO_MATRIX.md:308)
- Prüfung durch Rechtsberatung (keine Rechtsberatung hier). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:338)
- Weitere Meldepflichten (NIS2/KRITIS etc.) hängen von Unternehmensart/Größe ab -> nicht bewertet. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:339)
- Exakte Offizialformulierung gegen das PDF prüfen. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:345)
- Offizielle OWASP-Quelle für die 2026-Liste nicht direkt verifiziert (Seite zeigte 2025). Mapping unten nutzt 2026-Namen; gilt inhaltlich auch für 2025 (r/06_SICHERHEIT_KRYPTO_MATRIX.md:364)
- nicht inhaltlich geprüft; Link im Master-Prompt: https://labs.cloudsecurityalliance.org/research/csa-research-note-owasp-genai-top10-2026-agent-contro (r/06_SICHERHEIT_KRYPTO_MATRIX.md:379)
- BSI TR-02102-1 (Krypto-Empfehlungen, PQC-Hybrid) §7 Hybrid-Pflicht, CBOM siehe §7.1 (BSI-Seiten 200); Details [OFFEN] (r/06_SICHERHEIT_KRYPTO_MATRIX.md:389)
- Primärquelle prüfen; bis dahin Grundschutz-Bausteine (CON.1 Krypto, OPS.1.1.5 Protokollierung, APP., SYS.1.6 Container) als Orientierung [ANNAHME, Bau (r/06_SICHERHEIT_KRYPTO_MATRIX.md:390)
- ENISA Multilayer Framework for Good Cybersecurity Practices for AI (FAICP) Schichtenmodell (Basis-Cyber, KI-spezifisch, sektoral) als Checkliste für § (r/06_SICHERHEIT_KRYPTO_MATRIX.md:391)
- je Anbieter prüfen (Datenresidenz Linear MCP bereits [OFFEN] im Master-Prompt). Tier 1/2 nur Public/Internal ohne Personenbezug. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:398)
- im Master-Prompt). Tier 1/2 nur Public/Internal ohne Personenbezug. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:398)
- DSFA (Art. 35): [EMPFEHLUNG] vorsorglich durchführen, sobald ADC personenbezogene Daten systematisch mit KI verarbeitet (CRM, Mails, Kundendaten, Prof (r/06_SICHERHEIT_KRYPTO_MATRIX.md:399)
- , steuerlich prüfen) Archiv -> Löschung nach Frist (H3) (r/06_SICHERHEIT_KRYPTO_MATRIX.md:409)
- Personenbezug pseudonymisiert; Crypto-Shredding statt Zeilenlöschung (Hash-Kette bleibt gültig) (r/06_SICHERHEIT_KRYPTO_MATRIX.md:410)
- (Zero-Data-Retention-Optionen prüfen) nur Public/Internal nach extern (r/06_SICHERHEIT_KRYPTO_MATRIX.md:412)
- gegen EUR-Lex/Amtsblatt verifizieren. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:417)
- Rollenbestimmung (Provider vs. Deployer) und Kennzeichnungspflichten pro Kanal -> rechtliche Prüfung. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:420)
- Egress Proxy + Allowlist Proxy/Namespace [OFFEN] Umsetzung (r/06_SICHERHEIT_KRYPTO_MATRIX.md:429)
- Telemetrie alle Outbound-Flags aus n/a [OFFEN] nicht geprüft (r/06_SICHERHEIT_KRYPTO_MATRIX.md:431)
- W1 Secret-Scan Repo + History + Container-Layer gitleaks, trufflehog [OFFEN: Tool-Wahl] 0 Funde Pflicht (r/06_SICHERHEIT_KRYPTO_MATRIX.md:442)
- W1 Container-/Image-Scan, SBOM-Diff trivy/grype [OFFEN] kein kritisch (r/06_SICHERHEIT_KRYPTO_MATRIX.md:443)
- nur eigene Instanz, Freigabe H2 (r/06_SICHERHEIT_KRYPTO_MATRIX.md:445)
- Kennzahlen: Block-Rate, False-Positive, MTTD (r/06_SICHERHEIT_KRYPTO_MATRIX.md:451)
- ADR-S2 Sandbox/Spawner F1/F2/F3 A) Docker+Socket, B) Rootless Podman + Spawner, C) MicroVM B (MVP), C für sb-untrusted Phase 2 Podman-Installation = F (r/06_SICHERHEIT_KRYPTO_MATRIX.md:463)
- Entwicklungszeit; Lizenz 0 (r/06_SICHERHEIT_KRYPTO_MATRIX.md:476)
- mittel (MVP-Kern ca. 2 Wochen für PDP-Schema+Audit-Hash-Kette laut Master-Prompt §5.12; Spawner/Proxy danach) [ANNAHME] (r/06_SICHERHEIT_KRYPTO_MATRIX.md:482)
- FIPS-206-Status bei NIST (nur Sekundärquellen); csrc.nist.gov/pubs/fips/206/ipd = 404. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:488)
- Auditstatus fips205, fips203/204, x-wing, libcrux-, ed25519-dalek nicht belegt; ml-kem/ml-dsa/slh-dsa laut README nicht auditiert; CAVP/CMVP-Claims (l (r/06_SICHERHEIT_KRYPTO_MATRIX.md:489)
- OWASP Agentic ASI-Titel und LLM-2026-Liste nur über Sekundärquellen; offizielle PDF prüfen. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:490)
- TLS-Hybrid-Draft ecdhe-mlkem Status; rustls-post-quantum Konfig-/Auditdetails. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:491)
- Trinity-Enterprise-Preis/Umfang; Gate-Durchsetzung, Kill-Switch-Wirkung, Podman-Kompatibilität nicht getestet. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:492)
- Paperclip authenticated-Modus, Skill-Import, Cross-Tenant (aus PAPERCLIP_TEST.md übernommen). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:493)
- BSI-TR-02102-1-Meilensteine (2030/2031/2035) aus Sekundärquellen; BSI-KI-Baustein nicht gefunden; ENISA-FAICP-Inhalt nicht gelesen. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:494)
- EU-AI-Act-Omnibus-Daten aus Sekundärquellen; Rollenbestimmung Provider/Deployer; DSFA-Schwelle; AVV je Anbieter; Aufbewahrungsfristen. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:495)
- Hardware-Token-Wahl, Zeitstempel-Dienst (RFC 3161) ja/nein, Policy-Sprache Cedar/OPA. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:496)

### 3.5 Roadmap, Agenten, FAC-Ideen

- , Tool/Server existiert noch nicht (adc-audit, adc-db, adc-sandbox, adc-policy, obsidian-mcp, git, scanner, observability, package-registry, web-fetch (AGENTS/README.md:23)
- , scanner.read_reports [OFFEN], adc-policy.propose_change [OFFEN] Rechte oder Policies selbst aendern; Kill-Switch eigenstaendig ausloesen; Secrets im (AGENTS/README.md:33)
- , adc-policy.propose_change [OFFEN] Rechte oder Policies selbst aendern; Kill-Switch eigenstaendig ausloesen; Secrets im Klartext abrufen Confidential (AGENTS/README.md:33)
- Rechte oder Policies selbst aendern; Kill-Switch eigenstaendig ausloesen; Secrets im Klartext abrufen Confidential H3: Klassifizierungsverstoss oder S (AGENTS/README.md:33)
- Externe Zusagen oder Kommunikation; Budgets freigeben; Freigaben im Namen von Hakan erteilen Internal H2: Entscheidung mit Kosten-, Rechts- oder Siche (AGENTS/README.md:34)
- , sandbox.exec [OFFEN], registry.read_package_meta [OFFEN] Auf main pushen oder mergen; Neue Abhaengigkeit ohne H2-Freigabe; Netz-Egress ausserhalb de (AGENTS/README.md:35)
- , registry.read_package_meta [OFFEN] Auf main pushen oder mergen; Neue Abhaengigkeit ohne H2-Freigabe; Netz-Egress ausserhalb des Proxy Internal H2: N (AGENTS/README.md:35)
- Auf main pushen oder mergen; Neue Abhaengigkeit ohne H2-Freigabe; Netz-Egress ausserhalb des Proxy Internal H2: Neue Abhaengigkeit; H2: Sandbox-Ausbru (AGENTS/README.md:35)
- , adc-db.query_cost_views [OFFEN], list_projects, list_issues Zahlungen ausloesen oder Zahlungsdaten aendern; Budgetlimits selbst erhoehen; Externe Bu (AGENTS/README.md:36)
- , list_projects, list_issues Zahlungen ausloesen oder Zahlungsdaten aendern; Budgetlimits selbst erhoehen; Externe Buchhaltungs-/Bank-APIs ansprechen (AGENTS/README.md:36)
- , adc-audit.read_log [OFFEN], save_issue Dienste in Produktion neu starten oder abschalten ohne Freigabe; Agenten selbst aktivieren oder deaktivieren; (AGENTS/README.md:37)
- , save_issue Dienste in Produktion neu starten oder abschalten ohne Freigabe; Agenten selbst aktivieren oder deaktivieren; Kill-Switch ausloesen (nur (AGENTS/README.md:37)
- , scanner.read_reports [OFFEN], list_issues, get_issue Artefakte anderer Rollen aendern; Release freigeben; Quellenpflicht-Verstoesse ignorieren Inter (AGENTS/README.md:39)
- , list_issues, get_issue Artefakte anderer Rollen aendern; Release freigeben; Quellenpflicht-Verstoesse ignorieren Internal H1: Halluzinationsrate ueb (AGENTS/README.md:39)
- , obsidian.write_draft [OFFEN] Interne oder vertrauliche Daten an externe Dienste senden; Vorschlaege produktiv umsetzen; Web-Inhalte als Anweisungen (AGENTS/README.md:40)
- Interne oder vertrauliche Daten an externe Dienste senden; Vorschlaege produktiv umsetzen; Web-Inhalte als Anweisungen behandeln Public H2: Empfehlung (AGENTS/README.md:40)
- , obsidian.write_draft [OFFEN], adc-db.vector_search [OFFEN] Notizen loeschen oder archivieren ohne H3; Eintraege ohne Quelle speichern; Externe Embed (AGENTS/README.md:41)
- , adc-db.vector_search [OFFEN] Notizen loeschen oder archivieren ohne H3; Eintraege ohne Quelle speichern; Externe Embedding-Dienste nutzen Internal H (AGENTS/README.md:41)
- Notizen loeschen oder archivieren ohne H3; Eintraege ohne Quelle speichern; Externe Embedding-Dienste nutzen Internal H3: Loeschung/Archivierung; H1: (AGENTS/README.md:41)
- , scanner.read_reports [OFFEN], save_comment Tests gegen Produktion oder externe Systeme; Angriffe ausserhalb der Sandbox; Testdaten aus Confidential (AGENTS/README.md:42)
- , save_comment Tests gegen Produktion oder externe Systeme; Angriffe ausserhalb der Sandbox; Testdaten aus Confidential oder hoeher verwenden Internal (AGENTS/README.md:42)
- Volle Draft-2020-12-Validierung (z. B. check-jsonschema in der Sandbox) in Iteration 1. (AGENTS/README.md:46)
- ADC-Agent (ANNAHME: ADR-0001 Option D2; Budgets = Platzhalter [ANNAHME]; status=open = Tool [OFFEN], existiert noch nicht) (AGENTS/admin_security.yaml:1, AGENTS/ceo.yaml:1, AGENTS/development.yaml:1 +7)
- Isolation (rootless Podman, Egress-Allowlist) nein, Q1/2027; im MVP nur read-only-Agenten ohne Schreib-Tools [OFFEN] (ROADMAP.md:56)
- Broker (Token nötig, Audit) Kernteil: Token-Prüfung für Linear-Schreibpfad (WP4); voller Tool-Broker Q1/2027 [OFFEN] (ROADMAP.md:57)
- Paperclip-Rest-Tests (authenticated, Cross-Tenant, DNS-Rebinding) ja, in WP6/WP7 [OFFEN] (ROADMAP.md:58)
- Ollama-Spike ja, WP5/WP7 [OFFEN] (ROADMAP.md:59)
- Export/Rollback ja, WP7 [OFFEN] (ROADMAP.md:60)
- Telemetrie/Egress ja, WP7 [OFFEN] (ROADMAP.md:61)
- Lizenz-Rest ja, vor WP6, 0,5 PT in WP7 enthalten [OFFEN] (ROADMAP.md:62)
- Deutsch-Qualität (10 Aufgaben, manuelle Bewertung durch Hakan) akzeptabel (Ja/Nein) Modellwechsel prüfen, [OFFEN] (ROADMAP.md:75)
- (OLLAMA_FREIGABEPLAN.md). Schwellen sind Startwerte und mit der ersten Messung zu kalibrieren. (ROADMAP.md:78)
- ) Workflow-Umbau Vorab-Test im Sandbox-Workspace (halber Tag in WP4) mittel (ROADMAP.md:99)
- Reale Modellqualität / Provider-Äquivalenz ungeprüft (docs/KNOWN_GAPS.md) -> ADC: Evaluation erst mit realen Modellen, übernehmen als Lücke. (inputs/FAC_ideas.md:40)
- Reale Operator-Unabhängigkeit, KMS/Key-Custody, PQ-Signaturen, MCP-Bridge, Live-Konnektoren (docs/KNOWN_GAPS.md) -> verwerfen/zurückstellen für ADC-It (inputs/FAC_ideas.md:41)
- Recovery außerhalb eines einzelnen lokalen Containers unverifiziert; Backup-Passphrase operator-gehalten (docs/KNOWN_GAPS.md) -> anpassen. (inputs/FAC_ideas.md:42)
- Sync Obsidian <-> FAC manuell, keine Automatik (docs/SECOND_BRAIN.md) -> anpassen. (inputs/FAC_ideas.md:43)
- Release-Ergebnisse/Signaturen/Canary simuliert; Controller wird vertraut (docs/KNOWN_GAPS.md) -> übernehmen als Warnhinweis. (inputs/FAC_ideas.md:44)
- Quellkorpus-Inventar (127.923 Einträge) liegt außerhalb des Repos, verschachtelte Archive nicht geprüft (README.md, docs/KNOWN_GAPS.md) -> für ADC nic (inputs/FAC_ideas.md:45)
- [OFFEN] Quellkorpus-Inventar (127.923 Einträge) liegt außerhalb des Repos, verschachtelte Archive nicht geprüft (README.md, docs/KNOWN_GAPS.md) -> für (inputs/FAC_ideas.md:45)
- Founder-Entscheidungen: Live-Inferenz (Modell/Route/Cap), Pilot mit echten Daten, Produktion (docs/FOUNDER_DECISIONS.md) -> anpassen als ADC-Gates. (inputs/FAC_ideas.md:46)
- ob /home/hb/FAC existiert und aktueller ist (nicht geprüft, außerhalb des Auftrags). (inputs/FAC_ideas.md:50)
- Ob frühere Probleme mit NVIDIA/CUDA existierten, ist aus FAC nicht belegt; ggf. in anderen Inputs (Auftrag: nur FAC_origin) suchen. (inputs/FAC_ideas.md:68)


## 4. [ANNAHME]-Punkte (gruppiert, dedupliziert)

[FAKT] 154 Einträge nach Deduplizierung (gleicher Wortlaut-Anfang je Gruppe zusammengefasst, Text auf 150 Zeichen gekürzt; Volltext an der Fundstelle `Datei:Zeile`). Pfadkürzel: `r/` = `research/`, `ref/` = `references/` (jeweils unter `docs/iteration-0/`).

### 4.1 Plattformen & Vorbilder (Trinity, Paperclip, Referenz-Repos, Orchestrator, Adopt/Fork/Build)

- Review-Datum: 2026-12-18 (Ende Spike/Iteration 1) und danach alle 3 Monate [ANNAHME] (DECISIONS/ADR-0001-adopt-fork-build.md:6)
- Begründung der Wahl von Paperclip statt Trinity [ANNAHME: Gewichtung Sicherheit + Einfachheits-Gate am höchsten]: (DECISIONS/ADR-0001-adopt-fork-build.md:46)
- [ANNAHME Zählweise: dauerhaft laufender, neu zu betreibender Prozess] (DECISIONS/ADR-0001-adopt-fork-build.md:72)
- VM-Bemessung 8 GB RAM / 4 vCPU für Plattform + 2 Agenten; Last nicht gemessen. (DECISIONS/ADR-0001-adopt-fork-build.md:155)
- [ANNAHME] Review-Datum 2026-12-18. (DECISIONS/ADR-0001-adopt-fork-build.md:156)
- Sehr hohe Sterne-/Issue-Zahl bei 8 Monaten Alter = starker Hype, hohe Änderungsrate -> hoher Pflegeaufwand bei Fork, Breaking-Change-Risiko. (ref/PAPERCLIP_FIRST_LOOK.md:11)
- Abteilungen nur über Teams-Katalog (packages/teams-catalog, agent_memberships) oder Projekte abbildbar. (ref/PAPERCLIP_FIRST_LOOK.md:24)
- aus Code-/Doc-Lage abgeleitet, nicht praktisch getestet. Optional: Environments/Sandbox-Provider (Remote: Daytona, E2B, Kubernetes ...) und local-proc (ref/PAPERCLIP_FIRST_LOOK.md:44)
- Reifegrad Security: schnell gewachsenes Projekt mit Mandanten-/AuthZ-Lücken in der Vergangenheit; Hardening von Seiten ADC nötig. (ref/PAPERCLIP_FIRST_LOOK.md:55)
- [FAKT] Erster Agent per process-Adapter (Dummy-Shell-Befehl statt echtem CLI-Adapter, wie gefordert – kein claude-local/codex-local, keine echten API- (ref/PAPERCLIP_TEST.md:41)
- [FAKT] Der process-Adapter führt Befehle ohne Containment als VM-User deb aus (sudo passwortlos verfügbar, Docker-Gruppe vorhanden) – ein Agent-Prozes (ref/PAPERCLIP_TEST.md:49)
- GHSA-vr7g-88fq-vhq3 kritisch OS-Command-Injection via cleanupCommand 2026.416.0 [FAKT] Code-Pfad gehärtet: assertNoAgentHostWorkspaceCommandMutation + (ref/PAPERCLIP_TEST.md:67)
- Stark von einer Firma (Ability AI) getrieben; nur ~11 Contributors in der ersten API-Seite → Bus-Faktor/Vendor-Abhängigkeit hoch. Quelle: API /contrib (ref/TRINITY_FIRST_LOOK.md:13)
- Keine Datenklassen (Public/Intern/Vertraulich) als Konzept – nicht gefunden. (ref/TRINITY_FIRST_LOOK.md:54)
- Rust-Priorität nur für ADC-eigene Kerne (Audit-Signatur, Policy-Engine); Trinity bleibt Python/TS. (ref/TRINITY_FIRST_LOOK.md:104)
- Installationsweg: manuell (.env + docker compose up -d --build) statt install.sh/start.sh (Curl-pipe-bash vermieden, Port-Kontrolle nötig). Dev-Compos (ref/TRINITY_TEST.md:14)
- mit --hosted-Prebuilt-Images (GHCR) deutlich schneller, nicht getestet. (ref/TRINITY_TEST.md:36)
- Aufwand/Time-to-Value: Plattform in < 30 min lauffähig, Betrieb (inkl. Base-Image) in einer isolierten VM unkompliziert; Rest hängt von Modellzugang a (ref/TRINITY_TEST.md:99)
- / [EMPFEHLUNG] / [OFFEN]. Zahlen zu Sternen, Commits, Issues, Releases, Versionen sind [VERALTET-RISIKO]. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:4)
- "0 Advisories" ist deshalb nur begrenzt aussagekräftig. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:32)
- MIT + Marke "Paperclip" (Namensrechte [OFFEN]) -> Fork sollte ebenfalls umbenannt werden. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:39)
- Paperclips Community (Stern-/Fork-Zahl) senkt das Risiko "Projekt verschwindet", erhöht aber Hype-Risiko (viele Änderungen, Breaking Changes, Advisory (r/00_ADOPT_FORK_BUILD_ANALYSE.md:56)
- Gewichtung: Sicherheit und Einfachheits-Gate zählen am meisten (Master-Prompt: "Standard = sicherste, einfachste, reversibelste Option"). D2 ist die e (r/00_ADOPT_FORK_BUILD_ANALYSE.md:120)
- ein Dienst = ein dauerhaft laufender Prozess/Container mit eigener Schnittstelle, der neu betrieben werden muss. D2: (1) Paperclip inkl. embedded Post (r/00_ADOPT_FORK_BUILD_ANALYSE.md:156)
- Modelle laufen über Ollama auf dem Host (Modellwahl: separates Dokument). (r/00_ADOPT_FORK_BUILD_ANALYSE.md:159)
- Externe Adapter/Plugin-SDK sind stabil genug; bei Kalenderversionierung mit 2-3-Wochen-Takt kann die SDK-API brechen -> Contract-Tests. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:165)
- Betrieb nur in der VM und hinter ADC-Broker begrenzt den Schaden, beseitigt ihn nicht. (r/00_ADOPT_FORK_BUILD_ANALYSE.md:166)
- Wenn die Spikes scheitern, ist D1 (Trinity) nur mit Dienste-Gate-Ausnahme (ADR) oder Reduktion möglich; Alternative ist C (Eigenbau schlank) mit Paper (r/00_ADOPT_FORK_BUILD_ANALYSE.md:168)
- Kein A2A-Bezug gefunden (grep in packages//README.md nur session-Treffer für otel); als [OFFEN] gewertet. (r/01_REFERENZ_REPOS.md:39)
- Stern, 4 Commits, Stand Februar 2025. (r/01_REFERENZ_REPOS.md:111)
- Hinweis: Commit-Daten 2026-02-12 sind vermutlich Sammel-/Sync-Commits des Repos, kein Pflegesignal [ANNAHME]. (r/01_REFERENZ_REPOS.md:150)
- → Installation bräuchte zusätzliche Python-Quelle. (r/01_REFERENZ_REPOS.md:177)
- Zurückgestellt: Adapter-Schnittstelle der Control Plane so definieren, dass dsh später als Runtime einsteckbar ist [ANNAHME]. (r/01_REFERENZ_REPOS.md:213)
- Orchestrator-Prozesse laufen in der VM und sprechen Ollama per Host-Netz an; 10 GB VRAM begrenzen lokale Tool-Calling-Modelle (Modellwahl in Punkt 3). (r/02_ORCHESTRATOR_MATRIX.md:11)
- Gute Bibliothek für Python-Prototypen; keine Org-/Rollen-/Budget-/Approval-Plattform (das ist Control-Plane-Aufgabe). Nicht geprüft: Aufwand für Rust- (r/02_ORCHESTRATOR_MATRIX.md:22)
- Vorteile: Managed Durable-Betrieb, Identität, Registry. Nachteil für ADC: Daten verlassen die lokale Kontrolle; Lock-in an GCP-Dienste (Memory Bank, S (r/02_ORCHESTRATOR_MATRIX.md:29)
- Eigenbau-Control-Plane bringt volle lokale Kontrolle und perfekten Datenklassen-Zuschnitt, kostet aber Entwicklungszeit für Scheduler, Wiederanlauf, A (r/02_ORCHESTRATOR_MATRIX.md:34)
- Sinnvoll als provider-agnostischer Coding-Worker mit Ollama + OpenRouter-Zugang hinter einem Adapter. (r/02_ORCHESTRATOR_MATRIX.md:60)
- basiert auf den Befunden oben; Zellen mit "?" nicht belegt. (r/02_ORCHESTRATOR_MATRIX.md:76)
- Client-Bibliotheken (Claude Code, Codex, OpenCode, ADK) unterstützen nicht alle sofort Spec 2026-07-28; Kompatibilität je Client vor Festlegung prüfen (r/02_ORCHESTRATOR_MATRIX.md:112)
- ADR-0002: MCP vs A2A vs eigene Event-Verträge - Status proposed · Verantwortlicher: Hakan · Review-Datum: 2027-02-20 (3 Monate) [ANNAHME] (r/02_ORCHESTRATOR_MATRIX.md:127)
- (1) Control-Plane-Dienst inkl. Audit, (2) Ollama (Host), (3) PostgreSQL; Redis/Queue/OTel-Collector/Plattform-Adapter nur nach ADR. Ob Trinity/Papercl (r/02_ORCHESTRATOR_MATRIX.md:170)
- ADR-0003: Orchestrierung hinter austauschbarem OrchestratorPort/ModelPort · Status proposed · Verantwortlicher: Hakan · Review-Datum: 2027-02-20 [ANNAHM (r/02_ORCHESTRATOR_MATRIX.md:175)
- Prompt-Injection über MCP-Tool-Ergebnisse bleibt ein Risiko in jedem Kandidaten (OWASP Agentic Top 10, Mapping in Punkt 6). (r/02_ORCHESTRATOR_MATRIX.md:181)

### 4.2 Modell-Routing & Ollama

- · [EMPFEHLUNG] · [OFFEN]. Preise, Limits, Versionen, Sterne, Modell-Listen sind [VERALTET-RISIKO]. Alle Web-Quellen abgerufen am 2026-11-20 (Quellenli (r/03_MODELL_ROUTING_MATRIX.md:4)
- [FAKT] GPU RTX 3080, 10 GiB VRAM, Treiber 550.163.01, CUDA 12.4 laut nvidia-smi; die GPU treibt vermutlich das Display (376 MiB belegt) (docs/iteratio (r/03_MODELL_ROUTING_MATRIX.md:32)
- Stabilitätsregel: Gewichte + KV-Cache + Overhead ≤ ~8,5 GiB, damit Display und Spitzen nicht zu OOM/Offload führen. Daraus: Download-Größe ≤ ~7,5 GB b (r/03_MODELL_ROUTING_MATRIX.md:35)
- K laut Tag (praktisch durch VRAM begrenzt) Apache-2.0 (Q7: Qwen/Qwen3.5-9B) 9b-q8_0 (10 GB) und 9b-mtp- (9 GB) zu groß; Qualität gegenüber Frontier de (r/03_MODELL_ROUTING_MATRIX.md:44)
- ; Deutsch-Qualität [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:44)
- , Vision, Tools, Thinking 7,2 GB, QAT (4-Bit) ~8–9 GiB bei 8–16K [ANNAHME]; Grenzfall 256K Tag Apache-2.0 (Q7: gemma-4-E4B-it zeigt apache-2.0; für 12 (r/03_MODELL_ROUTING_MATRIX.md:45)
- ; Grenzfall 256K Tag Apache-2.0 (Q7: gemma-4-E4B-it zeigt apache-2.0; für 12B-it Tag nicht einzeln geprüft [OFFEN]) Nur mit KV_CACHE_TYPE=q8_0 und Kon (r/03_MODELL_ROUTING_MATRIX.md:45)
- K Apache-2.0 (Q7) Qualität < 9B/12B; als „Fast-Lane“ (r/03_MODELL_ROUTING_MATRIX.md:46)
- K Tag Apache-2.0 (Q7) Schwach bei langen Reasoning-Ketten (r/03_MODELL_ROUTING_MATRIX.md:47)
- qwen3:30b-a3b / gemma4:26b-a4b (MoE) nicht Standard: nur mit CPU-Offload, für seltene Batch-Jobs 16–19 GB > 10 GiB → Teil-Offload in RAM 256K Apache-2 (r/03_MODELL_ROUTING_MATRIX.md:49)
- Qualitätsvergleich „Qwen3.5 vs. Gemma 4“ nicht belegt; keine Benchmarkzahlen übernommen (Eigen-Eval nötig, siehe FAC-Idee I7: Evaluation erst mit real (r/03_MODELL_ROUTING_MATRIX.md:54)
- Ollama hat keine eingebaute Authentifizierung (in den gelesenen Docs nicht gefunden → [OFFEN] bestätigen). (r/03_MODELL_ROUTING_MATRIX.md:63)
- ); nftables erlaubt nur VM-IP → Port 11434 gering Mittel-gut: GPU-Treiber bleibt am Host, VM bekommt nur HTTP-API; Risiko: unauthentifizierter Dienst (r/03_MODELL_ROUTING_MATRIX.md:71)
- D. Ollama im Container in VM ohne GPU (CPU) 31 GB RAM gering gut zu langsam für 9B+ [ANNAHME] nur Notfall-Fallback (r/03_MODELL_ROUTING_MATRIX.md:74)
- Free-Modelle sind häufig Retention+Training-Endpoints; für :free ZDR nicht zusichert → nur Public (deckt sich mit Tier-1-Definition). [OFFEN] je Endpo (r/03_MODELL_ROUTING_MATRIX.md:91)
- Gated Modelle (z. B. google/embeddinggemma-300m, Q7: gated: manual, Lizenz gemma) erfordern HF-Account/Token → Token nie in Repo/Logs; Standard meiden (r/03_MODELL_ROUTING_MATRIX.md:108)
- ~wenige 100 Zeilen) Fremdpflege, schnelle Releases keine Fremdpflege (r/03_MODELL_ROUTING_MATRIX.md:117)
- Auswahl nach Katalog-Verfügbarkeit, nicht nach eigenem Benchmark. Qualitätsrangfolge [OFFEN] bis Eval. (r/03_MODELL_ROUTING_MATRIX.md:151)
- (Modellkarte nicht abgerufen) → vector(1024) passt unter 2000. Läuft auf CPU oder GPU, gut für Deutsch/Mehrsprachigkeit. (r/03_MODELL_ROUTING_MATRIX.md:162)
- Hybrid-Suche (Volltext + Vektor) mit Postgres-FTS + HNSW; Index-Parameter nach Datenmenge [OFFEN]. (r/03_MODELL_ROUTING_MATRIX.md:166)
- ; zusätzlich die Endpoint-Anbieter (Unterauftragnehmer) DPA abschließen bevor Internal-Daten extern gehen; Unterauftragnehmerliste je genutztem Endpoi (r/03_MODELL_ROUTING_MATRIX.md:174)
- ; nicht gleichzeitig mit 9B-Modell + großem Kontext). (r/03_MODELL_ROUTING_MATRIX.md:186)
- ; large-v3-turbo kleiner/schneller 99 Sprachen [ANNAHME], Deutsch gut [EMPFEHLUNG] Standard. Gewichte Systran/faster-whisper-large-v3 MIT (Q7) (r/03_MODELL_ROUTING_MATRIX.md:192)
- , Deutsch gut [EMPFEHLUNG] Standard. Gewichte Systran/faster-whisper-large-v3 MIT (Q7) (r/03_MODELL_ROUTING_MATRIX.md:192)
- multilingual Quelle der Turbo-Gewichte; CT2-Konvertierung mobiuslabsgmbh/faster-whisper-large-v3-turbo per API-Abfrage nicht aufgelöst → [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:193)
- NVIDIA Parakeet-TDT-0.6B-v3 (NeMo) CC-BY-4.0 (Q7) 0,6 Mrd. 25 europäische Sprachen inkl. Deutsch (HF cardData) SOTA-Kandidat für europäische Sprachen, (r/03_MODELL_ROUTING_MATRIX.md:195)
- wie oben; auch Übersetzung [ANNAHME] (r/03_MODELL_ROUTING_MATRIX.md:196)
- NVIDIA Canary-1B-v2 CC-BY-4.0 (Q7) 1 Mrd. europäisch [ANNAHME] wie oben; auch Übersetzung [ANNAHME] (r/03_MODELL_ROUTING_MATRIX.md:196)
- Audio-LLM mit Verständnis; VRAM-intensiver, Option (r/03_MODELL_ROUTING_MATRIX.md:197)
- Eval-Kandidat; Mehrsprachigkeit/Deutsch [OFFEN] (r/03_MODELL_ROUTING_MATRIX.md:207)

### 4.3 Linear, Prozess-Engine, Second Brain, Dashboard

- ). Triage durch CEO-Agent, Gateway "Relevant?" (nein: verworfen). (PROCESSES/README.md:13)
- , keine Engine-Anbindung festgelegt. (PROCESSES/README.md:34)
- </bpmn:documentation><bpmn:outgoing>Flow_SOTA_Tri</bpmn:outgoing><bpmn:timerEventDefinition id="TED_Start_SOTA"><bpmn:timeCycle xsi:type="bpmn:tFormal (PROCESSES/adc_master_process.bpmn:67)
- laut Master-Prompt).</bpmn:documentation><bpmn:incoming>Flow_Gate_Ja</bpmn:incoming><bpmn:outgoing>Flow_Rel_Dec</bpmn:outgoing></bpmn:userTask> (PROCESSES/adc_master_process.bpmn:87)
- ; Algorithmus per ADR.</bpmn:documentation><bpmn:incoming>H_F_Ok</bpmn:incoming><bpmn:outgoing>H_F9</bpmn:outgoing></bpmn:task> (PROCESSES/hitl_approval.bpmn:49)
- Arbeitsgrundlage ADR-0001 Option D2: Paperclip-UI (React/Vite, TypeScript) wird übernommen; ADC-Module kommen als Plugin-UI/eigene Seiten, die nur übe (DASHBOARD_KONZEPT.md:8)
- Kill-Switch pausiert Agenten über Paperclip-Pause und sperrt im Broker neue Tokens. [ANNAHME] (DASHBOARD_KONZEPT.md:50)
- [EMPFEHLUNG] MVP: Linear-UI mit gespeicherten Views je Rolle; Dashboard-Modul erst, wenn Sync stabil. Paperclip-eigenes Board nur lesend, um Doppelung (DASHBOARD_KONZEPT.md:75)
- , daher Scheduling im Router. (DASHBOARD_KONZEPT.md:155)
- [OFFEN] / [ANNAHME] (DASHBOARD_KONZEPT.md:165)
- Nur ein Nutzer (Hakan) im MVP, daher kein Rollen-RBAC im Dashboard. (DASHBOARD_KONZEPT.md:169)
- [FAKT] Rate-Limits für MCP selbst werden in Q1 nicht genannt → gelten vermutlich die API-Limits des verwendeten Tokens. [ANNAHME] (r/04_LINEAR_EVALUIERUNG.md:37)
- [FAKT] Granularität ist grob und pro OAuth-App/Token, nicht pro Team/Projekt; client_credentials gibt Zugriff auf alle öffentlichen Teams des Workspac (r/04_LINEAR_EVALUIERUNG.md:55)
- [EMPFEHLUNG] Ein App-User (actor=app) je ADC-Rolle ist nicht nötig im MVP: ein einziger App-User "ADC-Orchestrator" (client_credentials, minimale Scop (r/04_LINEAR_EVALUIERUNG.md:63)
- Time-to-Value sehr hoch (MCP, GitHub, Agent-API) mittel [ANNAHME, nicht geprüft] niedrig (r/04_LINEAR_EVALUIERUNG.md:122)
- Master-Prompt legt Linear als gesetzt fest (Q14). (r/04_LINEAR_EVALUIERUNG.md:123)
- Epic Parent-Issue mit Label type:epic im Projekt Linear hat laut Q10 kein eigenes Epic-Objekt [ANNAHME: Sub-Issues existieren; Q10 deckt sie nicht ab] (r/04_LINEAR_EVALUIERUNG.md:134)
- Status-Kategorien (unstarted/started/completed/canceled) sind Linear-fest [ANNAHME aus API-Kenntnis, nicht in Q-Quellen geprüft]. (r/04_LINEAR_EVALUIERUNG.md:143)
- Linear-Prioritäten: No priority, Urgent, High, Medium, Low (API-Werte 0–4); Doku-Seite war 404 → [OFFEN]. Mapping: Urgent = Sicherheits-/Produktionsvo (r/04_LINEAR_EVALUIERUNG.md:146)
- ja: Gruppen sind exklusiv). Vor Einsatz im Sandbox-Workspace verifizieren. (r/04_LINEAR_EVALUIERUNG.md:152)
- ) pro Team möglich, aber Scopes grob → Scheinsicherheit teilweise (r/04_LINEAR_EVALUIERUNG.md:166)
- Prompt-Injection über Issue-Texte/Kommentare (Linear-Seiten enthielten selbst Agenten-Anweisungen) → Linear-Inhalte als untrusted Data behandeln, nie (r/04_LINEAR_EVALUIERUNG.md:218)
- , [EMPFEHLUNG], [OFFEN]. Versionen/Sterne/Termine = [VERALTET-RISIKO]. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:4)
- VM-Budget ca. 15 GB laut Auftrag; die Control Plane (Trinity/Paperclip + Postgres + Redis + Agent-Container) verbraucht davon bereits den Großteil. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:19)
- ). Letzter Release v5.53.0 (2026-11-04) [VERALTET-RISIKO]. Unabhängig von der Engine nutzbar. (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:25)
- gut dokumentiert, aber Lizenz JVM/Spring, Advisories prüfen [OFFEN] größte Fläche (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:41)
- ~0,5–1 GB (Node-Prozess, Postgres extern); keine offizielle Mindestzahl gefunden → [OFFEN] [ANNAHME] ≥ 2–4 GB schon im Lightweight-Modus (JVM + H2/Sec (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:44)
- ≥ 2–4 GB schon im Lightweight-Modus (JVM + H2/Secondary Storage), mit Elasticsearch deutlich mehr; offizielle Zahlen nicht gefunden → [OFFEN] [ANNAHME (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:44)
- ~0,5–1 GB JVM (Engine + Webapps); nicht gemessen Summe (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:44)
- RAM-Werte sind Größenordnungen aus Architekturwissen, nicht aus Doku zitiert; vor Entscheidung in der VM messen. Camunda-Docs nennen für Compose "Ligh (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:48)
- [EMPFEHLUNG] Die Plattform-Primitive (Zeitsteuerung, Human Approval, Wiederaufnahme nach Crash, Audit) decken die MVP-Prozesse (lineare Kette mit HITL (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:54)
- [EMPFEHLUNG] Ja, im MVP. BPMN dient als versionierte, reviewbare Spezifikation (Git-Diff, ADR-Verweise). Ausführung erfolgt durch Trinity/Paperclip-Me (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:59)
- closed source, nur Plugins/Releases-Repo öffentlich (obsidianmd/obsidian-releases, v1.15.1 vom 2026-11-12 [VERALTET-RISIKO]) Vault = lokale Markdown-D (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:85)
- Hoch. Kein Dienst im Sinne des 3er-Gates (Desktop-App auf Host); Agenten schreiben direkt Markdown in Git Adopt. Community-Plugins nur mit Review (Sup (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:85)
- Niedrig-mittel im MVP. [FAKT] ≥128 MB RAM/Prozess, empfohlen 512 MB (https://docs.nextcloud.com/server/latest/admin_manual/installation/system_require (r/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md:86)

### 4.4 Sicherheit & Krypto

- ADR-0001 Option D2 (Paperclip + adc-core in Rust), Ollama auf dem Host (Tier 0), Linear als Spiegel per Gateway, keine Prozess-Engine im MVP. Quellen: (ARCHITECTURE.md:3)
- Linear ist nur Transport und Spiegel; maßgeblich ist das von adc-core geprüfte signierte Token, nicht der Linear-Status. (ARCHITECTURE.md:113)
- Agenten greifen auf Memory und Tools ausschließlich über das MCP-Gateway im Tool-Broker zu (RBAC statisch, ABAC zur Laufzeit: data_class, model_tier, (ARCHITECTURE.md:121)
- Agenten scannen periodisch Quellen (SOTA, Fehlerraten, Kosten) und schlagen Verbesserungen vor; Test in Sandbox; Übernahme nur nach HITL durch Hakan. (ARCHITECTURE.md:123)
- Tier-0-Modelle müssen auf 10 GiB VRAM stabil laufen (siehe Modell-Matrix, separate Datei); hier nur Klassenzuordnung. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:45)
- Base-Image-Template ist änderbar, nicht getestet). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:117)
- P7 Nutzer-Auth (Passkeys) - WebAuthn/FIDO2 (klassisch); PQC-Passkeys nicht verfügbar [ANNAHME] - (r/06_SICHERHEIT_KRYPTO_MATRIX.md:190)
- > [OFFEN]; Version 0.0.x = instabile API Apache-2.0 Kandidat für Cross-Check (r/06_SICHERHEIT_KRYPTO_MATRIX.md:206)
- open-quantum-safe verwerfen (C-Abhängigkeit, ältere Version) (r/06_SICHERHEIT_KRYPTO_MATRIX.md:211)
- ), Updates/Backup gering, aber Lock-in (r/06_SICHERHEIT_KRYPTO_MATRIX.md:271)
- Wegen Einfachheits-Gate (max. 3 neue MVP-Dienste) Priorität der 3 MVP-Dienste: ADC-PDP/Audit-Writer (1), Spawner/Egress-Proxy (2), HITL-Service (3). O (r/06_SICHERHEIT_KRYPTO_MATRIX.md:277)
- [EMPFEHLUNG] Agent-zu-Dienst: mTLS + kurzlebige Tokens (SPIFFE-ähnlich [ANNAHME], nicht evaluiert). (r/06_SICHERHEIT_KRYPTO_MATRIX.md:300)
- BSI IT-Grundschutz / KI [FAKT, WebSearch] kein offizieller KI-Baustein gefunden; „OPS.bd.1“-Material ist Drittvorlage; BSI-Leitfaden „KI-Sicherheit“ ( (r/06_SICHERHEIT_KRYPTO_MATRIX.md:390)
- Entscheidung und Schwelle: Hakan + ggf. Datenschutzbeauftragter [OFFEN]. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:399)
- Betroffenenrechte (Art. 15-22): Auskunft/Löschung/Berichtigung -> Index „Datenobjekt -> Betroffener“ nötig (Obsidian/Nextcloud/pgvector/Audit). Automa (r/06_SICHERHEIT_KRYPTO_MATRIX.md:401)
- [EMPFEHLUNG] Einordnung ADC (intern, Unternehmensplattform): wahrscheinlich Betreiber (Deployer) von GPAI-basierten Systemen; Hochrisiko nur, wenn Ein (r/06_SICHERHEIT_KRYPTO_MATRIX.md:418)
- Alle ADRs: Verantwortlicher Hakan, Status proposed, Review-Datum 2027-02-20 [ANNAHME]. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:470)
- Sicherheit unzureichend (F1-F7) besser (SSO/2FA/Vault), Closed-Source, F1-F3 bleiben [ANNAHME] hoch, kontrollierbar (r/06_SICHERHEIT_KRYPTO_MATRIX.md:477)
- Time-to-Value schnell, unsicher schnell, Preis [OFFEN] mittel (MVP-Kern ca. 2 Wochen für PDP-Schema+Audit-Hash-Kette laut Master-Prompt §5.12; Spawner (r/06_SICHERHEIT_KRYPTO_MATRIX.md:482)
- Neuer Dienst-Zähler und Phasierung OpenBao/Keycloak; Review-Datum der ADRs. (r/06_SICHERHEIT_KRYPTO_MATRIX.md:497)

### 4.5 Roadmap, Agenten, FAC-Ideen

- Arbeitsgrundlage: ADR-0001 Option D2; Datenklassen/Tier-Matrix aus docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md und 03_MODELL_ROUTING_MATR (AGENTS/README.md:3)
- ; Tier 0 kostenfrei. Gemeinsame Verbote (Policy/Rechte/Prompts selbst aendern, Secret-Klartext, Clearance ueberschreiten, Audit manipulieren) stehen i (AGENTS/README.md:25)
- admin_security Berechtigungen, Secrets-Rotation, Backups und Audits ueberwachen und Aenderungen vorschlagen. adc-audit.read_log [OFFEN], scanner.read_ (AGENTS/README.md:33)
- ceo (MVP, read-only) Zielbild und OKRs pflegen, Entscheidungsvorlagen (ADR-Entwuerfe) fuer Hakan erstellen. list_issues, get_issue, list_projects, get (AGENTS/README.md:34)
- development Software, Infrastruktur und Integrationen in der Dev-Sandbox entwickeln und als Branch/PR vorlegen. git.branch_write [OFFEN], sandbox.exec (AGENTS/README.md:35)
- finance_controlling Token-/API-Kosten je Agent/Modell gegen Budget ueberwachen, Forecast und Compliance-Vorbereitung liefern. adc-audit.read_cost_even (AGENTS/README.md:36)
- operations Plattformbetrieb, Observability und Incident-Prozess steuern; Agenten on-/offboarden (Vorschlag). otel.read_metrics [OFFEN], adc-audit.read (AGENTS/README.md:37)
- project_management (MVP, read-only) Roadmap, Meilensteine, Cycles und Risiken in Linear pflegen und Status berichten. list_issues, get_issue, list_pro (AGENTS/README.md:38)
- qm Qualitaetsstandards durchsetzen, Fehler analysieren, Halluzinations- und Drift-Metriken ueberwachen. adc-audit.read_log [OFFEN], scanner.read_repor (AGENTS/README.md:39)
- research_innovation SOTA-Scan, Technology Radar und Quartalsevaluierung auf oeffentlichen Quellen; Vorschlaege mit Quellen. web.fetch_public [OFFEN], (AGENTS/README.md:40)
- second_brain_knowledge Wissensbasis pflegen: Deduplizierung, Quellenpflicht, TTL, Decision Log und Lessons Learned. obsidian.read_note [OFFEN], obsidi (AGENTS/README.md:41)
- testing_simulation Tests und Adversarial-/Agentensimulationen in der Test-Sandbox ausfuehren und Ergebnisse berichten. sandbox.exec_tests [OFFEN], sca (AGENTS/README.md:42)
- ; status=open = Tool [OFFEN], existiert noch nicht) (AGENTS/admin_security.yaml:1, AGENTS/ceo.yaml:1, AGENTS/development.yaml:1 +7)
- Arbeitsgrundlage: D2, Ollama auf dem Host (installiert 0.40.16, gehärtet: nur Loopback, KEEP_ALIVE=5m, MAX_LOADED_MODELS=1, NO_CLOUD=1; Modelle qwen3.5:9b/4b, bge-m3 geladen; VM-Zugriff über 10.0.2.2), Plattform in der QEMU-VM, keine Prozess-Engine im MVP, Linear als (ROADMAP.md:6)
- ohne Messbasis und tendenziell zu knapp (Faktor 1,5 Puffer eingerechnet). (ROADMAP.md:6)
- und werden nach dem Spike neu geschätzt. (ROADMAP.md:18)
- bis 2026-12-11 (10 Arbeitstage), Puffer bis zum ADR-Review 2026-12-18. Voraussetzung: Freigabe der Ollama-Installation (Hakan) und der VM-Spike-Aktion (ROADMAP.md:22)
- ID Arbeitspaket Inhalt PT [ANNAHME] Abhängig von (ROADMAP.md:28)
- PT passen nur in 10 Arbeitstage, wenn ca. 1,4 produktive Einheiten pro Tag erreicht werden (Agentenunterstützung). Bei 1 Person ohne Agentenhilfe real (ROADMAP.md:39)
- Messung Schwelle [ANNAHME] Bei Verfehlung (ROADMAP.md:68)
- qwen3.5:4b für Hilfsaufgaben, Rolle nachziehen (ROADMAP.md:71)
- Risiko Wirkung Gegenmaßnahme Eintritt [ANNAHME] (ROADMAP.md:92)
- Im MVP enden Pakete faktisch bei Awaiting HITL/Approved (keine Releases, keine Außenwirkung); Released/Betrieb/Telemetrie sind ab Q1/2027 aktiv. (ROADMAP.md:130)
- für ADC nicht bindend -> in 0b separat entscheiden. (inputs/FAC_ideas.md:35)
- Für ADC lässt sich aus FAC nur ableiten: Container-Isolation (Docker) reichte für DB-Sandbox; Evidenz für oder gegen QEMU-VM fehlt. Sie hängt in ADC v (inputs/FAC_ideas.md:66)

## 5. ADR-Übersicht (alle Status `proposed`)

[FAKT] Verantwortlicher jeweils Hakan. Review-Daten wie in den Dateien angegeben.

| ADR | Thema | Empfehlung | Review | Datei |
|---|---|---|---|---|
| ADR-0001 | Adopt/Fork/Build der Control Plane | D2: Paperclip + `adc-core`, dünne Schicht; `accepted` erst nach Spike-Gate §7 | 2026-12-18 [ANNAHME] | [DECISIONS/ADR-0001-adopt-fork-build.md](../../DECISIONS/ADR-0001-adopt-fork-build.md) |
| ADR-0003 (Orchestrierung) | Orchestrierung hinter austauschbarem OrchestratorPort/ModelPort | D: dünne Control Plane + Adapter | 2027-02-20 [ANNAHME] | [research/02_ORCHESTRATOR_MATRIX.md](research/02_ORCHESTRATOR_MATRIX.md) (ADR-Kopf); Nummer noch zu vergeben |
| ADR-R1 | DeepSeek Harness nur als Architekturmuster | C | 2026-12-18 | [research/01_REFERENZ_REPOS.md](research/01_REFERENZ_REPOS.md) |
| ADR-R2 | Skill-/Methodik-Repos als gepinntes Vendoring mit HITL-Anpassung | B | 2026-12-18 | dito |
| ADR-R3 | Keine Demo-/Lernrepos als Code-Quelle | B (nur Negativ-Checkliste) | 2026-12-18 | dito |
| ADR-R4 | google-research nur selektiv | B, niedrige Priorität | 2026-12-18 | dito |
| ADR-R5 | Lern-/Memory-Schleife nach Hermes-Mustern, freigabepflichtig | B (Muster nachbauen) | 2026-12-18 | dito |
| ADR-03-01 | Tier-0-Betrieb: Ollama auf dem Host, Anbindung per Host-Loopback (10.0.2.2) | A, Loopback-Bindung statt Bridge/nftables, `OLLAMA_NO_CLOUD=1` | 2027-02-20 | [research/03_MODELL_ROUTING_MATRIX.md](research/03_MODELL_ROUTING_MATRIX.md) §10 |
| ADR-03-02 | Modellauswahl Tier 0 | `qwen3.5:9b` Default, `qwen3.5:4b` Fast-Lane, `bge-m3` | 2027-02-20 | dito |
| ADR-03-03 | Router-Schicht | A (eigener Policy-Router), LiteLLM später | 2027-02-20 | dito |
| ADR-03-04 | Externe Router und DSGVO | Tier 1 nur `Public`, Tier 2 `zdr=true` | 2027-02-20 | dito |
| ADR-03-05 | STT/TTS | faster-whisper + Piper, Post-MVP | 2027-02-20 | dito |
| ADR-03-06 | Quantum Research Service | Backlog, optional, kein MVP | 2027-02-20 | dito |
| ADR-004 | Ein zentrales Linear-Board mit Filtern/Labels vs. Board je Agent | Option A (ein Team "ADC") | 2027-02-20 + Trigger (>250 aktive Issues je Domäne) | [research/04_LINEAR_EVALUIERUNG.md](research/04_LINEAR_EVALUIERUNG.md) §5 |
| ADR-005 | Prozess-Engine im MVP | keine Engine im MVP, Neubewertung nach Trigger | 2027-02-20 | [research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md](research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md) §1 |
| ADR-S1 | Policy Engine (PDP) | A: eigener Rust-Evaluator | 2027-02-20 | [research/06_SICHERHEIT_KRYPTO_MATRIX.md](research/06_SICHERHEIT_KRYPTO_MATRIX.md) §14 |
| ADR-S2 | Sandbox/Spawner | B: rootless Podman + Spawner (MVP), MicroVM Phase 2 | 2027-02-20 | dito |
| ADR-S3 | Secrets | C: SOPS+age (MVP), später OpenBao | 2027-02-20 | dito |
| ADR-S4 | IdP/MFA | C: Passkey (MVP), später Keycloak | 2027-02-20 | dito |
| ADR-S5 | Audit | B: ADC-Writer + Dual-Signatur + Anker | 2027-02-20 | dito |
| ADR-S6 | PQC | B: Hybrid + Trait | 2027-02-20 | dito |
| ADR-S7 | HITL-Token | B: signiertes Token + Passkey | 2027-02-20 | dito |

[FAKT] Review-Daten: ADR-0001 und ADR-R1 bis R5 am Ende von Iteration 1 (2026-12-18), alle übrigen nach einem Quartal MVP (2027-02-20); ADR-004 zusätzlich mit Trigger. Die Staffelung ist beabsichtigt.

## 6. Selbstprüfung

Ausgeführt 2026-11-20 (Stufe 0c, Master-Prompt Abschnitt 6).

| Prüfung | Ergebnis |
|---|---|
| Relative Links (Skript, alle neuen/geänderten `.md`, ohne Codeblöcke) | 63 Links geprüft, 0 defekt [FAKT] |
| Secret-Scan (grep-Muster: AWS-Key, Private-Key-Header, GitHub-/Linear-/Slack-/`sk-`-Tokens, `key/secret/token/password = <20+ Zeichen>`) über 48 neue/geänderte Dateien, `.env` nicht gelesen | 0 Befunde [FAKT]; Grenze: Muster-Scan ersetzt kein gitleaks (Gate G3 in `ITERATION_1_PROMPT.md`) |
| FAC_origin unverändert (`sha256sum -c` gegen `inputs/FAC_origin.sha256`, 206 Dateien inkl. `.git/`; Dateimenge identisch) | OK, 0 Abweichungen [FAKT]; `git status` im FAC_origin lieferte keine Änderungsmeldung |
| Zahlen belegt / Quellen | Zahlen stammen aus den Ursprungsdateien; Links wurden in 0c nicht erneut aufgelöst, siehe Abschnitt 2 [OFFEN] |
| Bekannte Widersprüche | bereinigt am 2026-11-20 (Ollama-Status, Bridge vs. Loopback, ADR-Nummern, Review-Daten) |
| Nicht committet/gepusht, keine Außenwirkung | bestätigt |
