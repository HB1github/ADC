# Blocker Iteration 3

## 2026-11-21 Freigabe-Umfang
Hakan hat "Iteration 3 freigeben und starten" erteilt. Nicht ausdruecklich freigegeben und daher offen:
- H4 Podman-Installation in der VM (WP6): ohne Freigabe nur Messung mit vorhandenen Werkzeugen (bwrap, Docker), Podman-Messung wartet. Hakan: [ ] Podman installieren erlaubt
- H7 Push/CI-Lauf (WP7): nur Trockenlauf. Hakan: [ ] Push erlaubt
- Egress (WP8): nicht entschieden, Detektion bleibt; Wiederholung des egress-check in ruhiger VM. Hakan: [ ] erzwingen  [ ] ueberwachen
- Drittes Kostengate "Internal exakt >= 60 %" (WP3): nicht bestaetigt; WP3 wird erst nach bestandenem AK-C und Bestaetigung ausgefuehrt. Hakan: [ ] bestaetigt

## WP8 Egress-Messung (2026-11-21, kein Blocker, Beleg)
`egress-check.sh` 100 s in ruhiger VM, waehrend beide Paperclip-Agenten liefen (Heartbeat-Invoke): Exit 0, nur Allowlist `10.0.2.2:11434`, sonst DHCP-/User-Net-INFO (10.0.2.2:67 usw., ausserhalb Scope). Die 2 :443-Treffer aus WP1b wiederholten sich nicht (vermutlich parallele VM-Arbeit). Netz bleibt weiterhin nur ueberwacht, nicht erzwungen; Entscheidung "erzwingen (QEMU restrict=on)" steht aus.
