# 03 – Modell-/Routing-Matrix (Stufe 0b, Punkt 3)

Stand: 2026-11-20. Status: Entwurf, ADRs `proposed`. Verantwortlicher: Hakan.
Kennzeichnung: [FAKT] (+Quelle) · [ANNAHME] · [EMPFEHLUNG] · [OFFEN]. Preise, Limits, Versionen, Sterne, Modell-Listen sind [VERALTET-RISIKO]. Alle Web-Quellen abgerufen am 2026-11-20 (Quellenliste am Ende, Kürzel Q1…).
Stand 2026-11-20 (Nachtrag): Ollama 0.40.16 ist auf dem Host installiert und gehärtet, die Modelle `qwen3.5:9b`, `qwen3.5:4b`, `bge-m3` sind geladen. Gemessen sind nur: `qwen3.5:9b` läuft zu 100 % auf der GPU (5,6 GB, Kontext 4096; Kurztest mit winziger Stichprobe, nicht belastbar) und `bge-m3` liefert 1024 Dimensionen. Alle übrigen Latenz-/VRAM-Zahlen sind **nicht gemessen**.

## 0. Kurzfassung (Empfehlung)

1. **Tier 0 (lokal, ab `Confidential` zwingend):** Ollama auf dem Host, genau **ein** Chat-Modell gleichzeitig im VRAM: Standard `qwen3.5:9b` (Q4_K_M, 6,6 GB), Alternative `gemma4:12b-it-qat` (7,2 GB); Embeddings `bge-m3` (1,2 GB, CPU-fähig). Größere Modelle (`gpt-oss:20b` 14 GB, `qwen3:14b` 9,3 GB, 26B/30B MoE) laufen **nicht stabil rein auf der GPU** und sind nicht Standard.
2. **Tier 1 (nur `Public`):** OpenRouter `:free`-Modelle (50 Req/Tag ohne Guthaben, 1000/Tag ab 10 USD Kauf) und Ultra-Low-Cost-Modelle (< 0,2 USD/M Input). Nie für `Internal` und höher.
3. **Tier 2 (Frontier, `Public`, `Internal` nur nach Policy-Freigabe):** OpenRouter mit `provider.zdr=true`, harte Caps pro API-Key (OpenRouter) **und** im Router-Layer; Failover Anthropic/OpenAI/Google. `Confidential`+ geht nie nach Tier 1/2 ohne explizite HITL-Freigabe.
4. **Router-Schicht:** Standard = **kein LiteLLM im MVP**; schlanker eigener Policy-Router (Datenklasse → Tier) vor einem OpenAI-kompatiblen Client, der Ollama und OpenRouter direkt anspricht. LiteLLM nur als Option (Supply-Chain-Vorfälle 03/2026 und 10/2026, siehe 3.3). OpenCode = Entwickler-Client, keine Plattform-Router-Komponente.
5. **Ollama-Anbindung:** Host-seitig, Bindung nur an `127.0.0.1` (nicht `0.0.0.0`); die VM erreicht den Host-Loopback über das QEMU-User-Netz (`10.0.2.2:11434`, getestet 2026-11-20), keine Bridge/kein LAN-Zugriff nötig, `OLLAMA_KEEP_ALIVE=5m` (GPU-Idle), `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NO_CLOUD=1`.
6. **STT/TTS:** STT `faster-whisper` (MIT) mit `large-v3-turbo`/`large-v3`; TTS `Piper` (Stimmen-Lizenz je Stimme prüfen, `piper1-gpl` ist GPL-3.0). Coqui XTTS-v2: **CPML, nicht kommerziell → nicht empfohlen**. F5-TTS-Gewichte CC-BY-NC → ausgeschlossen.
7. **IBM Quantum/Qiskit:** optionaler, isolierter Python-Service, **nicht im MVP**, nie im kritischen Pfad.

## 1. Datenklassen × Tier (Routing-Regel)

| Datenklasse | Tier 0 lokal | Tier 1 (Free/Low-Cost) | Tier 2 (Frontier) | Anmerkung |
|---|---|---|---|---|
| `Public` | ja | ja | ja | Kostenpfad: Tier 1 zuerst, Tier 2 bei Qualitäts-Eskalation |
| `Internal` | ja (Standard) | **nein** | ja, nur mit `zdr=true`, EU-Endpoint wo möglich und Rollen-Clearance | [EMPFEHLUNG]; per Policy-ADR bestätigen |
| `Confidential` | ja | nein | nein, außer explizite HITL-Freigabe je Vorgang | Master-Prompt: verlässt das System nicht ohne Freigabe |
| `Restricted` | ja | nein | nein, außer HITL | |
| `Secret` | **nie an ein LLM**; nur deterministische Verarbeitung | nein | nein | [EMPFEHLUNG]: Secrets nie im Prompt |

[EMPFEHLUNG] Fail-closed: fehlt die Klassifizierung oder ist der lokale Dienst down, wird **nicht** auf extern ausgewichen, sondern der Auftrag wartet/eskaliert (Failover nur innerhalb der erlaubten Tiers). Failover Tier 0 → extern nur bei `Public`.

## 2. Tier 0 – lokal (Ollama, RTX 3080 10 GB)

### 2.1 Randbedingungen
- [FAKT] GPU RTX 3080, 10 GiB VRAM, Treiber 550.163.01, CUDA 12.4 laut nvidia-smi; die GPU treibt vermutlich das Display (376 MiB belegt) (`docs/iteration-0/hardware_inventory.md`). [ANNAHME] nutzbar ca. 9,5 GiB.
- [FAKT] 31 GiB RAM, Swap 32 GiB (ebenda). RAM-Offload ist möglich, aber langsam.
- [FAKT] Ollama-Default-Kontext: 4096 Token; `OLLAMA_CONTEXT_LENGTH`/`num_ctx` ändert das (Q1). Höherer Kontext erhöht KV-Cache-VRAM. `OLLAMA_KV_CACHE_TYPE=q8_0` halbiert KV-Cache (nur mit Flash Attention), `q4_0` ca. ein Viertel, ggf. Qualitätsverlust (Q1).
- [ANNAHME] Stabilitätsregel: Gewichte + KV-Cache + Overhead ≤ ~8,5 GiB, damit Display und Spitzen nicht zu OOM/Offload führen. Daraus: Download-Größe ≤ ~7,5 GB bei Ziel-Kontext 16–32K.
- [OFFEN] Tatsächlicher VRAM-Verbrauch bei 16K/32K-Kontext, Tokens/s und Time-to-first-token sind **nicht gemessen**. Benchmark-Gate in Iteration 1 (siehe 2.4).

