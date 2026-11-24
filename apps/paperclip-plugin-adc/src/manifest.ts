import type { PaperclipPluginManifestV1 } from "@paperclipai/plugin-sdk";

const manifest: PaperclipPluginManifestV1 = {
  id: "adc.audit-view",
  apiVersion: 1,
  version: "0.1.0",
  displayName: "ADC Audit & Sicherheit",
  description: "Ansicht der signierten ADC-Audit-Kette (Laeufe, Datenklasse, Tier, Modell, verify-Status) und Freigabe-Board: Karten ziehen, mit Passkey bestaetigen, jeder Schritt landet in der Kette.",
  author: "ADC",
  categories: ["ui"],
  capabilities: ["ui.page.register", "ui.dashboardWidget.register", "ui.sidebar.register", "agents.read", "agents.pause", "agents.resume", "approvals.read", "plugin.state.read", "plugin.state.write"],
  instanceConfigSchema: {
    type: "object",
    properties: {
      auditDb: { type: "string", title: "Audit-DB (Pfad)", description: "Pfad zur signierten ADC-Audit-DB (nur Lesezugriff)." },
      pubkeyFile: { type: "string", title: "Public-Key-Datei (Pfad)", description: "Hex-Public-Key zur Verifikation der Kette." },
      anchorsFile: { type: "string", title: "Anker-Datei (optional)" },
      coreBin: { type: "string", title: "adc-core Binary", default: "adc-core" },
      auditKeyFile: { type: "string", title: "Audit-Schluesseldatei (Server-Key fuer Eintraege)", description: "Seed-Hex-Datei des System-Audit-Schluessels (nicht Hakans Schluessel)." },
      approverPubkeyFile: { type: "string", title: "Public Key des Freigebenden (Hakan)", description: "Hex-Public-Key; der Server prueft Freigabe-Token nur damit." },
      approverId: { type: "string", title: "Freigebender (ID)", default: "hakan" },
      brainIndex: { type: "string", title: "Second-Brain-Index (Pfad)", description: "Standard: <Ordner der Audit-DB>/brain/index.db (nur lesend)." },
      passkeyRpId: { type: "string", title: "Passkey rpId", description: "Hostname der Seite (Standard localhost; WebAuthn akzeptiert keine IP-Adresse).", default: "localhost" },
      passkeyOrigin: { type: "string", title: "Passkey Origin", description: "Standard http://localhost:3100", default: "http://localhost:3100" },
      passkeyAllowReplace: { type: "string", title: "Passkey ersetzen erlauben (true/false)", description: "Nur der Admin setzt dies, um einen neuen Passkey zu registrieren.", default: "false" },
      operatorUserIds: { type: "string", title: "Operator-User-IDs (Komma)", description: "Operatoren duerfen Agenten pausieren, Anfragen ablehnen und den Kill-Switch ausloesen, aber nichts freigeben oder fortsetzen." },
      allowedUserIds: { type: "string", title: "Admin-User-IDs (Komma)", description: "Nur diese Nutzer duerfen schreiben (Freigeben/Ablehnen/Pause/Resume/Kill-Switch). Leer = Schreiben gesperrt." },
    },
  },
  entrypoints: { worker: "./dist/worker.js", ui: "./dist/ui" },
  ui: {
    slots: [
      { type: "page", id: "adc-audit-page", displayName: "ADC Audit", exportName: "AdcAuditPage", routePath: "adc" },
      { type: "page", id: "adc-board-page", displayName: "ADC Freigaben", exportName: "AdcBoardPage", routePath: "adc-board" },
      { type: "page", id: "adc-decisions-page", displayName: "ADC Entscheidungen", exportName: "AdcDecisionsPage", routePath: "adc-decisions" },
      { type: "page", id: "adc-control-page", displayName: "ADC Steuerung", exportName: "AdcControlPage", routePath: "adc-control" },
      { type: "page", id: "adc-agents-page", displayName: "ADC Agenten", exportName: "AdcAgentsPage", routePath: "adc-agents" },
      { type: "page", id: "adc-brain-page", displayName: "ADC Second Brain", exportName: "AdcBrainPage", routePath: "adc-brain" },
      { type: "sidebar", id: "adc-brain-sidebar", displayName: "ADC Second Brain", exportName: "AdcBrainSidebarLink" },
      { type: "sidebar", id: "adc-agents-sidebar", displayName: "ADC Agenten", exportName: "AdcAgentsSidebarLink" },
      { type: "sidebar", id: "adc-audit-sidebar", displayName: "ADC Audit", exportName: "AdcAuditSidebarLink" },
      { type: "sidebar", id: "adc-board-sidebar", displayName: "ADC Freigaben", exportName: "AdcBoardSidebarLink" },
      { type: "sidebar", id: "adc-decisions-sidebar", displayName: "ADC Entscheidungen", exportName: "AdcDecisionsSidebarLink" },
      { type: "sidebar", id: "adc-control-sidebar", displayName: "ADC Steuerung", exportName: "AdcControlSidebarLink" },
      { type: "dashboardWidget", id: "adc-audit-widget", displayName: "ADC Sicherheit", exportName: "AdcAuditWidget" },
    ],
  },
};

export default manifest;
