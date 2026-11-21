# ADR-0027: Freigabe per Passkey/WebAuthn statt Terminal-Token (Entwurf)

- Status: `accepted` (Hakan, 2026-11-21: "Freigabe für alle")
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-21
- Quelle: Bedienbarkeits-Befund Iteration 4 (Token per Terminal zu kompliziert), WP1 Variante B

## 1. Kontext
Freigaben und risikoerhoehende Aktionen (Aktivieren/Fortsetzen) brauchen heute einen Ed25519-signierten Token, den der Freigeber im Terminal mit `adc-core sign-approval` erzeugt und im Browser einfuegt. Sicher (privater Schluessel verlaesst das Geraet nie, Server kennt nur den Public Key), aber fuer Nicht-Techniker zu umstaendlich.

## 2. Optionen
| Option | Beschreibung | Bewertung |
|---|---|---|
| A (heute) | Terminal-Signatur, Token einfuegen | sicher, schlechte Bedienung |
| B | **Passkey/WebAuthn**: Der Browser signiert die Challenge `{issue_id, diff_hash, expires, nonce}` mit dem Passkey des Freigebers (Fingerabdruck/Sicherheitsschluessel). Server prueft die WebAuthn-Assertion gegen den registrierten Public Key, schreibt `hitl_approved` in die Kette | gute Bedienung, Schluessel in Hardware/Plattform, phishing-resistent |
| C | Lokaler Signier-Helfer (Desktop-Tool, localhost) | mittlere Bedienung, eigener Installationsaufwand |

## 3. Empfehlung
Option B. Design-Eckpunkte: (1) Challenge = Hash der Freigabe-Anfrage (`diff_hash`) + Ablauf + Nonce (einmalig, wie bisher), damit die Signatur an genau eine Aktion gebunden bleibt; (2) Registrierung des Passkeys einmalig durch Hakan (Public Key in der Plugin-Konfiguration, kein Private Key auf dem Server), `userVerification: required`; (3) `adc-core approve` bekommt einen zweiten Verifikationspfad (ES256/Ed25519-Assertion, `rpId`, `origin` pruefen), Selbstfreigabe-/Replay-/Ablauf-Regeln unveraendert; (4) Terminal-Token bleibt als Notfallweg; (5) Audit enthaelt Methode (`passkey`/`token`), nie Schluesselmaterial.

### Umsetzungsentscheid (2026-11-21)
Pruefung im Plugin-Worker (Node) mit `node:crypto` (ES256/P-256), **keine neue Abhaengigkeit**, kein Download (die VM ist offline, `p256` waere nicht verfuegbar). Registrierung per `AuthenticatorAttestationResponse.getPublicKey()` (SPKI, `attestation: none`), kein CBOR. Vertrauensgrenze wie bisher: Die Kette wird mit dem Server-Audit-Schluessel signiert; der Server haelt nur den Public Key des Passkeys. Challenge = SHA-256 ueber `{issue_id, diff_hash, expires, nonce}`, Nonce einmalig. Zielgeraet: Passkey im Handy (hybrid per QR-Code/Bluetooth, Chrome/Chromium); Adresse `http://localhost:3100` (WebAuthn akzeptiert keine IP-Adresse als rpId). Primitive + Tests: `apps/paperclip-plugin-adc/src/webauthn.ts`, `test/webauthn.test.mjs` (10/10, Software-Authenticator). Offen: Worker-Aktionen (Challenge, Registrierung, Freigabe/Fortsetzen), UI-Buttons, Nonce-Ablage, E2E.

## 4. Risiken / offene Punkte
WebAuthn braucht einen sicheren Kontext (HTTPS oder `localhost`); der SSH-Tunnel auf `127.0.0.1` zaehlt als localhost, Produktivbetrieb braucht TLS. `rpId`-Bindung an den Hostnamen. Wiederherstellung bei Geraeteverlust (zweiter Passkey, Backup-Schluessel). Neue Abhaengigkeit (WebAuthn-Bibliothek) braucht Pruefung nach Abhaengigkeits-Policy.

## 5. Entscheidung
Angenommen durch Hakan (2026-11-21). Umsetzung in Iteration 5 (WP Passkey), neue Abhaengigkeit (WebAuthn-/ECDSA-Bibliothek) vorab per `cargo deny` pruefen; Aufwand 3-4 PT inkl. E2E mit Wegwerf-Passkey (virtueller Authenticator).