### 2.2 Modell-Matrix Tier 0

Größen = Ollama-Download laut Tags-Seite (Q2–Q6). Lizenz = Hugging-Face-Lizenz-Tag des Originalmodells (Q7), nicht die Ollama-Seite (die zeigt keine Lizenz). Latenz = [OFFEN] bis Messung; Kosten = Strom + Abschreibung, keine API-Kosten. Datenschutzklasse: alle bis `Restricted` lokal zulässig (Daten verlassen den Host nicht), `Secret` nie an ein LLM.

| Modell (Ollama-Tag) | Zweck | Größe / Quant. | VRAM (Schätzung) | Kontext (Modell/Tag) | Lizenz | Grenzen / Status |
|---|---|---|---|---|---|---|
| `qwen3.5:9b` (= `9b-q4_K_M`) | **Standard-Allrounder**, Tool-Calling/Agenten-Rolle, Text+Bild | 6,6 GB, Q4_K_M | ~7–8 GiB inkl. KV bei 16K [ANNAHME] | 256K laut Tag (praktisch durch VRAM begrenzt) | Apache-2.0 (Q7: Qwen/Qwen3.5-9B) | `9b-q8_0` (10 GB) und `9b-mtp-*` (9 GB) zu groß; Qualität gegenüber Frontier deutlich geringer [ANNAHME]; Deutsch-Qualität [OFFEN] |
| `gemma4:12b-it-qat` | Alternative mit starker Mehrsprachigkeit/Deutsch [ANNAHME], Vision, Tools, Thinking | 7,2 GB, QAT (4-Bit) | ~8–9 GiB bei 8–16K [ANNAHME]; **Grenzfall** | 256K Tag | Apache-2.0 (Q7: gemma-4-E4B-it zeigt `apache-2.0`; für `12B-it` Tag nicht einzeln geprüft [OFFEN]) | Nur mit `KV_CACHE_TYPE=q8_0` und Kontext ≤ 16K empfohlen; Display-VRAM kann knapp werden |
| `gemma4:e4b-it-qat` | Schnelles Klein-Modell (Klassifikation, Routing, Zusammenfassungen) | 6,1 GB, QAT | ~6,5 GiB [ANNAHME] | 128K | Apache-2.0 (Q7) | Qualität < 9B/12B; als „Fast-Lane“ |
| `qwen3.5:4b` (`4b-q4_K_M`) | Sehr schnelle Hilfsaufgaben (Klassifizierungs-Gate, Extraktion), parallel zu Embeddings | 3,3 GB, Q4_K_M | ~4 GiB [ANNAHME] | 256K Tag | Apache-2.0 (Q7) | Schwach bei langen Reasoning-Ketten |
| `qwen3:8b` | Fallback, ältere stabile Generation (07/2025) | 5,2 GB (Q4_K_M) | ~6 GiB | 40K | Apache-2.0 (Q7) | 40K-Kontext; nur falls Qwen3.5 Probleme macht |
| `qwen3:30b-a3b` / `gemma4:26b-a4b` (MoE) | **nicht Standard**: nur mit CPU-Offload, für seltene Batch-Jobs | 16–19 GB | > 10 GiB → Teil-Offload in RAM | 256K | Apache-2.0 (Q3/Q7 für Qwen3; Gemma4-26B nicht einzeln geprüft [OFFEN]) | Nicht „stabil auf GPU“; Latenz hoch [ANNAHME]; nur Option |
| `gpt-oss:20b` | **ausgeschlossen als Standard** | 14 GB | > 10 GiB | 128K | Apache-2.0 (Q7) | Passt nicht in 10 GB VRAM; Offload-Betrieb langsam |
| `qwen3:14b` | **ausgeschlossen** | 9,3 GB | zu knapp (~10+ GiB mit KV) | 40K | Apache-2.0 | Kein Headroom für KV-Cache/Display |

[EMPFEHLUNG] MVP-Konfiguration: `qwen3.5:9b` als Default, `qwen3.5:4b` oder `gemma4:e4b-it-qat` als Fast-Lane; **nicht beide gleichzeitig** mit großem Kontext im VRAM (`OLLAMA_MAX_LOADED_MODELS=1`, Q1). Modellwechsel kostet Ladezeit [OFFEN, nicht gemessen].
[ANNAHME] Qualitätsvergleich „Qwen3.5 vs. Gemma 4“ nicht belegt; keine Benchmarkzahlen übernommen (Eigen-Eval nötig, siehe FAC-Idee I7: Evaluation erst mit realen Modellen).

### 2.3 Ollama-Betrieb

| Thema | Befund / Empfehlung |
|---|---|
| `OLLAMA_KEEP_ALIVE` | [FAKT] Default 5 Minuten; Dauer-String, Sekunden, negativ = unbegrenzt, `0` = sofort entladen; `keep_alive` im Request überschreibt (Q1). [EMPFEHLUNG] Standard `5m` (GPU wird nach Idle freigegeben, Display/andere GPU-Nutzer bekommen VRAM zurück); `0` für Embedding-Batch-Läufe, `30m` nur während interaktiver Sitzungen, **nie** `-1`. Idle-Stromverbrauch der GPU ohne geladenes Modell [OFFEN]. |
| Weitere Env-Variablen | [FAKT] `OLLAMA_MAX_LOADED_MODELS` (Default 3×GPUs), `OLLAMA_NUM_PARALLEL` (Default 1 für CUDA), `OLLAMA_MAX_QUEUE` 512, `OLLAMA_FLASH_ATTENTION`, `OLLAMA_KV_CACHE_TYPE`, `OLLAMA_CONTEXT_LENGTH` (Q1). [EMPFEHLUNG] `MAX_LOADED_MODELS=1`, `NUM_PARALLEL=1` (höher vergrößert effektiv den Kontext/VRAM), `FLASH_ATTENTION=1`, `KV_CACHE_TYPE=q8_0`, `CONTEXT_LENGTH=16384`. |
| Telemetrie/Cloud | [FAKT] Lokal sieht Ollama laut eigener Aussage keine Prompts/Daten; Cloud-Modelle und Web-Search lassen sich mit `OLLAMA_NO_CLOUD=1` abschalten (Q1). [EMPFEHLUNG] `OLLAMA_NO_CLOUD=1` setzen: Cloud-Tags (z. B. `gemma4:cloud`, `gpt-oss:*-cloud`) sind **kein** Tier 0. |
| Netzbindung | [FAKT] Default bindet `127.0.0.1:11434`; `OLLAMA_HOST` öffnet das Netz (Q1). [ANNAHME] Ollama hat keine eingebaute Authentifizierung (in den gelesenen Docs nicht gefunden → [OFFEN] bestätigen). |
| Host vs. VM | s. u. |
| Lizenz | [FAKT] Ollama MIT (GitHub-API: `ollama/ollama`, 187k Sterne [VERALTET-RISIKO], zuletzt gepusht 2026-11-20; Release v0.40.16, Q8). |

