import type { PaperclipPluginManifestV1 } from "@paperclipai/plugin-sdk";

const manifest: PaperclipPluginManifestV1 = {
  id: "adc.audit-view",
  apiVersion: 1,
  version: "0.1.0",
  displayName: "ADC Audit & Sicherheit",
  description: "Nur lesende Ansicht der signierten ADC-Audit-Kette: Laeufe, Datenklasse, Tier, Modell, verify-/Anker-Status.",
  author: "ADC",
  categories: ["ui"],
  capabilities: ["ui.page.register", "ui.dashboardWidget.register", "ui.sidebar.register"],
  instanceConfigSchema: {
    type: "object",
    properties: {
      auditDb: { type: "string", title: "Audit-DB (Pfad)", description: "Pfad zur signierten ADC-Audit-DB (nur Lesezugriff)." },
      pubkeyFile: { type: "string", title: "Public-Key-Datei (Pfad)", description: "Hex-Public-Key zur Verifikation der Kette." },
      anchorsFile: { type: "string", title: "Anker-Datei (optional)" },
      coreBin: { type: "string", title: "adc-core Binary", default: "adc-core" },
    },
  },
  entrypoints: { worker: "./dist/worker.js", ui: "./dist/ui" },
  ui: {
    slots: [
      { type: "page", id: "adc-audit-page", displayName: "ADC Audit", exportName: "AdcAuditPage", routePath: "adc" },
      { type: "sidebar", id: "adc-audit-sidebar", displayName: "ADC Audit", exportName: "AdcAuditSidebarLink" },
      { type: "dashboardWidget", id: "adc-audit-widget", displayName: "ADC Sicherheit", exportName: "AdcAuditWidget" },
    ],
  },
};

export default manifest;
