#!/usr/bin/env bash
# Faehrt die ADC-VM sauber herunter (z. B. vor einem Snapshot). Ollama auf dem Host bleibt unberuehrt.
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
ssh -i "$KEY" -p 2223 -o ConnectTimeout=5 deb@127.0.0.1 'sudo poweroff' 2>/dev/null
while pgrep -x qemu-system-x86 >/dev/null; do sleep 2; done
echo "VM aus. Snapshot: qemu-img snapshot -c <name> $HOME/adc-vm.qcow2"
