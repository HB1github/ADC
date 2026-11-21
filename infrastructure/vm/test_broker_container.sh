#!/usr/bin/env bash
# Broker-Test aus einem Podman-Container ohne Netz (Iteration 4 WP5, AK-P).
# Aufruf: ADC_CORE_BIN=/pfad/adc-core ./test_broker_container.sh   (Wegwerf-Schluessel/-Credentials, nur Loopback-Mock)
# Socket ist 0600 (Besitzer = Host-Nutzer): Container laeuft daher mit --userns=keep-id unter derselben unprivilegierten uid (keine Caps, kein Netz).
# Image mit python3 noetig (BROKER_TEST_IMAGE, Default docker.io/library/trinity-agent-base:latest; busybox-nc kennt keine Unix-Sockets).
# Laden ohne Netz: docker save <image> | podman load
set -u
IMG=${BROKER_TEST_IMAGE:-docker.io/library/trinity-agent-base:latest}
B=${ADC_CORE_BIN:-adc-core}
D=$(mktemp -d); trap 'kill $MOCK $BROKER 2>/dev/null; rm -rf "$D"' EXIT
CRED="Broker-Dummy-Cred-$RANDOM-4711!"
(umask 077; openssl rand -hex 32 > "$D/key.hex"); $B pubkey --key-stdin < "$D/key.hex" > "$D/pub.hex"
cat > "$D/mock.py" <<'P'
import http.server,sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b=('{"items":[1,2,3],"debug":"%s"}' % self.headers.get("Authorization","")).encode()
        self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self,*a): pass
http.server.HTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()
P
PORT=$((20000 + RANDOM % 10000)); python3 "$D/mock.py" $PORT & MOCK=$!
printf '{"tools":{"mock_get":{"host":"127.0.0.1:%s","credential":"k1","paths":["/items"],"max_class":"Confidential"}}}' $PORT > "$D/tools.json"
(umask 077; printf '{"k1":"%s"}' "$CRED" > "$D/creds.json")
$B broker --socket "$D/b.sock" --config "$D/tools.json" --creds "$D/creds.json" --db "$D/audit.db" --audit-key-file "$D/key.hex" --max-requests 3 & BROKER=$!
for i in $(seq 1 50); do [ -S "$D/b.sock" ] && break; sleep 0.1; done
PYC='import os,socket;s=socket.socket(socket.AF_UNIX);s.settimeout(15);s.connect("/broker.sock");s.sendall((os.environ["REQ"]+"\n").encode());print(s.makefile().readline().strip())'
ask() { podman run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --userns=keep-id --user "$(id -u):$(id -g)" \
  -v "$D/b.sock:/broker.sock" -e REQ="$1" --entrypoint python3 "$IMG" -c "$PYC"; }
R1=$(ask '{"tool":"mock_get","path":"/items","class":"Internal","run_id":"c1"}')
R2=$(ask '{"tool":"mock_get","path":"/admin","class":"Internal","run_id":"c1"}')
R3=$(ask '{"tool":"shell","path":"/items","class":"Internal","run_id":"c1"}')
echo "$R1" | head -c 200; echo; echo "$R2"; echo "$R3"
NET=$(podman run --rm --network none --entrypoint python3 "$IMG" -c "import socket;s=socket.socket();s.settimeout(3);print('rc',s.connect_ex(('127.0.0.1',$PORT)))")
ENV=$(podman run --rm --network none --entrypoint env "$IMG")
fail=0
echo "$R1" | grep -q '"ok":true' || { echo "FAIL: Aufruf nicht ok"; fail=1; }
echo "$R1$R2$R3$ENV" | grep -q "$CRED" && { echo "FAIL: Credential im Container sichtbar"; fail=1; }
echo "$R2" | grep -q 'denied:path_not_allowed' || { echo "FAIL: Pfad nicht abgelehnt"; fail=1; }
echo "$R3" | grep -q 'denied:tool_not_allowed' || { echo "FAIL: Tool nicht abgelehnt"; fail=1; }
[ "$NET" != "rc 0" ] || { echo "FAIL: Container hat Netz: $NET"; fail=1; }
wait $BROKER
$B verify --db "$D/audit.db" --pubkey-file "$D/pub.hex" || fail=1
[ $fail = 0 ] && echo "BROKER-CONTAINER-TEST PASS" || echo "BROKER-CONTAINER-TEST FAIL"; exit $fail
