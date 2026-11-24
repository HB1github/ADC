# ADR-0033: Experience-Schicht als Paperclip-Plugin auf A2UI-Katalog

- Status: `accepted` (Hakan, 2026-11-24: angenommen wie vorgeschlagen)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-24

## 1. Kontext
Die Harness-Ebene ist gebaut und geprüft (Rollen, Datenklasse, Broker, signierte Audit-Kette, HITL,
lokale Modelle). Was fehlt, ist die Ebene darüber: eine Oberfläche, die für Mitarbeitende eine
Aufgabe erledigt, statt Audit-Rohdaten zu zeigen. Heute gibt es nur die lesende Audit-Seite im
Paperclip-Plugin. Die Recherche (`docs/iteration-8/UI_RECHERCHE.md`) zeigt: fertige Werkzeuge sind
entweder lizenzkritisch (AFFiNE, AppFlowy, ToolJet), sicherheitskritisch (Budibase-CVEs) oder
Cloud-gebunden; kostenlose Canvas-Engines (tldraw) verlangen in Produktion einen Schlüssel.

## 2. Entscheidung
**Eigene Experience-Schicht als Paperclip-Plugin, generative UI nur über einen freigegebenen
Komponentenkatalog.**

- Ort: `apps/paperclip-plugin-adc` (bestehende Anmeldung, kein neuer Dienst, keine Netzfreigabe).
- Bibliotheken: nur was in der VM bereits liegt – React 19, Tailwind 4, `@dnd-kit/core` 6.3.1,
  `@dnd-kit/sortable` 10, `@assistant-ui/react` 0.15.22, `motion`, `cmdk`, `lucide-react`.
  Kein `tldraw`, kein `Budibase`, kein neues Framework.
- Der Agent liefert **strukturierte UI-Beschreibungen** (A2UI 1.0, Apache-2.0) gegen einen
  geschlossenen Katalog (`Card`, `CheckItem`, `SourceChip`, `ActionBar`, `ProgressSteps`,
  `FieldTable`, `Diff`, `ApprovalGate`, `Timeline`). Unbekannte Komponente = Anzeigefehler,
  **niemals** freies HTML.
- Events in der Form von AG-UI 1.0 (MIT). Eine Rust-Anbindung ist möglich, aber nicht nötig:
  solange der Worker die Events erzeugt, bleibt das Backend unverändert.
- Jede Drag-and-Drop-Aktion ist ein **definierter Zustandsübergang** mit Audit-Eintrag, kein
  freier Agentenaufruf. Tastatur- und Button-Alternative ist Pflicht.

## 3. Begründung
1. **Klassengrenze muss in der Oberfläche gelten, nicht nur im Backend.** Ein `SourceChip` über
   `Confidential` darf für Rollen ohne Freigabe nicht gerendert werden. Das ist mit einem eigenen
   Katalog in zehn Zeilen umgesetzt, in einem Fremd-Workspace gar nicht.
2. **Audit als Produktmerkmal.** Ziehen = signierter Schritt heißt: die Oberfläche erzeugt Beweise.
   Retool, AFFiNE und Copilot Studio können das nicht, weil sie unsere Kette nicht kennen.
3. **Kein Beschaffungsrisiko.** Alle genutzten Pakete sind MIT/Apache und liegen schon in der VM.
   Die Offline-VM ist damit kein Hindernis, sondern der Grund, nichts Neues einzuführen.
4. **Art. 50 EU AI Act** (gilt seit 2026-08-02) verlangt die Kennzeichnung KI-erzeugter Inhalte.
   Der Katalog erzwingt den Hinweis, statt ihn der Disziplin der Entwickler zu überlassen.

## 4. Konsequenzen
- **Positiv:** eine Oberfläche für alle drei Formen (Aufgaben-Blatt, Freigabe-Board, Wissens-Canvas);
  ein Katalog, ein Renderer; keine neuen Lizenzen; Audit und Rollen automatisch mitgeführt.
- **Negativ:** wir bauen selbst, was ein Low-Code-Tool als Baukasten liefert – gerechtfertigt, weil
  wir nur ~10 Bausteine brauchen und die Sicherheitsanforderungen die Bausteine bestimmen.
- **Risiko:** Paperclip-Plugin-API kann sich ändern. Gegenmittel: nur `usePluginData`,
  `usePluginAction`, `usePluginNavigation` nutzen; Katalog und Renderer getrennt halten.
- **Risiko:** ein Katalog zu klein → Oberflächen sehen gleich aus. Gegenmittel: Katalog erweitern,
  sobald ein zweiter echter Anwendungsfall es verlangt (nicht vorher).
- **Nicht Teil dieser Entscheidung:** Prozess-Editor (BPMN bleibt in Git, Camunda Modeler),
  KPI-Dashboard (eigene Owner-Seite), freie Canvas-Skizzen (erst wenn belegt nötig).

## 5. Umsetzungsstand (2026-11-24)
Erste Scheibe W2 gebaut: `apps/paperclip-plugin-adc/src/ui/board.tsx` (Seite `/adc-board`,
Sidebar-Eintrag `ADC Freigaben`). Spalten Offen/Freigabe/Ablehnung kommen aus der Kette
(`inbox`), Drag-and-Drop ist HTML5-nativ (keine neue Abhaengigkeit im Plugin-Bundle),
Tastatur-/Button-Alternative an jeder Karte, Board ohne verifizierte Kette gesperrt.
Abweichung zu §2: Ziehen erzeugt **nicht** selbst den Audit-Eintrag, sondern oeffnet die
bestehende signierte Bestaetigung (Passkey/Token) - ein zweiter Schreibweg neben
`passkey-approve` waere ein Sicherheitsverlust, kein Fortschritt. `@dnd-kit` bleibt Option fuer
Sortierung innerhalb einer Spalte.

## 6. Beleg
Klickbarer Prototyp ohne Build: `docs/iteration-8/prototyp/arbeitsflaeche.html`. Geprüft am
2026-11-24 im Browser: Lighthouse Accessibility 100, Best Practices 100, keine Konsolenfehler;
Karte per Button und Tastatur verschiebbar, jede Verschiebung und die Freigabe erhöhen den
Kettenzähler.
