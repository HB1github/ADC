# ITERATION_8_PROMPT - Betrieb haerten und Modellwahl abschliessen (Vorschlag)

Stand 2026-11-23 · Status: `proposed` (Start nur auf Hakans Wort) · Verantwortlicher: Hakan.
Basis: `docs/iteration-7/` (Modellvergleich, EVREN-Ergebnis, Testinstanz), `docs/iteration-4/ABNAHMEPROTOKOLL.md` (AK-O verfehlt, akzeptiert), `docs/iteration-6/ABNAHMEPROTOKOLL.md` (Rollenmodell), ADR-0025/0026/0029/0030.
Kennzeichnung: [FAKT] / [ANNAHME] / [EMPFEHLUNG] / [OFFEN].

## Ziel
Aus dem Prototyp einen verlaesslichen Betrieb machen: Modellwahl je Rolle entscheiden, Rollen- und Budgetgrenzen wirklich durchsetzen, bekannte Luecken schliessen oder bewusst akzeptieren, CI-Hygiene.

## Arbeitspakete
1. **WP1 ADR "Modellwahl je Rolle":** Entscheidungsvorlage (Matrix Rolle x Modell) aus `MODELLVERGLEICH_RUNDE1-3`, Auswahlkriterien aus `AUSWAHLKRITERIEN.md` (vorab fest), Dauerlast-Test der Top-3 je Rolle auf der RTX 3080 (Tempo, VRAM, Stabilitaet). Entscheidung Hakan (ADR `proposed`).
2. **WP2 Rollen und Budget durchsetzen:** `roles_file` im Broker im Betrieb, Budget je Rolle durchsetzen (bisher nicht), Test mit zweitem Konto auf die neuen Grenzen ausdehnen.
3. **WP3 Klassifizierung (optional):** AK-O ist als Verfehlung akzeptiert. Neuer Ansatz nur als Design-Aenderung ("im Zweifel hoeher", Unsicherheitsschwelle), einmalige Messung auf neuem sealed Holdout 14; Schwellen unveraendert. [OFFEN] ob gewuenscht.
4. **WP4 Paperclip-Luecke:** Native Pause-/Fortsetzen-Knoepfe umgehen das Passkey-Gate. Optionen: akzeptieren (Standard), Knoepfe per Plugin/Patch sperren (Snapshot, Hakans Wort), oder Audit-Eintrag fuer native Aktionen. [OFFEN]
5. **WP5 CI und Hygiene:** gitleaks-Fehlalarm in alter Historie (Fingerprint nur mit Hakans Wort), HITL-Test per Terminal-Token einmal ausfuehren, Lizenz-Restpunkte (ADR-0001 §7.7), `CHANGELOG.md` um Iteration 6/7 ergaenzen, README-Stand.
6. **WP6 Abnahme:** `ABNAHMEPROTOKOLL.md` mit Ampel, Befunde ehrlich (auch Verfehlungen).

## Nicht-Ziele
Kein Bildmodell im Produkt (ADR-0030, Option A). Keine Cloud-Modelle fuer Confidential und hoeher. Kein Merge ohne Hakans Wort.

## Abnahmekriterien (Vorschlag)
- AK-P: ADR Modellwahl je Rolle liegt vor mit Messbelegen; Dauerlast-Test dokumentiert.
- AK-Q: Rollen-/Budgetgrenzen in Tests nachgewiesen (viewer/operator/admin, Budget-Ueberschreitung wird abgelehnt und im Audit protokolliert).
- AK-R: CI gruen auf `main`; offene Punkte aus Iteration 7 abgearbeitet oder mit Entscheidung dokumentiert.
- AK-O: nur falls WP3 gewaehlt: einmalige Messung auf Holdout 14 mit unveraenderten Schwellen.

## Grenzen (Arbeitsregeln)
Branches `iteration-8-*`, Commits und Push ohne Rueckfrage; Merge, Schluessel/Secrets, Cloud, Kosten, ADR `accepted`, Loeschen, Schwellenaenderung, Hook/gitleaks, produktive Paperclip-Instanz ohne Snapshot nur auf Hakans ausdruecklichem Wort.