**Host-vs-VM-Anbindung (Optionen):**

| Option | Beschreibung | Kosten/Aufwand | Sicherheit | Stabilität | Bewertung |
|---|---|---|---|---|---|
| A. Ollama auf Host, VM ruft per Host-Loopback (QEMU-User-Netz `10.0.2.2`; Variante mit libvirt-Bridge/nftables nur bei späterem Netzwechsel) | Ollama bindet an Host-Bridge-IP (libvirt-Default-Netz, typisch `192.168.122.1` [ANNAHME]); nftables erlaubt nur VM-IP → Port 11434 | gering | Mittel-gut: GPU-Treiber bleibt am Host, VM bekommt nur HTTP-API; Risiko: unauthentifizierter Dienst auf Bridge, jeder VM-Prozess kann Modelle nutzen/ziehen | hoch (kein Passthrough) | **[EMPFEHLUNG] Standard** |
| B. Ollama in der VM mit GPU-Passthrough (VFIO) | GPU exklusiv für VM | hoch; IOMMU/VFIO [OFFEN] (Inventur: nicht geprüft) | gut isoliert, aber Host verliert GPU/Display (einzige GPU, treibt vermutlich Display) | riskant (Reset-Bugs, Display weg) | nicht empfohlen |
| C. Ollama auf Host, nur `127.0.0.1`, VM per SSH-Tunnel/vsock-Proxy | Tunnel ersetzt Netzöffnung | mittel | gut (Authentifizierung durch SSH-Key) | gut | Option für strengere Variante; Aufwand höher |
| D. Ollama im Container in VM ohne GPU (CPU) | 31 GB RAM | gering | gut | zu langsam für 9B+ [ANNAHME] | nur Notfall-Fallback |

[EMPFEHLUNG] Option A mit Mitigation: Bindung **nur** an `127.0.0.1` (umgesetzt, VM-Zugriff über `10.0.2.2` getestet; bei Wechsel auf libvirt-Bridge: Bindung an Bridge-IP + nftables-Regel nur VM → Port 11434), kein Port-Forward ins LAN, Modell-Pulls nur vom Host-Admin (nicht aus der VM; Pull = Netzzugriff auf ollama.com/Hugging Face → Supply-Chain-Risiko; Modelle per Digest pinnen), Egress der VM-Agenten separat filtern (Trinity-Befund: Agent-Egress offen, `TRINITY_TEST.md`). Freigabeplan (Zweck: LLM-Zugriff der VM; Risiko: unauthentifizierter Dienst; Kosten: 0; Rollback: Dienst stoppen/Regel löschen) vor Installation erforderlich; **nichts davon wurde ausgeführt**.

### 2.4 Benchmark-Gate (Iteration 1, [EMPFEHLUNG])
Messen und dokumentieren: VRAM bei 8K/16K/32K, Tokens/s (Prompt/Gen), TTFT, Ladezeit, Idle-VRAM nach `KEEP_ALIVE`, Stabilität 24 h, Deutsch-Qualität an 20 echten ADC-Aufgaben. Erst danach Modell-Pin im Router.

## 3. Router- und Plattform-Bewertung

### 3.1 OpenRouter (Tier 1/2-Zugang)
- [FAKT] Free-Modelle (`:free`): 20 Req/min und 50 Req/Tag, mit ≥ 10 gekauften Credits 1000/Tag; bezahlte Varianten haben keine Plattform-Request-Caps (Q9).
- [FAKT] Pro API-Key optionales Ausgabenlimit (`limit`, `limit_reset`); bei Erschöpfung HTTP 402 mit `limit_source=openrouter_key_limit` (Q9). → harter Cap als Backstop je Agenten-Rolle/Key.
- [FAKT] 5,5 % Gebühr auf Credit-Käufe (min. 0,80 USD); BYOK über freier Menge 5 % (Q10).
- [FAKT] Prompts/Completions werden standardmäßig nicht geloggt; Opt-in-Logging gegen 1 % Rabatt; Metadaten (Zeit, Modell, Token) werden geloggt (Q10).
- [FAKT] ZDR: account-weit oder per Request `provider: {zdr: true}`; Endpoint-Tiers ZDR / Safety Retention / Retention+Training; nicht verifizierbare Endpoints gelten als speichernd/trainierend; Liste unter `https://openrouter.ai/api/v1/endpoints/zdr`; ab 2026-10-27 CSAM-Screening auch bei ZDR (Q11).
- [FAKT] `eu.openrouter.ai`: Entschlüsselung in der EU, Routing nur zu europäischen Shared-Endpoints (EU/EWR, UK, CH); Account-/Billing-Daten können in den USA verarbeitet werden; DPA mit SCCs verfügbar (Q10).
- [FAKT] Modell-Katalog (API, 476 Modelle, 12 `:free`) enthält u. a. `google/gemma-4-26b-a4b-it:free`, `google/gemma-4-31b-it:free`, `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (Q12) [VERALTET-RISIKO].
- [ANNAHME] Free-Modelle sind häufig Retention+Training-Endpoints; für `:free` ZDR nicht zusichert → **nur `Public`** (deckt sich mit Tier-1-Definition). [OFFEN] je Endpoint in Logging-Tabelle prüfen.
- Grenzen: US-Anbieter (Vertragspartner OpenRouter) → Drittlandtransfer (Abschnitt 6); zusätzlicher Hop = Vertrauen in OpenRouter; Free-Limits unzuverlässig für Produktion.

### 3.2 OpenCode
- [FAKT] `anomalyco/opencode` (frühere URL `sst/opencode` leitet weiter), MIT, 228k Sterne [VERALTET-RISIKO], aktiv (Q8). Provider: Ollama wird unter `http://127.0.0.1:11434` automatisch erkannt (Remote via `baseURL` mit `/v1`), OpenRouter nativ (`openrouter/<model-id>`), generische OpenAI-kompatible Provider per Config; LiteLLM in der Provider-Doku nicht erwähnt (Q13).
- [OFFEN] Telemetrie-/Datenschutzverhalten von OpenCode (Doku-Auszug enthält keine Aussage) → vor Einsatz im Code der Policy prüfen.
- [EMPFEHLUNG] OpenCode ist ein **Coding-Agent-Client** (Rolle Entwicklung, via Adapter in Paperclip/Trinity-Umfeld, siehe `references/*`), kein Model-Router für die Plattform. Für Entwicklung mit vertraulichem Code: Provider auf Ollama (Tier 0) beschränken. Einsatz nur in der Dev-Sandbox.

