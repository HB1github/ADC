# Krypto-Notizen (Audit-Log, Iteration 1)

Stand 2026-11-20. Status: [ANNAHME]. Keine Eigenkrypto; nur Bibliotheks-Primitive.

## Verfahren [FAKT: Code `services/adc-core/src/audit/`]
- Hash-Kette: SHA-256 ueber laengenpraefixierte Felder (`adc-audit-v1`, seq, ts, alg, event_type, actor, payload, prev_hash); Genesis-`prev_hash` = 32 Null-Bytes.
- Signatur: Ed25519 ueber den Eintrags-Hash; Pruefung mit `verify_strict`.
- Speicher: SQLite im WAL-Modus, Append-only per Trigger (UPDATE/DELETE -> ABORT). Die Trigger sind kein Schutz gegen Dateizugriff; den Schutz liefern Kette + Signatur (`adc-core verify`).
- Schluessel: Privatschluessel nur beim Signierenden (Hakan, H6); Pruefung nur mit Public Key. Tests erzeugen Wegwerf-Schluessel zur Laufzeit.

## Crates (aufgeloest ueber crates.io am 2026-11-20)
| Crate | Version | Rolle | Auditstatus |
|---|---|---|---|
| ed25519-dalek | 3.0.0 | Ed25519 | [OFFEN] Der bekannte Audit (Quarkslab 2019) betraf 1.x; fuer 3.x ist hier kein Audit belegt. `cargo audit`-Stand siehe `docs/iteration-1/FORTSCHRITT.md`. [VERALTET-RISIKO] |
| curve25519-dalek | 5.0.0 (transitiv) | Kurvenarithmetik | wie oben |
| sha2 | 0.11.1 | SHA-256 | RustCrypto, kein Einzelaudit belegt [OFFEN] |
| rusqlite (bundled) | 0.43.0 | SQLite | SQLite weit verbreitet; Advisory-Stand per `cargo audit` |
| getrandom | 0.4.3 | nur Tests (Wegwerf-Schluessel) | - |

## Grenzen
- Kuerzung am Kettenende: erkennbar ueber signierte Anker (`adc-core anchor`, Praefix `adc-anchor-v1`, JSON-Lines in `SECURITY/anchors/audit_anchors.jsonl`, in Git). `adc-core verify --anchors <datei>` prueft Signatur jedes Ankers, Kettenlaenge >= Anker-n und Hash von Eintrag n. Siehe `SECURITY/anchors/README.md`.
- Restrisiko Kuerzung: Wer Kette UND Anker-Datei kuerzt (bzw. letzte Anker entfernt), wird lokal nicht erkannt; Erkennung nur ueber Git-Historie/Remote der Anker-Datei (Anker-Commits nicht per force-push ueberschreiben, Remote-Kopie halten). Ohne `--anchors` ist Kuerzung weiterhin unsichtbar. Ein Angreifer mit Signaturschluessel kann beliebige Anker erzeugen.
- Kein Schutz gegen Neuschreiben der gesamten Kette durch jemanden, der den Signaturschluessel besitzt.

## ML-DSA (PQC)
Nur Schnittstelle: Traits `AuditSigner`/`AuditVerifier` (`audit/sign.rs`), Algorithmus-Kennung steht im Hash (`alg`). Eine ML-DSA-Implementierung (z. B. ein FIPS-204-Crate) wird erst nach Pruefung/ADR ergaenzt; hybride Signatur (Ed25519 + ML-DSA) ist die vorgesehene Migration. Keine Implementierung in Iteration 1.
