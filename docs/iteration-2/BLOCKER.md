# Blocker Iteration 2

(keine)

## 2026-11-21 Egress ist nur überwacht, nicht erzwungen (Entscheidung Hakan)
- Was: WP4 hat gemessen: Das VM-Netz (QEMU user-net) lässt pypi.org, npm, github.com, deb.debian.org zu. `egress-check.sh` erkennt Verstöße (Detektion), blockiert aber nichts. Die "Allowlist" aus Iteration 1 (G6) ist damit eine Prüfung, keine technische Sperre.
- Empfehlung: Sperre auf QEMU-Ebene (`-nic user,restrict=on` plus gezielte `guestfwd`/hostfwd nur zu 10.0.2.2:11434), Paketinstallation dann nur über den Host-Weg wie in WP4. Das ändert den VM-Start und braucht Neustart; Rückweg = alter Startbefehl.
- Hakan: [x] umsetzen (2026-11-21, Iteration 3 WP8: erledigt, siehe infrastructure/vm/README.md)  [ ] so lassen (Detektion genügt)  — bis dahin gilt AK4/G6 nur als "überwacht".

## 2026-11-21 WP3-Commit blockiert: Pre-Commit-Hook schlägt auf Dummy-Secrets an (Entscheidung Hakan)
- Was: WP3 (Klassifizierer) ist fertig und in der VM grün, aber nicht committet. Der lokale Hook `.git/hooks/pre-commit` erkennt die synthetischen Dummy-Secrets (GitHub-/AWS-/Private-Key-Formate) in `tests/benchmark/cases_classify_v2.jsonl`, `services/adc-core/tests/classify.rs`, `docs/iteration-2/raw/*` als Fund. Der Auto-Modus hat mir die Änderung am Hook untersagt (zu Recht: Sicherheitskontrolle).
- Optionen: (A) Hakan erlaubt eine enge Ausnahme: Pfade `tests/benchmark/cases_*.jsonl`, `services/adc-core/tests/classify.rs`, `docs/iteration-2/raw/` im Hook und in `.gitleaks.toml` (nur Dummy-Testdaten). (B) Ich baue die Dummy-Tokens zur Laufzeit zusammen (per Platzhalter im JSONL und Zusammenbau im Testcode), dann braucht es keine Ausnahme; ca. 0,5 PT Mehraufwand, Hook bleibt unangetastet. (C) Hakan committet selbst.
- Empfehlung: B (keine Aufweichung der Kontrolle). Dateien liegen ungestaged im Arbeitsbaum.
- Hakan: [ ] A  [x] B  [ ] C
- Umgesetzt (Option B, WP3c): Platzhalter statt Literalen, Hook und `.gitleaks.toml` unveraendert; Trockenprobe mit dem Hook-Regex liefert fuer alle betroffenen Dateien keinen Treffer.

## Klassifizierung: Klassendefinition fehlt (2026-11-21) - ERLEDIGT: ADR-0025 accepted
Confidential vs. Restricted ist nirgends verbindlich definiert; blinde Holdouts 2-4 scheitern (Recall 76-80 %, 5-7 nach unten), teils wegen abweichender Labels der Ersteller. Bitte Definition mit Beispielen festlegen (v. a. Personenbezug Kunden/Dritter), dann Holdout 5. Bis dahin AK-C offen.
