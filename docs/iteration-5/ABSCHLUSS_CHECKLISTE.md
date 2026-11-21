# Abschluss-Checkliste Iteration 4/5 (fuer Hakan)

Stand 2026-11-21. Alles hier fuehrst du aus (oder gibst dem Agenten das genannte Stichwort). Befehle einzeln einfuegen, `$` = Host. Es wird nie ein Passwort oder Schluessel angezeigt.

## 1. Aufraeumen: Screenshots und Board-Passwort
**Stand 2026-11-21: b) Passwort rotiert (Hakan: "Passwort rotieren"), 3) Demo-Schluessel geloescht (Hakan: "Demo-Schluessel loeschen"); a) Screenshots loescht Hakan selbst. Skript fuer kuenftige Rotationen: `infrastructure/vm/rotate_board_password.py` (liest das alte Passwort per Eingabe, legt keine Datei an, gibt das neue nur in die Zwischenablage aus; Aufruf steht im Kopf der Datei). `board.pw` in der VM ist geloescht, Passwort liegt nur im Passwortmanager.**

**a) Screenshots mit sichtbarem Passwort loeschen** (nur diese zwei, sie zeigen das Passwort im Terminal):
```
$ rm "/home/hb/Bilder/Bildschirmfotos/Bildschirmfoto vom 2026-11-21 20-56-33.png" "/home/hb/Bilder/Bildschirmfotos/Bildschirmfoto vom 2026-11-21 21-00-54.png"
```
Danach im Papierkorb leeren, falls dein Desktop sie dorthin verschoben hat. Pruefen, dass kein weiteres Bild ein Passwort zeigt.

**b) Board-Passwort aendern** (`board@adc.invalid`). Paperclip hat dafuer keine Oberflaeche (geprueft). Zwei Wege:
- **Empfohlen, Stichwort "Passwort rotieren":** Der Agent meldet sich in der VM mit dem alten Passwort an (aus `~/adc-wp6/board.pw`, nie angezeigt), setzt ueber die Auth-Schnittstelle ein neues zufaelliges Passwort, schreibt es mit Rechten 0600 in dieselbe Datei und kopiert es **nur in deine Zwischenablage** (`xsel`). Du fuegst es im Passwortmanager ein (Strg+V) und leerst die Zwischenablage (`$ xsel -c`). Danach loescht du die Datei in der VM (siehe 3) oder behaeltst sie bis zur naechsten Rotation. Das Verfahren ist noch nicht gegen die Instanz getestet; der Agent testet es zuerst und meldet das Ergebnis.
- **Manuell:** nur mit Aufwand ueber die Datenbank; nicht empfohlen.

## 2. Pull-Requests mergen (GitHub, im Browser)
Die PRs sind gestapelt (Basis jeweils der Vorgaenger). **Reihenfolge: #5, #4, #3, #2, #1** (nicht 1 zuerst, sonst fehlen die anderen Aenderungen in `main`). Jeweils **"Create a merge commit"** waehlen (kein Squash, kein Rebase) und **"Delete branch" nicht anklicken**, bis alle fuenf gemergt sind:

| Schritt | PR | von -> nach |
|---|---|---|
| 1 | #5 Iteration 4/5 | `iteration-4` -> `iteration-3` |
| 2 | #4 Iteration 3 | `iteration-3` -> `iteration-2` |
| 3 | #3 Iteration 2 | `iteration-2` -> `iteration-1` |
| 4 | #2 Iteration 1 | `iteration-1` -> `iteration-0` |
| 5 | #1 Iteration 0 | `iteration-0` -> `main` |

Vorher je PR kurz pruefen: alle Checks gruen, keine Konflikte (angezeigt unter dem PR). **Getestet:** Die komplette Merge-Kette wurde lokal simuliert, ohne Konflikte; `main` entspricht danach exakt `iteration-4`. Nach dem letzten Merge `main` pruefen (Dateien da, CI auf `main` gruen), dann Branches optional loeschen. `main` hat keinen Branch-Schutz (nur mit GitHub Pro moeglich).

## 3. Demo-Schluessel in der VM loeschen (nach deinem Wort)
Der Demo-Freigabeschluessel ist wirkungslos (der Server prueft gegen deinen Public Key). Die Dateien liegen aber noch in der VM. Stichwort **"Demo-Schluessel loeschen"**: der Agent entfernt dann sicher (`shred -u`): `demo-approver.key`, `demo-approver.key.bak-20261121` und die alten `demo-approver.pub.bak-20261121`; er legt vorher keine Kopie an. Selbst ausfuehren (Host):
```
$ ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'shred -u ~/adc-wp1b/run/demo-approver.key ~/adc-wp1b/run/demo-approver.key.bak-20261121 ~/adc-wp1b/run/demo-approver.pub.bak-20261121 && echo geloescht'
```
Weitere alte Sicherungen (erst nach einigen Tagen, wenn alles stabil laeuft): `~/paperclip-wp6-home.pre-passkey-20261121`, `~/paperclip-wp6-home.pre-restore-20261120T233736`, `~/adc-wp1b/bin/adc-core.pre-brain-20261121` und alte Snapshots der VM (nur nach deinem Wort).

## 4. Danach (optional)
Rotation des Audit-Schluessels der Kette ist noch nicht unterstuetzt (siehe `H6_ANLEITUNG.md`, Abschnitt 7). Neue Arbeit: Rollenmodell, weiterer Vault fuer ein anderes Projekt, AK-O (offen belassen).
