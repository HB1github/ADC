# H6: Erstanker, Schluessel und Rotation (Anleitung fuer Hakan, Schritt fuer Schritt)

Diese Schritte fuehrst **du** aus. Der Agent liest, erzeugt oder speichert keinen echten Schluessel (Regel G13). Alle Befehle zeigen **kein** Geheimnis an: Der private Schluessel wird nur per `< datei` in einen Befehl geleitet, nie ausgegeben. Befehle einzeln einfuegen. `$` = Host, `VM$` = in der VM.

## Warum
Die Audit-Kette ist signiert und verkettet, aber wer die Kette **und** ihren Schluessel hat (der Server), koennte das Ende kuerzen. Ein **Anker** ist eine von dir signierte Momentaufnahme (Laenge + Kopf-Hash), die in Git liegt. Danach faellt Kuerzen oder Umschreiben auf (`adc-core verify --anchors`).

## 1. Anker-Schluessel erzeugen (einmal, auf dem Host)
```
$ mkdir -p ~/adc-secrets && chmod 700 ~/adc-secrets
```
```
$ (umask 077; openssl rand -hex 32 > ~/adc-secrets/hakan_anchor.seed)
```
Die Datei enthaelt den privaten Schluessel (64 Hex-Zeichen). **Nie anzeigen, nie in Chat, Repo oder Screenshot.** Sicherung: auf einem verschluesselten Datentraeger oder im Passwortmanager als Datei/Notiz ablegen (nicht nur diese eine Kopie).

## 2. Oeffentlichen Schluessel ableiten (der Schluessel geht nur per SSH-Eingabe in die VM und wird dort nicht gespeichert)
```
$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 '~/adc-wp1b/bin/adc-core pubkey --key-stdin' < ~/adc-secrets/hakan_anchor.seed > SECURITY/keys/hakan_anchor.pub.hex
```
Im Repo-Ordner ausfuehren. Der Public Key ist oeffentlich (darf in Git).

## 3. Erstanker setzen
```
$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 '~/adc-wp1b/bin/adc-core anchor --db ~/adc-wp1b/run/audit.db --key-file /dev/stdin --out ~/adc-wp1b/run/anchors.jsonl' < ~/adc-secrets/hakan_anchor.seed
```
Ausgabe: eine JSON-Zeile (n, head, ts, sig) - ein Anker, kein Geheimnis.

## 4. Pruefen (Kette + Anker mit deinem Public Key)
```
$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 "~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub --anchors ~/adc-wp1b/run/anchors.jsonl --anchor-pubkey $(cat SECURITY/keys/hakan_anchor.pub.hex)"
```
Erwartung: `OK: N entries verified, 1 anchors verified`.

## 5. Anker in Git ablegen (du)
```
$ scp -i ~/.ssh/adc_vm_key -P 2223 deb@127.0.0.1:adc-wp1b/run/anchors.jsonl SECURITY/anchors/audit_anchors.jsonl
```
```
$ git add SECURITY/anchors/audit_anchors.jsonl SECURITY/keys/hakan_anchor.pub.hex
```
```
$ git commit -m "Add first audit anchor and anchor public key"
```
```
$ git push origin iteration-4
```
Nie per Force-Push ueberschreiben (sonst verliert der Anker seinen Wert). Danach regelmaessig (z. B. woechentlich oder nach groesseren Laeufen) Schritt 3, 4 und 5 wiederholen (jeweils neuer Anker, Datei waechst).

## 6. Freigabe-Schluessel (Notfallweg per Terminal-Token) - ERLEDIGT 2026-11-21
Hakan hat `hakan_approver.seed` erzeugt, `SECURITY/keys/hakan_approver.pub.hex` committet; der Agent hat die Public-Key-Datei in der VM ersetzt (`demo-approver.pub`, Backup `.bak-20261121`); Test: Token mit dem alten Demo-Schluessel wird mit `invalid_signature` abgelehnt. Token erzeugen: siehe `docs/GEBRAUCHSANWEISUNG.md` Abschnitt 6.
Im Alltag gilt der **Passkey** (Handy). Der Terminal-Token-Weg bleibt als Notfall. **Achtung:** Heute prueft der Server Token gegen den Demo-Schluessel, dessen privater Teil in der VM liegt (`~/adc-wp1b/run/demo-approver.key`); wer VM-Zugriff hat, koennte Token faelschen. Der Passkey-Weg ist davon nicht betroffen. Fuer Produktion: eigenen Freigabe-Schluessel erzeugen und den Demo-Schluessel ersetzen:
```
$ (umask 077; openssl rand -hex 32 > ~/adc-secrets/hakan_approver.seed)
```
```
$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 '~/adc-wp1b/bin/adc-core pubkey --key-stdin' < ~/adc-secrets/hakan_approver.seed > SECURITY/keys/hakan_approver.pub.hex
```
Dann den **Public Key** (nicht den privaten!) in der Plugin-Konfiguration `approverPubkeyFile` eintragen lassen: Sag dem Agenten "Approver-Key ersetzen" - er kopiert nur `hakan_approver.pub.hex` in die VM und setzt die Konfiguration. Token erzeugst du danach mit `~/adc-secrets/hakan_approver.seed` per `adc-core sign-approval ... --key-stdin < datei` ueber SSH (Schluessel nur per Eingabe, nicht in der VM speichern).

## 7. Rotation
- **Anker-/Freigabe-Schluessel:** neuen Schluessel wie oben erzeugen, neuen Public Key committen, alten Anker-Schluessel nicht mehr verwenden (alte Anker bleiben mit dem alten Public Key pruefbar: Public Keys aufbewahren, nicht loeschen).
- **Audit-Schluessel des Servers (Kette):** Rotation ist **noch nicht** unterstuetzt (die Kette wird mit genau einem Public Key geprueft). Vorgehen bis dahin: alte Kette mit letztem Anker archivieren, neue Datenbank mit neuem Schluessel beginnen, beide Public Keys dokumentieren [OFFEN: Unterstuetzung mehrerer Schluessel in `verify`].
- **Board-Passwort** (`board@adc.invalid`): in Paperclip aendern, neuen Wert nur im Passwortmanager halten, Datei `~/adc-wp6/board.pw` in der VM danach loeschen.
- **Frueher versehentlich angezeigte Schluessel/Tokens:** beim jeweiligen Dienst neu ausstellen (z. B. Linear-Token) und das alte widerrufen.

## 8. Ablage (Regeln)
`~/adc-secrets/` nur fuer dich lesbar (0700/0600), nicht im Repo, nicht in Backups ohne Verschluesselung. `SECURITY/keys/*.pub.hex` und `SECURITY/anchors/` sind oeffentlich und gehoeren in Git.
