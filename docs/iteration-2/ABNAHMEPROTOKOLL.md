# Abnahmeprotokoll Iteration 2 (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-2` (lokal committet, nicht gepusht). Alle Messungen in der QEMU-VM `adc-vm` bzw. gegen Host-Ollama (`qwen3.5:9b`), nur Dummy-Daten. Gates auf VM-Stand: `cargo fmt --check` ok, `clippy --workspace --all-targets -D warnings` ok, `cargo test --workspace` 51 passed / 0 failed, `cargo deny` ok (advisories, bans, licenses, sources).

## Akzeptanzkriterien

| AK | Kriterium | Status | Beleg |
|---|---|---|---|
| A | Jeder Paperclip-Lauf erzeugt signierte Audit-Eintraege; `verify` nach Rollback gruen | **erfuellt** (mit Wegwerf-Key) | WP1/WP1b: `adc_audited_run.py`, Tests 3/3, echte Paperclip-Laeufe research/qm je 3 Eintraege, `verify` Exit 0 (6 Eintraege), Rollback-Test RESTORE PASS; FORTSCHRITT.md, infrastructure/vm/README.md. Produktivschluessel = H6 offen. |
| B | Gekuerzte Kette wird gegen Anker erkannt; unveraenderte Kette Exit 0 | **erfuellt** (Test) | WP2: `adc-core anchor`, `verify --anchors`, `tests/audit_anchor.rs` 8/8. Erstanker mit Hakans Key und Einchecken der Ankerdatei offen (HITL). |
| C | Klassifizierung: Recall >= 95 % bei 0 Fehlrouting nach unten; Unsicherheit routet nie nach unten | **nicht erfuellt** | siehe unten und KLASSIFIZIERUNG_ERGEBNIS.md |
| D | G1-G4 vollstaendig (ruff, pytest, pip-audit, gitleaks ueber Historie), Befunde dokumentiert | **erfuellt mit Vorbehalten** | TOOLING_GATES.md: gitleaks 13 Commits sauber, pytest 16 ok/5 skip (Live-Tests), ruff 27 -> 9 Funde (Stil, dokumentiert), pip-audit nur auf dem Host (VM ohne Netz-Erlaubnis), keine hohen Advisories. CI enthaelt weiterhin kein ruff/pytest/mmdc (WP8 nicht umgesetzt). |
| E | Spike 3 mit Belegen je Teilpunkt; Spike 1-2 als ADR-Entwurf mit Messwerten | **teilweise erfuellt** | Spike 3 Rest in docs/iteration-1/SPIKE_ERGEBNISSE.md (Cross-Tenant fuer Nicht-Mitglied, Host-Header: bestanden; Sign-up offen, Bootstrap-Claim, keine MFA, Skill-Policy default allow: Befunde; Zwei-Mitglieder-Test, Skill-Allowlist-Test, Passkeys, DNS-Rebinding: nicht geprueft). Spike 1-2: ADR-0024 (proposed) mit bwrap/Docker-Messwerten; Podman und microVM nicht gemessen. |
| F | Lizenztabelle vollstaendig, keine unklare Lizenz im Laufzeitpfad ohne Vermerk | **erfuellt mit Vorbehalt** | LIZENZEN.md; offen: opencode-/cursor-Plattformpakete ohne LICENSE, claude-agent-sdk-Herkunft, juristische MPL/LGPL-Bewertung. |
| G | Keine Schwelle nachtraeglich veraendert; Verfehlungen offen im Protokoll | **mit Offenlegung** | Die Kennzahl von AK-C wurde auf Entscheidung von Hakan (2026-11-21, "Option B") um getrennte Gates ergaenzt; die Original-Kriterien (Recall >= 95 %, 0 nach unten) werden unten zusaetzlich gegen die Messungen berichtet und nicht als erfuellt gewertet. Keine Schwelle wurde abgesenkt; Verfehlungen stehen unten. |

## AK-C im Detail (Klassifizierung)

Definition: ADR-0025 (accepted, Hakan). Abnahmesets: versiegelt (Hash vor Messung committet, Regelstand eingefroren, einmalige Messung, zwei unabhaengige Labeler), Details HOLDOUT6_SEAL.md.

| Set (n C/R/S) | nie unter Soll | obere 95-%-Schranke | Secret-Unterschreitung | exakter Recall (Original >= 95 %) | Ueberhebung C/R |
|---|---|---|---|---|---|
| Holdout 6 (223) | 99,55 % | 2,11 % | 1 (Fallfehler im Set) | 96,4 % | 4,8 % |
| Holdout 7 (218) | 97,71 % | 4,76 % | 5 (Wortschatzluecke, danach behoben) | 94,0 % | 5,6 % |
| Holdout 8 (264) | 99,24 % | 2,37 % | 1 (Mehrwort-Passphrase) | 94,3 % | 7,7 % |

