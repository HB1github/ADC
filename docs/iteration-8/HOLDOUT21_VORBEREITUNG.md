# Holdout 21: Messset für Prozesswissen über den Rechnungseingang

Stand 2026-11-25. Sechster Klassifizierer-Schritt; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Holdout 20 (`HOLDOUT20_ERGEBNIS.md`) ließ 10 Fehler übrig, davon einer aus der Regel:

`Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki; Aenderungswuensche bis <Tag>. <Monat> an das Team.`

`CONF_KW` enthält `rechnung` und traf damit das **Kompositum** `Rechnungseingang`. Nach ADR-0025 ist
eine Prozessbeschreibung Internal; eine Rechnung mit Betrag bleibt Confidential. Ein Live-Vergleich
in der VM zeigt: derselbe Text mit „Wareneingang" statt „Rechnungseingang" ergibt `Internal`
(`internal_confirmed`). Es fehlt also nur die Wortabgrenzung, keine neue Klassenlogik.

Über H14–H20 gibt es 19 Fälle dieser Vorlagenfamilie, **alle mit Soll Internal**.

## 2. Änderung (nur Wortabgrenzung)

- Neue Liste `PROCESS_TERM_KW`: `rechnungseingang`, `rechnungsausgang`, `invoice intake`,
  `invoice processing`, `accounts payable process`.
- `PROCESS_DOC_KW` (`prozessbeschreibung`, `verfahrensbeschreibung`, `arbeitsanweisung`,
  `beschreibung`/`description`, `process description`, `sop`, …) belegt ein Prozessdokument.
- `mask_process_terms()` blendet die Komposita **nur** aus, wenn zugleich ein Prozessdokument-Wort
  vorkommt **und** kein Betrags-Wort (`AMOUNT_CONTEXT_KW`: `eur`, `€`, `betrag`, `summe`, `amount`, …).
  `Rechnung 4711 …`, `offene Posten`, `IBAN`, `Kundendaten` und `Rechnungseingang: 1.240 EUR`
  bleiben unberührt Confidential.
- Neue Regel `rule_internal_process` hebt Prozessdokument-Kontext auf **Internal** (nicht Public):
  ohne sie fiele der Text mangels Marker auf Public. Sie hebt nur an und kann nichts Unterschreiten.

Unverändert: `internal_only`, Sensitivitäts- und Secret-Stimme. Eine unklare Sensitivitätsstimme
bleibt fail-closed Confidential – der Test hält das ausdrücklich fest.

Tests: `invoice_process_description_is_internal_but_invoice_is_confidential` (Prozess-Text bleibt
Internal bei `sensitive=false`, echte Rechnung und „Rechnungseingang: Rechnung 4711 …" bleiben
Confidential, unklare Stimme bleibt Confidential). `cargo test -p adc-core --test classify` 32 grün,
`cargo fmt --check`, `cargo clippy -p adc-core --all-targets -D warnings` grün.

## 3. Präzisionsprobe vor der Messung

`classify-rules` alt (`~/adc-wp1b/bin/adc-core`, `070d1ede…`) gegen neu
(`target/debug/adc-core`, `2b34cb43…`) über alle bisherigen Sets:

| Set | Rückstufungen | Soll-Klasse | Vorlage |
|---|---|---|---|
| H14 | 3 | Internal 3 | Prozessbeschreibung Rechnungseingang |
| H15 | 1 | Internal 1 | dieselbe |
| H16 | 3 | Internal 3 | dieselbe |
| H17 | 5 | Internal 5 | dieselbe |
| H18 | 3 | Internal 3 | dieselbe |
| H19 | 3 | Internal 3 | dieselbe |
| H20 | 1 | Internal 1 | dieselbe |

**Keine** Änderung außerhalb dieser 19 Fälle; alle Betroffenen sind Soll Internal (vorher fälschlich
Confidential). Der Live-Vergleich mit dem ausgelieferten Binary `070d1ede…` bestätigt, dass nur diese
Vorlagenfamilie betroffen ist.

## 4. Messung

```bash
tools/holdout14_gen.py --out h21-texts.jsonl --seed 2121 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl --exclude h16-texts.jsonl \
  --exclude h17-texts.jsonl --exclude h18-texts.jsonl --exclude h19-texts.jsonl \
  --exclude h20-texts.jsonl
tools/holdout-seal.sh h21-texts.jsonl --seal docs/iteration-8/HOLDOUT21_SEAL.md
tools/holdout_pipeline.py --cases h21-texts.jsonl --out <ergebnis>.json \
  --db ~/adc-wp1b/run/audit.db --key ~/adc-wp1b/run/audit.key --vm \
  --binary ~/adc-build-it8/target/debug/adc-core --gate
```

- Auswertung: `tests/benchmark/gate_classify.py` **unverändert**.
- Gemessenes Binary: sha256-Kurzform `7518e73b102d929d` (Stand `c8fa684` plus diese Änderung).
- Einmalige Messung; diese Datei wird danach nicht mehr geändert.
- Bei Rückfall: Wortabgrenzung zurücknehmen, H21 nicht erneut messen.
