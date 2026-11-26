# ADR-0035: Nachweisbare Freigaben

- Status: `accepted` (Hakan, 2026-11-26: "alle wie vorgeschlagen")
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-26
- Bezug: ADR-0027 (Passkey), ADR-0029 (Rollen), `SECURITY/anchors/README.md`

## 1. Kontext

Heute ist eine Freigabe ein Eintrag `hitl_approved` in der Audit-Kette. Die Kette beweist, dass jemand **mit dem Audit-Schluessel der VM** ihn geschrieben hat, nicht dass Hakan zugestimmt hat. Befunde aus dem Code:

| Nr. | Befund | Stelle |
|---|---|---|
| B1 | Der Passkey-Weg prueft im Plugin und schreibt `hitl_approved` per `audit-append`. Er durchlaeuft weder die Selbstfreigabe-Pruefung noch die Nonce-Tabelle von `adc-core`. | `apps/paperclip-plugin-adc/src/worker.ts` (`passkey-approve`) |
| B2 | Kein Eintrag enthaelt den Nachweis (Token bzw. WebAuthn-Assertion). Niemand kann eine Freigabe nachtraeglich pruefen. | `worker.ts`, `services/adc-core/src/hitl/mod.rs` |
| B3 | `diff_hash` deckt nur `id`, `action`, `class`, `tier` ab. Autor, Policy, Risiko und Kontext-Hash koennen abweichen, ohne dass die Signatur ungueltig wird. | `main.rs` (`hitl-request`) |
| B4 | `approve` prueft nicht, ob es die Anfrage in der Kette gibt; Autor und `diff_hash` kommen vom Aufrufer. Niemand rechnet `diff_hash` nach. | `hitl/mod.rs` |
| B5 | Die Linear-Bridge wertet jede `hitl_approved` mit passender `issue_id`, ohne `diff_hash` oder Nachweis. | `services/linear-bridge/bridge.py` |
| B6 | Die Nonce-Tabelle ist nicht append-only (loeschbar, danach Replay bis zum Ablauf des Tokens). | `hitl/mod.rs` (`hitl_nonce`) |
| B7 | `Fortsetzen` ignoriert, ob der Audit-Eintrag geschrieben wurde. | `worker.ts` (`control`, `passkey-approve`) |

### Vertrauensgrenze (entscheidend fuer die Optionen)
In der VM laufen Paperclip, Plugin und Broker unter demselben Benutzer `deb`; ihm gehoert auch `audit.key` (0600). Wer diesen Benutzer uebernimmt, kann Eintraege signieren, Plugin-Code und Plugin-Zustand (dort liegt der Public Key des Passkeys) aendern, die Datei mit Hakans Public Key ersetzen und Agenten direkt ueber Paperclip fortsetzen. **Eine Pruefung nur in der VM verhindert das nicht.**

## 2. Ziel und Nicht-Ziel
- **Ziel:** Jede Freigabe ab einem Stichtag ist von jemandem, der der VM nicht vertraut, nachpruefbar: Wer hat genau welche Anfrage freigegeben, genau einmal. Faelschungen werden **erkannt**.
- **Nicht-Ziel:** Faelschungen in einer uebernommenen VM zu **verhindern**. Dafuer braucht es getrennte Benutzer oder eine getrennte Signier-Instanz (Option C, spaeter).

## 3. Optionen

| | A: Pruefung in `adc-core` | B: A + Nachweis in der Kette + Pruefung auf dem Host | C: B + getrennte Benutzer in der VM |
|---|---|---|---|
| Schliesst | B1, B3, B4, B7 (gegen Fehler und die Oberflaeche) | B1-B7, B6 und B5 durch Pruefung des Nachweises | zusaetzlich: kein direkter Zugriff von Paperclip auf Audit-Schluessel |
| Gegen uebernommene VM | kein Schutz | **Erkennung** auf dem Host | teilweise Verhinderung |
| Aufwand (grobe Schaetzung) | 2-3 PT | 4-5 PT | zusaetzlich 3-5 PT, hohes Umbaurisiko |
| Neue Abhaengigkeit | ES256 in Rust | ES256 in Rust | wie B |

## 4. Empfehlung: Option B
Sie folgt demselben Muster wie die Host-Anker: Der Host prueft selbst, mit Schluesseln, die er selbst hinterlegt hat. C bleibt als spaeterer Schritt moeglich und baut auf B auf.

### 4.1 Anfrage v2
`hitl-request` schreibt `"v": 2`. `diff_hash` = SHA-256 ueber **laengenpraefixierte** Felder (wie `audit/chain.rs`) mit Praefix `adc-hitl-request-v2`: `id`, `author`, `action`, `class`, `tier`, `policy`, `risk`, `context_sha256` (leer, wenn nicht vorhanden). `hitl-request` lehnt eine ID ab, fuer die schon eine offene Anfrage existiert.

