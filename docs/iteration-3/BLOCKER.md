# Blocker Iteration 3

## 2026-11-21 Freigabe-Umfang
Hakan hat "Iteration 3 freigeben und starten" erteilt. Nicht ausdruecklich freigegeben und daher offen:
- H4 Podman-Installation in der VM (WP6): ohne Freigabe nur Messung mit vorhandenen Werkzeugen (bwrap, Docker), Podman-Messung wartet. Hakan: [ ] Podman installieren erlaubt
- H7 Push/CI-Lauf (WP7): nur Trockenlauf. Hakan: [ ] Push erlaubt
- Egress (WP8): nicht entschieden, Detektion bleibt; Wiederholung des egress-check in ruhiger VM. Hakan: [ ] erzwingen  [ ] ueberwachen
- Drittes Kostengate "Internal exakt >= 60 %" (WP3): nicht bestaetigt; WP3 wird erst nach bestandenem AK-C und Bestaetigung ausgefuehrt. Hakan: [ ] bestaetigt

## WP8 Egress-Messung (2026-11-21, kein Blocker, Beleg)
`egress-check.sh` 100 s in ruhiger VM, waehrend beide Paperclip-Agenten liefen (Heartbeat-Invoke): Exit 0, nur Allowlist `10.0.2.2:11434`, sonst DHCP-/User-Net-INFO (10.0.2.2:67 usw., ausserhalb Scope). Die 2 :443-Treffer aus WP1b wiederholten sich nicht (vermutlich parallele VM-Arbeit). Netz bleibt weiterhin nur ueberwacht, nicht erzwungen; Entscheidung "erzwingen (QEMU restrict=on)" steht aus.

## 2026-11-21 Push blockiert: Secret-Scan findet Test-Dummys in der Historie (Entscheidung Hakan)
- Was: Vor dem Push (H7 freigegeben) lief gitleaks ueber die gesamte Historie (Bundle in der VM, 50 Commits): **6 Treffer, alle Commit `787d3dd`** (Klassifizierer-Commit), Dateien `tests/benchmark/cases_classify_v2.jsonl` (1x stripe-aehnlich) und `cases_classify_holdout.jsonl` (5x: stripe/curl-auth-header/generic-api-key). Es sind synthetische Dummy-Werte (`sk_test_DUMMY...`, `dummy_tok_...`), der lokale Pre-Commit-Hook hat sie nicht erkannt. Der CI-Job `secret-scan` (gitleaks ueber die Historie, `fetch-depth: 0`) wuerde beim Push rot.
- Warum nicht selbst geloest: Eine `.gitleaksignore` (exakte Fingerprints) wurde mir als Aufweichung einer Sicherheitskontrolle untersagt; History-Rewrite wuerde die in den Seals zitierten Commit-Hashes aendern.
- Optionen: (A) Hakan erlaubt `.gitleaksignore` mit genau diesen 6 Fingerprints (Dummy-Daten, Regeln/Hook unveraendert) [Empfehlung, geringster Eingriff, Hashes bleiben]; (B) Historie der lokalen, ungepushten Branches `iteration-2/3` neu schreiben (Dummy-Literale -> Platzhalter), Seal-/Protokoll-Hashes werden danach angepasst; (C) nicht pushen, CI nur lokal.
- Hakan: [x] A (2026-11-21 freigegeben). Umgesetzt: `.gitleaksignore` mit 6 exakten Fingerprints (gitleaks ueber 55 Commits: keine Treffer), Branches `iteration-1/2/3` gepusht (kein Push auf main, kein Merge), secret-scan gruen.
