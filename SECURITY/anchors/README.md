# Audit-Anker (Schutz gegen Kuerzung am Kettenende)

Ein Anker ist ein signierter Checkpoint der Audit-Kette: Zaehler `n`, Kopf-Hash (Hash von Eintrag `n`), Zeitstempel (ms), Algorithmus, Ed25519-Signatur. Signiert wird ein SHA-256 ueber laengenpraefixierte Felder mit Praefix `adc-anchor-v1` (Domain-Trennung zur Kette `adc-audit-v1`). Datei: `audit_anchors.jsonl`, eine JSON-Zeile je Anker, nur anhaengen.

## Betrieb
- Erzeugen: `adc-core anchor --db <audit.db> --key-file <seed-hex> --out SECURITY/anchors/audit_anchors.jsonl`
- Pruefen: `adc-core verify --db <audit.db> --pubkey-file <pub> --anchors SECURITY/anchors/audit_anchors.jsonl` (Exit 1 bei Kuerzung, ersetztem Eintrag, manipuliertem/fremd signiertem Anker; Exit 0, wenn die Kette ueber den letzten Anker hinaus gewachsen ist).
- Die Anker-Datei wird eingecheckt (Orchestrator/Hakan) und nie per force-push oder History-Rewrite veraendert; Remote-Kopie halten.
- Intervall-Empfehlung: nach jedem Iterations-/Release-Abschluss und mindestens taeglich bei aktivem Betrieb; zusaetzlich vor jedem Backup/Restore.
- Verifikation nutzt denselben Public Key wie die Kette (`--pubkey`).

## Wer signiert (Anker im Repo)
Der Signaturschluessel gehoert Hakan und wird per HITL eingesetzt; der Agent erzeugt und signiert keine Anker und hat keinen Zugriff auf den Schluessel. Tests nutzen nur Wegwerf-Schluessel.

## Automatische Host-Anker (zweiter Weg, Entscheidung Hakan 2026-11-26)
Zusaetzlich zu Hakans Ankern setzt ein Host-Timer stuendlich eigene (`tools/audit_anchor_host.py`, Units `infrastructure/systemd/adc-anchor.{service,timer}`). Er nutzt einen **eigenen Anker-Schluessel nur auf dem Host** (`~/adc-secrets/anchor.seed`, 0600) - weder Hakans Schluessel noch den der VM. Der Host holt eine Kopie der Datenbank und prueft sie selbst mit einem hinterlegten `adc-core` und dem bei der Einrichtung hinterlegten Public Key der Kette; Anker liegen in `~/adc-anchor/anchors.jsonl`.

- Einrichten (einmalig): `tools/audit_anchor_host.py init`, dann `tools/audit_anchor_host.py run`.
- Timer: beide Unit-Dateien nach `~/.config/systemd/user/` kopieren, `systemctl --user daemon-reload`, `systemctl --user enable --now adc-anchor.timer`.
- Stand: `tools/audit_anchor_host.py status`; Log `~/adc-anchor/anchor.log`. Exit 1 / `ALARM`: Kette oder Anker passen nicht - nichts loeschen, `~/adc-anchor` sichern, untersuchen. Exit 2 / `FEHLER`: nicht pruefbar (z. B. VM aus).
- Neues `adc-core` mit geaendertem Kettenformat: Binary bewusst nach `~/adc-anchor/bin/` kopieren (wird nie automatisch aktualisiert).
- Grenzen: schuetzt, solange der Host nicht uebernommen ist. Eintraege seit dem letzten Anker sind ungeschuetzt. Liefert die VM einen alten Stand, faellt das erst auf, wenn er kuerzer als der letzte Anker ist. Die Anker liegen bisher nur auf diesem Rechner.

## Freigaben nachpruefen (ADR-0035)
Derselbe Lauf prueft auf derselben Kopie jede Freigabe ab dem Stichtag (`adc-core verify-approvals`), mit den Schluesseln, die der **Host** hinterlegt hat. Ein Verstoss ist `ALARM` (Exit 1); die Kette wird trotzdem geankert, damit der Beleg nicht entfernbar ist. Solange `approvals.from` fehlt, meldet jeder Lauf `Freigaben ungeprueft`.

Einrichten, nur von Hand:
1. `~/adc-anchor/approvers.json` anlegen:
   `{"rp_id": "localhost", "origin": "http://localhost:3100", "approvers": {"hakan": {"ed25519": "<Hex>", "passkeys": [{"credential_id": "...", "spki": "..."}]}}}`.
   `ed25519` leitet Hakan selbst ab: `target/debug/adc-core pubkey --key-stdin < ~/adc-secrets/hakan_approver.seed` (der Wert stammt so nicht aus der VM; er muss `run/demo-approver.pub` in der VM entsprechen). Den Passkey-Eintrag zeigt die Seite ADC Steuerung.
2. `tools/audit_anchor_host.py fingerprints` ausfuehren und den Passkey-Fingerabdruck mit dem auf der Seite vergleichen. Beide Anzeigen stammen aus der VM: der Vergleich deckt Uebertragungsfehler auf und setzt voraus, dass die VM beim Uebernehmen vertrauenswuerdig ist.
3. Ein `adc-core` mit `verify-approvals` bewusst nach `~/adc-anchor/bin/` kopieren.
4. Zuletzt den Stichtag setzen: `echo <naechste Eintragsnummer> > ~/adc-anchor/approvals.from`. Das schaltet die Pruefung ein.

## Restrisiko
Wird die Anker-Datei lokal gekuerzt (letzter Anker fehlt) oder werden Kette und Anker gemeinsam gekuerzt, meldet `verify` nichts. Erkennbar nur ueber die Git-Historie (`git log -p SECURITY/anchors/audit_anchors.jsonl`) bzw. die Remote-Kopie. Wer den Signaturschluessel besitzt, kann gueltige Anker fuer eine neu geschriebene Kette erzeugen.
