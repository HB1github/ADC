# Visuelle Arbeitsflächen für Mitarbeitende – Recherche und Umsetzungsvorschlag

Stand 2026-11-24 (Iteration 8). Auftrag: Wie bekommen Anwender **einfache, schöne, visuelle**
Werkzeuge mit Drag-and-Drop statt trockener Dashboards – und was davon ist für ADC mit seinen
Randbedingungen (VM offline, lokale Modelle, Klassengrenze vor dem Prompt, Audit-Pflicht)
realistisch?

Grundlage: die fünf neuen Dokumente in `~/Downloads/Recherche_AI` (`KI-Visuelle-Arbeitsflaechen-
Generative-UI.md`, `Dashboard_Design_Gem.md` (ODT), `Dashboard_Perp.docx`, `deepseek_text_*`,
`deepseek_markdown_*6ca7ee`) plus eigene Web-Recherche am 2026-11-24. Was ich nur aus den
Dokumenten habe und nicht selbst gegengeprüft habe, ist unten in §10 als solches markiert.

## 0. Kurzfassung

1. **Die Form ist entschieden, nicht mehr strittig:** keine Chat-Konsole und kein 30-KPI-Dashboard,
   sondern eine **Aufgaben-Arbeitsfläche** – links Kontext, Mitte vorbereitete Entscheidung, rechts
   Aktionen – plus ein Board für Zustände und ein Canvas für freie Arbeit.
2. **Der Protokollstand ist neu und für uns günstig:** AG-UI 1.0 (2026-09-30, MIT), A2UI 1.0
   (2026-11-11, Apache-2.0) und MCP Apps (Spez 2026-07-28) erlauben genau das, was ADC braucht:
   Der Agent schickt **strukturierte UI-Beschreibungen**, die App rendert nur **freigegebene
   Komponenten**. Kein Modell schreibt HTML.
3. **Wir müssen fast nichts einkaufen.** Die Paperclip-Oberfläche in der VM bringt React 19,
   Tailwind 4, `@dnd-kit/core` 6.3.1, `@dnd-kit/sortable` 10, `@assistant-ui/react` 0.15.22,
   `motion` 13, `cmdk` und `@base-ui/react` bereits mit. Drag-and-Drop und Thread-UI sind damit
   **ohne neue Abhängigkeit** baubar.
4. **Zwei Fallen sind konkret:** `tldraw` verlangt für Produktion einen Lizenzschlüssel (kommerziell
   kostenpflichtig), und `Budibase` hat 2026 mehrere unbehobene, teils unauthentifizierte
   RCE-/Auth-Bypass-Lücken gemeldet. Beides schließt Optionen aus, die in der Recherche
   unkritisch empfohlen werden.
5. **Vorschlag:** drei Oberflächen (Aufgaben-Arbeitsfläche, Freigabe-Board, Wissens-Canvas) auf
   **einem** A2UI-Komponentenkatalog, gebaut als Paperclip-Plugin – kein neuer Dienst, keine
   Cloud. Erste Scheibe: Freigabe-Board, 2–3 Tage. Siehe §8, ADR-0033, Prototyp in
   `docs/iteration-8/prototyp/arbeitsflaeche.html`.

## 1. Was „schön und bedienbar" belegbar heißt

Die Recherche-Dokumente argumentieren überzeugend, aber aus Erfahrung. Belastbarer Anker:

| Prinzip | Beleg | Folge für ADC |
|---|---|---|
| Ein Bildschirm, eine Aufgabe: Vorgang, Status, nächste Aktion – nicht 30 Kennzahlen | NN/g, *State of UX 2026*; NN/g *AI UX Debt* (Design-System + freigegebene Interaktionsmuster als Voraussetzung für KI-Oberflächen) | KPI-Sicht ist eine **eigene** Seite für Owner, nicht die Startseite für Mitarbeitende |
| KI muss als KI erkennbar sein | EU AI Act Art. 50, **gilt ab 2026-08-02**: Information spätestens bei der ersten Interaktion | Dauerhafter, nicht wegklickbarer Hinweis „KI-generiert" an jedem Entwurf – nicht nur im Footer |
| Vertrauen entsteht über Quellen und Unsicherheit, nicht über Prosa | NN/g *Explainable AI in Chat Interfaces* | Jede Aussage mit Quelle + Klasse; Unsicherheit als sichtbare Karte, nicht als Fließtext-Satz |
| Barrierefreiheit ab Tag 1: Tastatur, Screenreader, Kontrast | WCAG 2.2 AA, für öffentliche Stellen BITV 2.0 / EN 301 549 | Drag-and-Drop braucht **immer** eine Tastatur-/Button-Alternative; `@dnd-kit` bringt sie mit, `tldraw` nicht |
| Mikro-Interaktionen statt Spinner | Recherche-Dokumente, plausibel und deckungsgleich mit NN/g zu Fortschritt/Status | Schrittliste mit Häkchen aus echten Audit-Events (`run_start` → `classify_decision` → `model_call` → `run_end`) |

