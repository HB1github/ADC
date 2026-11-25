#!/usr/bin/env bash
# Paperclip laeuft in der VM auf 127.0.0.1:3100. Der Host hat keinen Port dorthin.
# Dieses Skript oeffnet den Tunnel, damit der Browser auf dem Host http://localhost:3100 nutzen kann.
#
#   tools/paperclip-tunnel.sh start     (Hintergrund, ueberlebt das Terminal)
#   tools/paperclip-tunnel.sh stop
#   tools/paperclip-tunnel.sh status
#
# Immer "localhost" verwenden, nicht 127.0.0.1: der Passkey ist an http://localhost:3100 gebunden.
set -euo pipefail
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
PORT=${ADC_BOARD_PORT:-3100}
LOG=${TMPDIR:-/tmp}/adc-board-tunnel.log

running() { pgrep -f "ssh .*-L $PORT:127.0.0.1:$PORT" >/dev/null 2>&1; }

case "${1:-status}" in
  start)
    if running; then echo "Tunnel laeuft schon: http://localhost:$PORT"; exit 0; fi
    ssh -f -N -i "$KEY" -p 2223 -o ExitOnForwardFailure=yes \
      -L "$PORT:127.0.0.1:$PORT" deb@127.0.0.1 2>"$LOG"
    sleep 1
    code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "http://localhost:$PORT/" || true)
    if [ "$code" = "200" ]; then echo "Tunnel offen: http://localhost:$PORT";
    else echo "Tunnel gestartet, aber keine Antwort (HTTP $code). Log: $LOG"; exit 2; fi ;;
  stop)
    pkill -f "ssh .*-L $PORT:127.0.0.1:$PORT" && echo "Tunnel beendet" || echo "Kein Tunnel aktiv" ;;
  status)
    if running; then echo "Tunnel aktiv"; else echo "Tunnel inaktiv"; fi
    curl -s -o /dev/null -w "HTTP %{http_code}\n" --max-time 5 "http://localhost:$PORT/" || true ;;
  *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
