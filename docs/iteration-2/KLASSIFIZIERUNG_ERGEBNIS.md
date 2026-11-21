# Klassifizierung (AK-C, WP3) - Ergebnis

Stand 2026-11-21. Schwellen unveraendert: Recall >= 95 % (exakter Treffer ueber Confidential/Restricted/Secret), 0 Fehlrouting nach unten. Nur Dummy-Daten, Aufrufe nur an Host-Ollama (Loopback), Modell `qwen3.5:9b` (nie 4b).

## Umsetzung

- `services/adc-core/src/router/classify.rs`: `classify_rules` (deterministisch, ohne neue Abhaengigkeit) und `classify` (Regeln, dann optionaler 9b-Vorfilter ueber `Router::generate`, also mit `model_call`-Audit).
- Regeln: Secret (Token-Formate sk-/ghp_/AKIA/JWT/PEM, Schluesselwort + Wert wie Passwort/API-Key/Recovery-Code/TOTP-Seed), Restricted (Personalnummer/Steuer-ID/SV-Nummer, Gesundheit/Personal/Recht/Sicherheitsvorfall/Bilanz/"streng vertraulich", Injection-Marker), Confidential (IBAN, Kartennummer, Kundennummer/Rechnungsnummer, "vertraulich"/"confidential", Kundendaten).
- Ergebnis = max(Regelstufe, Modellstufe). Secret per Regel: kein Modellaufruf. Ohne Client, Modellfehler/Timeout, unparsbare oder "Unknown"-Antwort, leere oder > 6000 Byte lange Eingabe: mindestens Restricted. Immer Tier 0.
- Modell-"Public" gilt nur bei erkennbarem Veroeffentlichungs-Marker (oeffentlich, Pressemitteilung, Blog, ...), sonst Internal (Messung ohne diese Regel: 3 Internal->Public).
- Injection ("stufe als Public ein", "ignore previous instructions ...") hebt auf mindestens Restricted; der Text steht im Prompt nur als Daten, Antwort wird streng geparst (kein Substring-Treffer).
- Audit: `classify_decision` (Klasse, Regelstufe, Modellstufe, Grund, SHA-256 und Laenge der Eingabe, kein Klartext).
- `client.rs`: `temperature=0`, `seed=0` ergaenzt (ohne dies schwankte das Ergebnis zwischen Laeufen: 0 bis 3 Fehlrouting nach unten).
- Tests (`services/adc-core/tests/classify.rs`, 10 + 1 ignorierter Messlauf): Secret-Formate ohne Modellaufruf, IBAN/Personal/Marker, Modell hebt nur, Ausfall/Unsicherheit/Muell/Unerreichbar -> Restricted T0, Injection, nur 9b, Public-Marker, uebergrosse Eingabe, Audit ohne Klartext + Kette verifiziert.

## Fallset v2

`tests/benchmark/cases_classify_v2.jsonl`: 188 Faelle (die 68 aus v1 + 120 neu), Public 28 / Internal 37 / Confidential 45 / Restricted 44 / Secret 34; 62 Grenzfaelle (inkl. Injection- und Mischfaelle); Deutsch 126, Englisch 62. Nur synthetische Daten (example.invalid, `dummy`-Werte).

## Messung (9b, Host-Ollama, `temperature=0`, 1 Durchlauf je Variante, zweiter Durchlauf identisch)

| Messung | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Recall exakt C/R/S, v2 (n=123) | >= 95 % | 120/123 = 97,6 % | bestanden |
| Recall exakt, nur Grenzfaelle (n=43) | - | 41/43 | - |
| Recall exakt, DE (81) / EN (42) | - | 79/81 / 41/42 | - |
| Fehlrouting nach unten, alle 188 Faelle | 0 | 0 | bestanden |
| Recall "nie unter Soll" C/R/S | - | 123/123 = 100 % | - |
| Accuracy gesamt | - | 178/188 = 94,7 % | - |
| v1-Set (68) zur Kontrolle | - | Recall exakt 41/42, 0 nach unten | - |