**Wichtig für die Ehrlichkeit:** „schön" ist keine messbare Größe. Messbar sind Aufgabe
(Sekunden bis zur Entscheidung), Fehlerquote, Abbruchrate und – als Stichprobe – subjektive
Bewertung. Diese Werte stehen in `PROCESSES/kpis.json` (Pilot A/B), nicht in einem Stimmungsbild.

## 2. Vier Ebenen, und wo ADC steht

```
Experience-Layer      Aufgaben-Arbeitsfläche · Board · Canvas · Chat   ← fehlt (nur Audit-Seite)
Generative-UI-Runtime A2UI-JSON → Allowlist-Katalog → Renderer         ← fehlt
Harness               Rollen, Klassen, Broker, Audit, HITL, Modelle     ← vorhanden und geprüft
Systeme               Obsidian-Vault, BPMN, Audit-DB, Ollama, Linear    ← vorhanden
```

Die Harness-Ebene ist unsere Stärke; die beiden oberen Ebenen fehlen. Genau deshalb wirken die
heutigen Oberflächen „trocken": Es gibt keine Experience-Schicht, die etwas anderes als Audit-Daten
zeigt.

## 3. Protokolle für generative Oberflächen (geprüft am 2026-11-24)

| Baustein | Stand | Lizenz | Für ADC |
|---|---|---|---|
| **AG-UI 1.0** | stabile Spez seit 2026-09-30; Event-Strom Agent → App (Messages, State, Tool-Calls, Generative UI); SDKs u. a. TypeScript, Python, .NET, **Rust** (`ag-ui` crate, `ag_ui::axum`) | MIT | **Ja.** Passt zu `adc-core`: Rust kann Events senden, ohne Node im Backend |
| **A2UI 1.0** | stabil seit 2026-11-11; Agent liefert deklaratives JSON, App rendert native Komponenten; Renderer für React/Angular/Lit/Flutter/SwiftUI; `@a2ui/react` + `@a2ui/web_core` auf npm; Community-Renderer auf shadcn-Basis | Apache-2.0 | **Ja, als Kern.** Erlaubt genau die Allowlist, die zu `ADR-0025` passt |
| **MCP Apps** | Erweiterung der MCP-Spez 2026-07-28: Tool verweist auf `ui://`-Ressource, Host rendert sie in **sandboxed iframe**; bidirektional (View darf Tools aufrufen) | Teil der MCP-Spez | **Später.** Sinnvoll, sobald ein Werkzeug seine eigene Ansicht mitbringt (z. B. Rechnungs-Split-View) |
| **assistant-ui** | React-Primitives für Threads/Karten; Runtime u. a. für Vercel AI SDK; **schon in Paperclip vorhanden** (0.15.22) | MIT | **Ja, sofort** – für den Chat-/Assistenz-Teil, ohne neues Paket |
| **Vercel AI SDK UI** | Streaming + Component Selection; „AI Elements" ist laut Sekundärquelle in Abkündigung (nicht gegengeprüft) | Apache-2.0 | Nur wenn wir Next.js einführen – nicht nötig |
| **Tambo** | React-SDK: Komponenten registrieren, Agent wählt aus; Streaming, State, MCP | MIT (Kern) | Alternative zu A2UI, aber jünger; kein Grund zu wechseln |
| **CopilotKit** | verbreitetes Framework, ~70 Standardkomponenten, Surfaces; treibt AG-UI | MIT (Kern), Cloud optional | Nicht nötig; AG-UI direkt reicht und bleibt schlanker |

**Konsequenz:** Wir brauchen kein Framework, sondern **ein JSON-Schema plus einen Renderer**
(A2UI) und **einen Event-Strom** (AG-UI). Beides ist spezifiziert, offen lizenziert und klein.

## 4. Interaktion: Drag-and-Drop und Canvas