### 3.3 LiteLLM
- [FAKT] Proxy mit Budgets global/Key/User/Team/Kunde (`max_budget`, `budget_duration`), Postgres nötig, sonst „fails open“; Fallbacks via `router_settings.fallbacks`; Modelle mit Kosten 0 bleiben nach Budgeterschöpfung verfügbar; **Budgets je Modell sind Enterprise-Feature** (Q14).
- [FAKT] Lizenz: MIT, außer `litellm/enterprise/` (eigene Lizenz) (Q8, LICENSE-Datei). 63k Sterne, aktuelle PyPI-Version 1.110.2 [VERALTET-RISIKO] (Q8, PyPI).
- [FAKT] **Supply-Chain-Vorfälle:** (a) 2026-03-24 PyPI-Versionen 1.82.7/1.82.8 kompromittiert (Credential-Stealer, ~40 min live; Ursache: kompromittierter Trivy-Scanner in der CI), offizielles Proxy-Docker-Image nicht betroffen, saubere Version 1.83.0, Cosign-Signierung der Images ab 1.83.0-nightly (Q15). (b) Laut Socket: 1.107.0 am 2026-10-21 kompromittiert, inkl. `ghcr.io/berriai/litellm:v1.107.0` und floating Tags; Pin auf 1.106.2 empfohlen (Q16). [OFFEN] offizielle Stellungnahme zu (b) nicht abgerufen; nur Sekundärquelle.
- [EMPFEHLUNG] Kein LiteLLM als harte Abhängigkeit im MVP (deckt sich mit FAC-Entscheidung „LiteLLM nicht hart“, `FAC_ideas.md`). Falls später gewünscht: nur Image per **Digest pinnen + Cosign prüfen**, in eigenem Netz ohne Egress außer Provider, Key-Rotation, keine Credentials im selben Container wie Agenten, Version nicht automatisch aktualisieren.
- LiteLLM bringt gegenüber eigenem schlanken Router: Spend-Tracking, Virtual Keys, viele Provider. Das ist in ADC teils Aufgabe der Control Plane (Budget je Agent), daher Doppelung.

### 3.4 Ollama (siehe Abschnitt 2), Hugging Face
- Hugging Face = **Gewichte-Quelle und Lizenzprüfung** (Hub-API liefert Lizenz-Tags), kein Laufzeit-Router. [FAKT] Lizenzen der Modelle in Abschnitt 2/5 per HF-API-Tag geprüft (Q7). [EMPFEHLUNG] Weder HF-Inference-API noch Spaces für nicht-öffentliche Daten. Gewichte nur per Digest/Hash pinnen, vor Import auf dem Host prüfen; keine `trust_remote_code`-Modelle. [FAKT] Trinity lädt zur Buildzeit ein HF-Embedding-Modell ohne Token (`references/TRINITY_TEST.md`) – Netzabhängigkeit beachten.
- [ANNAHME] Gated Modelle (z. B. `google/embeddinggemma-300m`, Q7: `gated: manual`, Lizenz `gemma`) erfordern HF-Account/Token → Token nie in Repo/Logs; Standard meiden.

### 3.5 Vergleichstabelle Router-Optionen

| Kriterium | A. Eigener schlanker Policy-Router + direkte Clients | B. LiteLLM Proxy | C. Nur OpenRouter (Provider-Failover) | D. OpenCode als Router |
|---|---|---|---|---|
| Kosten | 0 (Eigenaufwand klein) | 0 (OSS); Enterprise-Features lizenzpflichtig | 5,5 % Aufschlag auf Credits | 0 |
| Sicherheit | kleine Angriffsfläche, volle Kontrolle | Supply-Chain-Vorfälle 2026; hohe Credential-Dichte | Vertrauen in OpenRouter | nicht dafür gedacht |
| DSGVO | volle Kontrolle (Klassifizierung vor Aufruf) | Selbsthosting gut, Logging konfigurierbar | Drittlandtransfer, ZDR/EU-Endpoint optional | n/a |
| Wartung | eigener Code (Rust/Python, [ANNAHME] ~wenige 100 Zeilen) | Fremdpflege, schnelle Releases | keine | Fremdpflege |
| Lock-in | gering (OpenAI-kompatibles Interface) | mittel | mittel (OpenRouter-spezifische Parameter) | mittel |
| Skalierbarkeit | ausreichend für 1-Person-Firma | hoch | hoch | gering |
| Time-to-Value | mittel (Tage) | schnell | sehr schnell | n/a |
| Einfachheits-Gate | kein neuer Dienst | +1 Dienst (Proxy+Postgres) | +0 (extern) | +0 |

**[EMPFEHLUNG] Standard = A + C**: Policy-Router (Datenklasse → Tier, Cap-Prüfung, Audit-Eintrag je Aufruf) in der Control Plane; Tier 0 direkt zu Ollama; Tier 1/2 direkt zu OpenRouter (ein Key je Rolle/Agent mit `limit`). B nur Upgrade-Pfad, wenn Spend-Tracking/Virtual Keys sonst nachgebaut werden müssten.

## 4. Tier 1 und Tier 2 (OpenRouter, Preise 2026-11-20 aus Katalog-API, Q12) [VERALTET-RISIKO]

