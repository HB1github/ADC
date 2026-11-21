# ADR-0028: Second-Brain-Index ohne neuen Dienst (Entwurf)

- Status: `accepted` (Hakan, 2026-11-21)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-21

## 1. Kontext
Iteration 5 baut ein Second Brain (Obsidian-Vault in Git). Der Master-Prompt nennt PostgreSQL + pgvector; die Recherche (05) empfiehlt fuer das MVP den Vault in Git plus Vektorsuche ohne zusaetzliche Dienste (3-Dienste-Gate). Die VM ist offline, neue Pakete/Erweiterungen muessen per Host-Download eingebracht werden.

## 2. Optionen
| Option | Wirkung | Bewertung |
|---|---|---|
| A | SQLite-Index, Embeddings `bge-m3` (Host-Ollama), Cosinus-Suche in `adc-core` | keine neue Abhaengigkeit ausser vorhandenem `rusqlite`; reicht fuer einige tausend Chunks |
| B | pgvector in Postgres | skaliert, aber neuer Dienst + Erweiterung + Betrieb |
| C | Externer Vektordienst | widerspricht Local-first, verworfen |

## 3. Empfehlung
Option A fuers MVP, Schnittstelle (`search(query, max_class, k)`) so schneiden, dass B spaeter austauschbar ist. Jeder Chunk traegt `data_class` der Notiz; Suche filtert vor dem Ranking nach der Klassengrenze des Aufrufers. Index enthaelt Chunks (lokal) und Hashes; Audit nur mit Hashes.

## 4. Vault-Zuschnitt (Hakan, 2026-11-21: "Einverstanden")
Ein Vault und ein Index je Projekt/Mandant (Mandantentrennung, getrennte Loeschung und Klassengrenzen); kein gemeinsamer Vault fuer mehrere Projekte. ADC-Vault bei echten Daten als eigenes privates Repo. Die Broker-Konfiguration (`brain.index`, `brain.vault`) ist je Vault getrennt, es ist keine Code-Aenderung noetig.

## 5. Entscheidung Index (Option A)
Angenommen durch Hakan (2026-11-21). Umgesetzt in Iteration 5 (`adc-core` Modul `brain`).
