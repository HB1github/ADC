# Second Brain (Obsidian-Vault in Git)

Gemeinsames Gedaechtnis fuer Menschen und Agenten. Reines Markdown mit Frontmatter; Obsidian ist nur ein Editor und nicht noetig. Die Ordnernamen 01-09 sind eine [ANNAHME] (Master-Prompt nennt nur `00-Company ... 10-Operations`, `99-Archive`); Umbenennen ist jederzeit moeglich.

## Pflicht-Frontmatter
`data_class` (Public, Internal, Confidential, Restricted; **nie Secret**), `owner`, `source` (Quellenpflicht), `updated` (JJJJ-MM-TT). Vorlage: `templates/note.md`. Klasse nach `DECISIONS/ADR-0025`.

## Regeln
- Keine Passwoerter, Schluessel, Tokens, Zugangsdaten (auch nicht als Beispiel). Gefundene Secrets blockieren den Check und die Indexierung.
- Im Zweifel die hoehere Klasse waehlen. Personenbezug (B2C) ist Restricted.
- `99-Archive` wird nicht indexiert. `templates/` und `.obsidian/` auch nicht.
- Pruefen: `python3 tests/brain/check_vault.py second-brain` (Exit 0 = sauber).
- Obsidian: kein Sync/Publish, Community-Plugins nur nach Pruefung.

## Ein Vault je Projekt/Mandant
Dieser Vault ist das Second Brain von ADC. Andere Projekte bekommen **eigene Vaults** (eigener Ordner, eigenes Git-Repo, eigener Index, eigene Broker-Konfiguration); Obsidian oeffnet Vaults einzeln (`Open folder as vault`). Grund: Mandantentrennung, getrennte Loeschung (DSGVO), getrennte Klassengrenzen. Obsidian immer nur auf `second-brain/` oeffnen, nicht auf den Repo-Wurzelordner. Mit echten Unternehmensdaten wird der Vault ein eigenes privates Repo (nicht im Code-Repo).
