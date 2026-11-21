# Fortschritt Iteration 5 (Second Brain)

Start 2026-11-21 (Freigabe Hakan: "Freigegeben"), Branch `iteration-4` bis zur Abspaltung (Branch `iteration-5` folgt, wenn WP2 beginnt). Plan: `ITERATION_5_PROMPT.md`, `DECISIONS/ADR-0028` (Index, `proposed`).

## WP1 Vault-Geruest (2026-11-21)
`second-brain/` mit Ordnern 00-Company bis 10-Operations und 99-Archive (Namen 01-09 [ANNAHME]), Template `templates/note.md`, README mit Regeln, Start-Notizen mit Frontmatter. Pruefskript `tests/brain/check_vault.py` (Frontmatter-Pflichtfelder, Datenklasse ohne Secret, Secret-Muster, Datum, Links), Tests `tests/brain/test_check_vault.py` 6/6, ruff sauber, in CI (pytest + Vault-Check). Naechster Schritt: WP2 Indexer (SQLite, `bge-m3`).

## WP2 Indexer (2026-11-21)
`adc-core` Modul `brain` (`src/brain.rs`) und Kommandos `brain-index`, `brain-search`: Vault -> Abschnitte nach Ueberschriften -> Embeddings `bge-m3` (Host-Ollama) -> SQLite. Notizen mit fehlendem/ungueltigem Frontmatter, `Secret`-Klasse oder Secret-Fund (classify_rules) werden uebersprungen und gemeldet; `99-Archive`, `templates`, `.obsidian` ignoriert; effektive Klasse = Maximum aus Frontmatter und Regelklasse. Inkrementell (SHA je Notiz), geloeschte/archivierte Notizen entfernen ihre Chunks. Suche filtert nach der Klassengrenze vor dem Ranking; Audit `brain_index`/`brain_search` nur mit Zaehlern/Hashes. Tests `tests/brain.rs` 5/5 (Mock-Embedder), Workspace-Tests gruen, clippy `-D warnings` und fmt sauber. Echter Lauf in der VM mit `bge-m3`: 12 Notizen indexiert, Re-Index 12 unveraendert, Suche liefert Treffer, Audit-Kette verifiziert. Naechster Schritt: WP3 Broker-Zugriff.
