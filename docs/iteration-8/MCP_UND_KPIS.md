# MCP-Anschluss und Prozess-KPIs (Iteration 8)

Stand 2026-11-24. Schließt zwei der im [Abgleich](RECHERCHE_ABGLEICH.md) benannten Lücken:
MCP war nur analysiert, KPIs gab es nur als Satz in `AGENTS/README.md`, ohne Bezug zu
Prozessschritten und ohne messbare Quelle.

## 1. MCP-Server (read-only)

`infrastructure/vm/adc_mcp_server.py` ist ein MCP-Server über stdio (JSON-RPC 2.0, stateless
Core der Spez 2026-07-28). Er hat **keine eigenen Schreibpfade** und bietet drei Werkzeuge:

| Werkzeug | Weg | Grenze |
|---|---|---|
| `adc_brain_search` | Broker-Socket → `brain.search` | Rolle und Klassengrenze aus der Umgebung; der Broker prüft zusätzlich |
| `adc_brain_read` | Broker-Socket → `brain.read` | dito, Secret-Inhalte werden im Broker redigiert |
| `adc_classify` | `adc-core classify` | schreibt `classify_decision` ins Audit; ohne Audit-Kontext verweigert |

**Sicherheitsmodell.** Rolle (`ADC_MCP_ROLE`), Rollenfreigabe (`ADC_ROLES_FILE`) und harte
Obergrenze (`ADC_MCP_MAX_CLASS`) kommen ausschließlich aus der Umgebung. Argumente im
Werkzeugaufruf können sie nicht überschreiben – ein Client kann sich also nicht selbst eine
höhere Freigabe geben. Fehlt die Rolle oder der Broker, wird abgelehnt (fail-closed,
`role_unknown`/`broker_unconfigured`). Diagnose geht nach stderr; stdout ist nur Protokoll.

**Werkzeug-Registry (P3, seit 2026-11-25).** `AGENTS/tools.json` führt je Werkzeug Art
(`read`/`write`/`exec`), Risikoklasse (`low`/`medium`/`high`), Freigabepflicht und Aliase.
Der MCP-Server lädt sie über `ADC_TOOLS_FILE` (Standard: `tools.json` neben `roles.json`),
prüft vor jedem Aufruf Rolle **und** Werkzeug und filtert `tools/list`. Abgelehnt werden
`tool_unknown`, `tool_not_in_role`, `permission_too_weak`, `role_inactive`,
`tools_registry_missing`, `tools_registry_invalid`; Werkzeuge mit Freigabepflicht werden im
read-only-Server grundsätzlich verweigert (`approval_required`). `tools/tool_registry.py
--registry AGENTS/tools.json` prüft Registry gegen Rollen (CI: `tests/tools`). Nebenwirkung:
`adc_classify` ist nur noch erlaubt, wenn die Rolle es in `roles.json` führt.

**Start (Beispiel, Client startet den Prozess):**

```
ADC_BRAIN_SOCKET=$HOME/adc-wp1b/run/broker/b.sock \
ADC_ROLES_FILE=$HOME/adc-wp1b/AGENTS/roles.json \
ADC_MCP_ROLE=research_innovation \
ADC_CORE_BIN=$HOME/adc-wp1b/bin/adc-core \
ADC_AUDIT_DB=$HOME/adc-wp1b/run/audit.db \
ADC_AUDIT_KEY_FILE=$HOME/adc-wp1b/run/audit.key \
python3 infrastructure/vm/adc_mcp_server.py
```

**Beleg (VM, echter Broker, echter Index):** `adc_brain_search` liefert Treffer aus dem
Obsidian-Vault mit Klasse `Internal`; `adc_classify` auf einen Passwort-Satz liefert
`Secret (rule_secret)`; die Audit-Kette wuchs dabei von 614 auf 617 Einträge und
`verify` meldet `OK: 617 entries verified`. Der Klartext steht nicht im Audit, nur
`input_sha256`.

