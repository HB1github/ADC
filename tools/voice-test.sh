#!/usr/bin/env bash
# Sprachschicht am eigenen Rechner ausprobieren (P1). Rechnet in der VM, hoert/spricht auf dem Host.
#
#   tools/voice-test.sh sag "Bitte pruefe die Rechnung von Nordwind."   # vorlesen
#   tools/voice-test.sh hoer 6                                        # 6 s aufnehmen und erkennen
#   tools/voice-test.sh datei pfad/audio.(wav|webm|mp3)                # vorhandene Datei erkennen
#   tools/voice-test.sh klassifiziere "Text"                           # nur Klasse anzeigen
#   tools/voice-test.sh runde 6                                        # vorlesen, aufnehmen, erkennen, Klasse
#   tools/voice-test.sh geraete                                        # Aufnahme-/Ausgabegeraete zeigen
#
# Das Standardgeraet laeuft ueber PipeWire; "hw:CARD=..." scheitert, solange PipeWire es haelt.
# Anderes Mikrofon:  ADC_MIC=plughw:CARD=PCH,DEV=0 tools/voice-test.sh hoer 6
#
# Die VM hat kein Audio-Geraet; Aufnahme und Wiedergabe bleiben deshalb auf dem Host.
# Audio wird nur durchgereicht und nicht abgelegt (ADR-0034: Audio nach Transkript verwerfen).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
SSH=(ssh -i "$KEY" -p 2223 deb@127.0.0.1)
VM=${ADC_VM_DIR:-/home/deb/adc-wp1b}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

die() { echo "FEHLER: $*" >&2; exit 2; }

vm_env="export ADC_PIPER_VOICE=$VM/voice/piper-voice/de_DE-thorsten-medium.onnx ADC_WHISPER_MODEL=$VM/voice/whisper-small; cd $VM"

sag() {
  local text=${1:?Text fehlt}
  printf '%s' "$text" > "$TMP/say.txt"
  scp -q -i "$KEY" -P 2223 "$TMP/say.txt" deb@127.0.0.1:/tmp/adc-say.txt
  "${SSH[@]}" "$vm_env; venv-voice/bin/python tools/voice.py tts --text-file /tmp/adc-say.txt --out /tmp/adc-say.wav; rm -f /tmp/adc-say.txt"
  scp -q -i "$KEY" -P 2223 deb@127.0.0.1:/tmp/adc-say.wav "$TMP/say.wav"
  aplay -q "$TMP/say.wav" || die "Wiedergabe fehlgeschlagen (aplay, Ausgabegeraet?)"
}

hoer() {
  local secs=${1:-6}
  command -v arecord >/dev/null || die "arecord fehlt (alsa-utils)"
  arecord -l 2>/dev/null | grep -q 'CAPTURE' || die "kein Aufnahmegeraet gefunden"
  echo "> ${secs}s aufnehmen, bitte sprechen ..." >&2
  # ADC_MIC erlaubt ein bestimmtes Geraet; sonst Standardgeraet (PipeWire).
  # Hinweis: "hw:CARD=BRIO" scheitert, solange PipeWire das Geraet haelt -> "pulse" nutzen.
  local dev=()
  [ -n "${ADC_MIC:-}" ] && dev=(-D "$ADC_MIC")
  arecord -q -f S16_LE -r 16000 -c 1 -d "$secs" "${dev[@]}" "$TMP/in.wav" || die "Aufnahme fehlgeschlagen"
  # Stille als klare Meldung, statt sie als "keine Sprache erkannt" zu verstecken
  python3 - "$TMP/in.wav" <<'PYEOF'
import array, sys, wave
w = wave.open(sys.argv[1])
a = array.array("h", w.readframes(w.getnframes()))
peak = max((abs(x) for x in a), default=0)
if peak < 300:
    print(f"HINWEIS: Aufnahme fast still (Pegel {peak}/32767). Mikrofon stumm oder falsches Geraet "
          f"(ADC_MIC=... setzen, Geraete mit 'geraete' anzeigen).", file=sys.stderr)
PYEOF
  scp -q -i "$KEY" -P 2223 "$TMP/in.wav" deb@127.0.0.1:/tmp/adc-in.wav
  "${SSH[@]}" "$vm_env; venv-voice/bin/python tools/voice.py stt /tmp/adc-in.wav; rc=\$?; rm -f /tmp/adc-in.wav; exit \$rc"
}

datei() {
  local f=${1:?Audiodatei fehlt}
  [ -f "$f" ] || die "Datei nicht gefunden: $f"
  local base
  base=$(basename "$f")
  scp -q -i "$KEY" -P 2223 "$f" deb@127.0.0.1:"/tmp/adc-file-$base"
  "${SSH[@]}" "$vm_env; venv-voice/bin/python tools/voice.py stt '/tmp/adc-file-$base'; rc=\$?; rm -f '/tmp/adc-file-$base'; exit \$rc"
}

klassifiziere() {
  local text=${1:?Text fehlt}
  printf '%s' "$text" > "$TMP/k.txt"
  scp -q -i "$KEY" -P 2223 "$TMP/k.txt" deb@127.0.0.1:/tmp/adc-k.txt
  scp -q -i "$KEY" -P 2223 "$ROOT/tools/adc-classify-one.py" deb@127.0.0.1:/tmp/adc-classify.py
  "${SSH[@]}" "$vm_env; venv-voice/bin/python /tmp/adc-classify.py /tmp/adc-k.txt; rm -f /tmp/adc-k.txt"
}

cmd=${1:-}; shift || true
case "$cmd" in
  sag) sag "${1:-}" ;;
  hoer) hoer "${1:-6}" ;;
  geraete)
    echo "== Aufnahme:"; arecord -l 2>/dev/null | grep -A2 CAPTURE | sed -n '1,20p'
    echo "== Ausgabe:"; aplay -l 2>/dev/null | grep -E "^Karte" | sed -n '1,12p'
    echo "== Pegel-Test 2 s (bitte kurz sprechen):"
    dev=()
    [ -n "${ADC_MIC:-}" ] && dev=(-D "$ADC_MIC")
    if arecord -q -f S16_LE -r 16000 -c 1 -d 2 "${dev[@]}" "$TMP/pegel.wav" 2>/dev/null; then
      python3 - "$TMP/pegel.wav" <<'PYEOF'
import array, sys, wave
w = wave.open(sys.argv[1])
a = array.array("h", w.readframes(w.getnframes()))
peak = max((abs(x) for x in a), default=0)
print(f"Pegel {peak}/32767", "-> brauchbar" if peak > 1000 else "-> zu leise, ADC_MIC setzen")
PYEOF
    else
      echo "Aufnahme nicht moeglich (Geraet belegt oder falsch)."
    fi
    ;;
  datei) datei "${1:-}" ;;
  klassifiziere) klassifiziere "${1:-}" ;;
  runde)
    secs=${1:-6}
    text=${2:-"Bitte pruefe die Rechnung von Nordwind Logistik, Zahlungsziel dreissig Tage."}
    echo "== sprechen:"; sag "$text"
    echo "== hoeren:"; out=$(hoer "$secs")
    echo "$out"
    erkannt=$(printf '%s' "$out" | python3 -c 'import json,sys; print(json.load(sys.stdin)["text"])' 2>/dev/null || true)
    [ -n "$erkannt" ] || die "kein Transkript"
    echo "== Klasse:"; klassifiziere "$erkannt"
    ;;
  *) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