Preise in USD pro 1 Mio. Token (Input/Output). Kontext in Token. Latenz: [OFFEN] (nicht gemessen; stark providerabhängig). Lizenz: bei gehosteten Frontier-Modellen proprietär/ToS, Nutzung nach OpenRouter-/Anbieter-Terms; Open-Weight-Modelle siehe Lizenz-Spalte.

### Tier 1 – nur `Public`

| Modell-ID | Zweck | Kontext | Preis in/out | Lizenz (Gewichte) | Grenzen |
|---|---|---|---|---|---|
| `google/gemma-4-26b-a4b-it:free`, `google/gemma-4-31b-it:free` | Entwürfe, Recherche, Klassifizierung öffentlicher Texte | 262k | 0 / 0 | Gemma 4: Apache-2.0 (E4B-Karte, Q7; 26B/31B nicht einzeln geprüft [OFFEN]) | 50/Tag bzw. 1000/Tag, 20/min; ggf. Training auf Daten (ANNAHME); kein SLA |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | Reasoning-Versuche | 256k | 0 / 0 | [OFFEN] | wie oben |
| `openai/gpt-oss-20b` | Ultra-Low-Cost Standardaufgaben | 131k | 0,017 / 0,085 | Apache-2.0 (Q7) | Provider-Variante prüfen |
| `deepseek/deepseek-v4-flash` | günstige Massenverarbeitung | 1,05M | 0,09 / 0,18 | [OFFEN] (nicht geprüft) | Herkunft/Provider-Jurisdiktion (siehe Abschnitt 6); nur `Public` |
| `qwen/qwen3.5-9b` | wie lokal, aber gehostet (Vergleich/Overflow) | 262k | 0,17 / 0,25 | Apache-2.0 (Q7) | nur `Public` |
| `anthropic/claude-haiku-5.5` | günstiges Frontier-nahes Modell | 1M | 0,10 / 0,50 | proprietär | bereits Tier 2-nah; ZDR möglich (siehe 3.1) |

### Tier 2 – Frontier, harte Caps, Failover

| Modell-ID | Zweck | Kontext | Preis in/out | Grenzen |
|---|---|---|---|---|
| `anthropic/claude-sonnet-5.5` | Standard-Frontier (Coding, Planung) | 1M | 2,0 / 10,0 | Primär; US-Anbieter |
| `anthropic/claude-opus-5.5` | schwierige Entscheidungsvorlagen/Review, nur mit Cap | 1M | 4,0 / 20,0 | teuer |
| `openai/gpt-5.6-sol` | Failover 1 | 1,05M | 4,0 / 20,0 | Modellname/Tier-Semantik [OFFEN] |
| `google/gemini-3.5-flash` | Failover 2 (Long-Context, günstiger) | 1,05M | 1,5 / 9,0 | |
| `mistralai/mistral-medium-3-5` | EU-Anbieter-Alternative (Mistral) | 262k | 1,5 / 7,5 | EU-Hosting je Endpoint [OFFEN] |
| `deepseek/deepseek-v4-pro` | Kostengünstiger Reasoning-Fallback, nur `Public` | 1,05M | 0,9 / 1,5 | Lizenz/Jurisdiktion [OFFEN] |

[ANNAHME] Auswahl nach Katalog-Verfügbarkeit, nicht nach eigenem Benchmark. Qualitätsrangfolge [OFFEN] bis Eval.

### Kosten-Caps (Design, [EMPFEHLUNG])
1. **Drei Cap-Ebenen:** (a) OpenRouter-Key-`limit` + `limit_reset` je Agent-Rolle (harter Backstop, 402 bei Überschreitung, Q9); (b) Policy-Router-Budget je Agent/Run in Integer-Mikro-EUR (FAC-Idee I8) mit Vorabschätzung (Input-Token × Preis + max_tokens × Output-Preis); (c) globales Monatslimit mit Kill-Switch (Hakan-Freigabe für Erhöhung).
2. Run-Limits: max. Modellaufrufe, max. Output-Token, max. Laufzeit, keine rekursiven Kind-Runs.
3. Failover nur zwischen **gleich-oder-strenger** klassifizierten Endpoints; jeder Failover wird im Audit-Log vermerkt; bei Cap-Erreichen: Abbruch + HITL-Ticket, kein stilles Downgrade auf unzulässige Tiers.
4. Prepaid-Guthaben klein halten (Verlustbegrenzung), OpenRouter-Key mit `expires_at`, Management-Key getrennt aufbewahrt (Q9). Konkrete EUR-Caps = Entscheidung Hakan [OFFEN].

## 5. Embeddings (pgvector-tauglich)

- [FAKT] pgvector v0.8.7 (Tag/README), Lizenz PostgreSQL-Lizenz (LICENSE-Kopf); `vector` bis 2000 Dimensionen, `halfvec` bis 4000, `bit` bis 64000 indizierbar; ab 0.8.0 iterative Index-Scans bei gefilterten Queries (Q17).
- [EMPFEHLUNG] **Standard `bge-m3`** (Ollama: 1,2 GB, 567M Parameter, 8K Kontext, > 100 Sprachen; Q6); Lizenz MIT (Q7). Dimension 1024 [ANNAHME] (Modellkarte nicht abgerufen) → `vector(1024)` passt unter 2000. Läuft auf CPU oder GPU, gut für Deutsch/Mehrsprachigkeit.
- Alternative `qwen3-embedding:0.6b/4b/8b` (Ollama 8b-q4_K_M 4,7 GB, 4b 2,5 GB, 0,6b 639 MB; 32–40K Kontext; Apache-2.0, Q7). Dimensionen [OFFEN] (nicht auf der Seite). Nur wählen, wenn bge-m3 im Eval unterliegt.
- `nomic-embed-text` (Apache-2.0 für v1.5, Q7), `embeddinggemma-300m` (Gemma-Lizenz, gated → vermeiden).
- [EMPFEHLUNG] Ein Embedding-Modell pro Index festschreiben (Modell+Version+Dimension in Metadatenspalte); Modellwechsel = Re-Index (ADR/Migration). Embeddings **immer lokal** (Tier 0), da sie Inhalte der Wissensbasis codieren; kein externer Embedding-Dienst für ≥ `Internal`. `KEEP_ALIVE` für Embeddings: eigener Request-Parameter, Modell bleibt nur während Indexläufen geladen.
- [ANNAHME] Hybrid-Suche (Volltext + Vektor) mit Postgres-FTS + HNSW; Index-Parameter nach Datenmenge [OFFEN].

