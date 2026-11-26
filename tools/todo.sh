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
    ok "Paperclip Health 200 (Browser: http://localhost:3100, Tunnel: tools/paperclip-tunnel.sh start)"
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

# Die GPU sitzt auf dem Host hinter Ollama, nicht in der VM (siehe GEBRAUCHSANWEISUNG 1b).
if command -v nvidia-smi >/dev/null 2>&1; then
  gpu=$(nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader 2>/dev/null | head -1)
  if [ -n "$gpu" ]; then
    ok "GPU: $gpu (Modell laeuft dort, nicht in der VM)"
  else
    warn "nvidia-smi ohne Antwort -> Treiber pruefen"
  fi
else
  warn "nvidia-smi fehlt -> GPU-Nutzung nicht pruefbar (Ollama laeuft trotzdem auf dem Host)"
fi

for s in adc-worker.service adc-bridge.service; do
  if systemctl --user is-active --quiet "$s" 2>/dev/null; then ok "$s aktiv"; else bad "$s inaktiv"; fi
done

[ -n "$SHORT" ] && exit 0

b "3. Deine Punkte (brauchen dich, nicht mich)"

b "4. Automatisch machbar (ohne dich)"
todo "RSI-Runde nur bei anstehender Aenderung" "tools/rsi_loop.py --round; ohne Codeaenderung nur eine weitere Messung desselben Stands"
todo "Praezisionsprobe vor jeder Prompt-Aenderung" "tools/secret_probe_check.py --probe secret|sensitive --prompt-file /tmp/neu.txt (alt/neu, alle Sets)"
todo "Streitfaelle gegen die volle Pipeline" "tools/streit_analyse.py --binary ~/adc-wp1b/bin/adc-core --db ... --key ... (in der VM)"
todo "Coarse-to-fine erneut pruefen" "tools/ncm_probe.py --mode single|coarse (Wiederaufnahme-Kriterien in NCM_PRUEFUNG.md)"

b "Erledigt 2026-11-24"
printf '  [x] Pilot C (Eingangsrechnungen) gewaehlt; A bleibt zweiter Fall\n'
printf '  [x] ADR-0032 und ADR-0033 angenommen (Hakan)\n'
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
printf '  [x] Assistent P0.1-P0.3: Aufgabenmodell, Sprach-Vorverarbeitung, Ausgabe-Redaktion (32 Tests)\n'
printf '  [x] P3 Werkzeug-Registry mit Risikoklasse, im MCP-Pfad erzwungen (25 Werkzeuge, 12 Tests)\n'
printf '  [x] Assistent P0.4: Session-Ablage und Aufgabenlauf ueber MCP (22 Tests)\n'
printf '  [x] Deploy-Stand gegen HEAD geprueft (keine Rust-Aenderung seit 1db95a6)\n'
printf '  [x] Assistent P0.5: Chat-Seite /adc-chat, im Browser belegt (11 Treffer, 0 Konsolenfehler)\n'
printf '  [x] Dubletten im Chat beseitigt: gleiche Frage setzt offene Aufgabe fort (4 Tests, live belegt)\n'
printf '  [x] esbuild als devDependency im Plugin festgenagelt\n'
printf '  [x] Preisliste/Vergabe: Holdout 19 Gate bestanden, 97,2 %% (583/600), 0 Unterschreitungen\n'
printf '  [x] Deploy c2b91ddb084c54de, Kette OK 3614, Live-Gegenprobe Preisliste Public\n'
printf '  [x] Entwuerfe ohne Betraege: Holdout 20 Gate bestanden, 98,3 %% (590/600), Ueberhebung 0,0 %%\n'
printf '  [x] Deploy 070d1ede2c552f65, Kette OK 6521, Live internal_draft\n'
printf '  [x] Prozess-Text Rechnungseingang: Holdout 21 Gate bestanden, 98,7 %% (592/600), Ueberhebung 0,0 %%\n'
printf '  [x] Deploy 7518e73b102d929d, Kette OK 9432, Live rule_internal_process\n'
printf '  [x] Assistent nennt Quellen statt Sackgasse: Trefferkopfzeilen, kein Notiztext, 96 Tools-Tests\n'
printf '  [x] Rollenfragen an den Assistenten: Holdout 22 Gate bestanden, 98,5 %% (591/600), 0 Unterschreitungen\n'
printf '  [x] Deploy 4fbb56ccc8fd0fc9, Kette OK 15398, Live Rollenfrage Internal mit Quellen\n'
printf '  [x] ADR-0025 geschaerft (A Public, B Restricted): Regel, Generator, Prompt, Praezisionsprobe 479 Aenderungen ohne Public/Internal-Treffer\n'
printf '  [x] Holdout 23 verworfen (92,5 %%, Prompt-Uebergeneralisierung), Holdout 24 97,8 %% nach Fix\n'
printf '  [x] Push-to-talk in /adc-chat: voice-transcribe/voice-say, gleicher Chat-Weg, Secrets gesperrt\n'
printf '  [x] Sprachprobe fuer den Nutzer: tools/voice-test.sh (sag/hoer/datei/runde/geraete), live belegt\n'
printf '  [x] P1 Sprache lokal: faster-whisper + Piper offline in der VM, WER 7,0 %% (Ziel 12 %%), Secrets gesperrt\n'
printf '  [x] Holdout 26 Gate bestanden, 100,0 %% (600/600), Deploy fc5d3a55bb4c0521, Kette OK 20789\n'
printf '  [x] Holdout 25 Gate bestanden, 99,3 %% (596/600), Deploy 4c8941170d006d01, Kette OK 20748\n'
printf '  [x] AK-O erfuellt: zwei unabhaengige Label, 488/600 uebereinstimmend, Seal V3 gemessen 99,0 %%\n'
printf '  [!] Gegenprobe alle 600 Labels: 81,2 %%, 22 Unterschreitungen - 21 davon Generator-vs-Mensch, kein Klassifizierer-Fehler\n'
printf '  [x] ADR-0034 angenommen: lokaler Assistent, keine Telefonie, interne Nutzung, Transkripte 30 Tage\n'
printf '  [x] adc-bridge Dauerneustart behoben: Release-Build (verify 0,5 s statt 84 s) + Export-Timeout 300 s\n'
printf '  [x] Deploy Release 1a895948432c1949, Bridge active ohne Neustart, Kette OK 15398\n'
printf '  [x] Holdout 27 Gate bestanden, 100,0 %% (600/600), Deploy f2348eeb998dc9a2\n'
printf '  [x] Secret-Stimme: 41 falsche Blockaden -> 0 bei 1170/1170 echten Secrets (Praezisionsprobe alle 13 Sets)\n'
printf '  [x] Streitfaelle: 112 gegen die volle Pipeline, 0 unter beiden Labels, 1 ueber beiden\n'
printf '  [x] NCM geprueft und nach Messung verworfen (0 Gewinn, 2,5x Latenz, kein deutsches Modell)\n'
printf '  [x] GPU-Doku berichtigt: Modell laeuft auf der Host-RTX-3080, VM ohne Passthrough\n'

b "5. Wartet auf extern"
todo "GitHub-CI auf main nachziehen" "Reset 2026-12-01 01:00 Berlin; dann: gh run list --branch main --limit 5"
todo "Budget je Rolle" "sinnlos solange EXTERNAL_TIERS_ACTIVE = false"