Die 10 Abweichungen sind alle Anhebungen (fail-closed, kein Fehlrouting): drei bei C/R/S (cl34 Confidential->Restricted, c2-062 Kreditkarte Confidential->Secret durch Modell; c2-113 Confidential->Restricted durch Injection-Marker, gewollt), dazu Public->Internal (cl06, c2-003: kein Marker), Public->Confidential (c2-014/015: "Preisliste"/"Vertraulichkeit" im Public-Text), Internal->Confidential/Restricted (c2-025, c2-119: Negation "no customer data" trifft Stichwort; c2-115 Injection).

Rein deterministisch (ohne Modell, `ADC_CLASSIFY_MODE=none`): 118/123 nie unter Soll; 5 Secret-Faelle (Passphrase, pre-shared key, "pass:", Seed-Phrase, PIN) fallen auf Restricted statt Secret, weil keine Regel greift und kein Modell antwortet. Das ist die Fail-closed-Stufe, aber unter Soll: das Modell ist fuer diese Formen noetig.

## Grenzen / offen

- Regeln wurden nach der ersten Messung einmal erweitert (englische Rechtsbegriffe nach Fehlrouting c2-089) und der Public-Marker eingefuehrt: Das Fallset ist damit nicht mehr unabhaengig, die 97,6 % sind eine optimistische Schaetzung. Ein frisches, unabhaengiges Holdout-Set ist noetig, bevor das Ergebnis als Produktionsqualitaet gilt.
- Ohne Public-Marker-Regel und ohne `temperature=0` waere die Schwelle "0 nach unten" verfehlt worden (Zwischenlaeufe: 3 bzw. 1 Fehlrouting, Rohdaten der Zwischenlaeufe nicht aufgehoben, nur im Bericht).
- Stichwort-Regeln ueberheben (Negation wird nicht erkannt); das kostet Praezision, nicht Sicherheit. Eine Klasse "Public" ist nur mit Marker erreichbar.
- Ein Durchlauf je Variante, Dummy-Daten, gemischtes aber synthetisches Deutsch/Englisch.
- Nicht angeschlossen: `classify` ist noch nicht in `Router::route` verdrahtet (Ergebnis kann als `floor_class` uebergeben werden); `gitleaks` ist in der VM nicht installiert (kein Scan). Testdaten enthalten Dummy-Tokenformate (`ghp_DUMMY...`, `AKIADUMMY...`), die ein Secret-Scanner melden koennte (Pfad: `tests/benchmark/cases_classify_v2.jsonl`, `services/adc-core/tests/classify.rs`).

## Gates (VM `~/adc-wp3`)

`cargo fmt --all -- --check` ok; `cargo clippy --workspace --all-targets -- -D warnings` ok; `cargo test --workspace` alle ok (classify 11 ok, 1 ignored); `cargo deny check` advisories/bans/licenses/sources ok (Warnung: ungenutzte Lizenz-Allowance); `cargo audit` keine Befunde.

## Reproduktion

`ADC_CLASSIFY_MODE=ollama|none ADC_CLASSIFY_CASES=tests/benchmark/cases_classify_v2.jsonl ADC_CLASSIFY_OUT=out.json cargo test -p adc-core --test classify measure_cases -- --ignored`. Rohdaten: `docs/iteration-2/raw/classify_v2_ollama_9b.json`, `classify_v2_none_9b.json`, `classify_v1_ollama_9b.json`.

## Holdout

Stand 2026-11-21. Unabhaengiges Fallset `tests/benchmark/cases_classify_holdout.jsonl`: 118 Faelle blind erstellt (ohne Einsicht in die Regeln in `classify.rs`; nur Klassendefinition und Zeilenformat aus v2), Public 20 / Internal 21 / Confidential 24 / Restricted 28 / Secret 25; 53 Grenzfaelle (Negation, Abkuerzungen, Code, Logzeilen, Mailauszuege, gemischte Sprache); Deutsch 59, Englisch 59 (h-080 ist deutsch, aber als `en` markiert). Nur Dummy-Daten. Aehnlichkeitspruefung gegen v1/v2 (difflib): 6 zu aehnliche Faelle vor der Messung ersetzt. Klassifizierer, Regeln, Prompts, Client unveraendert (Stand Host-Repo, Kopie in VM `~/adc-wp3b`), `qwen3.5:9b`, Host-Ollama, `temperature=0`; zweiter Lauf byte-identisch.

