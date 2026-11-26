#!/usr/bin/env bash
# Startet ADC komplett (Host): Ollama pruefen, VM starten, Paperclip starten, Selbsttest, Tunnel-Hinweis.
# Aufruf: infrastructure/vm/adc-up.sh        (adc-down.sh faehrt die VM sauber herunter)
set -u
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
SSH=(ssh -i "$KEY" -p 2223 -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new deb@127.0.0.1)
ok() { printf '[ok]   %s\n' "$1"; }
bad() { printf '[FEHLT] %s\n' "$1"; }

if curl -s -m3 http://127.0.0.1:11434/api/tags | grep -q 'gemma4:e4b'; then ok "Ollama mit gemma4:e4b"
else bad "Ollama/gemma4:e4b nicht erreichbar -> sudo systemctl start ollama"; exit 1; fi

if ! "${SSH[@]}" true 2>/dev/null; then
  echo "VM startet ..."
  (cd "$HOME" && setsid nohup qemu-system-x86_64 -name adc-vm -enable-kvm -cpu host -smp 6 -m 16G -machine q35 \
    -drive file="$HOME/adc-vm.qcow2",format=qcow2,if=virtio \
    -nic "user,restrict=on,hostfwd=tcp:127.0.0.1:2223-:22,guestfwd=tcp:10.0.2.100:11434-cmd:socat - TCP:127.0.0.1:11434" \
    -vnc 127.0.0.1:1 >/dev/null 2>&1 &)
  for _ in $(seq 1 40); do "${SSH[@]}" true 2>/dev/null && break; sleep 3; done
fi
"${SSH[@]}" true 2>/dev/null && ok "VM erreichbar" || { bad "VM nicht erreichbar"; exit 1; }

code=$("${SSH[@]}" 'curl -s -m3 -o /dev/null -w "%{http_code}" http://127.0.0.1:3100/api/health' 2>/dev/null)
if [ "$code" != 200 ]; then
  echo "Paperclip startet ..."
  "${SSH[@]}" 'bash ~/adc-wp1b/run/start.sh' >/dev/null 2>&1
  for _ in $(seq 1 40); do
    code=$("${SSH[@]}" 'curl -s -m3 -o /dev/null -w "%{http_code}" http://127.0.0.1:3100/api/health' 2>/dev/null)
    [ "$code" = 200 ] && break; sleep 3
  done
fi
[ "$code" = 200 ] && ok "Paperclip laeuft (Health 200)" || { bad "Paperclip antwortet nicht (Health $code)"; exit 1; }

b=$("${SSH[@]}" 'bash ~/adc-wp1b/infrastructure/vm/adc-broker.sh start 2>&1 | tail -1')
case "$b" in *gestartet*|*laeuft*) ok "Broker: $b";; *) bad "Broker: $b";; esac

v=$("${SSH[@]}" '~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub 2>&1 | tail -1')
case "$v" in OK*) ok "Audit-Kette: $v";; *) bad "Audit-Kette: $v";; esac

w=$(bash "$(dirname "$0")/adc-worker.sh" start 2>&1 | tail -1)
case "$w" in *gestartet*|*laeuft*) ok "Worker (Paperclip-Aufgaben): $w";; *) bad "Worker: $w";; esac

echo
echo "Tunnel (eigenes Terminal, offen lassen):"
echo "  ssh -i $KEY -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1"
echo "Browser: http://127.0.0.1:3100"
