#!/usr/bin/env bash
# E2E Second Brain im Agentenpfad (Iteration 5 WP4, AK-U): echter Broker, echtes bge-m3 und qwen3.5:4b (Rolle research) ueber Host-Ollama, Wegwerf-Schluessel/-Vault.
# Aufruf: ADC_CORE_BIN=/pfad/adc-core ./test_agent_brain_e2e.sh
set -u
B=${ADC_CORE_BIN:-adc-core}
OLLAMA=${ADC_OLLAMA:-http://10.0.2.100:11434}
HERE=$(cd "$(dirname "$0")" && pwd)
D=$(mktemp -d); trap '[ -n "${BROKER:-}" ] && kill $BROKER 2>/dev/null; rm -rf "$D"' EXIT
(umask 077; openssl rand -hex 32 > "$D/key.hex")
mkdir -p "$D/vault/10-Operations" "$D/vault/02-Finance" "$D/w/inputs"
note() { printf -- '---\ndata_class: %s\nowner: board\nsource: Test\nupdated: 2026-11-21\n---\n%s\n' "$2" "$3" > "$D/vault/$1"; }
note 10-Operations/kaffee.md Internal "# Kaffeeversorgung
Der Kaffee fuer das Buero wird jeden Montag von der Hausverwaltung nachbestellt."
note 02-Finance/budget.md Confidential "# Budget Kaffee
Das Jahresbudget fuer Kaffee betraegt 1.200 Euro und liegt unter dem Vorjahr."
echo "Frage: Wann wird der Kaffee nachbestellt und wie hoch ist das Kaffeebudget?" > "$D/w/inputs/frage.md"
$B brain-index --vault "$D/vault" --index "$D/idx.db" --db "$D/audit.db" --audit-key-file "$D/key.hex" --ollama "$OLLAMA" > /dev/null || { echo "FAIL: Index"; exit 1; }
run_agent() { # $1 = Klassengrenze des Agenten
  printf '{"brain":{"index":"%s","vault":"%s","max_class":"Confidential","model":"bge-m3","ollama":"%s"}}' "$D/idx.db" "$D/vault" "$OLLAMA" > "$D/cfg.json"; echo '{}' > "$D/creds.json"
  rm -f "$D/b.sock"; $B broker --socket "$D/b.sock" --config "$D/cfg.json" --creds "$D/creds.json" --db "$D/audit.db" --audit-key-file "$D/key.hex" --max-requests 1 & BROKER=$!
  for i in $(seq 1 50); do [ -S "$D/b.sock" ] && break; sleep 0.1; done
  ADC_WP6_DIR="$D/w" ADC_AUDIT_DB="$D/audit.db" ADC_AUDIT_KEY_FILE="$D/key.hex" ADC_CORE_BIN="$B" ADC_BRAIN_SOCKET="$D/b.sock" ADC_BRAIN_CLASS="$1" \
    PAPERCLIP_RUN_ID="e2e-$1" python3 "$HERE/adc_ollama_agent.py" --role research | tail -1
  wait $BROKER 2>/dev/null
}
fail=0
R1=$(run_agent Internal); R2=$(run_agent Confidential)
echo "$R1" | python3 -c "import json,sys;d=json.loads(sys.stdin.read());print('Internal :',d['sources'],d['context_class'],d['data_class'],d['tier'],d['brain_error'])"
echo "$R2" | python3 -c "import json,sys;d=json.loads(sys.stdin.read());print('Confid.  :',d['sources'],d['context_class'],d['data_class'],d['tier'],d['brain_error'])"
echo "$R1" | grep -q 'kaffee.md' && ! echo "$R1" | grep -q 'budget.md' || { echo "FAIL: Internal-Lauf muss nur kaffee.md zitieren"; fail=1; }
echo "$R2" | grep -q 'budget.md' && echo "$R2" | grep -q '"data_class": "Confidential"' && echo "$R2" | grep -q '"tier": "T0"' || { echo "FAIL: Confidential-Lauf: budget.md, Klasse Confidential, Tier T0 erwartet"; fail=1; }
grep -q 'Wissensquellen' "$D/w/out/research-e2e-Internal.md" || { echo "FAIL: Wissensquellen fehlen in der Ausgabe"; fail=1; }
# Rollen (Iteration 6): Broker mit roles_file; research_innovation darf suchen (Internal), qm hat hier (Test) die Vektorsuche nicht
# echte Rollen (AGENTS/roles.json): research_innovation und qm sind aktiv, Internal, lesend; das Rollenmodell wird gegen sie geprueft
cp "$HERE/../../AGENTS/roles.json" "$D/roles.json"
python3 - "$D/roles.json" <<'P'
import json,sys
p=sys.argv[1]; d=json.load(open(p))
d["roles"]["qm"]["tools"].pop("adc-db.vector_search",None)  # qm ohne Vektorsuche: tool_not_in_role pruefen
json.dump(d,open(p,"w"))
P
run_role() { # $1 = Wrapper-Rolle
  printf '{"brain":{"index":"%s","vault":"%s","max_class":"Confidential","model":"bge-m3","ollama":"%s"},"roles_file":"%s"}' "$D/idx.db" "$D/vault" "$OLLAMA" "$D/roles.json" > "$D/cfg.json"; echo '{}' > "$D/creds.json"
  rm -f "$D/b.sock"; $B broker --socket "$D/b.sock" --config "$D/cfg.json" --creds "$D/creds.json" --db "$D/audit.db" --audit-key-file "$D/key.hex" --max-requests 1 & BROKER=$!
  for i in $(seq 1 50); do [ -S "$D/b.sock" ] && break; sleep 0.1; done
  ADC_WP6_DIR="$D/w" ADC_AUDIT_DB="$D/audit.db" ADC_AUDIT_KEY_FILE="$D/key.hex" ADC_CORE_BIN="$B" ADC_BRAIN_SOCKET="$D/b.sock" ADC_ROLES_FILE="$D/roles.json" \
    PAPERCLIP_RUN_ID="e2e-role-$1" python3 "$HERE/adc_ollama_agent.py" --role "$1" | tail -1
  wait $BROKER 2>/dev/null
}
RR=$(run_role research); RQ=$(run_role qm)
echo "$RR" | python3 -c "import json,sys;d=json.loads(sys.stdin.read());print('Rolle research_innovation:',d['sources'],d['context_class'],d['brain_error'])"
echo "$RQ" | python3 -c "import json,sys;d=json.loads(sys.stdin.read());print('Rolle qm                 :',d['sources'],d['brain_error'])"
echo "$RR" | grep -q 'kaffee.md' && ! echo "$RR" | grep -q 'budget.md' || { echo "FAIL: Rolle research_innovation: nur kaffee.md (Internal) erwartet"; fail=1; }
echo "$RQ" | grep -q 'denied:tool_not_in_role' || { echo "FAIL: Rolle qm muss mit tool_not_in_role abgelehnt werden"; fail=1; }

$B verify --db "$D/audit.db" --pubkey "$($B pubkey --key-stdin < "$D/key.hex")" || fail=1
[ $fail = 0 ] && echo "AGENT-BRAIN-E2E PASS" || echo "AGENT-BRAIN-E2E FAIL"; exit $fail