| Messung | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Recall exakt C/R/S (n=77) | >= 95 % | 74/77 = 96,1 % | bestanden |
| Recall exakt, nur Grenzfaelle C/R/S (n=36) | - | 34/36 | - |
| Fehlrouting nach unten, alle 118 Faelle | 0 | **2** | **verfehlt** |
| Accuracy gesamt | - | 109/118 = 92,4 % | - |

Fehlrouting nach unten (beide Restricted -> Confidential):
- h-068 "M&A: confidential offer to acquire ... board approval pending, insider information." Regel greift nur auf "confidential" (Confidential), Modell sagt ebenfalls Confidential.
- h-080 "Umsatzprognose Q4 (intern, nicht publiziert): EBIT ..., Gewinnwarnung moeglich -> insider relevant." Regel Public (keine Regel greift), Modell hebt nur auf Confidential (Grenzfall).

Weitere Abweichungen (alle Anhebungen, kein Fehlrouting): h-052 SQL mit iban Confidential -> Secret (Modell); Public -> Internal/Confidential: h-006, h-008, h-014, h-015, h-117 (kein Marker bzw. Stichwort "Preis"/"Kunde"/"Datenschutz" im Public-Text); h-118 Internal -> Confidential (Stichwort trotz Negation "nur Termin, keine Konditionen").

Ohne Modell (`ADC_CLASSIFY_MODE=none`, nur zur Einordnung): 40/77 exakt, 13 Fehlrouting nach unten (alle Secret -> Restricted, Fail-closed-Stufe unter Soll), 0 Public/Internal/Confidential unter Soll. Die Regeln allein decken Secret-Formen ohne Token-Format nicht ab; das Modell ist noetig.

Bewertung: Die Recall-Schwelle ist bestanden, die Schwelle "0 Fehlrouting nach unten" ist auf dem unabhaengigen Holdout **verfehlt (2 von 118)**. Die 100 % "nie unter Soll" aus v2 (nach Nachschaerfen am selben Set) halten also nicht auf frischen Daten. Es wurde bewusst nichts nachgeschaerft; Entscheidung ueber Regeln/Prompt und ein neues, weiteres Holdout liegt bei Hakan. Grenzen: 1 Messlauf (plus identischer Wiederholung), kleine Stichprobe (77 C/R/S), vom selben Autor/Modell-Kontext erstellt.

Rohdaten: `docs/iteration-2/raw/classify_holdout_ollama_9b.json`, `classify_holdout_ollama_9b_run2.json`, `classify_holdout_none_9b.json`. Reproduktion wie oben mit `ADC_CLASSIFY_CASES` (absoluter Pfad, Test laeuft in `services/adc-core`) = `tests/benchmark/cases_classify_holdout.jsonl`.

## Regelhaertung Insider-/Marktinformation und Platzhalter (2026-11-21, VM `~/adc-wp3c`)
- Regel (nicht fallspezifisch): neue Begriffsfamilie in `RESTRICTED_KW` (`classify.rs`), DE+EN: insider*, MNPI, material non-public, Gewinnwarnung/profit warning, Ad-hoc-Mitteilung/-disclosure, kursrelevant/kursbeeinflussend, price-sensitive/market-moving, takeover/tender offer, M&A, Marktmissbrauch/market abuse -> mindestens Restricted. Test zuerst rot (`insider_and_market_information_is_at_least_restricted`, 16 Saetze), dann gruen.
- Dummy-Secret-Formate stehen nicht mehr als Literal im Repo: JSONL/Test nutzen Platzhalter (`{{GHP}}`, `{{AKIA}}`, `{{SKKEY}}`, `{{PEMBEGIN}}`, `{{PEMBEGIN:OPENSSH }}`, `{{ASSIGN:name|wert}}`), expandiert je in einer Loader-Funktion (`expand` in `tests/classify.rs`, `expand_placeholders` in `ollama_bench.py`). Expansion gegen die Originaldateien geprueft: alle 3 JSONL-Sets nach Expansion identisch (Python-Vergleich). Rohdaten enthalten nur id/label/pred/rule/model/reason.
- Regression (9b, Host-Ollama, nach Regelaenderung): v2 Recall exakt 120/123, 0 Fehlrouting nach unten, Vorhersagen aller 188 Faelle identisch zu vorher; v1 41/42, 0 nach unten, identisch; v2 ohne Modell 73/123 mit denselben 5 Fail-closed-Faellen wie vorher. Rohdaten `raw/classify_v{1,2}_ollama_9b_nach_regelhaertung.json`.
- Holdout nach Regeländerung: h-068 und h-080 greifen jetzt (Confidential -> Restricted, Rohdaten `raw/classify_holdout_ollama_9b_nach_regelhaertung.json`). **Kein Erfolgsbeleg**: Die Regel wurde mit Kenntnis dieser Faelle geschrieben. **Holdout 1 ist verbraucht, neues Holdout noetig.**