Fortsetzen eines Agenten bekommt eine echte Anfrage (`hitl-request`, ID `control:resume:<agent>:<nonce>`) statt eines im Plugin errechneten Hashes. So gilt fuer beide Faelle derselbe Pruefweg.

### 4.2 Eine einzige Stelle, die freigibt
- `adc-core approve` bleibt der Token-Weg, neu `adc-core approve-passkey` (Assertion auf stdin).
- Beide **lesen die Anfrage aus der Kette**, rechnen `diff_hash` nach, nehmen den Autor von dort (nicht vom Aufrufer), lehnen bereits entschiedene Anfragen ab und pruefen Selbstfreigabe, Ablauf und Einmaligkeit.
- Einmaligkeit wird **aus der Kette** bestimmt (Nonce kommt in keiner frueheren `hitl_approved` vor), in derselben Schreibtransaktion wie der neue Eintrag. `hitl_nonce` entfaellt.
- `audit-append` lehnt `hitl_approved` und `hitl_request` ab. Das verhindert Fehler und Umwege im Code, **nicht** einen Angreifer mit dem Audit-Schluessel.

### 4.3 Nachweis im Eintrag
`hitl_approved` enthaelt `"v": 2`, `issue_id`, `diff_hash`, `author`, `approver`, `method` und `proof`:
- `token`: das signierte Token (Nonce, Ablauf, Signatur).
- `passkey`: `credential_id`, `authenticator_data`, `client_data_json`, `signature`, `nonce`, `expires`. Die Challenge bleibt wie in ADR-0027 (`{v, issue_id, diff_hash, expires, nonce}`); Rust muss dieselben Bytes erzeugen (gemeinsamer Testvektor).

Ein Nachweis ist eine Signatur, kein Geheimnis. Er enthaelt keine Inhalte der Anfrage. Er ist an Anfrage und Nonce gebunden und nach Gebrauch wertlos. Die Regel "Audit nur mit Hashes" (keine Klartext-Inhalte) bleibt eingehalten.

### 4.4 Hinterlegte Freigeber
Datei `approvers.json`: je Freigeber Ed25519-Public-Key und/oder Passkey (Public Key als SPKI, `credential_id`), dazu `rp_id` und `origin`.
- **Host** (`~/adc-anchor/approvers.json`): massgeblich fuer die Nachpruefung. Aenderungen nur von Hand; ein Passkey wird erst uebernommen, wenn Hakan seinen Fingerabdruck verglichen hat.
- **VM**: Kopie fuer die Pruefung beim Freigeben. Die Registrierung im Plugin allein reicht nicht fuer den Host.

### 4.5 Nachpruefung
`adc-core verify-approvals --db <db> --pubkey-file <pub> --approvers <datei> --from <seq>`: Ab dem Stichtag muss jede `hitl_approved` (a) v2 sein, (b) einen gueltigen Nachweis eines hinterlegten Freigebers haben, (c) zu einer frueheren Anfrage passen, deren `diff_hash` nachgerechnet stimmt, (d) eine noch nicht benutzte Nonce tragen, (e) die einzige Entscheidung zu dieser Anfrage sein. Der stuendliche Anker-Lauf ruft das auf derselben Datenbankkopie auf; Verstoss = `ALARM`.

Der Zeitstempel eines Eintrags stammt aus der VM. Die Pruefung "innerhalb der Gueltigkeit" ist deshalb nur eine Plausibilitaet.

### 4.6 Verbraucher
Linear-Bridge und Posteingang werten `hitl_approved` ab dem Stichtag nur mit passendem `diff_hash`; die Bridge ruft dafuer `verify-approvals` auf, statt selbst Nachweise zu pruefen. `Fortsetzen` geschieht erst **nach** erfolgreicher Freigabe; Pausieren geschieht immer, ein fehlender Audit-Eintrag wird gemeldet.

### 4.7 Altbestand
Die vorhandenen Freigaben haben keinen gespeicherten Nachweis und bleiben **nicht nachpruefbar**. Sie werden nicht veraendert. Der Stichtag (Eintragsnummer) wird bei der Umstellung auf dem Host hinterlegt. Offene v1-Anfragen werden vor der Umstellung entschieden (am 2026-11-26 war nach der Ablehnung von `ui-test-1` keine bekannt offen).

