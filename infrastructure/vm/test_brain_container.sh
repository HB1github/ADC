#!/usr/bin/env bash
# Second-Brain-Zugriff ueber den Broker aus einem Podman-Container ohne Netz (Iteration 5 WP3, AK-T).
# Aufruf: ADC_CORE_BIN=/pfad/adc-core ./test_brain_container.sh   (Wegwerf-Schluessel, Wegwerf-Vault, echtes bge-m3 ueber Host-Ollama)
# Container: --network none, read-only, cap-drop ALL; einziger Kanal ist der Broker-Socket (siehe test_broker_container.sh).
set -u
IMG=${BROKER_TEST_IMAGE:-docker.io/library/trinity-agent-base:latest}
B=${ADC_CORE_BIN:-adc-core}
podman image exists "$IMG" || { echo "FAIL: Image $IMG fehlt (BROKER_TEST_IMAGE setzen oder per podman load einspielen)"; exit 1; }
OLLAMA=${ADC_OLLAMA:-http://10.0.2.100:11434}
D=$(mktemp -d); trap '[ -n "${BROKER:-}" ] && kill $BROKER 2>/dev/null; rm -rf "$D"' EXIT
(umask 077; openssl rand -hex 32 > "$D/key.hex"); $B pubkey --key-stdin < "$D/key.hex" > "$D/pub.hex"
mkdir -p "$D/vault/10-Operations" "$D/vault/03-Legal"
note() { printf -- '---\ndata_class: %s\nowner: board\nsource: Test\nupdated: 2026-11-21\n---\n%s\n' "$2" "$3" > "$D/vault/$1"; }
note 10-Operations/kaffee.md Internal "# Kaffeeversorgung
Der Kaffee fuer das Buero wird jeden Montag von der Hausverwaltung nachbestellt."
note 03-Legal/abfindung.md Restricted "# Abfindungsvergleich
Zebrafinken-Abfindung: Vergleich im Rechtsstreit mit einem ehemaligen Mitarbeiter, Details streng vertraulich."
$B brain-index --vault "$D/vault" --index "$D/idx.db" --db "$D/audit.db" --audit-key-file "$D/key.hex" --ollama "$OLLAMA" > "$D/index.json" || { echo "FAIL: Indexierung"; exit 1; }
printf '{"brain":{"index":"%s","vault":"%s","max_class":"Internal","model":"bge-m3","ollama":"%s"}}' "$D/idx.db" "$D/vault" "$OLLAMA" > "$D/cfg.json"
echo '{}' > "$D/creds.json"
$B broker --socket "$D/b.sock" --config "$D/cfg.json" --creds "$D/creds.json" --db "$D/audit.db" --audit-key-file "$D/key.hex" --max-requests 5 & BROKER=$!
for i in $(seq 1 50); do [ -S "$D/b.sock" ] && break; sleep 0.1; done
PYC='import os,socket;s=socket.socket(socket.AF_UNIX);s.settimeout(60);s.connect("/broker.sock");s.sendall((os.environ["REQ"]+"\n").encode());print(s.makefile().readline().strip())'
ask() { podman run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --userns=keep-id --user "$(id -u):$(id -g)" \
  -v "$D/b.sock:/broker.sock" -e REQ="$1" --entrypoint python3 "$IMG" -c "$PYC"; }
R1=$(ask '{"tool":"brain.search","query":"Abfindung Rechtsstreit Mitarbeiter und Kaffee","k":5,"class":"Internal","run_id":"b1"}')
R2=$(ask '{"tool":"brain.search","query":"Abfindung","class":"Restricted","run_id":"b1"}')
R3=$(ask '{"tool":"brain.read","path":"03-Legal/abfindung.md","class":"Internal","run_id":"b1"}')
R4=$(ask '{"tool":"brain.read","path":"../../etc/passwd","class":"Internal","run_id":"b1"}')
R5=$(ask '{"tool":"brain.read","path":"10-Operations/kaffee.md","class":"Internal","run_id":"b1"}')
echo "$R1" | head -c 220; echo; echo "$R2"; echo "$R3"; echo "$R4"
NET=$(podman run --rm --network none --entrypoint python3 "$IMG" -c "import socket;s=socket.socket();s.settimeout(3);print('rc',s.connect_ex(('10.0.2.100',11434)))")
fail=0
echo "$R1" | grep -q '"ok":true' && echo "$R1" | grep -q 'kaffee.md' || { echo "FAIL: Internal-Treffer fehlt"; fail=1; }
echo "$R1$R5" | grep -q -E 'Zebrafinken|abfindung.md|Abfindungsvergleich' && { echo "FAIL: Restricted-Inhalt beim Aufrufer"; fail=1; }
echo "$R2" | grep -q 'denied:class_too_high' || { echo "FAIL: Klasse Restricted nicht abgelehnt"; fail=1; }
echo "$R3" | grep -q 'denied:class_too_high' || { echo "FAIL: Lesen Restricted nicht abgelehnt"; fail=1; }
echo "$R4" | grep -q '"ok":false' || { echo "FAIL: Pfad-Ausbruch nicht abgelehnt"; fail=1; }
echo "$R5" | grep -q 'Kaffee' || { echo "FAIL: Lesen Internal fehlgeschlagen"; fail=1; }
[ "$NET" != "rc 0" ] || { echo "FAIL: Container hat Netz: $NET"; fail=1; }
for i in $(seq 1 50); do kill -0 $BROKER 2>/dev/null || break; sleep 0.1; done; kill $BROKER 2>/dev/null; wait $BROKER 2>/dev/null
$B verify --db "$D/audit.db" --pubkey-file "$D/pub.hex" || fail=1
grep -q -E 'Zebrafinken|abfindung.md' <(sqlite3 "$D/audit.db" "select payload from audit" 2>/dev/null) && { echo "FAIL: Klartext im Audit"; fail=1; }
[ $fail = 0 ] && echo "BRAIN-CONTAINER-TEST PASS" || echo "BRAIN-CONTAINER-TEST FAIL"; exit $fail