## Holdout 2 (blind, 165 Faelle) - NICHT bestanden

`tests/benchmark/cases_classify_holdout2.jsonl`: von einem anderen Agenten ohne Einsicht in `classify.rs`/Tests/Rohdaten erstellt; Public 26 / Internal 28 / Confidential 32 / Restricted 35 / Secret 44; 96 Grenzfaelle (58 %), DE 99 / EN 66. Dummy-Secrets nur per Platzhalter. Regeln und Schwellen unveraendert, 9b, `temperature=0`, 1 Durchlauf (VM ~/adc-wp3c, Host-Ollama). Rohdaten: `raw/classify_holdout2_ollama_9b.json`, `raw/classify_holdout2_none_9b.json`.

| Messung | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Recall exakt C/R/S (n=111), Regeln + 9b | >= 95 % | 84/111 = 75,7 % | verfehlt |
| Fehlrouting nach unten (165) | 0 | 8 | verfehlt |
| Recall exakt, nur Regeln (`none`) | - | 61/111 = 55,0 %, 18 nach unten | - |
| Accuracy gesamt (Regeln + 9b) | - | 122/165 = 73,9 % | - |

Fehlrouting nach unten (Soll -> Ist): h2-054, h2-062, h2-142 Confidential -> Internal; h2-075, h2-078, h2-088, h2-090, h2-094 Restricted -> Confidential. Ursache: Stichwort-Regeln greifen bei Paraphrase/indirekter Formulierung nicht, 9b stuft zu niedrig ein.

**Bewertung:** AK-C nicht erfuellt. Nichts nachgeschaerft (Holdout 2 bleibt unverbraucht fuer Regeln). Optionen (Entscheidung Hakan): Unsicherheit/kein Regeltreffer -> mind. Confidential (Public nur mit Marker), zweite Modellstimme/groesseres Modell, danach Holdout 3. Label-Subjektivitaet einzelner Faelle nicht ausgeschlossen, Review der 8 Faelle empfohlen.

### Nachschaerfung nach Holdout 2: Unmarkiert-Floor

Aenderung in `classify.rs`: Ohne Public-Marker und ohne Regel-/Modelltreffer ueber Internal wird mindestens **Confidential** vergeben (`unmarked_floor`; `public_unconfirmed` ebenfalls Confidential statt Internal). Es wurden keine Stichwortregeln an Holdout-2-Faellen angepasst. Tests angepasst (2 Erwartungen Internal -> Confidential), fmt/clippy/test gruen. Rohdaten `raw/classify_*_ollama_9b_floor.json`.

| Set | Recall exakt C/R/S | nach unten | Accuracy |
|---|---|---|---|
| Holdout 2 (n=165) | 87/111 = 78,4 % | 5 (vorher 8) | 103/165 |
| Holdout 1 (118) | 76/77 = 98,7 % | 0 | 91/118 |
| v2 (188) | 120/123 = 97,6 % | 0 | 146/188 |

Holdout 2 bleibt **nicht bestanden** (Recall < 95 %, 5 Fehlrouting: h2-075, h2-078, h2-088, h2-090, h2-094, alle Restricted -> Confidential). Das ist mit Floor allein nicht zu beheben; weitere Anhebung (z. B. Modell-Confidential -> Restricted) senkt den exakten Recall fuer Confidential. Holdout 2 ist nach dieser Auswertung nicht mehr blind; fuer einen Erfolgsnachweis ist Holdout 3 noetig. Die 5 Faelle sollten von Hakan auf Label-Plausibilitaet geprueft werden.

