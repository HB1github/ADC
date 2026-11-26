#!/usr/bin/env bash
# Credential-Broker im Paperclip-Betrieb (laeuft IN der VM, Iteration 8). Aufruf: adc-broker.sh start|stop|status
# Dienst: `adc-core broker` auf einem Unix-Socket; Agenten erreichen Second Brain nur darueber (ADC_BRAIN_SOCKET, ADC_ROLES_FILE).
# Konfiguration wird bei Bedarf erzeugt (Vault/Index/Audit-Schluessel der Instanz); keine Schluessel werden angezeigt.
set -eu
B=${ADC_BASE:-$HOME/adc-wp1b}
D=$B/run/broker
mkdir -p "$D"; chmod 700 "$D"
CORE=$B/bin/adc-core
SOCK=$D/b.sock
PIDF=$D/broker.pid
OLLAMA=${ADC_OLLAMA:-http://10.0.2.100:11434}
MAXC=${ADC_BRAIN_MAX_CLASS:-Internal}
running() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
case "${1:-status}" in
  start)
    running && { echo "Broker laeuft (pid $(cat "$PIDF"))"; exit 0; }
    [ -f "$B/AGENTS/roles.json" ] && cp "$B/AGENTS/roles.json" "$D/roles.json"
    [ -f "$B/AGENTS/tools.json" ] && cp "$B/AGENTS/tools.json" "$D/tools.json"
    [ -f "$D/roles.json" ] || { echo "FEHLT: $D/roles.json (AGENTS/roles.json dorthin kopieren)"; exit 1; }
    [ -f "$D/tools.json" ] || { echo "FEHLT: $D/tools.json (AGENTS/tools.json dorthin kopieren)"; exit 1; }
    printf '{"brain":{"index":"%s","vault":"%s","max_class":"%s","model":"bge-m3","ollama":"%s"},"roles_file":"%s"}' \
      "$B/run/brain/index.db" "$B/brain-vault" "$MAXC" "$OLLAMA" "$D/roles.json" > "$D/config.json"
    echo '{}' > "$D/creds.json"; chmod 600 "$D"/creds.json "$D"/config.json
    rm -f "$SOCK"
    setsid nohup "$CORE" broker --socket "$SOCK" --config "$D/config.json" --creds "$D/creds.json" \
      --db "$B/run/audit.db" --audit-key-file "$B/run/audit.key" > "$D/broker.log" 2>&1 < /dev/null &
    echo $! > "$PIDF"
    for _ in $(seq 1 50); do [ -S "$SOCK" ] && break; sleep 0.2; done
    [ -S "$SOCK" ] && echo "Broker gestartet (pid $(cat "$PIDF"), $SOCK)" || { echo "FEHLER: Socket fehlt, siehe $D/broker.log"; exit 1; } ;;
  stop)
    running && kill "$(cat "$PIDF")" && echo "Broker beendet" || echo "Broker lief nicht"; rm -f "$PIDF" "$SOCK" ;;
  status)
    running && [ -S "$SOCK" ] && echo "laeuft (pid $(cat "$PIDF"))" || { echo "aus"; exit 1; } ;;
  *) echo "Aufruf: $0 start|stop|status"; exit 2 ;;
esac
