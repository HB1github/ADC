# Blocker Iteration 2

(keine)

## 2026-11-21 Egress ist nur überwacht, nicht erzwungen (Entscheidung Hakan)
- Was: WP4 hat gemessen: Das VM-Netz (QEMU user-net) lässt pypi.org, npm, github.com, deb.debian.org zu. `egress-check.sh` erkennt Verstöße (Detektion), blockiert aber nichts. Die "Allowlist" aus Iteration 1 (G6) ist damit eine Prüfung, keine technische Sperre.
- Empfehlung: Sperre auf QEMU-Ebene (`-nic user,restrict=on` plus gezielte `guestfwd`/hostfwd nur zu 10.0.2.2:11434), Paketinstallation dann nur über den Host-Weg wie in WP4. Das ändert den VM-Start und braucht Neustart; Rückweg = alter Startbefehl.
- Hakan: [ ] umsetzen  [ ] so lassen (Detektion genügt)  — bis dahin gilt AK4/G6 nur als "überwacht".
