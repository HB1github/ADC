# ADR-0026: MFA-Luecke im Paperclip und Zugriffskompensation (Entwurf)

- Status: `accepted` (Hakan, 2026-11-21)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-21
- Quelle: Code-Suche in `server/src/auth/better-auth.ts` (Iteration 2/3): keine 2FA-/Passkey-/TOTP-Konfiguration; Paperclip authenticated-Modus nutzt E-Mail/Passwort.

## 1. Kontext

Board-Konten haben nur Passwort-Anmeldung, keine MFA. Sign-up war offen (Iteration 3: geschlossen per `auth.disableSignUp=true`, in der produktiven VM-Instanz seit 2026-11-21 gesetzt, Test: 400 `EMAIL_PASSWORD_SIGN_UP_DISABLED`).

## 2. Optionen

| Option | Wirkung | Aufwand/Risiko |
|---|---|---|
| A: Kompensation ohne MFA (Empfehlung MVP) | Dienst nur auf Loopback (`bind=loopback`), Zugriff nur ueber SSH-Tunnel mit Schluesselauthentifizierung (ein Mensch, ein Schluessel), Sign-up zu, starkes Passwort, Freigaben zusaetzlich nur mit Hakans Signatur-Token (Schluessel verlaesst den Rechner nie) | gering; Restrisiko: Passwort allein schuetzt die UI-Sitzung, kritische Aktionen sind aber durch Token geschuetzt |
| B: Reverse Proxy mit zweitem Faktor (z. B. Passkey/WebAuthn vor dem UI) | zweiter Faktor fuer die UI | neue Komponente, Betrieb/Update, eigene Angriffsflaeche; erst bei Fernzugriff ohne SSH sinnvoll |
| C: MFA im Paperclip nachruesten (Fork/Upstream) | echte MFA | Pflege-/Merge-Aufwand; Upstream-Antrag moeglich |

## 3. Entscheidungsvorschlag [ANNAHME]

A fuer MVP/Iteration 4. B oder C erst, wenn ein Zugriff ausserhalb des SSH-Tunnels gewuenscht ist (Remote-Team, mobiler Zugriff). Die Schutzwirkung kritischer Aktionen (Freigabe, Fortsetzen) haengt bereits nicht an der UI-Sitzung, sondern am signierten Token (WP1).

## 4. Folgen

- Zugriff dokumentieren (README: Tunnel-Befehl), `allowedUserIds` im ADC-Plugin begrenzt Schreibaktionen.
- Passwortrichtlinie fuer Board-Konten festlegen (Hakan), Rotation bei Verdacht.
- Review bei jeder Aenderung der Exposition (nicht mehr Loopback) - dann zwingend B oder C.
