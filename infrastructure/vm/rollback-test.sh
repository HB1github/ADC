#!/usr/bin/env bash
# G5 Rollback-Test fuer die Paperclip-Daten in der VM (nur VM, nichts wird geloescht).
#   rollback-test.sh snapshot <home> <tar>      # kalter Snapshot (Dienst gestoppt) + Manifest-Hash
#   rollback-test.sh restore  <home> <tar>      # altes <home> -> <home>.pre-restore-<ts>, Tar entpacken, Hash vergleichen
#   rollback-test.sh export-json <url> <outdir> # JSON-Export per API (Cookie-Datei in $COOKIE, nur Dummy-Konto)
#   rollback-test.sh db-dump <home>             # SQL-Dump via 'paperclipai db:backup' (Server laeuft)
# Re-Import: Dump/JSON liegen neben dem Tar; Wiederherstellung der Betriebsdaten erfolgt per restore.
set -euo pipefail
manifest() { (cd "$1" && find . -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1); }
assert_stopped() { # kein laufender Paperclip-/Postgres-Prozess fuer dieses Home
  if compgen -G "$1/instances/*/db/postmaster.pid" >/dev/null || pgrep -f "bin/postgres .*$1" >/dev/null; then
    echo "Dienst laeuft noch (Home $1): erst stoppen" >&2; exit 2; fi; }
case "${1:-}" in
  snapshot)
    home=$2; tar=$3; assert_stopped "$home"
    tar --numeric-owner -C "$(dirname "$home")" -cf "$tar" "$(basename "$home")"
    manifest "$home" >"$tar.manifest"; sha256sum "$tar" >"$tar.sha256"
    echo "snapshot ok: $tar manifest=$(cat "$tar.manifest")";;
  restore)
    home=$2; tar=$3; assert_stopped "$home"
    sha256sum -c "$tar.sha256" >/dev/null
    mv "$home" "$home.pre-restore-$(date +%Y%m%dT%H%M%S)-$$"
    tar --numeric-owner -C "$(dirname "$home")" -xf "$tar"
    now=$(manifest "$home"); want=$(cat "$tar.manifest")
    [ "$now" = "$want" ] && echo "RESTORE PASS manifest=$now" || { echo "RESTORE FAIL $now != $want"; exit 1; };;
  export-json)
    url=$2; out=$3; mkdir -p "$out"; c=(curl -sf -b "${COOKIE:?Cookie-Datei fehlt}" -H "Origin: $url")
    "${c[@]}" "$url/api/companies" >"$out/companies.json"
    for id in $(python3 -I -c "import json,sys;print(*[x['id'] for x in json.load(open('$out/companies.json'))])"); do
      for r in agents issues approvals activity; do "${c[@]}" "$url/api/companies/$id/$r" >"$out/$id-$r.json" || echo "skip $r"; done
    done
    (cd "$out" && sha256sum *.json >export.sha256); echo "export ok: $out"; cat "$out/export.sha256";;
  db-dump)
    cd "${PAPERCLIP_SRC:-$HOME/paperclip}"; pnpm paperclipai db:backup -d "${2:?home}";;
  *) sed -n 2,7p "$0"; exit 64;;
esac
