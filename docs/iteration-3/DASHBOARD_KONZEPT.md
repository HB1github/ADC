# Dashboard-Konzept: Synthese aus Vorbildern (Entwurf zur Diskussion)

Stand 2026-11-21. Status: `proposed`. Ziel: Ein Mensch (Hakan) kann nachvollziehen, was die Agenten tun, und es steuern, ohne Kommandozeile. Basis: Paperclip-UI (adopt) plus ADC-Plugin; Muster aus Vorbildern, kein 1:1-Nachbau. Quellen sekundaer (Vendor-/Praxisblogs, READMEs); Hermes-/Trinity-UI wurden in dieser Recherche nicht im Detail gesichtet [OFFEN: Trinity-Frontend (Images in der VM) und Hermes-UI gezielt ansehen].

## Was wir aus den Vorbildern uebernehmen

| Vorbild | Muster | Uebernahme in ADC |
|---|---|---|
| HITL-Praxis (Gravitee, Cloudflare, Praxisblogs) | **Eine** Freigabe-Queue fuer alle Ausloeser; Freigabeoberflaeche zeigt die **aufgeloeste Aktion** (nicht nur "Agent will X"); Stufen auto / informieren / blockieren; Batch-Freigabe und Zeit-Eskalation gegen Freigabe-Muedigkeit; Audit-Felder Agent, Freigebender, Aktion, Policy, Zeiten, Ergebnis, gezeigter Kontext | Inbox "Entscheidungen" mit Risikostufe; Eintrag = Aktion + Datenklasse + Tier + Begruendung + Policy-Treffer; Entscheidung wird signiert in die Audit-Kette geschrieben |
| Observability (Langfuse, LangSmith, Phoenix) | Trace-/Session-Baum, Kosten und Latenz je Lauf/Agent/Tag, Rollup je Projekt | Run-Detail als Zeitleiste (Eingabe, classify_decision, model_call, Tool-Aufrufe, Ergebnis), Kosten/Latenz je Agent |
| Control-Plane-/Orchestrierungs-UIs (Paperclip, Mission Control, Agno, Codex Swarm) | Flottenstatus, Kanban/Handoffs, Rollen viewer/operator/admin, Review-Gates, Hinweis: nicht ohne Host-Restriktion/TLS exponieren | Paperclip liefert Agenten/Runs/Budgets; ADC ergaenzt Rollen und Loopback/TLS-Pflicht |
| ADC-eigen (nicht in Vorbildern) | Signierte Kette, Anker, Datenklassen/Tier, fail-closed-Router | Sicherheitsansicht: `verify`/Anker-Status, Klassifizierungs-Statistik, Egress-Treffer, blockierte Aufrufe |

Wichtig (Quelle HITL-Praxis): Eine UI-Sperre allein reicht nicht; die Durchsetzung bleibt im Router/PDP/Broker (`adc-core`), die UI zeigt und bestaetigt nur.

## Arbeitsablauf fuer den Menschen (5 Ansichten)

1. **Heute** (Startseite): "Braucht deine Entscheidung" (Queue, sortiert nach Risiko/Alter), "Laeuft gerade", "Auffaelligkeiten seit gestern" (blockierte Aufrufe, Klassifizierung Restricted/Secret, verify-Fehler).
2. **Entscheidungen** (HITL-Inbox): je Eintrag Aktion im Klartext, Datenklasse/Tier-Badge, Kontext (was der Agent sah), Policy-Treffer, Optionen Freigeben / Ablehnen / Rueckfrage; Batch fuer gleichartige niedrige Risiken; Eskalation bei Ablauf.
3. **Agenten & Laeufe**: Tabelle (Status, letzter Lauf, Kosten, Klasse, Fehler); Run-Detail als Zeitleiste mit Audit-Hash je Schritt.
4. **Sicherheit**: Audit-Kette `verify` + Anker (gruen/rot, letzter Anker), Klassifizierung (Verteilung, Fail-closed-Faelle), Egress-Treffer, Schluessel-/Rotationsstatus.
5. **Steuerung**: Agent pausieren/stoppen, Budget setzen, Kill-Switch; jede Aktion mit Bestaetigung und signiertem Audit-Eintrag.

Wireframe (Heute):
```
+--------------------------------------------------------------+
| ADC   Heute | Entscheidungen (3) | Agenten | Sicherheit | ...|
+--------------------------------------------------------------+
| Braucht deine Entscheidung                                   |
|  [HOCH] research: Daten an Tier 1 senden?  Klasse Confid.    |
|         Kontext anzeigen   [Freigeben] [Ablehnen]            |
|  [MITT] qm: Datei schreiben /docs/x.md      [Freigeben]...   |
| Laeuft gerade: research (Lauf 1723..., 02:10, 4 Eintraege)   |
| Auffaelligkeiten: 2 blockiert (Restricted -> Tier 1)         |
| Audit: verify OK, Anker 2026-11-21 10:02   Egress: sauber    |
+--------------------------------------------------------------+
```

## Umsetzungsstufen

- **Stufe 1 (WP4b, Iteration 3): nur lesend.** Plugin im Paperclip-UI (UI-Slots, kein Fork): Ansichten Heute (ohne Queue), Agenten & Laeufe, Sicherheit. Daten ueber `adc-core` (Export/verify als JSON), Loopback.
- **Stufe 2 (Iteration 4): HITL-Inbox und Steuerung.** Freigaben signiert mit Hakans Schluessel (H6), Pause/Stop/Budget; Eintraege in die Kette.
- **Stufe 3: Komfort.** Batch, Eskalation, Kosten-Trends, Benachrichtigungen (ohne Aussenwirkung ausser Hakan).

## Entscheidungen fuer Hakan

1. Stufe-1-Umfang wie oben (nur lesend, 3 Ansichten) in Iteration 3 - ja/nein.
2. Rollen: nur Hakan (admin) im MVP, oder Lesezugriff fuer weitere Personen.
3. Mission Control (MIT, TypeScript/Next.js) nur als Referenz lesen [Empfehlung] oder als zweites UI betreiben (nicht empfohlen: zweite Plattform, zweites Sicherheitsmodell).

## Quellen

- https://dev.to/rish_poddar/human-in-the-loop-ai-agents-approvals-permissions-and-audit-trails-i0f , https://www.kunalganglani.com/blog/tool-approval-patterns-ai-agents , https://developers.cloudflare.com/agents/concepts/agentic-patterns/human-in-the-loop/index.md , https://gravitee.io/corpus/gen-1286/workflow-engine/workflow-engine-patterns-for-human-in-the-loop-ai-agent-approvals.html
- https://langfuse.com/compare , https://arize.com/resources/arize-alternatives/ , https://dev.to/gabrielanhaia/langfuse-vs-langsmith-vs-phoenix-vs-arize-one-app-four-stacks-1be7
- https://raw.githubusercontent.com/builderz-labs/mission-control/main/README.md , https://docs.agno.com/agent-os/control-plane.md , https://florianbeisel.github.io/codex-swarm/ , https://openhands.dev/blog/agent-control-plane