## 6. DSGVO-Aspekte externer Router (Tier 1/2)

Keine Rechtsberatung; Prüfung durch Hakan/Datenschutzberater [OFFEN].

| Aspekt | Befund | Empfehlung |
|---|---|---|
| Rollen | OpenRouter verarbeitet Prompt-Inhalte als Auftragsverarbeiter (DPA mit SCCs verfügbar, Q10) [ANNAHME zur Rollenverteilung]; zusätzlich die Endpoint-Anbieter (Unterauftragnehmer) | DPA abschließen **bevor** `Internal`-Daten extern gehen; Unterauftragnehmerliste je genutztem Endpoint prüfen [OFFEN] |
| Drittlandtransfer | Account/Billing ggf. USA; Standard-Routing weltweit; EU-Routing nur über `eu.openrouter.ai` (Q10) | Für `Internal`: `eu.openrouter.ai` + ZDR + SCC/TIA; `Public` unkritisch |
| Datenminimierung | Prompts standardmäßig nicht geloggt; Metadaten schon (Q10) | Keine personenbezogenen Daten in Tier 1; PII-Redaction vor Tier 2 |
| Speicherung/Training | Endpoint-Tiers ZDR / Safety Retention / Retention+Training; unverifizierbar = speichernd (Q11) | `provider.zdr=true` für Tier 2 immer; Tier 1 nur öffentliche Daten |
| CSAM-Screening ab 2026-10-27 auch bei ZDR (Q11) | Inhalte können bei Treffer zurückgehalten werden | Im Verarbeitungsverzeichnis erwähnen |
| Betroffenenrechte/Löschung | Lokal vollständig kontrollierbar; extern über Provider/OpenRouter | Keine PII im extern verarbeiteten Material, dann Pflichten minimal |
| Audit | – | Jeder externe Aufruf im Audit-Log: Zeit, Rolle, Datenklasse, Modell, Endpoint, Token, Kosten, `zdr`-Flag (Prompt-Hash statt Klartext) |
| Rechtsrahmen | EU AI Act/DSGVO Bezug: [OFFEN] in separater Datei (Stufe 0b, Compliance) | – |
| Provider-Herkunft | Open-Weight-Modelle von Anbietern in Drittstaaten werden über beliebige Endpoints gehostet | [EMPFEHLUNG] Allowlist von Endpoints/Providern statt „beliebig“ |

## 7. STT/TTS (lokal)

Lizenz-Tags aus HF-API (Q7), Repo-Lizenzen aus GitHub-API (Q8). Latenz auf RTX 3080 [OFFEN, nicht gemessen]. Alle laufen lokal, Datenschutzklasse bis `Restricted` zulässig. VRAM-Konflikt mit LLM: STT/TTS entweder CPU oder zeitlich getrennt (Whisper large ca. 3–5 GiB VRAM [ANNAHME]; nicht gleichzeitig mit 9B-Modell + großem Kontext).

### 7.1 STT

| Modell/Tool | Lizenz | Größe/VRAM | Sprachen | Bewertung |
|---|---|---|---|---|
| **faster-whisper 1.2.1** (CTranslate2) | MIT (Repo; 27k Sterne [VERALTET-RISIKO]) | `large-v3` ~3 GiB (int8_float16) [ANNAHME]; `large-v3-turbo` kleiner/schneller | 99 Sprachen [ANNAHME], Deutsch gut | **[EMPFEHLUNG] Standard.** Gewichte `Systran/faster-whisper-large-v3` MIT (Q7) |
| `openai/whisper-large-v3-turbo` | MIT (Q7) | ~0,8 Mrd. Parameter [ANNAHME] | multilingual | Quelle der Turbo-Gewichte; CT2-Konvertierung `mobiuslabsgmbh/faster-whisper-large-v3-turbo` per API-Abfrage nicht aufgelöst → [OFFEN] |
| `whisper.cpp` | MIT (55k Sterne) | CPU/GPU | wie Whisper | Alternative ohne Python/CUDA-Stack; Edge-Option |
| NVIDIA Parakeet-TDT-0.6B-v3 (NeMo) | CC-BY-4.0 (Q7) | 0,6 Mrd. | 25 europäische Sprachen inkl. Deutsch (HF cardData) | SOTA-Kandidat für europäische Sprachen, kommerziell nutzbar mit Namensnennung; NeMo-Stack schwer [ANNAHME] → Eval in Iteration 2 |
| NVIDIA Canary-1B-v2 | CC-BY-4.0 (Q7) | 1 Mrd. | europäisch [ANNAHME] | wie oben; auch Übersetzung [ANNAHME] |
| Voxtral-Mini-3B-2507 (Mistral) | Apache-2.0 (Q7) | 3 Mrd. | multilingual [ANNAHME] | Audio-LLM mit Verständnis; VRAM-intensiver, Option |
| Silero VAD | MIT (Repo) | winzig | – | Ergänzung (Sprachaktivität) |

### 7.2 TTS