## 5. Folgen
- **Leichter:** Freigaben sind belegbar; ein Pruefweg statt zwei; Faelschungen fallen spaetestens beim naechsten Host-Lauf auf (solange VM an und Host unversehrt).
- **Schwerer:** Neue Passkeys brauchen einen Schritt auf dem Host. Format-Wechsel verlangt gemeinsames Deployment von `adc-core`, Plugin, Bridge und dem hinterlegten `adc-core` im Anker-Ordner.
- **Abhaengigkeit:** ADC prueft ES256 bisher bewusst ohne Zusatzpaket in Node (ADR-0027). Fuer Rust wird eine Bibliothek noetig. Vorschlag `ring` (`ECDSA_P256_SHA256_ASN1`): Version 0.17.14 und mehrere benoetigte Pakete liegen im Cargo-Cache der VM. **Noch nicht geprueft:** Bau ohne Netz und `cargo deny` (Lizenzen). `p256` war laut ADR-0027 offline nicht verfuegbar.

## 6. Was dieser Entwurf nicht loest
1. Eine uebernommene VM kann weiterhin **handeln** (z. B. Agenten direkt ueber Paperclip fortsetzen), ohne eine Freigabe zu schreiben. Der Host sieht nur, was in der Kette steht.
2. Die Passkey-Abfrage am Handy zeigt **nicht**, welche Aktion signiert wird. Eine manipulierte Oberflaeche kann A anzeigen und fuer B signieren lassen. Die Nachpruefung zeigt danach, dass B freigegeben wurde.
3. Es gibt noch keinen Agenten, der selbst Freigaben anfordert, und ausser `Fortsetzen` keine Aktion, die technisch an eine Freigabe gebunden ist. Das ist eine eigene Entscheidung.
4. Eintraege zwischen zwei Anker-Laeufen kann ein Angreifer noch entfernen.

## 7. Umsetzung (nach Annahme), je Schritt Test zuerst

> **Nicht einzeln deployen.** Ab Schritt 2 lehnt `adc-core` das `Fortsetzen` im heutigen Plugin ab (keine Anfrage in der Kette, `unknown_request`). `adc-core`, Plugin, Bridge und Anker-Lauf gehen erst mit Schritt 7 gemeinsam in den Betrieb.

1. [x] Abhaengigkeit pruefen (2026-11-26, Wegwerf-Kopie in der VM): `ring` 0.17.14 baut offline als Release; neu im Lockfile fuer Linux sind `ring`, `untrusted`, `getrandom` 0.2 (weitere Eintraege sind Windows-/WASI-Ziele). `cargo deny` offline: `bans`, `licenses`, `sources` und `advisories` ok (Advisory-DB Stand 2026-11-21; RUSTSEC-2025-0009 ist ab 0.17.12 behoben). Ins Repo kommt die Abhaengigkeit erst mit Schritt 3.
2. [x] Anfrage v2 und `approve` mit Anfrage aus der Kette (B3, B4, B6), 2026-11-26. `approve` ignoriert ein uebergebenes `--author`; der Token-Nachweis steht unter `proof`.
3. [x] `approve-passkey` mit Testvektoren aus `webauthn.ts`; Sperre in `audit-append`, 2026-11-26. Der Freigeber folgt aus der `credential_id` in `approvers.json` (`{rp_id, origin, approvers: {<name>: {passkeys: [{credential_id, spki}]}}}`); E4 gilt in der gemeinsamen Kettenpruefung. Den Zaehler `signCount` prueft nur das Plugin, gegen Wiederverwendung wirkt die Nonce.
4. [x] `verify-approvals`, einschliesslich Faelschungstests (fremder Schluessel, falscher Hash, doppelte Nonce, fehlender Nachweis), 2026-11-26. `approvers.json` traegt je Freigeber zusaetzlich `ed25519` (Hex). Ausgabe `{ok, error, checked, approved, violations}`, Exit 1 bei Verstoss, `--from` ist Pflicht. Eine `hitl_denied` nach der Freigabe derselben Anfrage gilt als Verstoss (`conflicting_decision`); beim Ablauf gelten 60 s Spielraum zum Zeitstempel.
5. [x] Plugin ruft `adc-core` auf statt selbst zu schreiben; Fortsetzen erst nach Freigabe (B1, B7); `h6-approve.sh` anpassen, 2026-11-26. Neu: Aktion `resume-request` (eine offene Anfrage je Agent und Nutzer) und Einstellung `approversFile`. `control:resume` wird nur beim Agenten freigegeben (nicht auf Freigabe-Board oder per Terminal). Der Passkey-Freigeber kommt aus `approvers.json`; `approverId` gilt nur noch fuer den Token-Weg. `test_inbox_e2e.py` ist angepasst, aber noch nicht gegen Paperclip gelaufen (Schritt 7).
6. [x] Bridge (B5) und Anker-Lauf; `approvers.json` auf dem Host (Code und Anleitung, 2026-11-26). Beide pruefen erst, wenn der Stichtag gesetzt ist (Host: `approvals.from`; Bridge: `ADC_APPROVALS_FROM`). Die Bridge laesst `adc-core` in der VM pruefen; massgeblich ist der Host. Posteingang (`inbox.ts`, `hitl_pending.py`): eine Freigabe zaehlt immer nur mit passendem `diff_hash`, ohne Stichtag. `approvers.json` auf dem Host legt Hakan an (Anleitung in `SECURITY/anchors/README.md`, Schritt 7).
7. [x] Gemeinsames Deployment, Stichtag setzen, je eine Probe-Freigabe per Token und Passkey (durch Hakan), 2026-11-26.
   - Stand `1c9c9b4`, `adc-core` Release sha256 `d9c132e5` (VM, `target/debug/`, Anker-Ordner). `approversFile` ueber die Plugin-API gesetzt; das gespeicherte Manifest kennt das Feld noch nicht. Stichtag **60210** (Host `approvals.from`, Bridge-Unit).
   - Nachweise: seq 60212 `hitl_approved` (`h7-token`, Token), 60213 Wiederholung abgelehnt (`replay`), 60214 `hitl_approved` (`h7-passkey`, Passkey). Anker-Lauf auf dem Host: `Freigaben ok (2 geprueft)`, Anker bei 60214; Bridge ohne Auffaelligkeit.
   - Rueckweg: erst Plugin (VM `plugin-backup-adr0035-20261126-1336`), dann `adc-core` (`adc-core.pre-adr0035-20261126-1336`), Broker neu starten; Plugin-Konfiguration aus `~/adc-wp6/plugin-config-pre-adr0035-20261126-1347.json`; `approvals.from` und Bridge-Einstellungen entfernen (Host-Sicherung `~/adc-backup-adr0035-20261126-1336`).
   - Offen: `Fortsetzen` ist nur in Tests geprueft, nicht im Betrieb. `infrastructure/vm/test_inbox_e2e.py` lief nicht und darf **nicht** gegen die Produktionsinstanz laufen (loescht das Plugin samt Passkey, `purge=true`).

