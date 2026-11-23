#!/usr/bin/env bash
# Gibt einem ADC-Agenten einen Auftrag (Host). Aufruf: adc-task.sh <rolle> <datei.md> [weitere.md ...]
# Rollen: research | qm | ceo | project_management. Die Dateien (Markdown, bis 10, je 4000 Zeichen genutzt) ersetzen die Eingaben des Agenten;
# die bisherigen Eingaben werden in ~/adc-wp6/inputs-archiv/<Zeit>/ abgelegt. Ausgabe: Ergebnis des Agenten (Datei in ~/adc-wp6/out/).
# Nur synthetische oder freigegebene Inhalte; Secret-Inhalte blockiert der Agent (blocked_secret), alles landet im signierten Audit.
set -eu
[ $# -ge 2 ] || { echo "Aufruf: $0 <research|qm|ceo|project_management> <datei.md> [...]"; exit 2; }
ROLE=$1; shift
case "$ROLE" in research|qm|ceo|project_management) ;; *) echo "Unbekannte Rolle: $ROLE"; exit 2;; esac
for f in "$@"; do [ -f "$f" ] && [[ "$f" == *.md ]] || { echo "Keine Markdown-Datei: $f"; exit 2; }; done
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
SSH=(ssh -i "$KEY" -p 2223 -o ConnectTimeout=5 deb@127.0.0.1)
SCP=(scp -q -i "$KEY" -P 2223)
TS=$(date +%Y%m%dT%H%M%S)
"${SSH[@]}" "mkdir -p ~/adc-wp6/inputs ~/adc-wp6/inputs-archiv/$TS && (mv ~/adc-wp6/inputs/*.md ~/adc-wp6/inputs-archiv/$TS/ 2>/dev/null || true); touch /tmp/adc-task.marker"
"${SCP[@]}" "$@" deb@127.0.0.1:adc-wp6/inputs/
if [ -n "${ADC_MODEL:-}" ]; then "${SSH[@]}" "printf '%s' '${ADC_MODEL}' > ~/adc-wp6/inputs/MODELL"; fi
if [ "${ADC_NO_BRAIN:-}" = 1 ]; then "${SSH[@]}" "touch ~/adc-wp6/inputs/KEIN_SECOND_BRAIN"; fi
"${SSH[@]}" "cd ~/adc-wp1b/run && python3 invoke.py $ROLE" > /dev/null
echo "Auftrag an $ROLE gestartet, warte auf das Ergebnis ..." >&2
for _ in $(seq 1 60); do
  OUT=$("${SSH[@]}" "find ~/adc-wp6/out -name '$ROLE-*.md' -newer /tmp/adc-task.marker 2>/dev/null | head -1")
  [ -n "$OUT" ] && { echo "== $OUT" >&2; "${SSH[@]}" "cat '$OUT'"; exit 0; }
  sleep 5
done
echo "Kein Ergebnis nach 5 Minuten (blockiert oder Fehler?). Audit: ssh ... adc-core audit-export --limit 10" >&2; exit 1
