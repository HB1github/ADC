# ADR-0032: Eigener Harness statt Orchestrierungsframework

- Status: `accepted` (Hakan, 2026-11-24: angenommen wie vorgeschlagen)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-24

## 1. Kontext
Die Recherche (November 2026) vergleicht LangGraph, CrewAI, Microsoft Agent Framework, AutoGen,
OpenAI Agents SDK, Google ADK und weitere. ADC hat bewusst keines davon übernommen und stattdessen
eine kleine eigene Steuerung gebaut: Broker mit Rollenprüfung, Router mit Datenklassen-Grenze,
signierte Audit-Kette, HITL-Token. Diese Entscheidung war bisher nirgends begründet – für
Nachvollziehbarkeit und für Kunden fehlte der Satz „warum nicht LangGraph".

## 2. Entscheidung
**Build statt Adopt für die Steuerungsschicht, Adopt für Modelle und Protokolle.**

- Steuerung bleibt im eigenen Code: `services/adc-core` (Rust), `infrastructure/vm/adc_worker.py`.
- Anschluss nach außen über offene Protokolle: MCP für Werkzeuge (`infrastructure/vm/adc_mcp_server.py`),
  Linear für Freigaben, Paperclip für Aufgaben. Kein Framework wird zur Voraussetzung.
- Ein Framework darf später **innerhalb** eines Werkzeug-Servers genutzt werden, nicht als Ort der
  Sicherheitsentscheidung.

## 3. Begründung
1. **Die Prüfpunkte liegen vor dem Framework.** Datenklasse, Rollenfreigabe und Audit müssen für
   *jeden* Aufruf gelten, auch für solche, die ein Framework selbst auslöst. Ein Framework, das
   eigene Tool-Aufrufe und eigene Zustände mitbringt, müsste an jeder Stelle nachgerüstet werden –
   mehr Arbeit als die schmale eigene Schleife.
2. **Fail-closed ist einfach, wenn man sie selbst schreibt.** `EXTERNAL_TIERS_ACTIVE = false`,
   unbekannte Klasse = Blockade, Audit-Fehler = Ablehnung. In Frameworks sind das Plugins mit
   eigenen Fehlerpfaden.
3. **Prüfmaßstab bleibt vergleichbar.** Die versiegelten Holdouts und das gepinnte Gate messen
   genau diesen Code. Ein Framework-Wechsel würde die Kette und damit die Messhistorie brechen.
4. **Betriebsaufwand.** Kein zusätzlicher Dienst im 3-Dienste-Gate; die VM ist offline und
   Paketwechsel sind teuer.

## 4. Folgen und Risiken
- **Risiko:** Eigenbau kostet Pflege (Retries, Streaming, Tracing) und wiederholt bekannte Muster.
  Gegenmittel: nur das bauen, was ein echter Pilot braucht; Muster übernehmen, Code nicht.
- **Risiko:** Anschluss an Kundenframeworks wird später erwartet. Gegenmittel: MCP als Grenze,
  nicht die eigene Schleife.
- **Folge:** Diese ADR ist die Antwort auf „warum nicht LangGraph"; sie ist kein Verbot, ein
  Framework zu evaluieren, wenn ein Pilot es erzwingt.

## 5. Alternativen
| Option | Warum nicht jetzt |
|---|---|
| LangGraph | Graph-/State-Modell passt, aber Sicherheits- und Audit-Grenze müsste vollständig nachgerüstet werden; neuer Python-Dienst |
| CrewAI | Rollen-/Task-Modell suggeriert Autonomie, die ADC bewusst nicht zulässt |
| Microsoft Agent Framework / AutoGen | jung, schnelle Breaking Changes, .NET-/Azure-Schwerpunkt |
| OpenAI Agents SDK | Cloud-/Provider-Bindung widerspricht Local-First |
| Keine Entscheidung | genau der Zustand, der diese ADR nötig macht |
