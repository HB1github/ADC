# Paperclip-Zugang wiederherstellen (Board-Login verloren)

Lage: Sign-up ist zu (ADR-0026), das Passwort des Board-Kontos ist unbekannt. Weg: einmaliger Bootstrap-Einladungslink der Paperclip-CLI legt einen **neuen** Instanz-Admin an; du setzt das Passwort selbst im Browser. Das alte Konto bleibt unveraendert. Dies aendert die Authentifizierung der produktiven Instanz (Hakans Freigabe noetig).

## Schritte
1. **Snapshot** (VM aus): `qemu-img snapshot -c adc-it4-vor-zugang-2026-11-21 /home/hb/adc-vm.qcow2`, VM danach wieder starten (Startbefehl: `infrastructure/vm/README.md`). Alternative ohne Ausschalten: Config-Backup `~/paperclip-wp6-home` kopieren.
2. **Paperclip laeuft** in der VM (`bash ~/adc-wp1b/run/start.sh`, Health: `curl http://127.0.0.1:3100/api/health` = 200).
3. **Einladungslink erzeugen** (in der VM, Node 24):
   `cd ~/paperclip && PATH=$HOME/opt/node/bin:$PATH node cli/node_modules/tsx/dist/cli.mjs cli/src/index.ts auth bootstrap-ceo --force -d $HOME/paperclip-wp6-home --base-url http://127.0.0.1:3100 --expires-hours 1`
   Ausgabe: `Invite URL: http://127.0.0.1:3100/invite/pcp_bootstrap_...` (einmalig, 1 h gueltig; den Link nicht teilen oder speichern).
4. **Tunnel** am Host: `ssh -i ~/.ssh/adc_vm_key -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1`.
5. **Link im Browser** oeffnen, E-Mail und ein starkes neues Passwort selbst vergeben (Passwortmanager!), Einladung annehmen.
6. **Plugin freischalten:** Die neue Nutzer-ID muss in der Plugin-Konfiguration unter `allowedUserIds` stehen, sonst sind Freigeben/Pausieren gesperrt (nur Lesen). ID aus Paperclip (Profil/Mitglieder) ablesen und per `POST /api/plugins/<id>/config` eintragen (bestehende Werte beibehalten) - das kann der Agent nach Hakans Wort uebernehmen.
7. Test: `/ADC/adc-agents` laden; MFA fehlt weiterhin (ADR-0026: nur Loopback/Tunnel, starkes Passwort, Sign-up zu).

## Risiken
Zweiter Admin-Account (spaeter nicht mehr benoetigte Konten entfernen), Link nur einmal verwendbar, Passwort nie in Chat/Repo/Logs.
