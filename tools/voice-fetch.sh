#!/usr/bin/env bash
# Holt das Offline-Paket fuer die Sprachschicht (faster-whisper, Piper, Modell, Stimme).
# Aufruf auf einem Rechner MIT Netz (Host). Die VM hat kein DNS, dort wird nur installiert.
#
#   tools/voice-fetch.sh /tmp/adc-voice          # nur herunterladen
#   tools/voice-fetch.sh /tmp/adc-voice --push   # zusaetzlich in die VM schieben
#
# Danach in der VM:  tools/voice-install.sh (dort dokumentiert).
set -euo pipefail

DEST=${1:-/tmp/adc-voice}
PUSH=${2:-}
WHEELS="$DEST/wheels"
MODEL="$DEST/whisper-small"
VOICE="$DEST/piper-voice"
PY=${PY:-python3}

mkdir -p "$WHEELS" "$MODEL" "$VOICE"

echo "== Wheels (faster-whisper, piper-tts, av 15 wegen faster-whisper 1.2.1)"
"$PY" -m pip download -q -d "$WHEELS" faster-whisper piper-tts "av==15.1.0"

echo "== Whisper-Modell (small, int8 auf CPU)"
for f in model.bin config.json tokenizer.json vocabulary.txt; do
  curl -sSL -o "$MODEL/$f" "https://huggingface.co/Systran/faster-whisper-small/resolve/main/$f"
done
# preprocessor_config.json gehoert nicht zum Set und wird als 404-Seite gespeichert
rm -f "$MODEL/preprocessor_config.json"

echo "== Piper-Stimme (de_DE, medium)"
for f in de_DE-thorsten-medium.onnx de_DE-thorsten-medium.onnx.json; do
  curl -sSL -o "$VOICE/$f" \
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium/$f"
done

du -sh "$WHEELS" "$MODEL" "$VOICE"

if [ "$PUSH" = "--push" ]; then
  KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
  echo "== in die VM uebertragen"
  tar -cf - -C "$DEST" wheels whisper-small piper-voice \
    | ssh -i "$KEY" -p 2223 deb@127.0.0.1 'mkdir -p ~/adc-wp1b/voice && tar -xf - -C ~/adc-wp1b/voice'
  ssh -i "$KEY" -p 2223 deb@127.0.0.1 'bash -s' <<'REMOTE'
set -e
cd ~/adc-wp1b
[ -x venv-voice/bin/python ] || python3 -m venv --without-pip venv-voice
# Die VM hat kein pip im venv (python3-venv fehlt) und kein Netz: vorhandenes pip mit --python
~/venv-adc/bin/pip --python venv-voice/bin/python -q install --no-index \
  --find-links ~/adc-wp1b/voice/wheels faster-whisper piper-tts "av==15.1.0"
venv-voice/bin/python -c "import faster_whisper, piper; print('Sprachschicht bereit')"
REMOTE
fi

cat <<'TIP'
Fertig. In der VM setzen:
  export ADC_PIPER_VOICE=$HOME/adc-wp1b/voice/piper-voice/de_DE-thorsten-medium.onnx
  export ADC_WHISPER_MODEL=$HOME/adc-wp1b/voice/whisper-small
TIP
