# Abnahmeprotokoll Iteration 6 - Rollenmodell (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-6-roles` (von `main`). Tests in der VM, nur Dummy-Daten. Entscheidung: `DECISIONS/ADR-0029-rollenmodell.md` (`accepted`, Hakan 2026-11-21).

| Nr | Kriterium | Status | Beleg |
|---|---|---|---|
| AK-X | Agentenrollen werden im Broker erzwungen (Rolle noetig/bekannt/aktiv, Tool in der Rolle, Klasse <= Freigabe), Aufrufer kann sie nicht selbst festlegen | **erfuellt** | `tests/broker.rs` (7 Ablehnungsfaelle + Erfolg + Audit mit Rolle, ohne Rollen unveraendert), E2E `test_agent_brain_e2e.sh` PASS (research_innovation nur Internal-Treffer, qm `tool_not_in_role`, 34 Eintraege verify OK) |
| AK-Y | `roles.json` entspricht den Rollen-YAMLs | **erfuellt** | `tests/roles` 3/3, `build_roles.py --check` in der CI |
| AK-Z | Menschenrollen viewer/operator/admin serverseitig erzwungen | **erfuellt (Unit-Ebene)** | `humanroles.test.mjs` 4/4 (Matrix, Gruende, sicherer Standard); alle 9 Schreibaktionen im Worker pruefen ihre Mindestrolle; **nicht** mit einem zweiten echten Konto getestet (braucht Einladung) |
| AK-AA | Passkey je Nutzer, Challenge an Nutzer gebunden, Altbestand erhalten | **erfuellt (Unit-Ebene)** | `passkey.test.mjs` 10/10; Hakans bestehender Passkey bleibt als Altbestand des ersten Admins nutzbar |
| AK-G | Keine Schwelle veraendert | **erfuellt** | - |

Gates: `cargo test --workspace` 71 ok, clippy/fmt ok, ruff ok, pytest (brain/roles/schema) ok, Agent-Tests 12 ok, Plugin-Tests 24 ok.

## [OFFEN] / Entscheidung Hakan
- ADR-0029 ist angenommen. Folge fuer die Rollen-YAMLs (nicht geaendert, offen): Rollen-YAMLs anpassen (Demo-Agenten: `research_innovation` hat `Public`, `qm` ist `mvp_active: false`; mit `roles_file` im Broker wuerden sie abgelehnt bzw. nur Public sehen).
- Rollen-YAMLs angepasst (Hakan: "Ich folge deinen Vorschlaegen"): `research_innovation` Internal/aktiv/read_only/T0, `qm` aktiv/read_only, beide mit Lesezugriff aufs Second Brain; E2E gegen die echten `roles.json` PASS. `roles_file` ist im Betrieb noch nicht gesetzt (kein Broker im Paperclip-Betrieb).
- Test mit zweitem Konto: durchgefuehrt, Ergebnisse viewer und operator in [`docs/iteration-7/TESTINSTANZ_ZWEITES_KONTO.md`](../iteration-7/TESTINSTANZ_ZWEITES_KONTO.md). Nicht geprueft: Kill-Switch per API als viewer (haette bei Fehler alle Agenten pausiert).
- Budget je Rolle wird noch nicht durchgesetzt.