Gegen die Original-Kriterien: Recall >= 95 % nur auf Holdout 6 erreicht; Fehlrouting nach unten 0 auf keinem der drei Sets. Gegen Option B: Sicherheits-Gate auf keinem Set bestanden (Schranke > 2 % bzw. Secret > 0), Qualitaets-Gate auf allen ok. Unsicherheit/Modellfehler routen nie nach unten (fail-closed, Tests gruen, mindestens Restricted).
Weitere Staende: Altsets (v2, Holdout 1-5) nach ADR-0025 relabelt, nur noch Regressionssuite: 0 Secret-Unterschreitung, nie-unter-Soll 98-100 %, Recall 92-98 % (nicht als Beleg zaehlbar, da zum Tuning genutzt).
Ursachen der Verfehlung: begrenzter Wortschatz der Stichwortregeln fuer Secret (Mehrwort-Passphrasen, neue Formen) und Modell-Einstufung bei Margen/Kostenhinweisen. Jedes neue sealed Set deckt neue Formulierungen auf; Nachbesserung am Abnahmeset waere Tuning.
Kosten: Internal wird zu ca. 80-95 % auf Confidential angehoben, Public zu ca. 20-27 % hoeher eingestuft (fail-closed). Im MVP nur T0 (lokal), daher ohne Cloud-Folgen.
Verdrahtung: `Router::generate_classified`/`embed_classified` (Floor = Max(Aufrufer, Klassifizierung)) sind implementiert und getestet; die Agenten-Aufrufpfade sind noch nicht umgestellt, bis AK-C entschieden ist.

## Offene Punkte / Entscheidungen fuer Hakan

1. **AK-C-Entscheid:** (a) als nicht erfuellt belassen und Iteration 3 mit Ziel "Secret-Erkennung ohne Stichwortliste" (z. B. zweite Modellstimme oder Entropie-/Struktur-Detektor plus Mehrwort-Regeln) und neuem sealed Holdout; (b) Gate-Schwelle fuer die Schranke auf <= 2,5 % lockern (Hakan-Entscheid, Aenderung offen dokumentieren); (c) Klassifizierung vorerst nur beratend einsetzen. Empfehlung: (a).
2. Egress erzwingen (QEMU `restrict=on`) oder nur ueberwachen (BLOCKER.md); 2 ungeklaerte :443-Treffer waehrend WP1b.
3. Push/Merge: PR #1 (iteration-0), `iteration-1`/`iteration-2` pushen, WP8 (CI real mit ruff/pytest/mmdc) braucht Push-Freigabe H7.
4. HITL-Test mit Hakans Private Key (H6), Erstanker, Rotation OpenRouter-/Linear-Key bestaetigen.
5. Paperclip-Haertung: `disableSignUp=true`, Bootstrap vor Erreichbarkeit abschliessen, Skill-Policy deny + Allowlist, MFA-Luecke akzeptieren oder kompensieren; Zwei-Mitglieder- und Allowlist-Test nachholen.
6. ADR-0024 (Isolation/Broker) und ADR-0023 (Jev nicht im MVP) formal entscheiden; Podman-/microVM-Messung.
7. Lizenz-Restpunkte (LIZENZEN.md), pip-audit in VM-Weg klaeren.
8. Deutsch-Qualitaet der Modelle, optional eigener Anker-Key.

## Empfehlung zu ADR-0001

ADR-0001 bleibt `proposed` (Paperclip + Rust adc-core als Arbeitsrichtung). Begruendung: Audit (AK-A/B), Router, Tooling-Gates und Tenant-Isolation tragen die Richtung; AK-C und Spike 1-2/3-Rest sind offen, das Spike-Gate G7 ist nicht bestanden. Empfehlung: ADR-0001 erst nach AK-C-Entscheid (Punkt 1), Paperclip-Haertung (Punkt 5) und Isolationsentscheid (Punkt 6) auf `accepted` setzen.

## Nachtrag 2026-11-21 (Iteration 3): AK-C
Auf dem versiegelten Holdout 9 (docs/iteration-3/KLASSIFIZIERUNG_ERGEBNIS_IT3.md) bestehen die Option-B-Gates (nie unter Soll 99,68 %, obere Schranke 1,51 %, Secret-Unterschreitung 0, Recall 95,8 %). Hakan wertet AK-C nach Option B als **bestanden**, mit Vermerk: Original-Wortlaut "0 Fehlrouting nach unten" um 1 Fall (h9-147) verfehlt. Die Ergebnisse der Holdouts 6-8 oben bleiben als Historie unveraendert.