| Modell/Tool | Lizenz | Befund | Bewertung |
|---|---|---|---|
| **Piper** | `rhasspy/piper`: MIT, aber **archiviert** (letzter Push 2025-08-26; README: „Development has moved“ nach `OHF-Voice/piper1-gpl`). `OHF-Voice/piper1-gpl`: **GPL-3.0**, PyPI `piper-tts` 1.8.0 `GPL-3.0-or-later` (Q8, PyPI) | CPU-tauglich, schnell, viele Stimmen (`rhasspy/piper-voices`: Repo-Tag MIT, **Lizenz je Stimme/Dataset kann abweichen** [OFFEN, pro Stimme MODEL_CARD prüfen]) | **[EMPFEHLUNG] Standard** für lokale Sprachausgabe; GPL-3 nur relevant bei Linking/Verteilung → als eigener Prozess/Container ansprechen (HTTP/CLI), nicht einbetten. Rechtsprüfung der GPL-Wirkung [OFFEN] |
| **Coqui TTS / XTTS-v2** | Code MPL-2.0 (`idiap/coqui-ai-TTS`, Fork, aktiv, zuletzt 2026-11-16; Original `coqui-ai/TTS` seit 2024-08 inaktiv). **XTTS-v2-Gewichte: Coqui Public Model License (CPML), HF-Tag `other`, Link `coqui.ai/cpml`** (Q7, Modellkarte) | CPML ist nach meinem Kenntnisstand nicht-kommerziell (Text nicht abgerufen → [OFFEN] Volltext lesen) | **nicht empfohlen** (Lizenzrisiko für Unternehmensplattform); Stimmklonen zusätzlich datenschutz-/persönlichkeitsrechtlich heikel |
| Kokoro-82M | Apache-2.0 (Q7; Repo `hexgrad/kokoro`, Apache-2.0, letzter Push 2025-08) | 82M, sehr schnell | Sprachabdeckung (Deutsch?) [OFFEN]; Kandidat falls Deutsch fehlt → nicht nutzbar |
| Chatterbox (Resemble AI) | MIT (Q7/Q8), 28k Sterne | Klonfähig, mit Wasserzeichen [ANNAHME] | Eval-Kandidat; Mehrsprachigkeit/Deutsch [OFFEN] |
| CosyVoice2-0.5B | Apache-2.0 (Q7) | Streaming | Deutsch-Unterstützung [OFFEN] |
| F5-TTS | Code MIT, **Gewichte CC-BY-NC-4.0** (Q7) | – | **ausgeschlossen** (nicht kommerziell) |

[EMPFEHLUNG] MVP: STT faster-whisper (`large-v3-turbo` oder `large-v3`, Eval), TTS Piper; beide als eigene Container/Prozesse hinter einem schmalen HTTP-Endpoint der VM zugänglich (analog Ollama-Anbindung), nicht im MVP-Kern (3-Dienste-Gate): Multimodal-Modul (Dashboard Modul 9) ist **nach** dem 2-Wochen-MVP.
[OFFEN] Neuere SOTA-TTS-Modelle (2026) wurden hier nicht systematisch gescannt; Quartals-Radar (Rolle Research & Innovation).

## 8. IBM Quantum / Qiskit (optional, sandboxed)

- [FAKT] Qiskit: `Qiskit/qiskit` Apache-2.0, PyPI qiskit 2.6.2; `qiskit-ibm-runtime` 0.52.1 Apache-2.0; Python ≥ 3.10 (Q8 GitHub/PyPI) [VERALTET-RISIKO].
- [FAKT] IBM Quantum Plans: **Open** (kostenlos, 10 min QPU-Zeit pro 28-Tage-Fenster, Instanzen nur in `us-east`), Pay-As-You-Go, Flex (≥ 400 min vorausbezahlt), Premium; Auth per Account-API-Key (44 Zeichen) über `QiskitRuntimeService`; Preise je Minute nicht angegeben; Region `eu-de` wird in einem Setup-Beispiel genannt, Plan-Zuordnung unklar (Q18) [VERALTET-RISIKO].
- [EMPFEHLUNG] **Quantum Research Service** (QRS): separater Python-Container/Prozess, nicht im MVP, nur Rolle „Research & Innovation“. Regeln:
  1. Nie im kritischen Pfad; keine Abhängigkeit anderer Dienste (Timeout, Circuit-Breaker, Ausfall = kein Effekt).
  2. Nur **synthetische oder `Public`** Eingaben; keine Kunden-/Firmendaten an IBM (Open Plan = US-Region, DSGVO-Drittlandtransfer).
  3. Zunächst lokale Simulation (Qiskit Aer, [OFFEN] Abruf nicht geprüft); IBM-Hardware nur nach HITL-Freigabe je Job-Batch.
  4. **Credentials**: IBM-API-Key ausschließlich im Secret Store/Container-Secret, nie in Repo, `.env`-Commit, Logs, Chat oder Prompt; keine `QiskitRuntimeService.save_account()` ins Dateisystem des Images; Log-Filter auf Key-Muster; Rotation; Kill-Switch.
  5. Rootless Container, read-only FS, Egress-Allowlist nur auf IBM-Endpunkte, Ressourcenlimits, Dependency-Pinning mit Hashes (Supply-Chain-Lehre LiteLLM), kein LLM-gesteuerter Zugriff auf den Key.
  6. Ergebnisse als Datei/Artefakt mit Metadaten in die Wissensbasis; Kostenkontrolle durch Plan (Open: 0 EUR).
- [OFFEN] Konkreter Nutzen für ADC; IBM-Vertragsbedingungen/Datenverarbeitung; Pay-as-you-go-Preise.

## 9. Gesamtvergleich (Entscheidungsgrundlage)

| Kriterium | Tier 0 Ollama (Host) | Tier 1 OpenRouter Free/Low | Tier 2 OpenRouter Frontier |
|---|---|---|---|
| Kosten | Strom/HW, ~0 variabel | 0 bis ~0,2 USD/M | 0,1–20 USD/M (Input 0,1–5; Output 0,5–25) |
| Sicherheit | höchste Datenkontrolle; Host-Dienst ohne Auth | Daten verlassen System | Daten verlassen System, ZDR steuerbar |
| DSGVO | beste | nur `Public` | `Internal` nur mit DPA/ZDR/EU |
| Wartung | Modell-Updates, Treiber | gering | gering |
| Lock-in | gering (OpenAI-kompatibel) | gering | gering/mittel |
| Skalierbarkeit | 1 GPU, ein Modell | Rate-Limits | hoch |
| Time-to-Value | mittel (Installation, Eval) | schnell | schnell |

## 10. ADRs (Status `proposed`; Verantwortlicher: Hakan; Review: 2027-02-20)

### ADR-03-01 Tier-0-Betrieb: Ollama auf dem Host, Anbindung per Host-Loopback (10.0.2.2)
- Kontext: Einzel-GPU 10 GB; Plattform in VM; Display auf GPU.
- Optionen: A Host+Bridge; B VFIO-Passthrough; C Host+SSH-Tunnel; D CPU in VM.
- Entscheidung (Vorschlag): A in der umgesetzten Variante Loopback-Bindung + QEMU-User-Netz (statt Bridge/nftables), `OLLAMA_NO_CLOUD=1`, `KEEP_ALIVE=5m`, `MAX_LOADED_MODELS=1`.
- Konsequenzen: GPU bleibt am Host; ungeschützter Dienst nur auf Loopback (jeder lokale Prozess und die VM erreichen ihn); Pulls nur durch Admin; Benchmark-Gate nötig. Rollback: Dienst deaktivieren.