**Bewusst nicht enthalten:** Schreibwerkzeuge, Ressourcen/Prompts, Sessions, OAuth. Der Server
läuft lokal hinter dem Broker; Authentifizierung ist die Unix-Socket-Berechtigung plus
Rollenprüfung. Ein Netzwerk-Transport (HTTP) wäre ein eigener Sicherheitsentscheid.

**Grenze:** MCP ersetzt die Tool-Registry nicht. `allowed_tools` aus `AGENTS/*.yaml` wird im
Paperclip-Pfad weiterhin nicht erzwungen (offen in `ADR-0029` §4); der Broker erzwingt nur die
Werkzeuge, die er selbst kennt.

## 2. Prozess-KPIs

`PROCESSES/kpis.json` verknüpft Kennzahlen mit echten BPMN-Elementen
(`PROCESSES/adc_master_process.bpmn`) und mit den Piloten aus
[USE_CASE_KATALOG.md](USE_CASE_KATALOG.md). Jede KPI nennt Definition, Formel, Quelle, Ziel und
Owner.

Zwei Quellen, strikt getrennt:

- `quelle: audit` – aus der signierten Audit-Kette berechenbar (`tools/kpi_report.py`).
- `quelle: stichprobe` – braucht einen Menschen und echte Fälle; der Wert wird **nicht**
  geschätzt.

`PROCESSES/validate_kpis.py` prüft in der CI: Pflichtfelder, eindeutige IDs, Element-ID
existiert im BPMN-Datei, `bpmn` liegt unter `PROCESSES/`, und jede Audit-KPI nutzt eine Metrik,
die der Report tatsächlich berechnet. Damit kann keine KPI im Katalog stehen, die niemand
messen kann.

**Report (nur lesend):**

```
tools/kpi_report.py --db ~/adc-wp1b/run/audit.db [--json] [--since 2026-11-01]
```

Gemessener Stand der Produktionskette (614 Einträge, 2026-11-24):

```
Laeufe: 138 gestartet, 131 beendet, 4 fehlgeschlagen, 87 uebersprungen
Dauer je Lauf: p50 9.7 s, p90 15.6 s
Modellaufrufe: 99, Fehlerquote 2.0 %
Klassen: Confidential 9, Internal 10, Public 3, Restricted 34, Secret 5
HITL: 4 Anfragen, 90.9 % angenommen, 9.1 % abgelehnt
Broker: 51 Aufrufe, 37.3 % abgelehnt (class_exceeds_role 2, class_too_high 3,
        index_no_metadata 1, path_invalid 2, role_inactive 2, role_missing 2,
        role_unknown 2, tool_not_in_role 5)
Wissenssuche: 31 Suchen, 0.0 % ohne Treffer
```

Drei Dinge, die dieser Lauf sofort zeigt und die vorher niemand sehen konnte:

1. **87 von 138 Läufen sind übersprungen** (keine Eingabedateien). Die Kennzahl „Läufe" ohne
   diese Trennung wäre wertlos – sie zählt sonst leere Trigger als Arbeit.
2. **37 % Broker-Ablehnungen** im Regelbetrieb. Das ist kein Grund zum Jubeln, sondern ein
   Sicherheitsbefund: überwiegend `tool_not_in_role` und `class_too_high`. Entweder sind Rollen
   zu eng oder Aufrufer falsch – beides muss angesehen werden.
3. **0 % Wissenssuchen ohne Treffer** bei 31 Suchen ist verdächtig gut. Entweder ist der Index
   passend, oder die Schwelle ist zu weich. Die ehrliche Antwort braucht die Stichprobe aus
   Pilot A.

**Nicht aus dem Audit ableitbar** und deshalb ausdrücklich offen: Akzeptanzrate,
Zeitersparnis und fachliche Korrektheit. Dafür braucht es die Vorher-Messung aus dem
Use-Case-Katalog, nicht ein weiteres Audit-Feld.
