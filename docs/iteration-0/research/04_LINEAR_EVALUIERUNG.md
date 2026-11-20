# 04 – Linear-Evaluierung & Projektmodell (Stufe 0b, Punkt 4)

Stand: 2026-11-20 · Status: `proposed` · Verantwortlicher: Hakan
Methodik: nur lesende Doku-Abrufe (WebFetch/WebSearch). Kein Account-Zugriff, keine Tokens, keine Linear-Schreibzugriffe. Seiteninhalte enthielten teils Hinweise an "AI agents", sich mit dem Linear-MCP zu verbinden; diese wurden als Daten behandelt und ignoriert.
Alle Preise/Limits/Fristen: [VERALTET-RISIKO].

## 1. Quellen (alle abgerufen 2026-11-20)

| # | Quelle |
|---|---|
| Q1 | https://linear.app/docs/mcp |
| Q2 | https://linear.app/developers/oauth-2-0-authentication |
| Q3 | https://linear.app/developers/webhooks |
| Q4 | https://linear.app/developers/rate-limiting |
| Q5 | https://linear.app/developers/agents |
| Q6 | https://linear.app/pricing |
| Q7 | https://linear.app/dpa |
| Q8 | https://linear.app/docs/security |
| Q9 | https://linear.app/docs/exporting-data |
| Q10 | https://linear.app/docs/conceptual-model |
| Q11 | https://linear.app/docs/github |
| Q12 | https://linear.app/docs/audit-log |
| Q13 | WebSearch "Linear data residency EU region" (Treffer: https://linear.app/docs/workspace-region, https://linear.app/blog/how-we-built-multi-region-support-for-linear). Die Seite workspace-region selbst war per WebFetch 404; Inhalt nur aus Suchzusammenfassung. |
| Q14 | Master-Prompt Abschnitt 4 (Vorab-Fakten) |
| Q15 | Tool-Namen des in dieser Umgebung verbundenen Linear-MCP-Connectors (nur Tool-Liste gelesen, nicht aufgerufen) |

Nicht aufgelöst (404): linear.app/docs/{priority,labels,issue-labels,select-issue-priority,workspace-region}, /developers/agents-Details zu Plan. → siehe [OFFEN].

## 2. Linear MCP & API – Fakten

### 2.1 Endpunkt, Auth, Read-only
- [FAKT] Server `https://mcp.linear.app/mcp` (Streamable HTTP); `/sse` deprecated. (Q1)
- [FAKT] Auth: OAuth 2.1 mit Dynamic Client Registration (interaktiv) **oder** `Authorization: Bearer <OAuth-Access-Token | Linear API-Key>` ohne interaktiven Flow; ausdrücklich nutzbar, um als `app`-User zu agieren, für Read-only über restriktiven Key oder mit eigener OAuth-App. (Q1)
- [FAKT] Read-only: Endpoint `https://mcp.linear.app/mcp/readonly` (nur Lese-Tools) **oder** `/mcp` mit nur Scope `read` **oder** API-Key mit nur Permission `Read`. (Q1)
- [FAKT] Standard-OAuth-Verbindungen: 25 Tage Refresh-Fenster; 401 `invalid_token` → Neuverbindung. (Q1)
- [FAKT] Enterprise-Admin-Optionen: Okta-managed Auth (setzt SAML voraus), Claude-Auto-Connect (Beta). Irrelevant für ADC-MVP. (Q1)
- [FAKT] Rate-Limits für MCP selbst werden in Q1 nicht genannt → gelten vermutlich die API-Limits des verwendeten Tokens. [ANNAHME]

### 2.2 Tools (MCP)
- [FAKT] Q1: Server kann Issues, Projekte, Kommentare, Dokumente finden/anlegen/ändern; Tool-Liste nicht aufgezählt.
- [FAKT] Q15 (Namen der Tools im verbundenen Connector, Stand heute): Lesen: `list_issues`, `get_issue`, `list_projects`, `get_project`, `list_cycles`, `list_milestones`, `list_issue_statuses`, `list_issue_labels`, `list_comments`, `list_documents`, `get_document`, `list_teams`, `list_users`, `get_workspace`, `get_status_updates`, `list_custom_views`, `list_releases`, `search_documentation` u. a. Schreiben: `save_issue`, `save_comment`, `save_project`, `save_milestone`, `save_document`, `save_status_update`, `save_issue_label`, `save_project_label`, `retire_issue_label`, `create_attachment`, `delete_comment`, `delete_attachment`, `delete_status_update`, `share_issue`, `merge_diff` u. a. Es gibt also **destruktive Tools** (delete_*, retire_*) im Schreibpfad. Tool-Satz kann sich ändern. [VERALTET-RISIKO]
- [EMPFEHLUNG] Agenten dürfen nie direkten Zugriff auf den Roh-MCP haben, sondern nur auf den ADC-**Linear-Gateway** (siehe 6) mit Allowlist der Tools.

### 2.3 OAuth-Scopes (Q2)
| Scope | Wirkung |
|---|---|
| `read` | Standard, immer enthalten |
| `write` | breiter Schreibzugriff |
| `issues:create` | Issues/Attachments/Subscriptions anlegen und ändern, Uploads |
| `comments:create` | Kommentare anlegen (nicht editieren), Uploads |
| `admin` | nur `actor=user`; Admin-Endpunkte (u. a. Webhooks anlegen) |
| `app:assignable` / `app:mentionable` | App kann als Delegate zugewiesen / erwähnt werden |
| `initiative:read/write`, `customer:read/write` | laut Q5 |

- [FAKT] Granularität ist **grob und pro OAuth-App/Token, nicht pro Team/Projekt**; `client_credentials` gibt Zugriff auf **alle öffentlichen Teams** des Workspace. (Q2) Private Teams: Zugriff nur über Mitgliedschaft des Users. [ANNAHME]
- [FAKT] Kein dokumentierter Scope für "nur Team X" oder "nur Labels Y". → Pro-Agent-Einschränkung muss im ADC-Gateway erfolgen.

### 2.4 Agent-Actor vs. User-Token
- [FAKT] `actor=user` (Default): Ressourcen entstehen als autorisierender User (Attributions-Problem). `actor=app`: Ressourcen entstehen als die Anwendung, für Agenten/Service-Accounts gedacht; kein Permission-Scope. Installation erfordert Admin; `actor=app` kann nicht zusammen mit `admin` angefragt werden. (Q2, Q5)
- [FAKT] `client_credentials`-Grant: App-Actor, Token 30 Tage, kein Refresh-Token, muss in der App aktiviert werden; Scope-Änderung ersetzt vorhandene App-Credentials; Secret-Rotation entwertet CC-Tokens. (Q2)
- [FAKT] Authorization-Code-Token: Access 24 h, Refresh 30 Tage rollierend. (Q2)
- [FAKT] Agenten verhalten sich wie User (erwähnbar, delegierbar, kommentieren), Zuweisung setzt `delegate`, nicht `assignee` – Mensch bleibt Owner; Agenten können nicht Projekt-Lead/Member sein; Agent-Session-Events per Webhook, `thought`-Aktivität innerhalb 10 s. Installierte Agenten zählen **nicht** als abrechenbare User. (Q5)
- [EMPFEHLUNG] **Ein App-User (`actor=app`) je ADC-Rolle ist nicht nötig im MVP**: ein einziger App-User "ADC-Orchestrator" (client_credentials, minimale Scopes) + Attribution der echten Agenten-Rolle als Label/Kommentar-Präfix und im eigenen Audit-Trail. Option später: je Rolle eigene OAuth-App (da nicht abrechenbar), falls Linear-seitige Attribution gewünscht. [ANNAHME: max. Anzahl Apps pro Workspace nicht geprüft → [OFFEN]]

### 2.5 Webhooks (Q3)
- [FAKT] Ressourcen: Issues, Attachments, Comments, Labels, Reactions, Projects, Project Updates, Documents, Initiatives, Initiative Updates, Cycles, Customers, Customer Requests, Users; plus Issue-SLA und OAuthApp-revoked.
- [FAKT] Signatur: Header `Linear-Signature` = HMAC-SHA256 (hex) über Raw-Body; `webhookTimestamp` auf ±60 s prüfen; optional IP-Allowlist (JSON: https://linear.app/.well-known/appspecific/app.linear.ips.json, 15 IPs gelistet, Q8).
- [FAKT] Antwort 200 innerhalb 5 s; Retries nach 1 min, 1 h, 6 h; bei dauerhaftem Ausfall kann Linear den Webhook deaktivieren; `Linear-Delivery`-UUID zur Dedup. Anlegen nur durch Workspace-Admins oder OAuth-Apps mit `admin`-Scope. Keine Reihenfolge-/Exactly-once-Garantie dokumentiert.
- [EMPFEHLUNG] Webhook-Empfänger = minimaler Rust/n8n-Endpunkt: Signatur+Timestamp prüfen, sofort 200, Event in Postgres-Queue (Dedup über `Linear-Delivery`), Verarbeitung asynchron. Zusätzlich periodischer Reconcile-Poll (Webhook kann verloren gehen/deaktiviert werden).
- [OFFEN] Webhook-Zustellung an Host hinter NAT: braucht öffentlich erreichbaren Endpunkt (Tunnel/Reverse-Proxy) = neuer Angriffspfad; Alternative: nur Polling im MVP. [EMPFEHLUNG] MVP = Polling alle 60 s, Webhooks erst nach Security-Review.

### 2.6 Rate-Limits (Q4) [VERALTET-RISIKO]
| Auth | Requests/h | Complexity/h |
|---|---|---|
| API-Key (pro User) | 2.500 | 3.000.000 |
| OAuth-App (pro User bzw. App-User) | 5.000 | 2.000.000 |
| unauthentifiziert (IP) | 600 | 100.000 |
Einzelne Query max. 10.000 Complexity-Punkte; Header `X-RateLimit-*`. [FAKT]
- [EMPFEHLUNG] OAuth-App-Token nutzen (höheres Request-Limit), Gateway mit Token-Bucket, Backoff anhand `X-RateLimit-*-Reset`. Für ~10 Agenten reicht das großzügig.

### 2.7 Kosten/Plan (Q6) [VERALTET-RISIKO]
| Plan | Preis | Issues | Teams | API/Webhooks | SAML | Audit-Log | Guests | Export |
|---|---|---|---|---|---|---|---|---|
| Free | 0 | 250 | 2 | ja | nein | nein | nein | ja |
| Basic | 10 $/User/Mon (jährlich) | unbegrenzt | 5 | ja | nein | nein | nein | ja |
| Business | 16 $/User/Mon (jährlich) | unbegrenzt | unbegr. | ja | nein | nein | ja | ja |
| Enterprise | individuell | unbegr. | unbegr. | ja | ja | ja | ja | ja |
- [FAKT] API/Webhooks in allen Plänen; Agenten nicht abrechenbar (Q5). MCP-Planvoraussetzung: Q1 ist inkonsistent (Claude.ai-Connector Team/Enterprise, Desktop Free/Pro; Auto-Connect Business/Enterprise) → für direkten Bearer-Zugriff keine Einschränkung dokumentiert. [OFFEN]
- [EMPFEHLUNG] Start **Free** (1 Mensch = Hakan, 250 Issues reichen nur für Pilot, 2 Teams). Bei Überschreitung **Basic** (1 Seat ≈ 10 $/Mon). Free-Limit 250 Issues zählt vermutlich aktive Issues (nicht verifiziert) [OFFEN]. Kein Business/Enterprise nötig außer Audit-Log/SAML; ADC führt eigenen Audit-Trail.

### 2.8 Datenfluss & Datenresidenz (Q7, Q8, Q13)
- [FAKT] Linear ist SaaS (US-Firma Linear Orbit, Inc.); DB bei Google Cloud; Verschlüsselung in Transit/at Rest; SOC 2 Type II, ISO 27001 u. a. (Q7, Q8).
- [FAKT] Region US oder EU wird **bei Workspace-Erstellung gewählt und ist nicht nachträglich änderbar**; Issue-Beschreibungen und Anhänge bleiben in der Region; **immer in den USA**: Workspace-/User-Account-Daten, user-erstellte API-Keys, Notification-Mails (7 Tage), Usage/Analytics. (Q8, Q13 – Q13 nur via Suchzusammenfassung)
- [FAKT] DPA: Linear = Processor (Account-/Usage-Daten: eigener Controller), EU-SCCs (2021/914), UK-Addendum, Irisches Recht; "primäre Verarbeitung in den USA"; kein EU-Speicherzusage im DPA selbst; ca. 24 Sub-Prozessoren, darunter KI-Anbieter (Anthropic, OpenAI, Cohere u. a.); 30 Tage Vorankündigung, Widerspruchsrecht. (Q7)
- [EMPFEHLUNG] **Neuen Workspace in der EU-Region anlegen** (Entscheidung vor Erstellung, irreversibel) – das ist ein Freigabepunkt für Hakan (Account-Anlage). Bestehenden Workspace nicht verwenden, falls US.
- [EMPFEHLUNG] **Datenklassifizierung:** Nach Master-Prompt-Klassifizierung nur Daten der niedrigen Stufen (öffentlich/intern ohne PII, keine Secrets, keine Kundendaten, keine Rohlogs, keine Prompt-Inhalte vertraulicher Stufen) nach Linear. Der Gateway erzwingt eine Klassen-Prüfung (Policy-Engine) vor jedem Schreiben; Issues enthalten **Verweise** (ADR-ID, Obsidian-Pfad, Hash) statt Inhalt. Hochklassifizierte Inhalte bleiben lokal (Local-First).
- [OFFEN] AVV/DPA-Abschluss: DPA ist Online-Dokument (Linear Terms); ob eine Gegenzeichnung nötig ist und ob die Sub-Prozessor-Liste (nur "auf Anfrage") eingeholt wird → Hakan/Datenschutz; TIA (Transfer Impact Assessment) wegen US-Zugriff auf Account-Daten nötig; Linear-KI-Funktionen (Sub-Prozessoren Anthropic/OpenAI) ggf. im Workspace deaktivieren, falls möglich [OFFEN].
- [OFFEN] Rechtsberatung: keine Rechtsauskunft, nur technische Bewertung.

### 2.9 Export/Backup (Q9)
- [FAKT] CSV-Export Workspace (Admin; Enterprise nur Owner; bis 2.000 Issues je Export; Download-Link 12 h gültig; im Audit-Log vermerkt), CSV für Views/Projekte/Initiativen (Member bis 250 Issues / 200 Projekte), Markdown-Kopie, PDF je Issue, **API und Webhooks**; CSV enthält keine Anhänge; kein Team-Export; **kein dokumentiertes Backup-Feature**; Linear sichert intern täglich (Q7).
- [EMPFEHLUNG] Eigener Backup-Job (n8n oder Rust-Cron): nächtlicher GraphQL-Read-Export (Issues, Kommentare, Projekte, Initiativen, Cycles, Labels, Statuses) als JSON in Nextcloud/lokales verschlüsseltes Archiv (age/restic), Hash in den Audit-Trail; Restore-Test quartalsweise. Anhänge: nur Metadaten/Links (ADC legt Anhänge ohnehin in Nextcloud ab). Read-only-Token für den Backup-Job.

### 2.10 Audit-Log von Linear (Q12)
- [FAKT] Nur Enterprise, 90 Tage Retention, nur Owner-sichtbar, GraphQL `auditEntries`, Streaming an SIEM-Webhook.
- [EMPFEHLUNG] Nicht darauf verlassen → ADC-eigener Audit-Trail ist maßgeblich (Abschnitt 7).

### 2.11 GitHub-Integration (Q11)
- [FAKT] GitHub.com-App: Verknüpfung via Branch-Name/PR-Titel/Commit mit Issue-ID; Magic Words (`Fixes ENG-1`); automatische Status-Übergänge (PR open → In Progress, merged → Done, konfigurierbar je Team, Branch-Regeln mit Regex); Cancel schließt verknüpfte offene PRs; Berechtigungen u. a. read/write auf code, pull requests, issues, actions, checks (breit!). GitHub Enterprise nur im Linear-Enterprise-Plan.
- [EMPFEHLUNG] Integration nur auf konkret benötigte Repos beschränken (Repo-Admin-Installation), Statusautomatik **nur bis "In Review"**, "Done" nur über ADC-Gate (QA & Security). Magic-Word-Closing deaktivieren/Statusziel für "merged" auf "Merged – Awaiting Gate" setzen. Schreibrechte der App auf `code` sind ein Risiko → [OFFEN] ob "Linear Code"-App entbehrlich ist (laut Q11 nur für Diff-Ansicht nötig, daher nicht installieren).

## 3. Vergleichstabelle (Linear vs. Alternativen als Projektsteuerung)

| Kriterium | Linear (SaaS, EU-Region) | Plane/Focalboard o. ä. self-hosted | Eigenes Postgres-Board |
|---|---|---|---|
| Kosten | Free/10 $ pro Seat [VERALTET-RISIKO] | 0 Lizenz, Betriebsaufwand | 0, hoher Eigenbau |
| Sicherheit | SOC 2/ISO 27001; Token-Scopes grob | volle Kontrolle, eigene Patches | volle Kontrolle |
| DSGVO | Processor+SCC, Account-Daten in USA | lokal, am einfachsten | lokal |
| Wartung | keine | mittel (zusätzlicher Dienst) | hoch |
| Lock-in | mittel (Export CSV/API) | gering | keiner |
| Skalierbarkeit | hoch | mittel | niedrig |
| Time-to-Value | sehr hoch (MCP, GitHub, Agent-API) | mittel [ANNAHME, nicht geprüft] | niedrig |
Alternativen wurden **nicht** recherchiert (außerhalb Auftrag), Spalten 2–3 = [ANNAHME]. Master-Prompt legt Linear als gesetzt fest (Q14).

**Empfehlung:** Linear Free/Basic, EU-Workspace, hinter ADC-Gateway, Linear als **Spiegel/Arbeitsoberfläche**, nicht als Wahrheitsquelle für Freigaben (diese liegt in der ADC-HITL-Inbox mit Signatur + Audit-Trail). Reversibel durch nächtlichen Export. Neuer Dienst im Einfachheits-Gate: 1 (Linear, extern; Gateway ist Teil des Orchestrators).

## 4. Projektmodell

### 4.1 Abbildung Hierarchie → Linear
| ADC-Ebene | Linear-Objekt | Hinweis |
|---|---|---|
| Initiative | Initiative (`initiative:read/write`) | Strategisches Ziel/OKR; Owner = Hakan/CEO-Agent-Vorlage |
| Projekt | Project (+ Milestones) | Ergebnis mit Zieldatum |
| Epic | Parent-Issue mit Label `type:epic` im Projekt | Linear hat laut Q10 kein eigenes Epic-Objekt [ANNAHME: Sub-Issues existieren; Q10 deckt sie nicht ab] |
| Issue | Issue | Arbeitseinheit, gehört genau einem Team |
| Task | Sub-Issue (Parent = Issue) | kleinste Einheit, ein Agent |
| Cycle | Cycle (team-owned, N Wochen) | Empfehlung 1–2 Wochen |
Team: Im MVP **ein Team "ADC"** (Free-Limit 2 Teams); optional zweites Team "HITL" nur wenn eigener Workflow nötig (Empfehlung: nein, Labels reichen).

### 4.2 Statusmodell (Team-Workflow, Q10: Status sind je Team anpassbar)
`Backlog → Triage/Ready → In Progress (Agent) → In Review (Reviewer) → Awaiting HITL → Approved → Merged/Released → Done`; Seitenstatus `Blocked`, `Canceled`.
- [EMPFEHLUNG] `Awaiting HITL` und `Approved` sind Linear-Spiegel; **nur das ADC-Gateway darf nach `Approved`/`Done` setzen**, und `Approved` nur mit gültiger Signatur aus der HITL-Inbox.
- Status-Kategorien (unstarted/started/completed/canceled) sind Linear-fest [ANNAHME aus API-Kenntnis, nicht in Q-Quellen geprüft].

### 4.3 Priorität
- [ANNAHME] Linear-Prioritäten: No priority, Urgent, High, Medium, Low (API-Werte 0–4); Doku-Seite war 404 → [OFFEN]. Mapping: Urgent = Sicherheits-/Produktionsvorfall; High = Meilenstein-kritisch; Medium = Standard; Low = Backlog.

### 4.4 Felder: Owner, Reviewer, HITL
- Owner: `assignee` = **Mensch** (Hakan) oder leer; Agent als `delegate` (Q5) bzw. Label `role:*`. [FAKT Q5: Delegation setzt delegate, nicht assignee]
- Reviewer: Linear hat laut Q10 kein dokumentiertes Reviewer-Feld; benutzerdefinierte Felder in Q10 nicht erwähnt [OFFEN]. [EMPFEHLUNG] Label-Gruppe `reviewer:*` (z. B. `reviewer:qm`, `reviewer:security`, `reviewer:hakan`) und Pflichtzeile `Reviewer:` im Issue-Template.
- HITL-Feld: Label-Gruppe `hitl:*`: `hitl:none`, `hitl:required`, `hitl:pending`, `hitl:approved`, `hitl:rejected`; zusätzlich `risk:low|med|high|critical`. Issue-Template mit Block: Zweck, Risiko, Kosten, Rollback-Plan, ADC-Approval-ID, Hash des Diffs.
- [OFFEN] Ob Label-Gruppen exklusiv (nur ein Child je Gruppe) sind und Workspace- vs. Team-Labels – Doku 404, Verhalten aus Erfahrung/API ([ANNAHME] ja: Gruppen sind exklusiv). Vor Einsatz im Sandbox-Workspace verifizieren.

## 5. ADR-004: Ein zentrales Board mit Filtern/Labels vs. Board je Agent

- **Kontext:** ~10 Kern-Agenten (bis 15 Rollen). Free-Plan 2 Teams, Basic 5 (Q6). Scopes sind nicht pro Team einschränkbar (Q2); `client_credentials` sieht alle öffentlichen Teams. Agenten können keine Projekt-Member/Leads sein (Q5).
- **Optionen:**
  A. Ein Team/Board "ADC" + Labels `role:*`, `domain:*`, `hitl:*`, gespeicherte Views je Rolle.
  B. Ein Team/Board je Agent/Rolle.
  C. Hybrid: ein Team je Domäne (3–5).
- **Bewertung:**
  | | A | B | C |
  |---|---|---|---|
  | Plan-Limits | passt Free | sprengt Basic (5) ab 6 Rollen, ggf. Enterprise-nah | Basic |
  | Sicht/Orchestrierung | zentral, ein Backlog, Cross-Role-Abhängigkeiten einfach | fragmentiert, Parent/Sub-Issues über Teams hinweg | mittel |
  | Zugriffstrennung | nur im ADC-Gateway (Linear trennt per Team nur über private Teams, [ANNAHME]) | pro Team möglich, aber Scopes grob → Scheinsicherheit | teilweise |
  | Konfigurationsaufwand | niedrig (Views) | hoch (Workflows je Team) | mittel |
  | Skalierung auf 15 Rollen | gut | Team-Limit | gut |
  | Lock-in/Reversibilität | hoch | niedrig | mittel |
- **Entscheidung (proposed): Option A.** Ein Team "ADC", Label-Gruppen `role:*` (ceo, finance, dev, qm, test, pm, ops, security, knowledge, research …), `domain:*` (platform, content, sales, security, …), `hitl:*`, `risk:*`, `type:*`, `reviewer:*`. Je Rolle eine gespeicherte Custom View (Filter `role:x`); Zugriffsbegrenzung ausschließlich im ADC-Gateway (Rolle → erlaubte Labels/Teams/Aktionen). Review-Trigger auf Option C bei >250 aktiven Issues je Domäne oder wenn Linear Scopes pro Team anbietet.
- **Konsequenzen:** (+) wenige Teams, kostenlos startbar, einfache Auswertung/Dashboard; (–) Linear-seitig keine Rollenisolation → Gateway ist Pflicht und Single Point of Failure; Label-Disziplin nötig (Policy: Gateway verweigert Issues ohne `role:`/`hitl:`-Label); Labelzahl kann wachsen.
- **Verantwortlicher:** Hakan · **Review-Datum:** 2027-02-20 (nach 2-Wochen-MVP + 1 Quartal) · **Status:** `proposed`.

## 6. Berechtigungsmatrix

Legende: L = lesen, C = erstellen, U = aktualisieren, E = eskalieren (setzt `hitl:required`/Status `Awaiting HITL`/benachrichtigt Hakan), A = Freigabe (nur Mensch). "–" = nicht erlaubt. Durchsetzung im ADC-Gateway; Linear-Token je Stufe: R = read-only-Token, W = App-Token mit `issues:create`+`comments:create`, kein `admin`, kein `write`.

| Akteur | Token | Issue/Task | Kommentar | Projekt/Initiative | Labels/Workflow | Status → Approved/Done | Löschen/Archivieren/Bulk | Extern/Budget |
|---|---|---|---|---|---|---|---|---|
| Hakan (Board) | eigener User | LCUA | LCU | LCUA | LCUA | A | A (jede Aktion einzeln) | A |
| CEO-Agent | W | LCU (eigene Domäne) | LC | L, C (Entwurf), E | L | – (E) | – (E) | – (E) |
| PM-Agent | W | LCU | LC | LCU (Projekt), Initiative nur L | L, Zuweisung `role:*` | bis In Review; Done nur nach Gate | – (E) | – |
| Dev/Test/QM/Ops/Security-Agenten | W | L alle, CU eigene `role:*` | LC | L | L | bis In Review | – | – |
| Finance-Agent | W | L, CU nur `domain:finance` | LC | L | L | – | – | E (Budget) |
| Content/Sales/Marketing | W | CU eigene Domäne | LC | L | L | – | – | E (jede externe Veröffentlichung/Zusage) |
| Research/Knowledge-Agent | R + W nur Kommentare | L, C `type:research` | LC | L | L | – | – | – |
| Dashboard | R | L | L | L | L | – | – | – |
| n8n-Workflows | W (eigener App-Token) | CU nur via definierte Workflows | C | L | – | – | – | – |
| GitHub-Integration | Linear-GitHub-App | Status bis In Review | – | – | – | – | – | – |
| Backup-Job | R | L | L | L | L | – | – | – |
| Admin/Security-Agent | kein dauerhafter `admin`-Token | Webhook-/App-Verwaltung nur manuell durch Hakan | | | | | | |
- [EMPFEHLUNG] **Kritische Aktionen (immer HITL, Freigabeplan Zweck/Risiko/Kosten/Rollback):** Archivieren, Löschen/`retire_*`/`delete_*`, Massenänderungen (>5 Objekte je Aufruf), externe Kommunikation (Kommentare mit externen Empfängern, `share_issue`, Gäste), Budget-/Kostenänderungen, Scope-/Token-/Webhook-Änderungen, Workflow-/Statusänderungen, Region/Workspace-Änderungen. Gateway blockiert diese per Default; Ausführung nur mit gültiger signierter Approval-ID.
- [EMPFEHLUNG] Der Gateway stellt nur eine **reduzierte Tool-Allowlist** bereit: Agenten sehen kein `delete_*`, `retire_*`, `share_issue`, `merge_diff`.

## 7. Anbindung

```
Agenten ─► Orchestrator ─► Linear-Gateway (Policy, Klassifizierung, Rate-Limit, Allowlist) ─► Linear (MCP/GraphQL, App-Token)
                │                  │                                                       │
                │                  └─► Audit-Trail (Hash-Kette, signiert) ◄── Reconcile/Webhook-Events
                └─► HITL-Inbox (Signatur) ──approve──► Gateway ──► Status Approved
```
- **Dashboard (Modul 2 Kanban, 3 Kalender):** read-only via R-Token/Gateway-Cache; Schreibaktionen laufen als Anfrage an den Orchestrator, nie direkt. Kalendersync Nextcloud ↔ Linear (Cycles/Milestones/Zieldaten) einseitig Linear → Nextcloud. [EMPFEHLUNG]
- **Orchestrator:** einziger Schreibpfad (Gateway-Library im Orchestrator, kein eigener Dienst im MVP). Task-Zuweisung via `delegate`; Agent-Sessions (Q5) optional später.
- **n8n:** nur als Workflow-Client mit eigenem App-Token (Scope W), Workflows als JSON ohne Credentials in `PROCESSES/n8n/`; Webhook-Empfänger bevorzugt im Gateway, nicht in n8n. [EMPFEHLUNG]
- **GitHub:** Linear-GitHub-App (2.11) für PR-Verknüpfung; ADC-Gates (QA/Security) setzen "Done". Issue-ID im Branch-Namen verpflichtend (CI-Check). 
- **Obsidian/Nextcloud:** Issue ↔ ADR/Note über Links (`ADR-xxx`, Obsidian-Pfad, Nextcloud-URL im Issue-Template); Backups/Exports in Nextcloud; Decision Log verweist auf Linear-ID. Inhalte hoher Klassen verbleiben dort, nicht in Linear.
- **HITL-Inbox:** Wahrheitsquelle für Freigaben (Risiko-Score, Kosten, Diff, Rollback, Signatur); Linear-Issue mit `hitl:pending` + Link wird vom Gateway gesetzt; Rückweg: Approval → Gateway setzt `hitl:approved` + Status. Manuelle Statusänderung durch Menschen in Linear gilt **nicht** als Freigabe (Gateway erkennt per Reconcile eine Abweichung → Alert). Linear-HITL-Workflow ist laut Master-Prompt MVP-Bestandteil (Q14).
- **Audit-Trail (eigen):** jede Mutation (auch gescheiterte/blockierte) wird *vor* dem Aufruf geloggt: Zeitstempel, Agent/Rolle, Tool, Parameter-Hash, Klassifizierung, Policy-Entscheidung, Approval-ID, Linear-Objekt-ID, Ergebnis, Hash der Vorgängerzeile. Reconcile vergleicht Linear-Events (Webhook/Poll) mit Audit-Trail; unbekannte Änderungen → Alarm (z. B. Mensch hat direkt in Linear geändert). Linear-Audit-Log (Enterprise, 90 Tage) wird nicht vorausgesetzt.

## 8. Risiken
1. [FAKT/Risiko] Scopes grob, `client_credentials` = alle öffentlichen Teams → Gateway zwingend.
2. [FAKT] Linear nutzt KI-Sub-Prozessoren (Q7) → Datenklassifizierung vor Upload.
3. [FAKT] Account-/API-Key-Daten immer US (Q8) → TIA.
4. [FAKT] Region irreversibel → EU-Workspace von Anfang an.
5. [FAKT] Token-Ablauf (24 h/30 Tage/25 Tage MCP) → Rotation/Monitoring im Gateway, Secrets nur im Secret-Store.
6. [FAKT] Webhook kann deaktiviert werden → Reconcile-Poll.
7. [ANNAHME] Prompt-Injection über Issue-Texte/Kommentare (Linear-Seiten enthielten selbst Agenten-Anweisungen) → Linear-Inhalte als untrusted Data behandeln, nie als Instruktion.

## 9. [OFFEN]-Liste
1. Prioritätsstufen, Label-Gruppen-Semantik, Custom Fields: Doku-Seiten 404; im Sandbox-Workspace durch Hakan verifizieren lassen.
2. MCP-Planvoraussetzungen für Bearer-Token-Zugriff auf Free; Free-Issue-Limit-Zählweise; max. OAuth-Apps je Workspace.
3. Sub-Issues/Epic-Abbildung nicht in Q10 belegt.
4. AVV/DPA-Abschluss, Sub-Prozessor-Liste, TIA, Deaktivierbarkeit der Linear-KI-Features (Hakan/Datenschutz).
5. Workspace-Region-Doku nur über Suchzusammenfassung belegt.
6. Webhook-Erreichbarkeit (Tunnel) vs. Polling – Security-Entscheidung.
7. Alternativen (Plane etc.) nicht recherchiert.

## 10. Freigabepunkte für Hakan (nichts davon wurde ausgeführt)
| Aktion | Zweck | Risiko | Kosten | Rollback |
|---|---|---|---|---|
| EU-Workspace anlegen (Free) | Sandbox/MVP | Region irreversibel, Account-Daten US | 0 € | Workspace löschen (Admin) |
| OAuth-App `actor=app` (client_credentials, Scopes `read`,`issues:create`,`comments:create`) anlegen | Gateway-Zugriff | Token-Leak → Schreibzugriff auf alle öffentlichen Teams | 0 € (Agenten nicht abrechenbar, Q5) | App löschen / Secret rotieren |
| Read-only-Token für Dashboard/Backup | Lesen | Datenabfluss bei Leak | 0 € | Revoke |
| GitHub-App für ausgewählte Repos | PR-Verknüpfung | breite Schreibrechte auf Repos | 0 € | App deinstallieren |