| Bibliothek | Lizenz | Stärke | Haken |
|---|---|---|---|
| **`@dnd-kit/core` 6.3.1 / `sortable` 10** | MIT | Kanban, Listen, Datei-Zonen; Tastatur- und Screenreader-Support eingebaut | **bereits installiert**; für komplexe Canvas-Gesten nicht gedacht |
| **Pragmatic Drag and Drop** (Atlassian) | Apache-2.0 | nutzt native HTML5-DnD, sehr performant in großen Listen, framework-agnostisch | keine Sortable-Primitives; Accessibility-Paket separat |
| **React Flow 13 (`@xyflow/react`)** | MIT | Industriestandard für Knoten-Graphen, Release 2026-11-16 (Performance-Umbau); jede Node ist eine React-Komponente | **nicht installiert** (Vendoring in die offline VM nötig) |
| **tldraw SDK 4** | **Lizenzschlüssel nötig** | schönste Infinite-Canvas-Engine, Agent-/Workflow-Kits, Multiplayer self-hostbar | Produktion nur mit Key; kommerziell kostenpflichtig, Hobby-Lizenz behält Wasserzeichen → **für ein Kundenprodukt ein Kostenrisiko** |
| **Excalidraw** | MIT | freies Whiteboard, gut für Skizzen und Erklärbilder | kein Business-Canvas, wenig Struktur/Persistenz |

**Regel, die aus der Recherche folgt und die ich übernehme:** Jede Drag-and-Drop-Aktion ist **kein**
freier KI-Aufruf, sondern ein **definierter, protokollierter Zustandsübergang** (z. B.
`Karte → Spalte „Freigabe"` = `hitl_request`/`hitl_approved` mit Nonce). Damit ist Drag-and-Drop
auditierbar – und genau das ist unser Verkaufsargument gegenüber Retool & Co.

Praktisch heißt das: `@dnd-kit` für Boards und Zonen (vorhanden), React Flow nur wenn wir wirklich
einen Prozess-Editor für Power-User bauen (dann vendoring), tldraw gar nicht.

## 5. Fertige Werkzeuge – und warum die meisten für uns ausscheiden

| Werkzeug | Lizenz / Betrieb | Urteil für ADC |
|---|---|---|
| **AFFiNE** | Client MIT, **Backend/Server in Enterprise Edition**; selbst gehostet inzwischen mit Nutzergrenze (Sekundärquellen, nicht selbst geprüft) | Schöne Arbeitsfläche, aber Lizenzmodell unklar → nicht als Fundament |
| **AppFlowy** | AGPL-3.0, Self-Hosting über AppFlowy Cloud, kommerzielle Self-Host-Lizenz für Teams | AGPL ist für ein Produkt, das wir Kunden geben, erklärungsbedürftig |
| **Budibase** | Open Source, Self-Host | **Ausgeschlossen:** CVE-2026-35216 (unauthentifizierte RCE über Automations), CVE-2026-41428 (Auth-Bypass), CVE-2026-122247 (Tenant-Confusion → globaler Admin auf Single-Tenant-Instanzen). Drei Klassen von Lücken in einem Jahr |
| **ToolJet** | Community Edition **AGPL-3.0**, MCP-Server MIT | Technisch passend, Lizenz wie AppFlowy |
| **Sim** | Apache-2.0-Kern, Self-Host | Interessant als Agenten-Canvas für Power-User, kein Endanwender-Werkzeug |
| **Langflow / Dify** | MIT / modifizierte Apache-2.0 (kein Multi-Tenant-Hosting) | Baukästen für RAG-Profis, nicht für Mitarbeitende |
| **n8n** | **Sustainable Use License**, keine OSI-Lizenz; eigenes Hosting erlaubt, Weiterverkauf als Dienst nicht | Für interne Automatisierung okay, aber „Open Source" wäre eine Falschaussage |
| **Activepieces** | MIT-Kern | Sauberste OSS-Option, falls wir je einen visuellen Workflow-Editor brauchen |
| **Copilot Studio / SAP Joule / Retool / Figma Make** | kommerziell | Nur relevant, wenn der Kunde Microsoft bzw. SAP als Systemhaus hat – dann sind wir nicht die Plattform |

**Erkenntnis:** Die „schönen All-in-One-Workspaces" sind entweder lizenzkritisch (AFFiNE,
AppFlowy, ToolJet) oder sicherheitskritisch (Budibase). Für ein Produkt mit Kundendaten ist der
Eigenbau auf offenen Bibliotheken der kleinere Aufwand – und er ist der einzige Weg, die
Klassengrenze und das Audit in die Oberfläche zu bekommen.

## 6. Was ADC heute schon hat (geprüft, nicht angenommen)

In der VM (`~/paperclip/ui/package.json`, `node -v` → v20.19.2):

