# Fortschritt Iteration 5 (Second Brain)

Start 2026-11-21 (Freigabe Hakan: "Freigegeben"), Branch `iteration-4` bis zur Abspaltung (Branch `iteration-5` folgt, wenn WP2 beginnt). Plan: `ITERATION_5_PROMPT.md`, `DECISIONS/ADR-0028` (Index, `proposed`).

## WP1 Vault-Geruest (2026-11-21)
`second-brain/` mit Ordnern 00-Company bis 10-Operations und 99-Archive (Namen 01-09 [ANNAHME]), Template `templates/note.md`, README mit Regeln, Start-Notizen mit Frontmatter. Pruefskript `tests/brain/check_vault.py` (Frontmatter-Pflichtfelder, Datenklasse ohne Secret, Secret-Muster, Datum, Links), Tests `tests/brain/test_check_vault.py` 6/6, ruff sauber, in CI (pytest + Vault-Check). Naechster Schritt: WP2 Indexer (SQLite, `bge-m3`).
