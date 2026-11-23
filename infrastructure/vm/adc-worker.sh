#!/usr/bin/env bash
# ADC-Worker steuern (Host). Aufruf: adc-worker.sh start|stop|status|once|log
# Beantwortet Paperclip-Aufgaben, die research/qm/ceo/project_management zugewiesen sind (siehe adc_worker.py).
set -u
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
D=$HOME/Projekte/adc-research; mkdir -p "$D"
PIDF=$D/worker.pid; LOG=$D/worker.log
running() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
if systemctl --user cat adc-worker.service >/dev/null 2>&1; then   # als systemd-Dienst installiert
  case "${1:-status}" in
    start) systemctl --user start adc-worker.service && echo "gestartet (systemd), Log $LOG" ;;
    stop) systemctl --user stop adc-worker.service && echo "beendet (systemd; startet beim naechsten Systemstart/Login wieder, dauerhaft aus: systemctl --user disable adc-worker)" ;;
    status) systemctl --user is-active --quiet adc-worker.service && echo "laeuft (systemd)" || { echo aus; exit 1; } ;;
    once) python3 "$HERE/adc_worker.py" once ;;
    log) tail -n 30 "$LOG" ;;
    *) echo "Aufruf: $0 start|stop|status|once|log"; exit 2 ;;
  esac
  exit $?
fi
case "${1:-status}" in
  start) running && { echo "laeuft (pid $(cat "$PIDF"))"; exit 0; }
         setsid nohup python3 "$HERE/adc_worker.py" loop 30 >> "$LOG" 2>&1 < /dev/null & echo $! > "$PIDF"; echo "gestartet (pid $!), Log $LOG" ;;
  stop)  running && kill "$(cat "$PIDF")" && echo beendet || echo "lief nicht"; rm -f "$PIDF" ;;
  status) running && echo "laeuft (pid $(cat "$PIDF"))" || { echo aus; exit 1; } ;;
  once)  python3 "$HERE/adc_worker.py" once ;;
  log)   tail -n 30 "$LOG" ;;
  *) echo "Aufruf: $0 start|stop|status|once|log"; exit 2 ;;
esac
