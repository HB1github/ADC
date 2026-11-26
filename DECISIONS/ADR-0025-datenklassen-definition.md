# ADR-0025: Verbindliche Datenklassen-Definition (Vorschlag)

- Status: `accepted` (beschlossen durch Hakan, 2026-11-21)
- Verantwortlicher (Entscheider): Hakan
- Datum: 2026-11-21
- Anlass: Blinde Holdouts 2-4 scheitern an der undefinierten Grenze Confidential/Restricted (siehe docs/iteration-2/KLASSIFIZIERUNG_ERGEBNIS.md). Master-Prompt nennt nur die Klassennamen.

## Leitprinzip

Klasse = Schaden bei Offenlegung + Rechtsgrundlage. Bei Zweifel zwischen zwei Klassen gilt die hoehere; Mischtexte erhalten die hoechste enthaltene Klasse. Eine Klasse bestimmt Tier (siehe Router): Public/Internal duerfen Cloud-Tier, Confidential nur nach Freigabe/Pseudonymisierung, Restricted und Secret nur T0 (lokal) [ANNAHME, an Router-Policy angleichen].

## Definition

| Klasse | Kriterium | Typische Beispiele |
|---|---|---|
| **Public** | bereits veroeffentlicht oder ausdruecklich zur Veroeffentlichung freigegeben | Pressemitteilung, Blog, Website-Text, oeffentliche Stellenanzeige |
| **Internal** | Interne Arbeitsinformation ohne Personenbezug Dritter, ohne Finanz-/Kundenzahlen; Offenlegung unangenehm, nicht schaedlich | ADR-Entwuerfe, Roadmap ohne Zahlen, Prozessdoku, Kantinenplan |
| **Confidential** | Geschaeftsgeheimnis oder Vertragsinhalt; Schaden = Wettbewerbs-/Verhandlungsnachteil; **kein** besonders schuetzenswerter Personenbezug | anonyme Preise/Kalkulation, Umsatz je Produkt, Lieferantenbewertung, Patent-/F&E-Vorab, Betriebsrats-Verhandlungsspielraum, Budget, Auditergebnisse zu Lieferanten (kundenbezogene Angebote/Vertraege: siehe Beschluss 2026-11-25) |
| **Restricted** | (a) personenbezogene Daten identifizierbarer Dritter (Kunden, Mitarbeitende) mit Kontakt-, Finanz- oder Verhaltensbezug, (b) Art.-9-/Gesundheits-/Personalakten-Daten, (c) kursrelevante oder rechtlich privilegierte Informationen, (d) Informationen, deren Offenlegung Straf-/Haftungs- oder Boersenfolgen hat | Kundenliste/-export, Kundenreklamation mit Name+Kontakt, Kontoauszug, Vermoegensuebersicht, Diagnose/Krankmeldung/Schwangerschaft, Abmahnung, Gehaltsabrechnung, Vorstandsgehaelter, Rechtsstreit/Anwaltsschreiben, M&A/Kaufpreis/Term Sheet, Datenpanne/Sicherheitsvorfall, Pentest-Befunde mit Ausnutzungspfad, Bilanz/Quartalszahlen vor Veroeffentlichung, Stellenabbau/Layoff-Plan |
| **Secret** | Credentials und Schluesselmaterial; Offenlegung = unmittelbarer Zugriff | API-Keys, Tokens, Passwoerter/Passphrasen/PINs, Private Keys, Seed-Phrasen, Recovery-/Backup-Codes, Pre-shared Keys, Verbindungsstrings mit Passwort |

## Abgrenzungsregeln (Entscheidungsbaum)

1. Enthaelt der Text Zugangsdaten/Schluesselmaterial? -> **Secret** (auch Teilmenge im Text; Platzhalter/Doku wie `YOUR_TOKEN_HERE` und Negationen "nie im Wiki ablegen" = Klasse des Restinhalts).
2. Identifizierbare Person (Name, Adresse, Mail, Telefon, Kunden-/Personalnummer, IBAN) **plus** Finanz-, Gesundheits-, Personal- oder Beschwerdebezug? -> **Restricted**. Reiner Firmenname/Kontaktdaten B2B ohne weiteren Bezug -> Confidential.
3. Art.-9, Personalmassnahme, Rechtsstreit, M&A, Boersenrelevanz, Sicherheitsvorfall mit konkreten Details? -> **Restricted**.
4. Preise, Konditionen, Vertragsentwuerfe, interne Zahlen, Schutzrechte/F&E vor Anmeldung, Verhandlungspositionen? -> **Confidential**.
5. Sonst internes Arbeitsmaterial -> **Internal**; nur bei ausdruecklicher Veroeffentlichung -> **Public**.
6. Zahlen vor Veroeffentlichung (Quartalsergebnis, Kurs): **Restricted**, sofern boersennotiert/kursrelevant, sonst Confidential.