```
react 19.2.8 · react-dom 19.2.8 · tailwindcss 4.3.3 · motion 13.1.1 · lucide-react 1.48.0
@dnd-kit/core 6.3.1 · @dnd-kit/sortable 10 · @dnd-kit/utilities 3.2.2
@assistant-ui/react 0.15.22 · @base-ui/react 1.7 · cmdk 1.1.1
class-variance-authority · clsx · tailwind-merge · @tanstack/react-query 5
```

**Nicht** vorhanden: `recharts`, `@xyflow/react`, `zod`, `sonner`. Und: Die VM hat kein Internet,
also kommen neue npm-Pakete nur per Host-Download in die VM.

Plugin-Oberflächen, die wir schon nutzen: Seite (`/adc`), Dashboard-Widget, Sidebar-Link,
`usePluginData`/`usePluginAction`, Host-Navigation, Passkey-Freigabe (`ADR-0027`). Das Plugin
`apps/paperclip-plugin-adc` ist der natürliche Ort für die Experience-Schicht: **kein neuer
Dienst**, keine Netzwerkfreigabe, gleiche Anmeldung.

## 7. Empfehlung: drei Oberflächen, ein Katalog

**G0 – A2UI-Komponentenkatalog (die Grundlage, ~1 Tag).**
Ein JSON-Schema mit genau den Bausteinen, die ADC erlaubt: `Card`, `DecisionList`, `CheckItem`
(mit `ok`/`warn`/`blocked`), `SourceChip` (Pfad + Klasse + Datum), `ActionBar`, `ProgressSteps`,
`FieldTable`, `Diff`, `ApprovalGate`, `Timeline`. Renderer mappt ausschließlich darauf; unbekannte
Komponente = Anzeigefehler, **nie** freies HTML. Der Katalog erbt die Klassengrenze: Ein
`SourceChip` über `Confidential` wird für Rollen ohne Freigabe nicht gerendert, sondern als
„gesperrt" gezählt.

**W1 – Aufgaben-Arbeitsfläche (~3–4 Tage).**
Links Kontext (Dokumente, Vorgang, Historie), Mitte Entscheidung (Prüfpunkte, Abweichungen,
Konfidenz), rechts Aktionen (`Freigeben`, `Rückfrage`, `Eskalieren`) und ein Fortschritt aus echten
Audit-Events. Datei-Dropzone startet einen Task über den Worker. Das ist Pilot A und B.

**W2 – Freigabe-Board (erste Scheibe, gebaut: `src/ui/board.tsx`, Seite `/adc-board`).**
Kanban aus dem HITL-Bestand: `Prüfen` → `Freigabe` → `Eskalation`. Ziehen einer Karte ist der
signierte Freigabeschritt (Passkey/Token wie heute), Zurückziehen ist erlaubt, solange nicht
signiert. Zeigt oben `verify`-Status der Kette – Vertrauen ohne Extra-Klick.

**W3 – Wissens-Canvas (~4–5 Tage).**
Dokumente/Notizen als Karten auf einer Fläche, Ziehen in eine Frage-Zone startet `brain.search`
mit Rollenfreigabe; Antwort erscheint als Kartenstapel mit Quellen. Braucht kein tldraw: `@dnd-kit`
plus absolute Positionierung reicht für den Nutzen; ein echtes Canvas ist erst bei freiem Skizzieren
nötig.

**Was wir bewusst nicht bauen:** ein KPI-Dashboard als Startseite (das ist die Sicht des Owners,
eigene Seite), einen freien HTML-Generator, einen zweiten Workflow-Editor neben BPMN.

Die Entscheidung selbst steht in `DECISIONS/ADR-0033-experience-schicht-paperclip-a2ui.md`
(Status `proposed`, braucht Hakan).

## 8. Erste Scheibe im Detail (W2)

