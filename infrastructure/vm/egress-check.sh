#!/usr/bin/env bash
# Egress-Beobachtung in der VM (nur lesend, blockiert/aendert nichts).
# Aufruf: egress-check.sh <sekunden> [logdatei]   (Intervall 0.2 s, ss -tup)
# Allowlist: 10.0.2.100:11434 (Host-Ollama); Loopback und SSH-Serverport 22 ignoriert.
# Scope: Prozesse der Paperclip-/Agent-Kette (SCOPE_RE); andere Prozesse nur als INFO.
# Exit 0 = keine unerwarteten Ziele im Scope, 3 = Verstoss (G6: Abbruch + Meldung).
# Grenze: reines Polling, Verbindungen <0,2 s koennen fehlen; kein tcpdump in der VM.
set -u
DUR=${1:-60}; LOG=${2:-egress-$(date +%Y%m%dT%H%M%S).log}
ALLOW=${EGRESS_ALLOW:-"10.0.2.100:11434"}
SCOPE_RE=${SCOPE_RE:-'^(node|python3[.0-9]*|postgres|curl)$'}   # Basename von /proc/PID/exe
END=$((SECONDS + DUR)); : >"$LOG"
while [ $SECONDS -lt $END ]; do
  { ss -tupnH state established state syn-sent 2>/dev/null; } | awk -v ts="$(date +%T)" '{
    peer=$(NF-1); proc=$NF; if (proc !~ /users:/) { peer=$NF; proc="-" }
    split($0,a," "); print ts, peer, proc }'
  sleep 0.2
done | awk -v allow="$ALLOW" -v scope="$SCOPE_RE" -v lf="$LOG" '
BEGIN{ n=split(allow, A, " "); for(i=1;i<=n;i++) ok[A[i]]=1 }
{ peer=$2; proc=$3
  if (match(proc, /pid=[0-9]+/)) { pid=substr(proc, RSTART+4, RLENGTH-4)
    if (!(pid in exe)) { c="readlink /proc/" pid "/exe"; e=""; c | getline e; close(c); n2=split(e, P, "/"); exe[pid]=P[n2] }
    proc=exe[pid] "(" pid ")" }
  name=proc; sub(/\(.*/, "", name)
  if (peer ~ /^(127\.|\[::1\]|\[::ffff:127\.)/) next
  key=peer " " name; if (key in seen) next; seen[key]=1
  verdict = (peer in ok) ? "ALLOW" : ((name ~ scope || name == "") ? "VIOLATION" : "INFO-out-of-scope")
  print $1, verdict, peer, proc >> lf; fflush(lf)
  if (verdict=="VIOLATION") v++ }
END{ exit (v>0)?3:0 }'
RC=$?
echo "egress-check: ${DUR}s, log=$LOG, allow=$ALLOW"; sort -k2,3 -u "$LOG" | cut -c1-160; echo "exit=$RC"; exit $RC