## 8. Entscheidungen (Hakan, 2026-11-26: alle wie vorgeschlagen)
| Nr. | Frage | Entscheidung |
|---|---|---|
| E1 | Option A, B oder C? | B |
| E2 | `ring` als neue Abhaengigkeit, falls Schritt 1 gelingt? | ja |
| E3 | Darf der Nachweis (Signaturdaten) in der Kette stehen? | ja |
| E4 | Fortsetzen: Anfrage und Freigabe durch dieselbe Person erlauben (heute faktisch so)? | ja, nur fuer `control:resume`; fuer alle anderen Anfragen bleibt Selbstfreigabe verboten |
| E5 | Terminal-Token als Notfallweg behalten? | ja |
| E6 | Option C (getrennte Benutzer) vormerken? | ja, als eigene Entscheidung nach B |

## 9. Nachtrag 2026-11-26: dritter Freigabeweg (beim Umsetzen gefunden, in Abschnitt 1 uebersehen)
`services/linear-bridge/bridge.py` hat einen eigenen Weg: `submit` schreibt `hitl_submitted` mit einem **vom Aufrufer gelieferten** `diff_hash` (ohne `hitl_request`), `approve` ruft danach `adc-core approve` und setzt Linear auf `Approved`. Mit 4.2 ("die Anfrage steht in der Kette") funktioniert er nicht mehr; die Bridge-Tests wuerden mit neu gebautem `adc-core` scheitern. In der Produktionskette gibt es am 2026-11-26 **keinen** `hitl_submitted`-Eintrag. `docs/iteration-8/ERSTE_AUFGABE.md` beschreibt: Freigaben bleiben im Plugin, Linear ist nur Anzeige.

| | E7-a: Linear-Freigabeweg entfernen | E7-b: auf Anfrage v2 umstellen |
|---|---|---|
| Inhalt | `submit`/`approve` und `hitl_submitted` entfallen; Abgleich und Alarm "Approved ohne signierte Freigabe" bleiben | `submit` legt per `hitl-request` eine v2-Anfrage an; Linear zeigt den dort berechneten Hash |
| Folge | ein Freigabeweg weniger; Status `Approved` in Linear gilt nie als Freigabe | zweite Oberflaeche zum Freigeben bleibt, mehr Code und Tests |

**Entschieden: E7-a** (Hakan, 2026-11-26), umgesetzt am selben Tag. Der Alarm ordnet `Approved` in Linear weiter ueber die Linear-ID einer `hitl_approved` zu; ab Schritt 6 zusaetzlich nur mit gueltigem Nachweis.

