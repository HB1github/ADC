# ADR-0023: TypeSafe Jev (gehostetes Entscheidungsmodell) – nicht im MVP

- Status: `accepted` (Hakan, 2026-11-21; angenommen wird die Empfehlung: TypeSafe-Jev fuer das MVP nicht nutzen, Review bei Self-Hosting-Angebot)
- Verantwortlicher (Entscheider): Hakan (alleiniger HITL-Entscheider)
- Datum: 2026-11-21
- Review-Datum: 2027-02-20 [ANNAHME] oder früher, sobald TypeSafe Self-Hosting/offene Gewichte ankündigt
- Quellen (alle sekundär, Primärquelle typesafe.ai/docs.typesafe.ai nicht gelesen): [ai-tldr](https://ai-tldr.dev/releases/typesafe-jev/index.md), [Langfuse](https://langfuse.com/faq/all/decision-model-typesafe-jev), [TechBloat, 22.10.2026](https://www.techbloat.com/typesafe-jev-for-ai-agents-safety-gains-without-adding-another-llm.html). nexos.ai lieferte 403 und ist nicht geprüft.
- Zahlen (Preis, Latenz, Versionen): [VERALTET-RISIKO]

## 1. Kontext

[FAKT, laut Quellen] Jev ist ein "System One"-Entscheidungsmodell von TypeSafe AI (Early Access seit 2026-09-15): Eingabe unstrukturierter State plus typisierte Fragen (`choice`, `score`, Ja/Nein-Wahrscheinlichkeit), Ausgabe typisierte Antworten mit Konfidenz; Kontext ca. 32k Tokens; wählt immer eine Antwort (daher Option wie `unclear` nötig).
[FAKT, laut Quellen] Nur gehostete API (Konsole-Key, SDKs, Gateways Vercel/OpenRouter). Offene Gewichte, Self-Hosting, Lizenz, Datenverarbeitung/-speicherung, EU-Region, Zero-Retention, Auftragsverarbeitung: in keiner geprüften Quelle angegeben.
[ANNAHME, Herstellerangabe] 70–500 ms, 0,042 USD je 1 Mio. Input-Tokens (TechBloat nennt abweichend ca. 0,001 USD je Entscheidung). Unabhängige Messungen: nicht belegt.
[FAKT, laut Quelle, nicht geprüft] Eine Studie (Deußer/Sparrenberg/Sifa 2026, 37 Datasets) zeigt 95–99 % auf einfachen Klassifikationsaufgaben, Schwächen bei Low-Resource-Sprachen, verrauschten Labels und Rubrik-Urteilen. Keine Benchmarks zu Prompt-Injection, Guardrails oder Policy-Entscheidungen. Anbieter selbst: "Not a safety guarantee."
ADC-Randbedingungen [FAKT, Master-Prompt/Policy]: Confidential und höher nur Tier 0 (lokal); Tier 1/2 im MVP inaktiv; fail-closed; Klassifizierung sieht Rohtext; Agenten dürfen Policies nicht selbst ändern.

## 2. Optionen

| | A Jev jetzt einsetzen (Cloud) | B Nicht im MVP, Muster lokal nachbauen | C Spike nur für Public/Internal-Daten |
|---|---|---|---|
| Datenschutz | Rohtext verlässt Rechner; keine Zusagen belegt | bleibt lokal | nur Public/Internal, mit Freigabe |
| Passt zu Klassifizierung (WP3) | nein (Zirkelschluss: Cloud sieht Text vor der Klassifizierung) | ja | nur nach Klassifizierung als Public |
| Aufwand | gering, aber Policy-Bruch | gering (JSON-Schema + Wahrscheinlichkeiten in `qwen3.5:9b`) | mittel, Konto/Kosten/DPA nötig |
| Risiko | hoch | niedrig | mittel (Early Access, Herstellerzahlen) |

## 3. Entscheidung (Empfehlung)

B. Jev wird im MVP und in Iteration 2 nicht eingesetzt. Das Muster "LLM schlägt vor, Entscheidungsmodell bewertet, Host-Code entscheidet" entspricht bereits der ADC-Architektur (Agent, Policy-Schicht in `adc-core`, HITL) und wird lokal mit typisierten Ausgaben (feste Optionen inkl. `unclear`, Konfidenz, expliziter Schwellenwert) weitergeführt.
Review/Trigger für C: TypeSafe bietet Self-Hosting oder offene Gewichte an, oder veröffentlicht belastbare Datenschutzangaben (Region, Retention, DPA), und es gibt unabhängige Benchmarks zu Guardrail-/Policy-Aufgaben.

## 4. Konsequenzen

- Keine neue Abhängigkeit, kein neuer Dienst, keine Kosten, kein Cloud-Egress.
- Typisierte, schwellenwertbasierte Entscheidungen bleiben als Designprinzip für `classify` und spätere PDP-Regeln.
- Eine spätere Nutzung (C) braucht: eigenes ADR-Update, Hakans Freigabe (Kosten, Cloud-Tier, Auftragsverarbeitung), nur nicht klassifizierungsrelevante Public/Internal-Daten, Tier-1-Freigabe in der Policy, Audit-Eintrag je Aufruf, Messung auf eigenen Fällen (nicht Herstellerzahlen).
- Ein positives Jev-Ergebnis wäre nie eine Autorisierung (Entscheidung bleibt im Host-Code/HITL).

## 5. [OFFEN]

- Primärquellen (typesafe.ai, docs.typesafe.ai, AGB/DPA) nicht gelesen.
- Existenz/Unabhängigkeit der zitierten Studie nicht geprüft.
- Preisangaben widersprüchlich.
