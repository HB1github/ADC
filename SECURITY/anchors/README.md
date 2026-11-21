# Audit-Anker (Schutz gegen Kuerzung am Kettenende)

Ein Anker ist ein signierter Checkpoint der Audit-Kette: Zaehler `n`, Kopf-Hash (Hash von Eintrag `n`), Zeitstempel (ms), Algorithmus, Ed25519-Signatur. Signiert wird ein SHA-256 ueber laengenpraefixierte Felder mit Praefix `adc-anchor-v1` (Domain-Trennung zur Kette `adc-audit-v1`). Datei: `audit_anchors.jsonl`, eine JSON-Zeile je Anker, nur anhaengen.

## Betrieb
- Erzeugen: `adc-core anchor --db <audit.db> --key-file <seed-hex> --out SECURITY/anchors/audit_anchors.jsonl`
- Pruefen: `adc-core verify --db <audit.db> --pubkey-file <pub> --anchors SECURITY/anchors/audit_anchors.jsonl` (Exit 1 bei Kuerzung, ersetztem Eintrag, manipuliertem/fremd signiertem Anker; Exit 0, wenn die Kette ueber den letzten Anker hinaus gewachsen ist).
- Die Anker-Datei wird eingecheckt (Orchestrator/Hakan) und nie per force-push oder History-Rewrite veraendert; Remote-Kopie halten.
- Intervall-Empfehlung: nach jedem Iterations-/Release-Abschluss und mindestens taeglich bei aktivem Betrieb; zusaetzlich vor jedem Backup/Restore.
- Verifikation nutzt denselben Public Key wie die Kette (`--pubkey`).

## Wer signiert
Der Signaturschluessel gehoert Hakan und wird per HITL eingesetzt; der Agent erzeugt und signiert keine Anker und hat keinen Zugriff auf den Schluessel. Tests nutzen nur Wegwerf-Schluessel.

## Restrisiko
Wird die Anker-Datei lokal gekuerzt (letzter Anker fehlt) oder werden Kette und Anker gemeinsam gekuerzt, meldet `verify` nichts. Erkennbar nur ueber die Git-Historie (`git log -p SECURITY/anchors/audit_anchors.jsonl`) bzw. die Remote-Kopie. Wer den Signaturschluessel besitzt, kann gueltige Anker fuer eine neu geschriebene Kette erzeugen.
