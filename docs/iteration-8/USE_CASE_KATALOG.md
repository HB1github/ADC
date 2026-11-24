# Use-Case-Katalog: echte Prozesse für ADC

Stand 2026-11-24. Grundlage: `RECHERCHE_ABGLEICH.md` (Abgleich mit dem Recherche-Ordner) und der
tatsächliche Stand von ADC. Ziel ist **ein** gemessener Pilot, nicht drei halbe.

Ein Fall kommt nur in Frage, wenn sechs Kriterien erfüllt sind:

1. tritt häufig auf und kostet messbar Zeit,
2. Eingaben, Regeln und gewünschtes Ergebnis sind beschreibbar,
3. Fehler sind erkennbar und durch einen Menschen abfangbar,
4. Daten und Systemzugriffe sind vorhanden,
5. Nutzen ist in einer Zahl messbar,
6. es gibt einen Owner, der Ausnahmen verantwortet.

## Übersicht

| # | Pilot | Nutzenversprechen | ADC-Reife | Aufwand bis Pilot |
|---|---|---|---|---|
| A | Interne Wissens- und Prozessassistenz | Suchen und Nachlesen entfällt, Antwort mit Quelle | **hoch** – fast alles vorhanden | 2–4 Wochen |
| B | Service-/IT-Triage | Tickets landen schneller beim richtigen Team | mittel – Klassifizierung ja, Ticketsystem nein | 4–6 Wochen |
| C | Eingangsrechnungen (Assisted) | Prüfaufwand je Rechnung sinkt, Ausnahmen begründet | niedrig – keine OCR-, ERP-, DMS-Anbindung | 8–12 Wochen |
| D | Vertrags-/Policy-Assistent | Fristen und Abweichungen werden gefunden statt gesucht | mittel – Wissenstest plus Regelwerk | 4–6 Wochen |

Empfehlung: **A zuerst**, weil es als einziger Fall ohne Fremdsystem messbar ist und die
Wissensschicht (P5 im Abgleich) ohnehin verbessert.

**Entschieden (Hakan, 2026-11-24): Pilot C – Eingangsrechnungen (Assisted).**
Begründung: C ist der Fall, für den die Harness-Teile bereits geprüft sind (HITL, Passkey,
Audit, Klassengrenze), und die Experience-Schicht (`ADR-0033`) hat dafür mit dem Prototyp
`docs/iteration-8/prototyp/arbeitsflaeche.html` schon eine Form. Die fehlende OCR-/ERP-Anbindung
ist der erste Arbeitsblock, nicht ein Ausschlussgrund: der Pilot startet mit Datei-Drop und
vorhandenen Belegen (PDF + Bestellung + Wareneingang) als Eingang.
Konsequenz: A bleibt zweiter Fall und wird nicht parallel gebaut.

---

## A – Interne Wissens- und Prozessassistenz

**Problem.** Richtlinien, Prozessdokus, Entscheidungen und Altlasten liegen verteilt. Menschen suchen
Minuten bis Stunden, finden veraltete Fassungen oder fragen Kollegen.

**Eingaben.** Frage in freier Sprache; Wissensbasis (Second Brain, freigegebene Projektordner).

**Ablauf.**
1. Frage wird klassifiziert (`ADR-0025`), Secret blockiert.
2. Vektorsuche mit **Klassengrenze der Rolle vor** der Zusammenstellung (`brain.rs`).
3. Antwort mit Quelle, Datum, Klasse; ohne ausreichende Quelle **keine** Antwort, sondern Rückfrage.
4. Fehlt eine Quelle, wird das als Lücke protokolliert – das ist der Verbesserungsmotor.

**Mensch entscheidet.** Bei personenbezogenen, vertraglichen oder sicherheitsrelevanten Fragen gibt
der Agent nur Fundstellen aus, keine Bewertung.

**Ausnahmen.** Keine Quelle über Schwellwert → Rückfrage. Widersprüchliche Quellen → beide nennen.
Vertrauliche Quelle, Rolle ohne Freigabe → Ablehnung mit Grund (heute schon so).

**KPI.** Zeit bis zur belastbaren Antwort (Stichprobe vorher/nachher), Anteil Antworten mit Quelle,
Anteil „keine Antwort" (soll hoch sein, wenn die Quelle fehlt), Akzeptanzrate.

**Datenklassen.** Internal/Confidential je Note; Rollenfreigabe steuert die Sicht.

**EU AI Act.** Kein Hochrisiko-Fall (Anhang III nennt Beschäftigung, Bildung, Kredit, Strafverfolgung,
kritische Infrastruktur). Sobald HR- oder Bewerberdaten im Spiel sind, kippt die Einstufung –
deshalb A ausdrücklich **ohne** Personalakten.

**Was ADC heute kann.** Klassifizierung, Rollen-/Klassengrenze, Audit, HITL, lokale Modelle,
Wissensindex, Worker mit Projektordnern.

**Was fehlt.** Hybridsuche/Reranking (P5), Schwellwert „keine Antwort" als erzwungene Regel,
Quellenanzeige im Ergebnis standardisiert, Messung der Antwortqualität (P2).

**Risiko.** Zu große Wissensbasis ohne Pflege → falsche Antworten mit Quelle. Gegenmittel: nur
freigegebene Ordner, Datum je Note, Lückenbericht.

---

## B – Service-/IT-Triage

**Problem.** Tickets kommen über Mail, Portal und Chat, werden von Hand sortiert, rutschen durch und
landen beim falschen Team.

**Eingaben.** Tickettext, ggf. Anhänge, Kundenstamm (nur lesend), Historie.

**Ablauf.**
1. Klassifizierung: Kategorie, Priorität, betroffenes System.
2. Ähnliche frühere Fälle aus der Wissensbasis.
3. Vorschlag: Lösungsschritte, Zielteam, Kontextpaket für die Übergabe.
4. Unsicherheit über Schwelle → Mensch.