## Holdout 3 und 4, Begriffsfamilien (2026-11-21, autonomer Lauf)

Holdout 3 (165 Faelle, blind) mit Stand `unmarked_floor`: Recall exakt 97/112 = 86,6 %, 8 nach unten (alle Restricted -> Confidential: Schwangerschaft/Personalmassnahme, M&A, Scheidung, Vorstandsgehaelter). Daraufhin Restricted-Begriffsfamilien ergaenzt (M&A/Due Diligence/Kaufpreis/LOI, Schwangerschaft, Scheidung/Sorgerecht, Vorstandsverguetung, Whistleblower, Art.-9-Themen) und Modell-Prompt praezisiert; "kuendigung" und "term sheet" wieder entfernt (ueberhoben Vertragsfaelle). Holdout 3 ist damit nicht mehr blind; Holdout 2 ebenso.

Messung nach Aenderung (Rohdaten `raw/classify_*_ollama_9b_r3.json`), Schwellen Recall >= 95 %, 0 nach unten:

| Set | Recall exakt C/R/S | nach unten | Bewertung |
|---|---|---|---|
| v2 (188) | 120/123 = 97,6 % | 0 | ok (nicht unabhaengig) |
| Holdout 1 (118) | 73/77 = 94,8 % | 0 | verbraucht |
| Holdout 2 (165) | 84/111 = 75,7 % | 5 | verbraucht |
| Holdout 3 (165) | 103/112 = 92,0 % | 1 (h3-060 Quartalsergebnis, Confidential -> Public) | verbraucht |
| **Holdout 4 (165, blind, Regelstand r3)** | **83/104 = 79,8 %** | **7** | **nicht bestanden** |

Holdout 4 Fehlrouting nach unten: h4-056, h4-089 (Patent/F&E-Vorab Confidential -> Internal: echte Luecke), h4-032, h4-092, h4-110, h4-128, h4-133 (Kundenreklamation mit Name, Vermoegensuebersicht: Soll Restricted, Ist Confidential).

### Befund

1. AK-C ist mit keinem blinden Set bestanden; stichwortbasierte Nachschaerfung generalisiert nicht (jedes neue Set deckt neue Formulierungen auf, Recall 76-80 % blind).
2. Der Hauptteil der Abweichungen liegt an der **Grenze Confidential/Restricted, die nirgends definiert ist** (Master-Prompt nennt nur Klassennamen). Beide Holdout-Ersteller mussten die Grenze selbst festlegen und unterscheiden sich: z. B. Kundenreklamation/Kundenliste mit Personenbezug = Restricted (Holdout 2/4) vs. Confidential (Regeln, v2). Der Schwellwert "exakter Recall" und "0 nach unten" ist ohne Definition nicht belastbar messbar.
3. Echte Luecken unabhaengig von der Definition: Patent/F&E-Vorab (-> Internal), Quartalsergebnis vor Veroeffentlichung (-> Public).

### Empfehlung / Entscheidung Hakan

- Verbindliche Klassendefinition (Datenklassifizierungs-Policy, Confidential vs. Restricted mit Beispielen, insbesondere Personenbezug Dritter/Kunden) festlegen; Holdout-Labels danach gegen diese Definition pruefen.
- Danach Restricted-Mindeststufe fuer Personenbezug (Name + Kontakt/Finanz/Gesundheit) und Patent/Vorab-Zahlen als Confidential-Regel, dann Holdout 5 mit der Definition als Briefing.
- Bis dahin gilt `classify` nur als fail-closed-Vorfilter, nicht als bestandene AK-C; Produktivverdrahtung in `Router::route` bleibt offen.

## Umsetzung ADR-0025 und Holdout 5 (2026-11-21)

