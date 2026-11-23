# Wiedereinstieg in ADC

## Nächster Schritt

[PR #32](https://github.com/HB1github/ADC/pull/32) enthält den integrierten Iteration-8-Stand. Hakan möchte beim kostenlosen GitHub-Konto bleiben und mit den gehosteten Checks warten, bis das Freikontingent erneuert ist. Der genaue Erneuerungstermin wurde nicht ermittelt. Vor einem Rerun den aktuellen PR-Stand und die Verfügbarkeit des Kontingents klären. Eine automatische Wiedervorlage wurde nicht eingerichtet.

GitHub meldete nach vier Reruns (jeweils Versuch 2) weiterhin eine Abrechnungs-/Budget-Sperre vor Jobstart. Die roten Checks enthalten daher keine Testergebnisse. Die lokale CLI-Anmeldung konnte die Nutzung mangels Berechtigung nicht lesen. Die Abrechnung ist unter [GitHub Billing & plans](https://github.com/settings/billing) einsehbar.

Sobald das Kontingent wieder verfügbar ist, die fehlgeschlagenen Läufe für den aktuellen PR-Commit erneut anstoßen und auf die Ergebnisse warten:

```bash
gh run list --commit "$(gh pr view 32 --json headRefOid --jq .headRefOid)" \
  --status failure --json databaseId --jq '.[].databaseId' |
  while read -r run_id; do gh run rerun "$run_id" --failed; done
gh pr checks 32 --watch
```

Bei gestarteten Jobs tatsächliche Testfehler untersuchen. Nach grüner CI und vor einem Merge prüfen, welche Änderungen aus PRs #28–#31 bereits in `main` bzw. #32 liegen. Hakan hat PR #31 als geklärt bezeichnet. Den technischen Status bei Bedarf frisch abfragen.

## Arbeitsstand

- Lokaler und veröffentlichter Branch `iteration-8-integration-lokal` auf `3bb7202`, Basis von PR #32. Enthält Worker-systemd-Dienst, Linear-Bridge, Ethereum/Silber, Folgefragen zu Anhängen und die Entfernung von Brave Search. Brave bleibt eingestellt. Nutzerlinks, RSS, arXiv, Wikipedia und spezialisierte Datenquellen sind weiter verfügbar.
- Worker und Bridge waren nach Dienstneustart aktiv und aktiviert. Linger war eingeschaltet. Paperclip meldete HTTP 200. Der optionale Stack-Dienst war inaktiv. Start des gesamten Stacks nach Host-Neustart ist ungeprüft.
- Der Bridge-Fix `aae778d` prüft den Verifikationsstatus und die Vollständigkeit des Audit-Exports und speichert gemeldete Alarme atomar. Live-Abgleich zeigte eine leere HITL-Inbox und den bekannten Altfall `HAK-5`.
- Ethereum verwendet Binance-Kerzen. Silber bleibt eine Näherung für zwölf Monate. Der [7-Gate-Plan](MARKETS_7_GATE_PLAN.md) liegt vor. Die MARKETS-Arbeitskopie wurde nicht geändert.
- Auf `3bb7202` bestanden 17 Bridge- und 40 VM-Tests mit der vorhandenen `adc-core`-Binärdatei, dazu Prozess- und Vault-Prüfung und `git diff --check`. Die vollständige GitHub-CI steht aus.
- Die lokale `QuantumAI.pdf` blieb unversioniert. Für diese Übergabe wurden keine Zugangsdaten gespeichert.

Weitere Details stehen im [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md), im [Betriebseinstieg](ERSTE_AUFGABE.md) und in der [Bridge-Dokumentation](../../services/linear-bridge/README.md).
