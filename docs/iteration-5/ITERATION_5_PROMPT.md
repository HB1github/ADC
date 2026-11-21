# ITERATION_5_PROMPT - Second Brain (Obsidian-Vault, Index, Zugriff ueber den Broker)

Stand 2026-11-21 · Status: `accepted` (Hakan: "Freigegeben", 2026-11-21) · Verantwortlicher: Hakan.
Basis: `docs/iteration-4/ABNAHMEPROTOKOLL.md`, `DECISIONS/ADR-0024` (Broker), `ADR-0025` (Datenklassen), `ADR-0028` (Index, Entwurf), `docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md`, Master-Prompt "Second Brain".
Kennzeichnung: [FAKT] / [ANNAHME] / [EMPFEHLUNG] / [OFFEN].

## Ziel
Agenten haben ein gemeinsames, nachvollziehbares Gedaechtnis: ein **Obsidian-Vault in Git** (Markdown, von Menschen und Agenten pflegbar), ein lokaler **Vektorindex** und ein **lesender Zugriff nur ueber den Broker** mit Datenklassen-Pruefung und Audit. Nichts ab `Confidential` verlaesst das lokale System; Notizen mit Secrets werden nicht indexiert.

## Entscheidungen (Entwurf, [EMPFEHLUNG])
- **Vault:** `second-brain/` im Repo (oder eigenes Git-Repo, Entscheid Hakan), Ordner `00-Company` bis `10-Operations`, `99-Archive`. Obsidian ist nur der Editor auf dem Host (kein Obsidian Sync/Publish, keine Community-Plugins ohne Pruefung; Obsidian ist proprietaer, kostenlos nutzbar [FAKT]). Der Vault ist reines Markdown + Frontmatter und bleibt ohne Obsidian nutzbar.
- **Pflicht-Frontmatter je Notiz:** `data_class` (Public/Internal/Confidential/Restricted), `owner`, `source`, `updated`; Quellenpflicht gegen Halluzinations-Propagation. `Secret` darf nie im Vault stehen (CI/Pre-Commit blockt).
- **Index (ADR-0028):** MVP ohne neuen Dienst: SQLite, Embeddings `bge-m3` ueber Host-Ollama, Cosinus-Suche in `adc-core` (Vault klein); pgvector spaeter bei Bedarf. Chunk traegt die Klasse der Notiz.
- **Zugriff:** Broker-Tools `brain.search` und `brain.read` (lesend); Schreiben (`brain.write`) nur als Vorschlag/Pull-Request-artig mit HITL ab Confidential. Antwort filtert nach der Klasse/dem Tier des Agenten (ADR-0025 `tier_rule`); Klasse des Kontexts = Maximum der Chunk-Klassen, bestimmt das Routing.

## Arbeitspakete
- **WP1 Vault-Ggeruest (AK-R):** Struktur, Templates, Frontmatter-Schema, Pruef-Skript `tests/brain/check_vault.py` (Frontmatter, `data_class` gueltig, keine Secrets, Links aufloesbar), Pre-Commit/CI-Anbindung ohne Lockerung von gitleaks. (1 PT)
- **WP2 Indexer (AK-S):** Chunking nach Ueberschriften, Embeddings `bge-m3`, SQLite-Index, inkrementell (Hash je Notiz), Notizen mit Secret-Treffer oder fehlender Klasse werden uebersprungen und gemeldet; Audit `brain_index` (Hashes, keine Klartexte). (3 PT)
- **WP3 Broker-Zugriff (AK-T):** `brain.search`/`brain.read` im Broker (Allowlist, Klassengrenze je Agent/Tier, Antwortfilter), Audit `brain_call` mit Hashes; abgelehnte Zugriffe auditiert. (2 PT)
- **WP4 Agentenpfad (AK-U):** `research`-Agent nutzt `brain.search` vor dem Modellaufruf; Kontextklasse = Maximum der Chunk-Klassen, Routing/Enforce wie bisher; Quellenangabe in der Antwort. (2 PT)
- **WP5 Sicherheit (AK-V):** Injection-Marker in Notizen (Klassifizierer-Regeln `injection`), Mandanten-/Rollentrennung, Loeschkonzept (DSGVO: Notiz loeschen entfernt Chunks und Embeddings), Secret-Fund bei Ingest = Warnung + Auffaelligkeit. (2 PT)
- **WP6 UI (AK-W):** Plugin-Seite "Second Brain" (lesend): Indexstand, letzte Zugriffe, blockierte Zugriffe, uebersprungene Notizen. (1 PT)
- **WP7 Bedienung:** Stufen/Batch-Freigabe (nur nach Designwort Hakan), Schritt-fuer-Schritt-Anleitung H6 (Erstanker, Key-Rotation; Hakan fuehrt selbst aus), Gebrauchsanweisung um Second Brain erweitern. (1 PT)
- **WP8 Abnahme:** `docs/iteration-5/ABNAHMEPROTOKOLL.md`, Regression, Screenshots (ohne Secrets), CI gruen. (1 PT)

## Akzeptanzkriterien
- **AK-R** Der Vault-Check laeuft sauber; absichtlich fehlerhafte Notizen (Klasse fehlt/ungueltig, Secret, kaputter Link) werden gemeldet (Test).
- **AK-S** Index entsteht reproduzierbar; Re-Index mit unveraenderten Notizen ist ein No-Op; Secret-Notiz wird nicht indexiert; Audit ohne Klartext.
- **AK-T** Agent im Container ohne Netz erhaelt nur Treffer bis zu seiner Klassengrenze; hoehere Klassen werden abgelehnt und auditiert.
- **AK-U** Antwort nennt Quellen; Kontextklasse steuert das Tier (Test mit Confidential-Notiz: kein Cloud-Tier).
- **AK-V** Injection-Notiz loest Regel aus; Loeschung entfernt Index-Eintraege nachweislich.
- **AK-W** Seite zeigt Stand und blockierte Zugriffe (Screenshot ohne Secrets).
- **AK-G** Keine Schwelle nachtraeglich veraendert; Verfehlungen offen berichtet.

## Grenzen (unveraendert)
VM-only fuer Plattform/Agenten; Host nur Ollama und Repo-Arbeit; keine Aussenwirkung; keine Cloud-Tiers; Passwoerter/Schluessel/Tokens nie anzeigen; `.env` und `adc-secrets` nie lesen; keine neuen Abhaengigkeiten ohne ADR; Dummy-Secrets nur per Platzhalter; Push nur auf `iteration-*`, kein Merge/PR-Merge ohne Hakans Wort.

## [OFFEN]
Vault im Haupt-Repo oder eigenes Repo (Empfehlung: eigenes privates Repo, wenn echte Unternehmensdaten einfliessen; fuer den MVP mit Dummy-Inhalten im Repo). Obsidian-Lizenz/Telemetrie bei Teamnutzung. pgvector-Zeitpunkt.