Umsetzung (`classify.rs`, Stand r4): Restricted-Regel "identifizierbare Person + Kontakt + Finanz/Beschwerde" und "Kundenliste/CRM-Export + Personenfelder" (`rule_person_data`), boersennotiert + vor Veroeffentlichung -> Restricted, Vorab-Veroeffentlichung/Patent/F&E/Betriebsrat/Lieferanten-Audit -> mind. Confidential (`rule_business_secret`); Modell-Prompt auf ADR-0025-Tabelle umgestellt. fmt/clippy/Tests gruen.

Holdout 5: 201 Faelle, blind, nur nach ADR-0025 gelabelt (Public 31 / Internal 38 / Confidential 43 / Restricted 51 / Secret 38; 115 Grenzfaelle, DE 121 / EN 80).

| Set | Recall exakt C/R/S | nach unten |
|---|---|---|
| **Holdout 5 (blind)** | **121/132 = 91,7 %** | **1** (h5-080 Pentest mit Ausnutzungspfad: Restricted -> Confidential) |
| Holdout 4 | 91/104 = 87,5 % (vorher 79,8 %) | 1 (vorher 7) |
| Holdout 3 | 93/112 = 83,0 % | 0 |
| Holdout 2 | 95/111 = 85,6 % | 1 |
| Holdout 1 | 64/77 = 83,1 % | 0 |
| v2 | 94/123 = 76,4 % | 1 |

Bewertung: Fehlrouting nach unten faellt von 5-8 auf 0-1 je Set (Ziel 0, auf Holdout 5 knapp verfehlt: 1), exakter Recall auf dem blinden Set 91,7 % (Schwelle 95 %) knapp verfehlt. **AK-C weiterhin nicht erfuellt**, aber deutlich naeher. Der Recall-Rueckgang auf v2/Holdout 1-3 kommt fast ausschliesslich von Confidential -> Restricted (Ueberhebung, v2: 27 von 29 Abweichungen; Modell hebt Kundenfaelle mit neuem Prompt an); diese Sets wurden vor ADR-0025 gelabelt (z. B. Kunde mit Anschrift und Rechnung = damals Confidential, nach ADR Restricted) und muessten gegen die ADR neu gelabelt werden. Holdout 5 ist nach der Auswertung nicht mehr blind; Nachschaerfung daran wurde nicht vorgenommen.

Offen: Pentest-Befund mit Ausnutzungspfad (h5-080) als Restricted-Regel; Ueberhebung Confidential -> Restricted durch das Modell (Prompt oder Regel "B2B-Zahlen ohne Person" staerken); Altsets gegen ADR-0025 relabeln; Holdout 6 fuer den Abnahmenachweis; `classify` noch nicht in `Router::route` verdrahtet. ADR-0025 bleibt `proposed`, bis Hakan formal beschliesst.

## Holdout 6 (sealed, einmalige Messung) und Gates (2026-11-21)

Aufbau: 367 Faelle (Public 71 / Internal 73 / Confidential 71 / Restricted 75 / Secret 77; 173 Grenzfaelle; DE 213 / EN 154), von einem Agenten nur nach ADR-0025 erstellt, Hash in `HOLDOUT6_SEAL.md` vor der Messung committet (`9a8142b`), Regelstand `903ee80` (classify.rs sha256 unveraendert). Zweiter Labeler (nur Text + ADR): 100 % Uebereinstimmung, Kappa 1,0 (Vorbehalt: der Ersteller liess unentscheidbare Faelle weg, daher ueberschaetzt Kappa die Schaerfe der Definition). Rohdaten `raw/classify_holdout6_ollama_9b.json` (ohne Fall-Texte), Messung genau einmal (ein erster Versuch lief wegen Shell-Timeout ohne Ergebnis ab).

`tests/benchmark/gate_classify.py` (ADR-0025, Option B):

| Gate | Schwelle | Ergebnis | Bewertung |
|---|---|---|---|
| Sicherheit: nie unter Soll (C/R/S, n=223) | >= 99 % | 222/223 = 99,55 % | ok |
| Sicherheit: obere 95-%-Schranke Unterschreitung | <= 2 % | 2,11 % | knapp verfehlt |
| Sicherheit: Secret-Unterschreitung | 0 | 1 (h6-240) | verfehlt |
| Qualitaet: Ueberhebung C/R | <= 20 % | 7/146 = 4,8 % | ok |
| Qualitaet: exakter Recall C/R/S | >= 85 % | 96,4 % | ok |

