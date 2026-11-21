# Pull-Request-Entwuerfe (nur Entwurf; Erstellung/Merge nur nach Hakans Wort)

Branch-Stapel: iteration-0 (PR #1) <- iteration-1 (#2) <- iteration-2 (#3) <- iteration-3 (#4) <- iteration-4 (#5). **Merge-Reihenfolge von oben nach unten: #5, #4, #3, #2, #1** (sonst fehlen die Aenderungen in `main`); Details und Simulation: `docs/iteration-5/ABSCHLUSS_CHECKLISTE.md`. Merge nur durch Hakan.

## iteration-4
**Titel:** Iteration 4: HITL-Inbox, Steuerung, Enforce, Broker-Prototyp, Haertung
**Inhalt:** siehe CHANGELOG.md, Abschnitt Iteration 4. **Bekannte Verfehlung:** AK-O (Holdout 12, Sicherheits-Gate 98,61 %, Secret-Unterschreitung 2) offen.
**Pruefung:** `docs/iteration-4/ABNAHMEPROTOKOLL.md`; CI auf dem Branch vor Merge; Secret-Scan sauber.
**Nicht enthalten:** echte Schluessel, Erstanker, Passkey-Signatur, Budget setzen.

## iteration-1..3
Beschreibungen jeweils aus dem Abnahmeprotokoll des Ordners `docs/iteration-N/`.
