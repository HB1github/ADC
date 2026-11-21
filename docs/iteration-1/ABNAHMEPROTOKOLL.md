# Abnahmeprotokoll Iteration 1 (ENTWURF zur Pruefung durch Hakan)

Stand 2026-11-21 · Status: Entwurf, nichts committet · Branch `iteration-1` · Ausfuehrung in der QEMU-VM (`~/adc-build`, Rust 1.100.0), Paperclip `v2026.1117.0`.
Belege: [FORTSCHRITT.md](FORTSCHRITT.md), [SPIKE_ERGEBNISSE.md](SPIKE_ERGEBNISSE.md), Benchmark: `BENCHMARK_ERGEBNIS.md` (ausstehend, vom Benchmark-Agenten).

## 1. Akzeptanzkriterien (ROADMAP §2.4)

| AK | Status | Beleg |
|---|---|---|
| AK1 Manipulierte Audit-Zeile erkannt, intakte Kette Exit 0 | bestanden | `tests/audit_tamper.rs` (9 Tests), FORTSCHRITT WP3; G1-Lauf unten |
| AK2 Schema-Tests gueltig/ungueltig (>= 5 negative je Schema) | bestanden | `tests/schema` 9 Tests; Agent >= 12, Role 8, Policy 10 negative Faelle (FORTSCHRITT WP2) |
| AK3 `Awaiting HITL -> Approved` nur mit Hakan-Signatur, Selbstfreigabe scheitert | bestanden (mit Wegwerf-Schluessel) | `tests/hitl_selfapproval.rs` (12), E2E HAK-5 (FORTSCHRITT WP4). Hakans echte Signatur/H6 nicht ausgefuehrt |
| AK4 Zwei Agenten read-only gegen lokales Ollama, keine externen Modellaufrufe | bestanden | FORTSCHRITT WP6; Wiederholung 2026-11-21 in [SPIKE_ERGEBNISSE.md](SPIKE_ERGEBNISSE.md) Spike 4/6: 0 `VIOLATION` |
| AK5 Confidential/Restricted nie an Tier 1/2 (inkl. Fehlklassifizierung) | bestanden | `tests/router_confidential.rs` (8), FORTSCHRITT WP5 |
| AK6 Keine Schreib-Tools, kein Aussenwirkungspfad | bestanden (Grep-Nachweis) | FORTSCHRITT WP6 "AK6": Agent-Configs, Grep ohne Treffer, einziger Client `router/client.rs` |
| AK7 Benchmark-Gate | **erfüllt (qwen3.5:9b)** | `BENCHMARK_ERGEBNIS.md`: 100 % GPU, 6,95 GiB VRAM, 98,2 tok/s, Tool-Calling 96,9 %, Klassifizierung Recall 100 % (0 Fehlrouting), 60 min Dauerlast ohne OOM. 4b verfehlt (Tool-Calling 87,5 %, Recall 85,7 %) und ist nur Fast-Tier ohne Klassifizierung |
| AK8 Jeder Zustandswechsel/jede Policy-Entscheidung signiert im Audit | bestanden fuer Router und HITL/Linear; Luecke Agentenlaeufe | `every_decision_and_call_is_audited_and_signed`; WP4 `intent`+`done`. Paperclip-Runs stehen nur im Run-Log, nicht in der signierten Kette (offen) |

## 2. Gates (Volllauf 2026-11-21, VM)