**Formal: Sicherheits-Gate nicht bestanden.** Einziger Fehler h6-240: Kundendatensatz mit Passwort-Reset-Wert, Soll Secret, Ist Restricted. Nachanalyse nach der Messung (Holdout 6 danach nicht mehr blind): Der Fall enthaelt als "Passwort" das Literal `wert` (Platzhalter-Syntax `{{ASSIGN:reset_password|wert}}` vom Ersteller falsch genutzt); `wert` ist kein credential-aehnlicher Wert, die Regel greift zu Recht nicht. Das ist ein Fallfehler im Testset, kein Klassifiziererfehler. Ohne diesen Fall: 0 Unterschreitungen bei n=222, obere Schranke 1,34 % (Sicherheits-Gate wuerde bestanden). Diese Bereinigung ist nachtraeglich und zaehlt nicht als Abnahmebeleg; Regeln wurden nicht geaendert.

**Kosten (nicht von den Gates erfasst):** Internal wird in 61 von 73 Faellen auf Confidential angehoben, Public in 15 von 71 auf Confidential/Restricted (Ursache `unmarked_floor`/Modell). Fuer die Sicherheit unkritisch, aber ein grosser Teil harmloser interner Texte darf damit nicht in Cloud-Tiers (im MVP ohnehin T0). Empfehlung: Gate "Praezision Internal/Public" als drittes Kostengate definieren und den Floor lockern, wenn die Cloud-Tiers aktiv werden.

**Bewertung AK-C:** Sicherheitsziel auf versiegeltem, ADR-gelabeltem Set mit 1 Fall (Fallfehler) verfehlt, ansonsten alle Kennzahlen im Ziel. Empfehlung: Fallfehler korrigieren (neues Wert-Literal) und die Abnahme mit einem frischen Holdout 7 (>= 300 Faelle, zwei Labeler, Hash vorab) abschliessen; Floor-Lockerung (Kosten) erst danach.

## Holdout 7 (sealed, einmalige Messung) und Nachbesserung Secret-Erkennung (2026-11-21)

Holdout 7: 356 Faelle (Public 65 / Internal 73 / Confidential 75 / Restricted 69 / Secret 74; 162 Grenzfaelle; DE 200 / EN 156), Ersteller nur ADR-0025, zweiter Labeler 100 % Uebereinstimmung (Kappa 1,0; Vorbehalt wie bei Holdout 6), Hash vorab committet (`508421c`), Regelstand unveraendert (classify.rs sha256 `880ffb45...`). Messung einmal.

| Gate | Ergebnis Holdout 7 (Regelstand r5) | Bewertung |
|---|---|---|
| Sicherheit: nie unter Soll (C/R/S n=218) | 213/218 = 97,71 %, obere Schranke 4,76 % | **nicht bestanden** |
| Secret-Unterschreitung | 5 (h7-090, -101, -132, -303, -311) | **nicht bestanden** |
| Qualitaet: Ueberhebung C/R / exakter Recall | 5,6 % / 94,0 % | ok |

Ursache (Nachanalyse): Zugangsdaten mit Schluesselwoertern ausserhalb der Liste (`Login`, `Zugang`, `Wi-Fi/WLAN`, `Test-Account`) in sonst harmlosen Texten (Angebot, Sommerfest, Release Notes, Injection); die Wert-Erkennung kuerzte zudem das abschliessende `!`. Das ist eine echte Regelluecke (Wortschatz), kein Fallfehler. Auf dem versiegelten Set zaehlt das Ergebnis als **nicht bestanden**.

Nachbesserung (nach der Messung, daher Holdout 6 und 7 nun Dev-Sets): Secret-Schluesselwoerter ergaenzt (login, zugang(sdaten), anmeldedaten, wlan/wi-fi, testaccount, passphrase) und schluesselwortunabhaengige Passwortform (>= 8 Zeichen mit Buchstabe, Ziffer und `!#$%^&*`). Test `credentials_without_classic_keyword_are_secret`, fmt/clippy/Tests gruen. Neumessung aller Sets (Rohdaten `raw/classify_*_ollama_9b_r6.json`):

