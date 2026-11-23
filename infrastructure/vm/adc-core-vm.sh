#!/usr/bin/env bash
# Fuehrt `adc-core` in der VM aus (fuer Host-Dienste wie die Linear-Bridge). Argumente werden sicher gequotet; stdin wird durchgereicht.
# Aufruf wie das Programm selbst: adc-core-vm.sh audit-export --db ... (Pfade gelten in der VM)
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
exec ssh -i "$KEY" -p 2223 -o ConnectTimeout=5 -o BatchMode=yes deb@127.0.0.1 "$(printf '%q ' /home/deb/adc-wp1b/bin/adc-core "$@")"
