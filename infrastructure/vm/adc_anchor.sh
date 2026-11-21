#!/usr/bin/env bash
# Periodischer signierter Audit-Anker (Iteration 4 WP6): haengt einen Checkpoint (n, Kopf-Hash, ts) an die Ankerdatei an
# und prueft danach Kette + Anker. Kein Commit/Push (das macht der Aufrufer bzw. Hakan).
# Env: ADC_AUDIT_DB, ADC_ANCHOR_KEY_FILE (Seed-Hex; produktiv = Hakans Anker-Schluessel, H6), ADC_ANCHORS_OUT, ADC_PUBKEY_FILE, ADC_CORE_BIN,
#      optional ADC_ANCHOR_PUBKEY_FILE (Public Key des Anker-Schluessels, wenn er nicht der Ketten-Schluessel ist).
# Beispiel crontab (stuendlich):  0 * * * *  /pfad/adc_anchor.sh >> /pfad/anchor.log 2>&1
set -eu
B=${ADC_CORE_BIN:-adc-core}
$B anchor --db "$ADC_AUDIT_DB" --key-file "$ADC_ANCHOR_KEY_FILE" --out "$ADC_ANCHORS_OUT"
$B verify --db "$ADC_AUDIT_DB" --pubkey-file "$ADC_PUBKEY_FILE" --anchors "$ADC_ANCHORS_OUT" ${ADC_ANCHOR_PUBKEY_FILE:+--anchor-pubkey-file "$ADC_ANCHOR_PUBKEY_FILE"}