| Gate | Befehl | Ergebnis |
|---|---|---|
| G1 | `cargo test --workspace` | exit 0: 9 audit + 12 hitl + 8 router (+1 live ignoriert) |
| G1 | `python3 -I -m unittest discover -s tests/schema -p "test_*.py"` | 9 Tests OK |
| G1 | `ADC_CORE_BIN=target/debug/adc-core python3 -m unittest discover -s services/linear-bridge/tests` | 12 Tests OK (Bridge) |
| G1 | `pytest services/linear-bridge` | nicht ausgefuehrt: pytest nicht in der VM, unittest als Ersatz |
| G2 | `cargo fmt --check` | exit 0 |
| G2 | `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| G2 | JSON-Schema-Metavalidierung | in `tests/schema` enthalten (Draft 2020-12), OK |
| G2 | `ruff check` | **nicht ausgefuehrt** (kein ruff, ungepinnter Download verweigert); nur `py_compile` (WP4) |
| G3 | `gitleaks dir . --redact -c .gitleaks.toml` (VM-Baum) | no leaks (~786 KB); `.env` nicht gelesen |
| G3 | `gitleaks git` (Historie) | in diesem Lauf **nicht** ausgefuehrt (`.git` wird nicht in die VM gespiegelt); letzter Stand: 2 Commits sauber (WP1); Historie nach WP4-Commit offen |
| G4 | `cargo deny check` | advisories/bans/licenses/sources ok (nur Warnungen `license-not-encountered`) |
| G4 | `cargo audit` | exit 0, 62 Crates, 1555 Advisories, keine Vulnerabilities |
| G4 | `pip-audit` | nicht ausgefuehrt (nicht installiert; keine Python-Abhaengigkeiten) |
| G5 | `rollback-test.sh snapshot/restore` + `adc-core verify` | RESTORE PASS, Hash identisch, Audit-Kette 84 Eintraege vor/nach Rollback verifiziert, danach weiter anhaengbar (Spike 5) |
| G6 | `egress-check.sh 110` mit beiden Agenten | exit 0, 0 `VIOLATION`, einziges externes Ziel `10.0.2.2:11434` (Spike 6). Linear-API nicht im Lauf (Allowlist-Ziel, im Lauf nicht genutzt) |
| G7 | Spikes 3-7 | 4-7 bestanden, 3 teilweise (Cross-Tenant, Skill-Import, DNS-Rebinding offen), 1-2 offen dokumentiert -> Spike-Gate **nicht** bestanden; Hakan entscheidet (D1/C bzw. `proposed`) |
| G8 | Verifikation | alle obigen Befehle real ausgefuehrt; nicht ausgefuehrte sind benannt |

## 3. VM-Haertung
`firefox-esr`, `firefox-esr-l10n-de`, `libevent-2.1-7t64` entfernt, `firefox-esr` purged; `dpkg -l | grep -ci firefox` = 0, kein Prozess, kein `~/.mozilla`. Kein weiteres Paket angefasst.

## 4. Selbstpruefung
- FAC_origin: `cd /home/hb/Downloads/FAC_origin && sha256sum -c /home/hb/Dokumente/ADC/docs/iteration-0/inputs/FAC_origin.sha256` -> alle `OK`, 0 Abweichungen.
- Links: alle relativen Links in beiden Dateien aufgeloest (Skriptpruefung, 5 Links, alle vorhanden).
- Secret-Scan: Arbeitsbaum sauber (G3); Historie offen.

## 5. Offene Punkte
[OFFEN] Spike 1/2 (Isolation, voller Broker, Q1/2027), Spike 3 Rest (Cross-Tenant, Skill-Import, DNS-Rebinding, MFA), Komplett-VM-Snapshot (`/home/hb/adc-vm.qcow2`), H6 (Hakans Signaturschluessel), Linear-Kommentar der Agenten (H5), `ruff`/`pytest`/`pip-audit`, `gitleaks git` ueber aktuelle Historie, Lizenzbewertung der Paperclip-Abhaengigkeiten "Unknown"/MPL/LGPL, Agentenlaeufe nicht in signierter Audit-Kette, Listener `127.0.0.1:11434`/`37837` in der VM = VM-eigene CPU-Ollama (geklaert, Abschalten geplant), CI-Workflows nur Geruest.

## 6. Empfehlung zu ADR-0001 (nur Empfehlung, Entscheidung H9 bei Hakan)
[EMPFEHLUNG] ADR-0001 bleibt `proposed`. Begruendung: Spikes 1-2 sind nicht gelaufen und Spike 3 ist nur teilweise belegt; der MVP ist damit nur als strikt read-only, `authenticated`, in der VM zulaessig. Spikes 4-7 und AK1-AK6/AK8 sprechen fuer D2 (Paperclip + duenne `adc-core`-Schicht) als Arbeitsrichtung. Wechsel zu D1/C nur, falls Spike 1 oder die Cross-Tenant-/Rebinding-Nachtests in Q1/2027 scheitern. `accepted` erst nach Spike 1-3 und AK7.