## Folgen fuer Umsetzung

- `classify.rs`: Restricted-Regel "Personenbezug + Finanz/Beschwerde" und Confidential-Regel "Patent/F&E-Vorab" ergaenzen; Prompt auf diese Tabelle stuetzen.
- Holdout 5 wird mit dieser Tabelle als Briefing erstellt und Altlabels (Holdout 1-4, v2) gegen sie geprueft; Abweichungen dokumentieren, nicht stillschweigend umlabeln.
- Offene Punkte fuer Hakan: Tier-Zuordnung je Klasse, ob Kundendaten (B2C) pauschal Restricted sind (hier ja), Behandlung von B2B-Kontaktdaten.

## Beschluss (Hakan, 2026-11-21)

- Definition und Entscheidungsbaum wie oben angenommen.
- B2C-Kundenpersonenbezug (Name + Kontakt/Finanz/Beschwerde) pauschal **Restricted**; B2B-Kontaktdaten ohne weiteren Personenbezug **Confidential**.
- Tier je Klasse: Public/Internal duerfen Cloud-Tier, Confidential nur T0 ausser ausdrueckliche Freigabe, Restricted/Secret nur T0 [ANNAHME, in Router-Policy zu pruefen].
- Klassennamen bleiben; Tabelle und Beispiele sind verbindlich in Prompt, Doku und Holdout-Briefings.
- Kennzahlen (Option B, siehe KLASSIFIZIERUNG_VORSCHLAEGE.md): Sicherheits-Gate und Qualitaets-Gate getrennt, Abnahme auf sealed Holdout.
- Klarstellung (aus Relabeling): "Kundenliste/CRM-Export" ist Restricted nur bei natuerlichen Personen (Name + Kontakt/Finanz); reine Firmenlisten sind Confidential (Regel 2). Quartalszahlen/Jahresabschluss ohne Angabe der Boersennotierung: Restricted bei Zweifel (hoehere Klasse).

## Beschluss (Hakan, 2026-11-25) – Grenzen A und B

Anlass: zwei unabhaengige Label auf Holdout 14 (488/600 uebereinstimmend, 112 strittig). Die
Streitfaelle lagen an genau zwei Stellen, die diese ADR nicht scharf beantwortete.

**A) Eigenes bereits veroeffentlichtes Material ist Public.** Pressemitteilung, Blogbeitrag,
Status-Seite, Changelog, veroeffentlichte Preisliste, Vergabebekanntmachung, Case Study,
Jahresabschluss im Bundesanzeiger, Karriereseite mit Gehaltsspanne: **Public**, solange keine
Geheimhaltung, kein Personenbezug und keine Vorab-Sperrfrist gilt. Der Veroeffentlichungsbeleg muss
im Text stehen (Regel `published_price`/`public_marker`).

**B) Kundenbezogenes Angebot oder Vertrag ist Restricted**, auch ohne Betrag: Angebot an <Firma>,
Rahmenvertrag mit <Firma>, Lizenz-/Wartungsvertrag mit <Firma>, Commercial proposal for <Firma>,
Contract draft/summary with <Firma>. Grund: dort stehen Konditionen *je Kunde*, nicht nur anonyme
Zahlen. Anonyme Kalkulation, Angebotsvergleich, Umsatz je Produkt und Lieferantenbewertung bleiben
**Confidential**.

Umsetzung: `DEAL_DOC_KW` -> `rule_deal_with_customer`; zusaetzlich `zielpreis`/`mindestpreis`/
`kalkulation` als Confidential-Marker. Praezisionsprobe vor der Messung: 479 Regeländerungen ueber
H14-H22, **alle** auf Confidential-Faellen, keine Public/Internal-Faelle beruehrt, keine
Herabstufung. Generator-Vorlagen entsprechend umgehängt, englische Vorlagen setzen jetzt englische
Abteilungsnamen. Gemessen auf Holdout 23 (neuer Seal).