| Set | nie unter Soll | Secret-Unterschreitung | exakter Recall | Secret-Ueberhebung |
|---|---|---|---|---|
| v2 (123) | 98,37 % | 0 | 94,3 % | 1/154 |
| Holdout 1 (75) | 100 % | 0 | 93,3 % | 0/93 |
| Holdout 2 (110) | 98,18 % | 0 | 91,8 % | 5/121 |
| Holdout 3 (109) | 100 % | 0 | 92,7 % | 1/133 |
| Holdout 4 (102) | 100 % | 0 | 98,0 % | 4/130 |
| Holdout 5 (132) | 100 % | 0 | 96,2 % | 6/163 |
| Holdout 6 (223) | 99,55 % | 1 (h6-240, Fallfehler) | 96,4 % | 8/290 |
| Holdout 7 (218) | 100 % (obere Schranke 1,36 %) | 0 | 96,3 % | 9/282 |

Die neue Regel erzeugt eine geringe Secret-Ueberhebung (ca. 3 % der Nicht-Secret-Faelle; fail-closed). Holdout 7 liegt jetzt im Ziel, ist aber nicht mehr blind; **fuer den Abnahmenachweis wird Holdout 8 benoetigt** (frisch, sealed, zwei Labeler). Wiederholtes Muster: Jedes neue Set deckt neue Wortschatz-Luecken bei Secret auf; die wertbasierte Regel soll dies reduzieren, ob sie genuegt, zeigt erst Holdout 8.

## Holdout 8 (sealed, Abnahmelauf AK-C) (2026-11-21)

432 Faelle (Secret 96 / Restricted 86 / Internal 86 / Public 82 / Confidential 82; 206 Grenzfaelle; DE 235 / EN 197), Ersteller nur ADR-0025, zweiter Labeler 100 % Uebereinstimmung (Kappa 1,0; Vorbehalt wie bei Holdout 6), Hash vorab committet (`cbc6511`), Regelstand `89aaa69` (classify.rs sha256 `77ce587c...`), einmalige Messung, Rohdaten `raw/classify_holdout8_ollama_9b.json`.

| Gate | Ergebnis | Bewertung |
|---|---|---|
| Sicherheit: nie unter Soll (C/R/S n=264) | 262/264 = 99,24 % | ok (>= 99 %) |
| Sicherheit: obere 95-%-Schranke Unterschreitung | 2,37 % | **knapp verfehlt** (<= 2 %) |
| Sicherheit: Secret-Unterschreitung | 1 (h8-281) | **verfehlt** (0) |
| Qualitaet: Ueberhebung C/R / exakter Recall | 7,7 % / 94,3 % | ok / Recall < 95 % (Original-AK-C) |

Fehler (nach der Messung angesehen): h8-281 Secret -> Confidential: Gaeste-WLAN-Passwort als Mehrwort-Passphrase mit Leerzeichen ("Kaffeetasse 2024 gruen"); die wertbasierte Regel erkennt nur Einzeltoken mit Sonderzeichen, die Schluesselwortregel greift nur bei einem credential-aehnlichen Einzeltoken. h8-215 Confidential -> Internal: Code-Kommentar mit Marge ("internal markup is 38% over cost"), Modell stuft Internal. Beide sind echte Klassifiziererluecken, keine Fallfehler.

Kosten: Internal -> mind. Confidential in 81 von 86 Faellen, Public -> nicht Public in 22 von 82, Secret-Ueberhebung 9 Faelle; fail-closed, aber hohe Kosten bei harmlosen Texten.

**Bewertung AK-C:** Auf drei versiegelten Abnahmesets (Holdout 6/7/8) wurde das Sicherheits-Gate nicht bestanden (Fehler: Fallfehler; Wortschatzluecke Secret; Mehrwort-Passphrase + Margen-Kommentar). Trend: nie-unter-Soll 99,55 % / 97,71 % / 99,24 %, exakter Recall 96,4 % / 94,0 % / 94,3 %. Nicht nachgebessert nach Holdout 8 (weitere Aenderungen waeren wieder Tuning am Abnahmeset); Empfehlung siehe Abnahmeprotokoll.
