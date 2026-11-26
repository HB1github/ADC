#!/usr/bin/env bash
# Installiert die Sprachschicht in der VM aus dem Offline-Paket (kein Netz, kein apt).
# Voraussetzung: tools/voice-fetch.sh hat ~/adc-wp1b/voice befuellt.
#
#   tools/voice-install.sh          Paket ist schon in der VM
#
# Auf dem Host aufrufen; das Skript arbeitet per ssh in der VM.
set -euo pipefail
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
ssh -i "$KEY" -p 2223 deb@127.0.0.1 'bash -s' <<'REMOTE'
set -eu
cd "$HOME/adc-wp1b"
[ -d voice/wheels ] || { echo "FEHLER: voice/wheels fehlt (zuerst tools/voice-fetch.sh --push)"; exit 2; }
# python3-venv fehlt in der VM, deshalb venv ohne pip und das vorhandene pip mit --python
[ -x venv-voice/bin/python ] || python3 -m venv --without-pip venv-voice
"$HOME/venv-adc/bin/pip" --python venv-voice/bin/python -q install --no-index \
  --find-links "$HOME/adc-wp1b/voice/wheels" faster-whisper piper-tts "av==15.1.0"
venv-voice/bin/python -c "import faster_whisper, piper; print('Sprachschicht bereit')"
REMOTE