**Mensch entscheidet.** Jede Antwort an Kunden und jede Prioritätsänderung.

**Ausnahmen.** Unbekannte Kategorie, widersprüchliche Signale, Kunde mit Sondervertrag → Mensch.
**Kein** automatisches Schließen von Tickets.

**KPI.** Anteil korrekt zugeordneter Tickets, Erstlösungsquote, Durchlaufzeit bis zur Zuweisung,
Eskalationsquote, Anteil KI-Vorschläge ohne wesentliche Änderung.

**Datenklassen.** Ticketinhalt meist Confidential, Kundenbezug Restricted → lokale Verarbeitung,
kein Cloud-Tier.

**EU AI Act.** Kein Hochrisiko, solange keine Beschäftigten- oder Kreditentscheidung anfällt.

**Was ADC heute kann.** Klassifizierung, HITL, Rollen, Audit, Antwortentwürfe.

**Was fehlt.** Anbindung an ein Ticketsystem (MCP/API, P4), Ticket-Queue und Statusmodell,
Feld-Extraktion in strukturiertes JSON, Messung der Zuordnungsqualität.

**Risiko.** Falsche Priorisierung bei sicherheitsrelevanten Vorfällen. Gegenmittel: Security-Fälle
immer an Menschen, nie automatisch herabstufen.

---

## C – Eingangsrechnungen (Assisted Workflow)

**Problem.** Rechnungen werden gegen Bestellung und Wareneingang geprüft; Abweichungen kosten Zeit
und werden schlecht dokumentiert.

**Eingaben.** Rechnungs-PDF, Bestellung, Wareneingang, Lieferantenstamm.

**Ablauf.**
1. Extraktion (Lieferant, Betrag, Positionen, Zahlungsziel).
2. Abgleich gegen Bestellung und Wareneingang.
3. Bei Übereinstimmung: Freigabeentwurf mit Abgleichprotokoll.
4. Bei Abweichung: begründeter Ausnahmefall an Finance.
5. Mensch genehmigt; revisionssicheres Zurückschreiben.

**Mensch entscheidet.** Jede Freigabe und jede Zahlung. Kein automatischer Zahlungsauslöser.

**KPI.** Minuten je Rechnung, Anteil ohne Rückfrage freigegeben, Fehlerquote, Durchlaufzeit.

**Datenklassen.** Confidential bis Restricted (Lieferanten-/Personendaten) → nur lokal.

**EU AI Act.** Kein Hochrisiko, aber **GoBD** und Revisionssicherheit sind Pflicht; die Audit-Kette
hilft, ersetzt aber keine Verfahrensdokumentation.

**Was ADC heute kann.** Klassifizierung, Audit, HITL, lokale Verarbeitung, PDF-Text (kein OCR).

**Was fehlt.** OCR/Document-AI, ERP-/DMS-Anbindung (MCP), Feldmodell, Zwei-/Drei-Wege-Abgleich,
GoBD-Verfahrensdoku, Testdaten aus einem echten Prozess.

**Risiko.** Falsche Extraktion fällt erst bei der Zahlung auf. Gegenmittel: zwei unabhängige
Durchläufe, Dissens → Mensch (Muster aus der Recherche), Betragsgrenze für Automatik = 0.

**Ehrlich:** Ohne Zugang zu einem echten Rechnungsprozess ist C nicht sinnvoll baubar. Es ist der
wertvollste Fall und der am weitesten entfernte.

---

## D – Vertrags-/Policy-Assistent

**Problem.** Fristen, Kündigungsoptionen und Abweichungen von der eigenen Policy werden gesucht statt
geprüft.

**Eingaben.** Vertragstext, interne Policy, ggf. Verhandlungshistorie.

**Ablauf.**
1. Vertrag klassifizieren (Confidential typisch).
2. Fristen, Laufzeit, Pflichten, Haftung extrahieren.
3. Abweichungen gegen Policy benennen, mit Fundstelle.
4. Mensch prüft; keine Rechtsberatung, keine Empfehlung „unterschreiben".

**KPI.** Zeit bis zur vollständigen Prüfliste, Anteil gefundener Fristen, Anteil falscher Treffer.

**EU AI Act.** Kein Hochrisiko, aber rechtliche Wirkung → Mensch entscheidet immer.

**Was fehlt.** Regelwerk je Vertragsart, Extraktionsschema, Testset aus echten Verträgen.

---

## Bewusst nicht im Katalog

- **Bewerbervorauswahl** – Hochrisiko nach Anhang III, ohne zweite Person und Rechtsprüfung nicht
  vertretbar.
- **Bonität/Kreditentscheidung** – Hochrisiko, zusätzlich Finanzaufsicht.
- **Medizinische oder diagnostische Auswertung** – Hochrisiko/Regulierung, nicht unsere Rolle.
- **Vollautonome Kundenkommunikation** – widerspricht dem HITL-Grundsatz; Entwurf ja, Versand nein.

## Was ein Pilot mindestens liefern muss

1. **Vorher-Messung**: 20–50 echte Fälle von Hand, Zeit und Fehler notiert.
2. **Golden Set**: dieselben Fälle mit Soll-Ergebnis, versioniert und versiegelt.
3. **Nachher-Messung**: gleiche Fälle durch ADC, plus 20 neue.
4. **Ehrlicher Bericht**: was besser wurde, was nicht, was der Mensch weiterhin tun muss.
5. **Rückfallweg**: Prozess läuft ohne ADC weiter, jederzeit.

Ohne Punkt 1 ist jeder Vorher-/Nachher-Vergleich wertlos – das ist die Lehre aus den Holdout-Runden.
