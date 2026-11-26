#!/usr/bin/env bash
# H6: eine offene Freigabe-Anfrage per Terminal-Token freigeben – ein Befehl statt sechs.
#
#   tools/h6-approve.sh <issue_id>            # freigeben, dann Replay-Probe
#   tools/h6-approve.sh <issue_id> --nur-token  # nur Token erzeugen und anzeigen
#
# Der private Schluessel wird nie angezeigt und nie kopiert: er geht per stdin in den
# Signaturbefehl. Freigeben ist eine risikoerhoehende Aktion – nur Hakan entscheidet das.
set -euo pipefail

SSH_KEY=${SSH_KEY:-$HOME/.ssh/adc_vm_key}
SSH_PORT=${SSH_PORT:-2223}
SSH_TARGET=${SSH_TARGET:-deb@127.0.0.1}
SEED=${SEED:-$HOME/adc-secrets/hakan_approver.seed}
CORE='~/adc-wp1b/bin/adc-core'
DB='~/adc-wp1b/run/audit.db'
AUDIT_KEY='~/adc-wp1b/run/audit.key'
APPR_PUB='~/adc-wp1b/run/demo-approver.pub'

issue=${1:-}
mode=${2:-}
[ -n "$issue" ] || { echo "Aufruf: tools/h6-approve.sh <issue_id> [--nur-token]" >&2; exit 2; }
[ -f "$SEED" ] || { echo "Schluessel fehlt: $SEED" >&2; exit 2; }

remote() { ssh -i "$SSH_KEY" -p "$SSH_PORT" "$SSH_TARGET" "$@"; }

echo "[1/5] Anfrage $issue suchen"
read -r hash author < <(
  remote "$CORE audit-export --db $DB --pubkey-file ~/adc-wp1b/run/audit.pub --limit -1 --event-prefix hitl_" \
  | python3 -c '
import json,sys
d=json.load(sys.stdin)
req={}; decided=set()
for e in sorted(d["events"], key=lambda x:x["seq"]):
    p=e["payload"] if isinstance(e["payload"],dict) else json.loads(e["payload"])
    if e["event_type"]=="hitl_request": req[p.get("issue_id")]=p
    elif e["event_type"] in ("hitl_approved","hitl_denied","hitl_rejected"): decided.add(p.get("issue_id"))
i=sys.argv[1]
if i not in req: sys.exit(f"keine Anfrage {i} in der Kette")
if i in decided: sys.exit(f"{i} ist bereits entschieden")
print(req[i]["diff_hash"], req[i]["author"])
' "$issue"
)
[ -n "${hash:-}" ] || { echo "Anfrage nicht gefunden oder schon entschieden" >&2; exit 1; }
echo "      diff_hash: $hash"
echo "      author   : $author"

echo "[2/5] Token signieren (Schluessel nur per stdin)"
remote "$CORE sign-approval --issue '$issue' --diff-hash '$hash' --approver hakan --ttl-secs 900 --key-stdin" \
  < "$SEED" > /tmp/token.json
python3 -m json.tool /tmp/token.json > /dev/null || { echo "Token ist kein gueltiges JSON" >&2; exit 1; }
echo "      Token gueltig geformt: /tmp/token.json"

if [ "$mode" = "--nur-token" ]; then
  echo
  echo "Token (eine Zeile, komplett ins Feld 'Token' kopieren):"
  cat /tmp/token.json
  exit 0
fi

echo "[3/5] Freigeben"
if remote "$CORE approve --db $DB --audit-key-file $AUDIT_KEY --approver-pubkey-file $APPR_PUB \
     --approver-id hakan --issue '$issue' --diff-hash '$hash' --author '$author' --token-stdin" \
     < /tmp/token.json; then
  echo "      freigegeben"
else
  echo "      Freigabe abgelehnt (siehe Meldung oben)" >&2
  exit 1
fi

echo "[4/5] Replay-Probe: derselbe Token muss scheitern"
if remote "$CORE approve --db $DB --audit-key-file $AUDIT_KEY --approver-pubkey-file $APPR_PUB \
     --approver-id hakan --issue '$issue' --diff-hash '$hash' --author '$author' --token-stdin" \
     < /tmp/token.json 2>&1; then
  echo "      [FEHLER] Replay wurde angenommen" >&2
  exit 1
else
  echo "      korrekt abgelehnt"
fi

echo "[5/5] Kette pruefen"
remote "$CORE verify --db $DB --pubkey-file ~/adc-wp1b/run/audit.pub"
rm -f /tmp/token.json
echo
echo "Fertig. Ergebnis in docs/iteration-8/HOWTO_DEINE_PUNKTE.md eintragen (seq, method: token, Replay abgelehnt)."
