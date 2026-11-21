# Paperclip-Zugang wiederherstellen (Board-Login verloren)

Lage: Sign-up ist zu (ADR-0026), das Passwort des Board-Kontos ist unbekannt. Weg: einmaliger Bootstrap-Einladungslink der Paperclip-CLI legt einen **neuen** Instanz-Admin an; du setzt das Passwort selbst im Browser. Das alte Konto bleibt unveraendert. Das aendert die Authentifizierung der produktiven Instanz (Hakans Freigabe noetig, Snapshot vorher). Befehle zeilenweise einzeln ausfuehren (nicht mehrere Zeilen auf einmal einfuegen).

## 1. VM sauber herunterfahren
Der Snapshot geht nur bei ausgeschalteter VM (sonst `Failed to get "write" lock`).
```
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'sudo poweroff'
```
```
while pgrep -x qemu-system-x86 >/dev/null; do sleep 2; done; echo aus
```

## 2. Snapshot anlegen
```
qemu-img snapshot -c adc-it4-vor-zugang-2026-11-21 /home/hb/adc-vm.qcow2
qemu-img snapshot -l /home/hb/adc-vm.qcow2
```
Zurueck zum alten Stand (VM aus): `qemu-img snapshot -a adc-it4-vor-zugang-2026-11-21 /home/hb/adc-vm.qcow2`.

## 3. VM starten (Ollama-Dienst muss laufen: `systemctl status ollama`)
```
cd /home/hb && setsid nohup qemu-system-x86_64 -name adc-vm -enable-kvm -cpu host -smp 6 -m 16G -machine q35 -drive file=/home/hb/adc-vm.qcow2,format=qcow2,if=virtio -nic "user,restrict=on,hostfwd=tcp:127.0.0.1:2223-:22,guestfwd=tcp:10.0.2.100:11434-cmd:socat - TCP:127.0.0.1:11434" -vnc 127.0.0.1:1 >/dev/null 2>&1 &
```
Nach ca. 40 s: `ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 true` muss ohne Fehler zurueckkommen.

## 4. Paperclip starten und pruefen
```
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'bash ~/adc-wp1b/run/start.sh; sleep 25; curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3100/api/health'
```
Ausgabe muss `200` sein (sonst kurz warten, `curl` wiederholen).

## 5. Einladungslink erzeugen (einmalig, 1 h gueltig)
```
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'cd ~/paperclip && PATH=$HOME/opt/node/bin:$PATH node cli/node_modules/tsx/dist/cli.mjs cli/src/index.ts auth bootstrap-ceo --force -d $HOME/paperclip-wp6-home --base-url http://127.0.0.1:3100 --expires-hours 1'
```
Ausgabe: `Invite URL: http://127.0.0.1:3100/invite/pcp_bootstrap_...`. Link nicht teilen, nicht in Chat/Repo/Logs einfuegen.

## 6. Tunnel (zweites Terminal, offen lassen)
```
ssh -i ~/.ssh/adc_vm_key -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1
```

## 7. Im Browser
Invite-Link oeffnen, E-Mail und ein starkes neues Passwort selbst vergeben (Passwortmanager), Einladung annehmen. Danach Sidebar: ADC Agenten, ADC Entscheidungen, ADC Steuerung.

## 8. Plugin freischalten
Ohne Eintrag unter `allowedUserIds` ist Schreiben gesperrt (nur Lesen). Nach Schritt 7 nur die **E-Mail** (kein Passwort) an den Agenten geben; er sucht die Nutzer-ID in der DB und traegt sie in die Plugin-Konfiguration ein (bestehende Werte bleiben).

## Hinweise
Zweiter Admin-Account (nicht mehr benoetigte Konten spaeter entfernen); Link nur einmal verwendbar; MFA fehlt weiterhin (ADR-0026: nur Loopback/Tunnel, starkes Passwort, Sign-up zu).
