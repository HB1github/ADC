#!/usr/bin/env bash
# Autonomer Nachtlauf: Vorflug, Standardkette, optional eine RSI-Runde, Log-Eintrag.
# Aendert nie main, deployt nicht und raeumt nichts auf (Stufen S0/S1 laut docs/iteration-8/AUTONOM.md).
#
# Aufruf:
#   tools/autonom.sh              Vorflug + Plan (aendert nichts)
#   tools/autonom.sh --run        Pins, Python-CI, Log-Eintrag
#   tools/autonom.sh --run --rsi  zusaetzlich eine RSI-Runde (neues Set, einmal messen)
#   tools/autonom.sh --status     letzte Log-Eintraege
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT" || exit 2
LOG="$ROOT/docs/iteration-8/AUTONOM_LOG.md"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY=$(command -v python3)

RUN=0; RSI=0; STATUS=0
for a in "$@"; do
  case "$a" in
    --run) RUN=1 ;;
    --rsi) RSI=1 ;;
    --status) STATUS=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unbekannte Option: $a" >&2; exit 2 ;;
  esac
done

b() { printf '\n\033[1m%s\033[0m\n' "$1"; }
ok() { printf '  [ok]   %s\n' "$1"; }
bad() { printf '  [STOP] %s\n' "$1"; }
plan() { printf '  [plan] %s\n' "$1"; }

if [ "$STATUS" = 1 ]; then
  [ -f "$LOG" ] || { echo "noch kein Log: $LOG"; exit 0; }
  grep -E '^## ' "$LOG" | tail -5
  exit 0
fi

FAIL=0
BRANCH=$(git rev-parse --abbrev-ref HEAD)

b "1. Vorflug"
if [ "$BRANCH" = "main" ]; then bad "Branch ist main - S2, hier wird nicht autonom gearbeitet"; FAIL=1
else ok "Branch $BRANCH"; fi
if [ -f docs/iteration-8/AUTONOM.md ]; then ok "Mandat gelesen: docs/iteration-8/AUTONOM.md"
else bad "Mandat fehlt"; FAIL=1; fi
if [ -x tools/rsi_loop.py ] && "$PY" tools/rsi_loop.py --check >/dev/null 2>&1; then ok "Pins unveraendert"
else bad "Pins verletzt - tools/rsi_loop.py --check zeigt die Datei"; FAIL=1; fi
if git ls-files --error-unmatch second-brain/09-Research/QuantumAI.pdf >/dev/null 2>&1; then
  bad "QuantumAI.pdf ist versioniert - vor jedem Commit entfernen"; FAIL=1
else ok "QuantumAI.pdf bleibt unversioniert"; fi
if ssh -i "${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}" -p 2223 -o ConnectTimeout=4 -o BatchMode=yes \
     deb@127.0.0.1 '~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub 2>&1 | tail -1' 2>/dev/null | grep -q '^OK'; then
  ok "VM erreichbar, Audit-Kette OK"
else bad "VM oder Audit-Kette nicht in Ordnung"; FAIL=1; fi
if command -v gh >/dev/null 2>&1; then
  pr=$(gh pr list --head "$BRANCH" --state open --json number,title,mergeable 2>/dev/null | head -c 200)
  case "$pr" in
    \[\]|"") ok "kein offener PR fuer $BRANCH" ;;
    *) printf '  [info] offener PR: %s\n' "$pr" ;;
  esac
  if gh run list --branch "$BRANCH" --limit 1 --json conclusion,createdAt 2>/dev/null | grep -q '"conclusion":"success"'; then
    ok "letzter CI-Run gruen"
  else
    printf '  [info] kein gruener CI-Run (Abrechnungslimit? dann erst nach 2026-12-01 mergen)\n'
  fi
fi

[ "$FAIL" = 1 ] && { echo; echo "Vorflug nicht bestanden - nichts ausgefuehrt."; exit 3; }

b "2. Plan"
plan "tools/ci-local.sh python"
[ "$RSI" = 1 ] && plan "tools/rsi_loop.py --round (neues Set, einmal messen)"
plan "Log-Eintrag in docs/iteration-8/AUTONOM_LOG.md"

if [ "$RUN" = 0 ]; then
  echo; echo "Trockenlauf. Mit --run ausfuehren."
  [ "$RSI" = 1 ] && echo "Hinweis: --rsi allein aendert nichts, --run wird gebraucht."
  exit 0
fi

b "3. Ausfuehrung"
RESULT=()
start=$(date -Iseconds)
if timeout 900 tools/ci-local.sh python >/tmp/opencode/autonom-ci.log 2>&1; then
  ok "ci-local.sh python: $(tail -1 /tmp/opencode/autonom-ci.log)"; RESULT+=("ci-local.python=gruen")
else
  bad "ci-local.sh python fehlgeschlagen (siehe /tmp/opencode/autonom-ci.log)"
  RESULT+=("ci-local.python=rot"); FAIL=1
fi

if [ "$RSI" = 1 ] && [ "$FAIL" = 0 ]; then
  if timeout 7200 tools/rsi_loop.py --round >/tmp/opencode/autonom-rsi.log 2>&1; then
    ok "RSI-Runde: $(grep -E 'exakt|Bericht' /tmp/opencode/autonom-rsi.log | tail -2 | tr '\n' ' ')"
    RESULT+=("rsi=gruen")
  else
    rc=$?
    bad "RSI-Runde Exit $rc (4 = Stopp-Regel, 3 = Pins, 1 = Gate nicht bestanden)"
    RESULT+=("rsi=exit$rc"); FAIL=1
  fi
fi

b "4. Log"
{
  printf '\n## %s  %s\n\n' "$start" "$BRANCH"
  printf -- '- HEAD vorher: `%s`\n' "$(git log --oneline -1 | cut -d' ' -f1)"
  for r in "${RESULT[@]}"; do printf -- '- %s\n' "$r"; done
  printf -- '- offen: %s\n' "$(git status --porcelain | wc -l) Datei(en) uncommittet"
  [ "$FAIL" = 0 ] || printf -- '- **Lauf mit Fehler beendet** - Stand liegt unveraendert, kein Commit.\n'
} >> "$LOG"
ok "Eintrag: docs/iteration-8/AUTONOM_LOG.md"

[ "$FAIL" = 1 ] && { echo; echo "Lauf mit Fehler beendet. Kein Commit, kein Push."; exit 1; }
echo; echo "Lauf gruen. Naechster Schritt bleibt Handarbeit: Diff pruefen, Beleg schreiben, committen."
echo "Regel: keine Deploy-/Merge-Aktion ohne Wort des Nutzers (S2 in docs/iteration-8/AUTONOM.md)."