### ADR-03-02 Modellauswahl Tier 0
- Entscheidung (Vorschlag): `qwen3.5:9b` Default, `gemma4:e4b-it-qat`/`qwen3.5:4b` Fast-Lane, `gemma4:12b-it-qat` optional nach Messung, `bge-m3` Embeddings. Alles ≥ 13 GB ausgeschlossen als Standard.
- Konsequenzen: Qualitätsgrenze lokal; harte Aufgaben nur über Tier 2 (bei `Public`/freigegeben) oder HITL.

### ADR-03-03 Router-Schicht
- Optionen: A eigener Policy-Router, B LiteLLM, C nur OpenRouter, D OpenCode.
- Entscheidung (Vorschlag): A (+C für Zugang); LiteLLM nur gepinnt/signiert als späterer Upgrade-Pfad.
- Konsequenzen: Eigencode für Klassifizierungs-Gate, Caps, Audit; kein zusätzlicher Dienst im MVP (Einfachheits-Gate).

### ADR-03-04 Externe Router und DSGVO
- Entscheidung (Vorschlag): Tier 1 nur `Public`; Tier 2 immer `zdr=true`; `Internal` extern nur mit DPA + EU-Endpoint + Rollen-Clearance; `Confidential`+ nie ohne HITL; Key-Limits je Rolle.

### ADR-03-05 STT/TTS
- Entscheidung (Vorschlag): faster-whisper + Piper (isoliert als Prozess), XTTS-v2 und F5-TTS ausgeschlossen; Parakeet/Canary als Eval-Kandidaten; Post-MVP.

### ADR-03-06 Quantum Research Service
- Entscheidung (Vorschlag): Backlog, optional, sandboxed, `Public`/synthetisch, HITL je Hardware-Job, kein MVP.

## 11. Offene Punkte
1. [OFFEN] Messwerte VRAM/Tokens/s/TTFT/Idle-Verbrauch (Benchmark-Gate; Ollama installiert, aber noch kein belastbarer Benchmark).
2. [OFFEN] Lizenz-Tag `gemma-4-12B-it`/`26B`/`31B` einzeln; Lizenz `nemotron`, `deepseek-v4-*`.
3. [OFFEN] CPML-Volltext (XTTS); Piper-Stimmenlizenzen für gewünschte deutsche Stimmen; GPL-3-Wirkung von `piper1-gpl`.
4. [OFFEN] Ollama-Authentifizierung/Reverse-Proxy-Optionen; OpenCode-Telemetrie.
5. [OFFEN] Offizielle LiteLLM-Stellungnahme zu 1.107.0 (nur Socket, Sekundärquelle).
6. [OFFEN] DPA/SCC-Details und Unterauftragnehmer von OpenRouter; juristische Bewertung (Hakan).
7. [OFFEN] Dimension bge-m3 (1024 angenommen) und Qwen3-Embedding; Qualität auf deutschen Dokumenten.
8. [OFFEN] Konkrete Monats-/Run-Caps in EUR (Entscheidung Hakan).
9. [OFFEN] IOMMU/VFIO-Gruppen nicht geprüft (nur für Option B relevant).

## Quellen (abgerufen 2026-11-20)
- Q1 Ollama FAQ: https://docs.ollama.com/faq
- Q2 https://ollama.com/library/qwen3.5/tags · Q3 https://ollama.com/library/qwen3/tags · Q4 https://ollama.com/library/gemma4/tags · Q5 https://ollama.com/library/gpt-oss/tags · Q6 https://ollama.com/library/bge-m3 und https://ollama.com/library/qwen3-embedding/tags · Ollama Library-Übersicht: https://ollama.com/library?sort=popular
- Q7 Hugging-Face-Hub-API (Lizenz-Tags), z. B. https://huggingface.co/api/models/Qwen/Qwen3.5-9B, …/google/gemma-4-E4B-it, …/openai/gpt-oss-20b, …/BAAI/bge-m3, …/coqui/XTTS-v2, …/SWivid/F5-TTS, …/Systran/faster-whisper-large-v3, …/nvidia/parakeet-tdt-0.6b-v3, …/hexgrad/Kokoro-82M, …/ResembleAI/chatterbox, …/FunAudioLLM/CosyVoice2-0.5B, …/mistralai/Voxtral-Mini-3B-2507, …/google/embeddinggemma-300m; XTTS-Karte: https://huggingface.co/coqui/XTTS-v2
- Q8 GitHub-API (`gh api repos/...`): ollama/ollama, anomalyco/opencode (=sst/opencode), BerriAI/litellm (LICENSE), pgvector/pgvector, SYSTRAN/faster-whisper, rhasspy/piper, OHF-Voice/piper1-gpl, idiap/coqui-ai-TTS, coqui-ai/TTS, Qiskit/qiskit, SWivid/F5-TTS, hexgrad/kokoro, resemble-ai/chatterbox, QwenAudio/CosyVoice, ggml-org/whisper.cpp, snakers4/silero-vad; PyPI-JSON: https://pypi.org/pypi/qiskit/json, …/qiskit-ibm-runtime/json, …/faster-whisper/json, …/piper-tts/json, …/litellm/json
- Q9 OpenRouter Limits: https://openrouter.ai/docs/api/reference/limits
- Q10 OpenRouter FAQ: https://openrouter.ai/docs/faq
- Q11 OpenRouter ZDR: https://openrouter.ai/docs/guides/features/zdr
- Q12 OpenRouter Modell-Katalog (API): https://openrouter.ai/api/v1/models
- Q13 OpenCode Provider-Doku: https://opencode.ai/docs/providers/
- Q14 LiteLLM Budgets: https://docs.litellm.ai/docs/proxy/users
- Q15 LiteLLM Security-Update: https://docs.litellm.ai/blog/security-update-march-2026
- Q16 Socket (1.107.0): https://socket.dev/blog/litellm-compromise
- Q17 pgvector README: https://github.com/pgvector/pgvector
- Q18 IBM Quantum Plans: https://quantum.cloud.ibm.com/docs/en/guides/plans-overview
- Intern: `docs/iteration-0/hardware_inventory.md`, `inputs/FAC_ideas.md`, `references/TRINITY_*.md`, `references/PAPERCLIP_*.md`
