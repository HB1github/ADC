#!/usr/bin/env bash
# Installiert den ADC-Worker als systemd-Benutzerdienst (startet nach Anmeldung bzw. beim Systemstart, startet bei Absturz neu).
# Aufruf: adc-install-service.sh install|install-stack|uninstall|status      Nur Dateien im eigenen Home; kein sudo.
# Optional (einmalig, damit der Dienst auch ohne Anmeldung beim Systemstart laeuft): loginctl enable-linger "$USER"
set -eu
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
SRC=$HERE/../systemd/adc-worker.service
DST=$HOME/.config/systemd/user/adc-worker.service
case "${1:-status}" in
  install)
    mkdir -p "$HOME/.config/systemd/user" "$HOME/Projekte/adc-research"
    bash "$HERE/adc-worker.sh" stop >/dev/null 2>&1 || true   # evtl. laufenden Hintergrundprozess beenden (kein Doppel-Worker)
    cp "$SRC" "$DST"
    systemctl --user daemon-reload
    systemctl --user enable --now adc-worker.service
    echo "Dienst installiert und gestartet."
    loginctl show-user "$USER" -p Linger 2>/dev/null | grep -q yes && echo "Linger: an (Start beim Systemstart)" \
      || echo "Linger: aus. Fuer Start beim Systemstart ohne Anmeldung einmalig: loginctl enable-linger $USER"
    systemctl --user --no-pager status adc-worker.service | sed -n 1,5p ;;
  install-stack)  # optional: ganzen Stack (VM, Paperclip, Broker, Worker) beim Systemstart starten; braucht Ollama beim Booten (sudo systemctl enable ollama)
    cp "$HERE/../systemd/adc-stack.service" "$HOME/.config/systemd/user/adc-stack.service"
    systemctl --user daemon-reload; systemctl --user enable adc-stack.service
    echo "Stack-Dienst aktiviert (startet beim naechsten Systemstart). Ollama fuer den Systemstart: sudo systemctl enable ollama" ;;
  uninstall)
    systemctl --user disable --now adc-worker.service 2>/dev/null || true
    systemctl --user disable adc-stack.service 2>/dev/null || true
    rm -f "$DST" "$HOME/.config/systemd/user/adc-stack.service"; systemctl --user daemon-reload; echo "Dienst entfernt." ;;
  status) systemctl --user --no-pager status adc-worker.service 2>&1 | sed -n 1,6p ;;
  *) echo "Aufruf: $0 install|uninstall|status"; exit 2 ;;
esac