Dateien:
- gebaut: `apps/paperclip-plugin-adc/src/ui/board.tsx` – Board mit HTML5-DnD (3 Spalten, Karten mit
  Klasse, Alter, Vorgang, Betrag; Tastatur-Alternative über „Verschieben nach …"-Menü).
- `apps/paperclip-plugin-adc/src/ui/catalog.ts` – G0-Katalog (Typen + Renderer), damit W1/W2/W3
  dieselben Bausteine nutzen.
- `apps/paperclip-plugin-adc/src/worker.ts` – zwei neue Aktionen: `hitl-list` (liest offene
  Anfragen aus der Audit-Kette) und `hitl-decide` (ruft `adc-core approve` mit Token; schreibt
  `hitl_approved`/`hitl_rejected`).
- `docs/iteration-8/prototyp/arbeitsflaeche.html` – klickbarer Prototyp (dieser Commit), damit
  Form und Ton vor der Implementierung entschieden werden können.

Abnahmekriterien:
1. Eine Karte lässt sich per Maus **und** per Tastatur verschieben; jede Verschiebung erzeugt genau
   einen Audit-Eintrag.
2. Ohne gültiges Token bleibt die Karte in `Prüfen` und es erscheint ein Grund – kein stiller
   Erfolg, kein stiller Fehler.
3. Die Seite zeigt `verify`-Status; bei gebrochener Kette ist das Board **gesperrt** (fail-closed).
4. Kontrast ≥ 4.5:1, Fokusring sichtbar, keine Information nur über Farbe.
5. Ein Satz am Entwurf sagt, dass die Vorbereitung von KI stammt (Art. 50).

## 9. Risiken und offene Punkte

| Risiko | Wirkung | Gegenmittel |
|---|---|---|
| `tldraw`-Lizenz | Kosten pro Kunde oder Wasserzeichen | nicht einsetzen (Excalidraw/`@dnd-kit`) |
| AFFiNE/AppFlowy/ToolJet-Lizenzen | AGPL bzw. Enterprise-Teile → Rechtsprüfung | Eigenbau auf MIT/Apache |
| Budibase-CVEs | Kompromittierung der Oberfläche = Zugriff auf alles | nicht einsetzen |
| Paperclip-Plugin-API-Drift | Umbau bei Host-Updates | schmale Schnittstelle (`usePluginData`/`usePluginAction`), Katalog getrennt |
| Offline-VM | neue Pakete nur per Host | Vendoring nur bei Bedarf (React Flow), sonst mit Vorhandenem bauen |
| „AI Elements abgekündigt" | nur Sekundärquelle | nicht verwenden, nicht darauf bauen |
| Art.-50-Kennzeichnung | Bußgeld/Abmahnung, Vertrauensverlust | Hinweis im Katalog erzwungen, nicht optional |
| Barrierefreiheit | Ausschluss von Kunden im öffentlichen Sektor | Katalog nur mit Tastaturpfad; Test je Baustein |

## 10. Quellen und Prüfstatus

Selbst geprüft am 2026-11-24 (Websuche/-abruf): AG-UI 1.0 (30.09.2026, MIT, Rust-Crate `ag-ui`
mit `ag_ui::axum`); A2UI 1.0 (11.11.2026, Apache-2.0, `@a2ui/react`, `@a2ui/web_core`,
shadcn-Renderer); MCP Apps (`ui://`, sandboxed iframe, Spez 2026-07-28); React Flow 13
(16.11.2026, MIT); dnd-kit (MIT, `sortable` 10); Pragmatic DnD (Apache-2.0); tldraw
(Lizenzschlüssel für Produktion, Hobby-Lizenz mit Wasserzeichen); Budibase-CVEs
(CVE-2026-35216, CVE-2026-41428, CVE-2026-122247); n8n Sustainable Use License; ToolJet AGPL-3.0;
Activepieces MIT-Kern; AFFiNE/AppFlowy-Lizenzlage (Sekundärquellen, widersprüchlich);
EU AI Act Art. 50 ab 2026-08-02; NN/g *State of UX 2026* und *AI UX Debt*.

Nicht selbst geprüft und deshalb offen: genaue AFFiNE-Nutzergrenze im Self-Hosting; ob
„Vercel AI Elements" tatsächlich abgekündigt ist; Preise für tldraw; ob `@a2ui/react` mit React 19
in Paperclips Bundler sauber läuft (erst im Build zu sehen); Verhalten von `@dnd-kit` in der
Paperclip-Shell mit Scroll-Containern.

Aus den Recherche-Dokumenten übernommen, ohne eigene Quellenprüfung: die Use-Case-Beispiele
(Angebots-Konfigurator, Einsatzplanung, Onboarding), die Formulierung „70 % der agentischen
Initiativen scheitern bis 2029" (Gartner, Sekundärzitat), die Zahlen zu GitHub-Stars.

**Fazit:** Die Recherche beschreibt den richtigen Zielzustand, aber sie überschätzt fertige
Werkzeuge und unterschätzt Lizenz- und Sicherheitskosten. Für ADC ist der Weg schmal und konkret:
A2UI-Katalog + AG-UI-Events + Paperclip-Plugin mit den bereits vorhandenen Bibliotheken.
