#!/usr/bin/env bash
# Lokale Nachbildung der GitHub-CI (.github/workflows/ci.yml), solange die gehosteten Runner gesperrt sind.
# Aufruf: tools/ci-local.sh            (alle Prüfungen)
#         tools/ci-local.sh python     (nur Python/Schema/Vault/BPMN)
# Rust läuft in der VM, wenn kein cargo auf dem Host ist (ADC_VM_KEY, Default ~/.ssh/adc_vm_key).
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
ROOT=$PWD
PY=${ADC_PY:-$ROOT/.venv/bin/python}
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
SSH=(ssh -i "$KEY" -p 2223 -o ConnectTimeout=5 -o BatchMode=yes deb@127.0.0.1)
WHAT=${1:-all}
fail=0
step() { printf '\n== %s\n' "$1"; }
run() { "$@" || { echo "[FEHLER] $*"; fail=1; }; }

if [ "$WHAT" = all ]; then
  step "Rust (fmt, clippy, test)"
  if command -v cargo >/dev/null; then
    run cargo fmt --check
    run cargo clippy --workspace -- -D warnings
    run cargo test --workspace
  elif "${SSH[@]}" true 2>/dev/null; then
    echo "kein cargo auf dem Host -> VM ~/adc-build-it8"
    rsync -a --exclude target --exclude .git --exclude .venv --exclude __pycache__ \
      --exclude .ruff_cache --exclude .pytest_cache --exclude .obsidian --exclude '*.pdf' \
      -e "ssh -i $KEY -p 2223" ./ deb@127.0.0.1:~/adc-build-it8/ || fail=1
    run "${SSH[@]}" 'cd ~/adc-build-it8 && . ~/.cargo/env && cargo fmt --check && cargo clippy --workspace -- -D warnings && cargo test --workspace'
    # Python testet gegen genau diesen Stand; target/debug bleibt die Kopie der Runtime.
    mkdir -p target/ci && scp -q -i "$KEY" -P 2223 deb@127.0.0.1:adc-build-it8/target/debug/adc-core target/ci/adc-core || fail=1
  else
    echo "[UEBERSPRUNGEN] Rust: weder cargo noch VM erreichbar"; fail=1
  fi
fi

if [ "$WHAT" = all ]; then
  step "Plugin (node:test ohne Build)"
  NODE_TEST='node --import ./test/ts-resolve.mjs --test test/*.test.mjs'
  # approvals.test.mjs laeuft gegen das eben gepruefte adc-core.
  if command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 24 ]; then
    (cd apps/paperclip-plugin-adc && ADC_CORE_BIN=${ADC_CORE_BIN:-$ROOT/target/debug/adc-core} run bash -c "$NODE_TEST"; exit "$fail") || fail=1
  elif "${SSH[@]}" true 2>/dev/null; then
    rsync -a --delete --exclude node_modules --exclude dist -e "ssh -i $KEY -p 2223" \
      apps/paperclip-plugin-adc/ deb@127.0.0.1:~/adc-build-it8/apps/paperclip-plugin-adc/ || fail=1
    run "${SSH[@]}" "export PATH=\$HOME/opt/node-v24.22.3-linux-x64/bin:\$PATH; cd ~/adc-build-it8/apps/paperclip-plugin-adc && ADC_CORE_BIN=\$HOME/adc-build-it8/target/debug/adc-core $NODE_TEST"
  else
    echo "[UEBERSPRUNGEN] Plugin: weder Node 24 noch VM erreichbar"; fail=1
  fi
fi

step "Python (ruff, pytest, Rollen, Vault, BPMN)"
[ -x "$PY" ] || { echo "[FEHLER] $PY fehlt (python3 -m venv .venv && .venv/bin/pip install ruff==0.17.6 pytest==9.2.0 jsonschema pyyaml)"; exit 1; }
if [ ! -x "$ROOT/target/debug/adc-core" ] && "${SSH[@]}" true 2>/dev/null; then
  mkdir -p "$ROOT/target/debug"
  scp -q -i "$KEY" -P 2223 deb@127.0.0.1:~/adc-wp1b/bin/adc-core "$ROOT/target/debug/adc-core" && chmod +x "$ROOT/target/debug/adc-core"
fi
CI_CORE=$ROOT/target/ci/adc-core
[ -x "$CI_CORE" ] && ! command -v cargo >/dev/null || CI_CORE=$ROOT/target/debug/adc-core
export ADC_CORE_BIN=${ADC_CORE_BIN:-$CI_CORE}
run "$PY" -m ruff check services/linear-bridge tests infrastructure/vm
run "$PY" -m pytest -q services/linear-bridge tests/schema tests/brain tests/roles tests/tools infrastructure/vm
run "$PY" tests/roles/build_roles.py --check
run "$PY" tests/brain/check_vault.py second-brain
run "$PY" -I PROCESSES/validate_bpmn.py PROCESSES/*.bpmn
run "$PY" PROCESSES/validate_kpis.py

printf '\n'
[ "$fail" = 0 ] && echo "ALLES GRUEN" || echo "MIT FEHLERN (siehe oben)"
exit "$fail"
