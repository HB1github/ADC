#!/usr/bin/env bash
# Offene Punkte und Live-Status von ADC. Nur lesend, kein Deploy, keine Aenderung.
# Aufruf: tools/todo.sh [--kurz]
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SHORT=${1:-}
KEY=${ADC_VM_KEY:-$HOME/.ssh/adc_vm_key}
SSH=(ssh -i "$KEY" -p 2223 -o ConnectTimeout=4 -o BatchMode=yes deb@127.0.0.1)

b() { printf '\n\033[1m%s\033[0m\n' "$1"; }
ok() { printf '  [ok]     %s\n' "$1"; }
warn() { printf '  [hinweis] %s\n' "$1"; }
bad() { printf '  [FEHLT]  %s\n' "$1"; }
todo() { printf '  [ ] %s\n      -> %s\n' "$1" "$2"; }

cd "$ROOT" || exit 1

b "1. Arbeitsstand"
printf '  Branch: %s\n' "$(git rev-parse --abbrev-ref HEAD)"
if [ -z "$(git status --porcelain)" ]; then ok "Arbeitsbaum sauber"
else warn "uncommittet: $(git status --porcelain | wc -l) Datei(en)"; fi
printf '  HEAD: %s\n' "$(git log --oneline -1)"

if [ -f docs/iteration-8/AUTONOM.md ]; then
  printf '  Autonomie: docs/iteration-8/AUTONOM.md, Job taeglich 02:00 (tools/autonom.sh --status)\n'
fi

b "2. Umgebung"
if "${SSH[@]}" true 2>/dev/null; then
  ok "VM erreichbar (:2223)"
  if "${SSH[@]}" 'curl -s -m3 -o /dev/null -w "%{http_code}" http://127.0.0.1:3100/api/health' 2>/dev/null | grep -qx 200; then
    ok "Paperclip Health 200"
  else
    bad "Paperclip antwortet nicht -> infrastructure/vm/adc-up.sh"
  fi
  if "${SSH[@]}" 'test -S ~/adc-wp1b/run/broker/b.sock' 2>/dev/null; then
    ok "Broker-Socket vorhanden"
  else
    bad "Broker-Socket fehlt -> adc-broker.sh start"
  fi
  v=$("${SSH[@]}" '~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub 2>&1 | tail -1' 2>/dev/null)
  case "$v" in OK*) ok "Audit-Kette: ${v#OK: }";; *) bad "Audit-Kette: ${v:-keine Antwort}";; esac
  vmhash=$("${SSH[@]}" 'sha256sum ~/adc-wp1b/bin/adc-core | cut -c1-16' 2>/dev/null)
  hosthash=$(sha256sum target/debug/adc-core 2>/dev/null | cut -c1-16)
  if [ -n "$vmhash" ] && [ "$vmhash" = "$hosthash" ]; then ok "adc-core identisch (${vmhash})"
  else warn "adc-core abweichend: VM=$vmhash Host=$hosthash"; fi
else
  bad "VM nicht erreichbar -> infrastructure/vm/adc-up.sh"
fi

if curl -s -m3 http://127.0.0.1:11434/api/tags 2>/dev/null | grep -q 'gemma4:e4b'; then
  ok "Ollama mit gemma4:e4b"
else
  bad "Ollama/gemma4:e4b nicht erreichbar -> sudo systemctl start ollama"
fi

for s in adc-worker.service adc-bridge.service; do
  if systemctl --user is-active --quiet "$s" 2>/dev/null; then ok "$s aktiv"; else bad "$s inaktiv"; fi
done

[ -n "$SHORT" ] && exit 0

b "3. Deine Punkte (brauchen dich, nicht mich)"
todo "Pilot waehlen: A Wissen, B Triage, C Rechnung, D Vertrag" "docs/iteration-8/USE_CASE_KATALOG.md - A ist heute ohne Fremdsystem messbar"
todo "ADR-0032 annehmen oder ablehnen (eigener Harness statt Framework)" "Entwurf: DECISIONS/ADR-0032-eigener-harness-statt-framework.md"
todo "ADR-0033 annehmen oder ablehnen (Experience-Schicht als Plugin, A2UI-Katalog)" "Entwurf: DECISIONS/ADR-0033-experience-schicht-paperclip-a2ui.md, Prototyp: docs/iteration-8/prototyp/arbeitsflaeche.html"

todo "Klassifizierer: Preisliste/Vergabe mit Veroeffentlichungsmarker" "Kandidat in docs/iteration-8/RSI_RUNDE_18.md; 4 Fehler public->confidential, schwaecht eine Confidential-Regel"
todo "Holdout 14: unabhaengige Zweitlabels (echter Soll-Zustand)" "Einzellabel jetzt: docs/iteration-8/HOLDOUT14_ERSTELLUNG.md"

b "4. Automatisch machbar (ohne dich)"
todo "P3: Tool-Registry mit Risikoklasse, allowed_tools im laufenden Pfad erzwingen" "offen in ADR-0029 Par. 4; kleine echte Luecke nach MCP"
todo "Deploy-Stand gegen HEAD pruefen" "tools/autonom.sh --run; dann VM-Binary-Hash gegen frischen Build von HEAD vergleichen"
todo "RSI-Runde nur bei anstehender Aenderung" "tools/rsi_loop.py --round; ohne Codeaenderung nur eine weitere Messung desselben Stands"

b "Erledigt 2026-11-24"
printf '  [x] Doku-Drift (Modelle, 10.0.2.100), Klassifizierer-Fence-Fix deployed\n'
printf '  [x] H6 abgenommen: Passkey (seq 591) und Terminal-Token inkl. Replay (seq 593)\n'
printf '  [x] ADR-0031 bestaetigt; 60-Min-Dauerlast fuer alle drei Modelle (0 Fehler)\n'
printf '  [x] Transitive npm-Lizenzen aufgenommen (1413 Pakete, keine GPL im Pflichtbaum)\n'
printf '  [x] Doku-Sweep: nur historische Stellen nennen alte Modelle (bewusst)\n'
printf '  [x] Holdout 14 erzeugt und versiegelt (600 Faelle, Seal V2 sha256 2c27678a)\n'
printf '  [x] Holdout 15 nach Prompt-Fix: Sicherheits-Gate bestanden (Seal 29fec49d)\n'
printf '  [x] Klassifizierer-Fix deployt (95230046, Kette OK 601, Live-Pfad Confidential)\n'
printf '  [x] Public-Marker + Bilanz-Regel: Holdout 16 Gate bestanden, 93,7 %% exakt\n'
printf '  [x] Zweiter Fix deployt (f81b9de8, Kette OK 606, Live-Pfad Public/Restricted)\n'
printf '  [x] Platzhalter/Entwurf-Deckel + Secret-Regel: Holdout 17 Gate bestanden, 96,2 %% exakt\n'
printf '  [x] Dritter Fix deployt (c10c6b5c, Kette OK 613, Live-Pfad Internal/Secret)\n'
printf '  [x] RSI-Loop (tools/rsi_loop.py), Gate gepinnt, Holdout 18: 96,5 %%, Gate bestanden\n'

b "5. Wartet auf extern"
todo "GitHub-CI auf main nachziehen" "Reset 2026-12-01 01:00 Berlin; dann: gh run list --branch main --limit 5"
todo "Budget je Rolle" "sinnlos solange EXTERNAL_TIERS_ACTIVE = false"
