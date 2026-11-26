# ADR-0029: Rollenmodell (Agentenrollen erzwingen, Menschenrollen viewer/operator/admin) - Entwurf

- Status: `accepted` (Hakan, 2026-11-21)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-21

## 1. Kontext
Rollen standen bisher nur als YAML (`AGENTS/*.yaml`, Schema geprueft) und wurden von keinem Code gelesen; die Freigabestufe eines Agenten kam aus Umgebungsvariablen und der Aufrufer konnte sie selbst angeben. Menschen: genau ein Admin (`allowedUserIds`), ein Freigeber, ein Passkey.

## 2. Entscheidung (Vorschlag, umgesetzt in Iteration 6)
**Agentenrollen (erzwungen im Broker):** `AGENTS/roles.json` wird aus den YAMLs erzeugt (CI prueft die Synchronitaet). Der Broker verlangt bei konfigurierter `roles_file` je Aufruf eine bekannte, **aktive** Rolle, die das Tool besitzt (`brain.search` = `adc-db.vector_search`, `brain.read` = `obsidian.read_note`); die angefragte Datenklasse darf die Freigabe der Rolle nicht uebersteigen. Ablehnungsgruende: `role_missing`, `role_unknown`, `role_inactive`, `tool_not_in_role`, `class_exceeds_role`; Audit enthaelt die Rolle.

**Menschenrollen (Plugin):** `viewer` (nur lesen), `operator` (Agenten pausieren, Anfragen ablehnen, Kill-Switch = risikosenkend), `admin` (zusaetzlich Freigeben, Fortsetzen/Aktivieren, Passkey einrichten = risikoerhoehend). Konfiguration: `allowedUserIds` = Admins (unveraendert), `operatorUserIds` = Operatoren, alle uebrigen angemeldeten Nutzer = viewer. Erzwungen serverseitig in jeder Aktion; die UI blendet Knoepfe nur aus. **Passkey je Nutzer** (`passkey:<userId>`); der erste Admin erbt den Altbestand und gilt weiter als `hakan`, weitere Admins erscheinen in der Kette als `board:<userId>`; eine Challenge ist an den Nutzer gebunden.

## 3. Folgen / Risiken
- Mit erzwungenen Rollen werden die Demo-Agenten abgelehnt bzw. sehen nur ihre Rollen-Freigabe: `research_innovation` hat `Public`, `qm` ist `mvp_active: false`. Die Rollen-YAMLs anzupassen ist eine Policy-Entscheidung (nicht automatisch geaendert).
- Die Rollen erlauben in den YAMLs teils T1/T2 (Zielzustand, `external_requires`); Cloud-Tiers bleiben technisch inaktiv, bis AK-O (Klassifizierungs-Gate) bestanden ist.
- Weitere Menschen brauchen ein Paperclip-Konto (Einladung) und einen Eintrag in der Plugin-Konfiguration; Konten-Verwaltung bleibt bei Paperclip.
- Nicht Teil: Abteilungs-/Mandantenrollen, Rollen aus einem externen Verzeichnis (SSO), eigene Budget-Erzwingung (Budget steht in `roles.json`, wird noch nicht durchgesetzt).

## 4. Entscheidung
Angenommen durch Hakan (2026-11-21: "Ja, passt, nehme ich an"). Rollen-Anpassung fuer die Demo-Agenten (Hakan: "Ich folge deinen Vorschlaegen", 2026-11-21): `research_innovation` Public -> Internal, aktiv und read_only (Schreibzugriff `obsidian.write_draft` entfernt, da aktive Rollen nur lesen duerfen), nur T0; `qm` aktiv und read_only; beide erhalten Lesezugriff auf das Second Brain (`obsidian.read_note`, `adc-db.vector_search`). Im Betrieb laeuft heute kein Broker mit `roles_file` (die Paperclip-Agenten nutzen den Broker noch nicht); die Erzwingung ist getestet und einsatzbereit.

Nachtrag 2026-11-25 (P3): `AGENTS/tools.json` ist die versionierte Werkzeug-Registry (Art read/write/exec, Risikoklasse, Freigabepflicht, Aliase). Der MCP-Server prueft sie vor jedem Aufruf (unbekanntes Werkzeug, fehlende Rollenfreigabe, inaktive Rolle und fehlende Registry werden abgelehnt) und filtert `tools/list`; `tools/tool_registry.py` prueft Registry gegen Rollen (`check_roles`). Der Broker nutzt sie noch nicht selbst - dort gilt weiter die Rollenliste aus `roles.json`.
