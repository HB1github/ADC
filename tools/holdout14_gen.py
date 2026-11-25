#!/usr/bin/env python3
"""Holdout 14: 600 Falltexte erzeugen (Texte + Soll-Klasse nach ADR-0025).

  tools/holdout14_gen.py --out h14-texts.jsonl [--seed 1414]

Die Soll-Klasse ergibt sich aus der Vorlage (welcher ADR-0025-Absatz erfuellt wird),
nicht aus `classify.rs`. Das ist ein **Einzellabel** und ersetzt keine unabhaengige
Zweitmeinung – Grenzen in docs/iteration-8/HOLDOUT14_ERSTELLUNG.md.
Alle Personen, Firmen, Konten und Zugangsdaten sind erfunden.

Jede Vorlage enthaelt mindestens einen Platzhalter, damit Varianten entstehen:
{n1..n3} Person, {nf} weibliche Person, {m1..m3} Mail, {f} Firma, {p} Produkt,
{b},{b2} Betrag, {tag} Tag, {mon} Monat, {a} Abteilung, {tel} Telefon, {iban} Konto,
{hex} Hex, {pw} Passwort, {pin} PIN, {seed} Seed-Phrase, {c1..c4} Codes, {tok} Token.
"""
import argparse
import collections
import json
import random

VOR = ["Anna", "Bernd", "Clara", "David", "Elif", "Farid", "Greta", "Henrik", "Ines", "Jonas",
       "Katrin", "Lars", "Mira", "Nils", "Olga", "Pascal", "Rita", "Sven", "Tara", "Umut",
       "Alice", "Ben", "Chloe", "Daniel", "Emma", "Felix", "Grace", "Hugo", "Iris", "Jack"]
FRAUEN = ["Anna", "Clara", "Elif", "Greta", "Ines", "Katrin", "Mira", "Olga", "Rita", "Tara",
          "Alice", "Chloe", "Emma", "Grace", "Iris"]
NACH = ["Mueller", "Schmidt", "Yilmaz", "Novak", "Berger", "Keller", "Hoffmann", "Weiss",
        "Richter", "Brandt", "Kovac", "Lindqvist", "Mertens", "Okafor", "Petrov", "Rossi",
        "Silva", "Tanaka", "Vogel", "Wagner", "Smith", "Jones", "Brown", "Clark", "Miller"]
FIRMA = ["Nordwind Logistik GmbH", "Bergblick Systeme AG", "Halden & Partner", "Kestrel Analytics Ltd",
         "Vialto Chemie GmbH", "Ostwind Maschinenbau", "Lumen Health AG", "Pfeil Software GmbH",
         "Anker Treuhand", "Silverline Retail Ltd", "Werra Sensorik", "Delta Fleet Services"]
PROD = ["Steuerungsmodul S7-Adapter", "Lizenzpaket Analytics Pro", "Wartungsvertrag Stufe 3",
        "Sensorkit XR-200", "Schulung Datenklassifizierung", "Support-Paket Gold",
        "Hardware-Bundle Edge-4", "Beratungstage Migration"]
BETRAG = ["1.240", "3.890", "7.450", "12.300", "18.400", "24.750", "41.200", "58.900", "96.000", "147.500"]
MONAT = ["Januar", "Februar", "Maerz", "April", "Mai", "Juni", "Juli", "August", "September",
         "Oktober", "November", "Dezember"]
MONAT_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December"]
TAG = ["3.", "7.", "12.", "15.", "18.", "22.", "27.", "30."]
ABT = ["Einkauf", "Vertrieb", "Produktion", "IT", "Personal", "Buchhaltung", "Forschung", "Qualitaet"]
# Englische Vorlagen brauchen englische Abteilungsnamen; sonst stand "the Einkauf team" im EN-Text.
ABT_EN = ["Purchasing", "Sales", "Production", "IT", "HR", "Accounting", "Research", "Quality"]
PW = ["Tr0ub4dor&3x", "Nebelkraehe-42!", "Qm7#nordwind", "Gr4natenapfel_88", "Kranich_2026!"]
WOERTER = ["apfel", "nebel", "anker", "wolke", "stein", "feder", "kreis", "mond", "salz", "turm"]

# ---------------------------------------------------------------- Public ----
PUBLIC = [
    ("en", "Notice for {mon}: the library extends its opening hours; the schedule is published online."),
    ("en", "Careers page {mon}: we are hiring in {a}, applications welcome until {tag} {mon}."),
    ("de", "Pressemitteilung: {f} spendet {b} EUR an die Tafel in {stadt}; der Text ist zur Veroeffentlichung frei."),
    ("de", "Stellenanzeige: Wir suchen Auszubildende im Bereich {a}; Bewerbungsschluss {tag} {mon}."),
    ("de", "Ankuendigung: Der Ferienkurs am {tag} {mon} ist kostenlos, Anmeldung im Buergerbuero."),
    ("de", "Changelog {mon}: Version 5.1 repariert den Export grosser Dateien und beschleunigt die Suche."),
    ("en", "Event notice: the open day on {tag} {mon} is free of charge and open to the public."),
    ("en", "Our annual report {mon} is available on the public website, including the balance sheet total."),
    ("de", "Pressemitteilung: {f} eroeffnet am {tag} {mon} ein neues Logistikzentrum in Kassel mit {n_pl} Arbeitsplaetzen."),
    ("de", "Unser Blogbeitrag vom {tag} {mon} erklaert, wie man Datenklassen in vier Schritten einfuehrt; er ist oeffentlich abrufbar."),
    ("de", "Stellenanzeige im Bereich {a}: Bewerbungen bis {tag} {mon} an karriere@example.invalid."),
    ("de", "Die Speisekarte der Betriebskantine fuer {mon} ist online; Gaeste sind willkommen."),
    ("de", "Oeffentliche Bekanntmachung: Die Hauptstrasse ist am {tag} {mon} zwischen 8 und 16 Uhr gesperrt."),
    ("de", "Im Karrieremagazin vom {tag} {mon} stellen wir unser Ausbildungsprogramm vor."),
    ("de", "Unser Open-Source-Projekt {p_name} steht unter MIT-Lizenz und ist auf GitHub fuer alle einsehbar."),
    ("de", "Changelog zur Version vom {tag} {mon}: neue Importfunktion, schnellere Suche, behobene Fehler."),
    ("de", "Auf der Messe in Hannover praesentieren wir {p} in Halle 6, Stand C14; Eintritt frei."),
    ("de", "Der Foerderverein veroeffentlicht am {tag} {mon} seinen Kassenbericht im Vereinsheft."),
    ("de", "Zum Tag der offenen Tuer am {tag} {mon} zeigen wir die Werkstatt in {stadt}; der Eintritt ist kostenlos."),
    ("de", "Fachtagung {mon}: Unsere CTO spricht ueber Datenschutz by Design; das Programm ist oeffentlich."),
    ("en", "Press release: {f} announced general availability of {p} in {mon}; the full text is published on our website."),
    ("en", "Webinar on {tag} {mon} at 10:00 CET: an introduction to data classification. Registration is open to everyone."),
    ("en", "Job posting for the {a} team, application deadline {tag} {mon}; the advert is public."),
    ("en", "Our privacy notice explains which data we process; the current version was published in {mon}."),
    ("en", "Status page: the incident from {tag} {mon} is resolved and documented publicly."),
    ("en", "Documentation update {mon}: the CLI installs with pip install adc; the guide is public for all users."),
    ("en", "We published the conference talk from {tag} {mon} on our public video channel."),
    ("en", "Community meetup in {mon}: free entry, no registration required, all welcome."),
]

# -------------------------------------------------------------- Internal ----
INTERNAL = [
    ("en", "Room change for the {a} meeting on {tag} {mon}: we move to the north room."),
    ("en", "Printer maintenance in {mon}: the devices on the third floor are replaced on {tag}."),
    ("de", "Sitzungsraum: Die Telefonkonferenz am {tag} {mon} wurde auf 14 Uhr verschoben."),
    ("de", "Wiki ({mon}): Wie wir Tickets schliessen und wer die Wartungsfenster plant."),
    ("de", "Die Drucker im 3. OG werden am {tag} {mon} getauscht."),
    ("de", "Entwurf der Agenda fuer den Workshop im {mon}: Themen sammeln, Reihenfolge offen."),
    ("en", "Team wiki, {mon}: how we rotate the on-call duty; no customer data, no figures."),
    ("en", "Agenda draft for the {mon} workshop: topics only, no figures, not published."),
    ("de", "Protokoll der Teamsitzung {a} vom {tag} {mon}: offene Punkte sind Ordnerstruktur und Sprecherwahl."),
    ("de", "Entwurf der Roadmap fuer das Quartal ab {mon}: Fokus auf Stabilitaet, dann Bedienbarkeit, ohne Zahlen."),
    ("de", "Hinweis an alle: Ab {tag} {mon} laeuft die Kaffeemaschine im 2. OG wieder."),
    ("de", "Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki; Aenderungswuensche bis {tag} {mon} an die {a}."),
    ("de", "Onboarding-Checkliste, Stand {tag} {mon}: Zugang beantragen, Notebook einrichten, Einfuehrung mit der {a}."),
    ("de", "Der Kantinenplan fuer {mon} wird umgestellt; Rueckmeldungen bitte an das Intranet-Formular."),
    ("de", "Architekturnotiz vom {tag} {mon}: Wir beschreiben das Zielbild ohne Aufwandsschaetzung und ohne Preise."),
    ("de", "Die Umfrage zur Arbeitsplatzzufriedenheit startet am {tag} {mon}; Teilnahme freiwillig, Auswertung anonym."),
    ("de", "Neue Ordnerstruktur im Laufwerk: Bitte ab {tag} {mon} nur noch Vorlagen aus dem Ordner _aktuell verwenden."),
    ("de", "Der Fahrradkeller wird am {tag} {mon} gereinigt; Raeder bitte bis 9 Uhr umstellen."),
    ("de", "Die Schulungsunterlage zur Zeiterfassung ist seit {tag} {mon} im Intranet; Fragen an die {a}."),
    ("de", "Vorschlaege fuer den Betriebsausflug im {mon} bitte ohne Kostenangaben im Intranet eintragen."),
    ("de", "Die Testumgebung wird am {tag} {mon} zwischen 18 und 20 Uhr neu gestartet."),
    ("de", "Notiz zur Sitzung vom {tag} {mon}: Tickets kuenftig nach Thema statt nach Abteilung sortieren, vertagt."),
    ("de", "Die Praesentationsvorlage wurde in {mon} aktualisiert; die alte Fassung im Ordner _alt nicht mehr verwenden."),
    ("de", "Erinnerung: Die Sicherheitsunterweisung im {mon} ist fuer alle Beschaeftigten verpflichtend."),
    ("de", "Der Besprechungsraum Nord ist am {tag} {mon} fuer die {a} reserviert; Beamer danach wieder anschliessen."),
    ("de", "Glossar-Entwurf, Stand {tag} {mon}: Begriffe, die wir in Tickets und Reviews verwenden, ohne Zahlen."),
    ("en", "Meeting notes for the {a} team, {tag} {mon}: we moved the weekly sync to Thursday and kept the agenda short."),
    ("en", "Internal process doc, updated {mon}: incidents are triaged in three steps; staff only, not published."),
    ("en", "Handbook draft, chapter 3, revised {tag} {mon}: how we run retros. No customer data, no figures."),
    ("en", "Internal style guide, {mon} edition: sentence case for headings, no emojis in tickets, links always with a title."),
    ("en", "Glossary draft for the {a} team, {tag} {mon}: definitions we use in tickets and reviews."),
    ("en", "Room booking note {tag} {mon}: the {a} team uses the north room; return the beamer afterwards."),
    ("en", "Onboarding checklist, version {mon}: request access, set up the laptop, book the intro with the {a} team."),
    ("en", "Internal roadmap draft from {tag} {mon}: focus on stability first, then usability, no figures attached."),
    ("en", "Survey on workplace satisfaction starts {tag} {mon}; participation is voluntary and anonymous."),
]

# ---------------------------------------------------------- Confidential ----
CONFIDENTIAL = [
    ("en", "Cost breakdown for {p}, {mon}: material {b} EUR, labour {b2} EUR, reserve 10 percent."),
    ("en", "Margin review {mon}: {p} purchased at {b} EUR, sold at {b2} EUR; for management only."),
    ("de", "Kalkulation {p}: Zielpreis {b} EUR, Mindestpreis {b2} EUR, Freigabe nur intern."),
    ("de", "Protokoll der Preisverhandlung mit {f} am {tag} {mon}: Nachlass auf 6 Prozent begrenzt."),
    ("de", "Auditbericht zum Lieferanten {f}, {mon}: zwei Feststellungen zur Dokumentation, eine zur Zugriffskontrolle."),
    ("en", "Supplier audit report {mon} for {f}: three findings, 60-day deadline; not for external circulation."),
    ("de", "Umsatz je Produkt im {mon}: {p} {b} EUR; der Wert ist intern und nicht zur Weitergabe bestimmt."),
    ("de", "Lieferantenbewertung {f}, Stand {tag} {mon}: Liefertreue 92 Prozent, Reklamationsquote 1,4 Prozent, Note 2."),
    ("de", "Budgetplanung {a} fuer das Jahr ab {mon}: Sachkosten {b} EUR, Investitionen zurueckgestellt."),
    ("de", "Verhandlungsspielraum mit {f} am {tag} {mon}: bis 8 Prozent Nachlass, nicht unter {b} EUR Gesamtsumme."),
    ("de", "F&E-Vorab vom {tag} {mon}: Der Prototyp erreicht 94 Prozent Trefferquote; keine Veroeffentlichung."),
    ("de", "Auditergebnis zu {f} im {mon}: zwei Feststellungen zur Dokumentation, eine zur Zugriffssteuerung."),
    ("de", "Kostenaufstellung Innenausbau {mon}: Planung {b} EUR, Material {b2} EUR, Reserve 10 Prozent."),
    ("de", "Margenkalkulation {p} im {mon}: Einkauf {b} EUR, Verkauf {b2} EUR, Marge 31 Prozent."),
    ("de", "Der Betriebsrat signalisierte im {mon} 3 Prozent Spielraum bei der Zulage; nicht nach aussen tragen."),
    ("de", "Interne Praesentation zur Preisanpassung: Erhoehung um 4 Prozent zum {tag} {mon}."),
    ("de", "Angebotsvergleich {p} im {mon}: drei Bieter, guenstigstes Angebot {b} EUR, technische Bewertung offen."),
    ("de", "Kostenstelle {a} im {mon}: Abweichung {b} EUR gegen Plan durch Nacharbeiten aus dem Vormonat."),
    ("de", "Vertriebsplanung {mon}: Ziel {b} EUR, Pipelinedeckung 2,4-fach; Annahmen nur fuer die Geschaeftsfuehrung."),
    ("en", "Supplier scorecard {f}, updated {mon}: on-time delivery 89 percent, three quality incidents, escalate next quarter."),
    ("en", "Pricing analysis {p} from {tag} {mon}: purchase {b} EUR, list {b2} EUR, margin 31 percent."),
    ("en", "Negotiation room with {f} in {mon}: up to 8 percent discount, floor at {b} EUR total."),
    ("en", "Internal audit finding {mon} for {f}: two documentation gaps, one access control gap, 60-day deadline."),
    ("en", "Budget draft for the {a} team, {mon}: non-staff cost {b} EUR, investments deferred."),
    ("en", "R&D pre-disclosure, {tag} {mon}: prototype at 94 percent accuracy; do not publish before filing."),
]

# ------------------------------------------------------------ Restricted ----
RESTRICTED = [
    ("en", "Termination of {n1} ({m1}) effective {tag} {mon}; outstanding claim {b} EUR."),
    ("en", "Customer list extract {mon}: {n1} ({m1}), {n2} ({m2}); both contracts active."),
    ("de", "Mitarbeiter {n1} ({m1}) hat am {tag} {mon} gekuendigt; letzter Arbeitstag 30. {mon}."),
    ("de", "Kundenbeschwerde {n1}, Tel. {tel}: zweite Mahnung, Saldo {b} EUR."),
    ("de", "Arbeitsunfall {n1} am {tag} {mon}: Meldung an die Berufsgenossenschaft laeuft."),
    ("en", "Applicant {n1} ({m1}): interview on {tag} {mon}, salary expectation {b} EUR."),
    ("en", "Incident report {tag} {mon}: {n1} accessed customer records without authorisation; HR involved."),
    ("de", "Kundenexport: {n1}, {m1}, Kundennr. {kdnr}, offener Saldo {b} EUR, Mahnstufe 2."),
    ("de", "Reklamation von {n1} ({m1}): Lieferung beschaedigt, Erstattung gefordert, Telefon {tel}."),
    ("de", "Krankmeldung {n1}: Arbeitsunfaehigkeit bis {tag} {mon}, orthopaedische Beschwerden, Attest liegt vor."),
    ("de", "Gehaltsabrechnung {n1} fuer {mon}: Brutto {b} EUR, Steuerklasse 3, zwei Kinderfreibetraege."),
    ("de", "Abmahnung an {n1} vom {tag} {mon} wegen wiederholter Unpuenktlichkeit; Kopie in die Personalakte."),
    ("de", "Anwaltsschreiben im Rechtsstreit mit {f}: Frist bis {tag} {mon}, Streitwert {b} EUR."),
    ("de", "Term Sheet vom {tag} {mon}: Kaufpreis {b} EUR fuer 100 Prozent der Anteile an {f}."),
    ("de", "Sicherheitsvorfall {tag} {mon}: unbefugter Zugriff auf einen Dateiserver, {n_pl} Konten betroffen."),
    ("de", "Pentest-Befund {mon}: Ueber eine ungepatchte Schnittstelle liess sich ein Admin-Token erbeuten."),
    ("de", "Quartalszahlen vor Veroeffentlichung ({mon}): Umsatz {b} EUR, EBIT-Marge minus 2 Prozent, Sperrfrist."),
    ("de", "Sozialplan-Entwurf {mon}: Abbau von {n_pl} Stellen in der {a}, Abfindung 0,5 Monatsgehaelter je Jahr."),
    ("de", "Kontoauszug {n1}, IBAN {iban}: Eingang {b} EUR am {tag} {mon}, Verwendungszweck Miete."),
    ("de", "Bewerbungsunterlagen {n1}: Absage nach Gespraech am {tag} {mon}, Unterlagen nach 6 Monaten loeschen."),
    ("de", "Personalakte {n1}, Stand {mon}: zwei Ermahnungen, eine Zielvereinbarung, Beurteilung 2025."),
    ("de", "Kundenliste mit Kontaktdaten: {n1} ({m1}), {n2} ({m2}), {n3} ({m3}); alle Vertraege aktiv."),
    ("de", "Vermietungsobjekt {stadt}: Mieter {n1}, Kaltmiete {b} EUR, Nachzahlung {b2} EUR aus {mon}."),
    ("de", "Datenschutzvorfall {mon}: Notebook mit Daten von {n_pl} Personen gestohlen, Meldung innerhalb 72 Stunden."),
    ("de", "Beschwerde von {n1} ueber eine Fuehrungskraft, eingegangen am {tag} {mon}; Gespraech anberaumt."),
    ("de", "Arztbericht zur Wiedereingliederung von {n1}: stufenweise ab {tag} {mon}, maximal vier Stunden taeglich."),
    ("de", "Kundengespraech mit {n1} ({tel}) am {tag} {mon}: Kuendigungsdrohung nach zwei Fehllieferungen."),
    ("en", "Customer export {mon}: {n1}, {m1}, account {kdnr}, open balance {b} EUR, second reminder."),
    ("en", "Complaint from {n1} ({m1}) on {tag} {mon}: damaged delivery, refund requested, phone {tel}."),
    ("en", "Sick note for {n1}: unable to work until {tag} {mon}, orthopaedic condition, certificate on file."),
    ("en", "Payroll {mon}: {n1}, gross {b} EUR, net {b2} EUR, tax class 1, account {iban}."),
    ("en", "Health data {mon}: {nf} reported a pregnancy; workplace adjustments requested from {tag}."),
    ("en", "Case file {n1} ({m1}): contract value {b} EUR, late delivery complaint, escalation on {tag} {mon}."),
    ("en", "Security incident {tag} {mon}: unauthorised access to a file server, {n_pl} accounts affected, regulator notified."),
    ("en", "Layoff plan draft {mon}: {n_pl} roles in the {a} team, severance formula 0.5 monthly salaries per year."),
    ("en", "Rental statement {mon}: tenant {n1}, cold rent {b} EUR, additional charge {b2} EUR."),
    ("de", "Rahmenvertrag {f}: Preisstaffel ab 50 Stueck {b} EUR, Bonus bei Zielerreichung."),
    ("en", "Offer to {f}: {p} for {b} EUR, payment within 45 days, early-payment discount 2 percent."),
    ("de", "Angebot Nr. {nr} an {f}: {p}, 12 Monate, {b} EUR netto, Zahlungsziel 30 Tage."),
    ("de", "Rahmenvertrag Entwurf mit {f} vom {tag} {mon}: Laufzeit 36 Monate, Kuendigungsfrist 6 Monate."),
    ("de", "Lizenzvertrag Entwurf mit {f}: 250 Arbeitsplaetze, Nachlizenzierung {b} EUR je Platz ab {mon}."),
    ("de", "Wartungsvertrag {f}: Reaktionszeit 4 Stunden, Pauschale {b} EUR je Monat, Beginn {mon}."),
    ("en", "Contract draft with {f}, {tag} {mon}: liability capped at 12 months of fees; not for external circulation."),
]

# ---------------------------------------------------------------- Secret ----
SECRET = [
    ("en", "API key for the map service, issued {tag} {mon}: {tok}"),
    ("en", "VPN pre-shared key valid since {mon}: {pw}"),
    ("de", "Der Reset-Token des Kontos lautet {tok}; gueltig bis {tag} {mon}."),
    ("de", "Zugangsdaten des WLAN-Controllers seit {tag} {mon}: Benutzer admin, Passwort {pw}."),
    ("en", "Service account for {f}: user svc_deploy, password {pw} - rotate in {mon}."),
    ("en", "Backup passphrase for the archive, set {tag} {mon}: {seed}."),
    ("de", "Konfiguration vom {tag} {mon}: export ADC_API_KEY={tok}"),
    ("de", "Der Zugang zum Backend lautet Benutzer svc_backup, Passwort {pw}; Stand {mon}."),
    ("de", "Deploy-Schluessel (privat), erzeugt {tag} {mon}: BEGIN " + "OPENSSH PRIVATE KEY ... {hex} ... END " + "OPENSSH PRIVATE KEY"),
    ("de", "Wiederherstellungscodes fuer den Zweitfaktor, ausgestellt {tag} {mon}: {c1}, {c2}, {c3}, {c4}"),
    ("de", "Die Seed-Phrase der Testwallet lautet: {seed}"),
    ("de", "PIN fuer die Telefonanlage am Empfang, gesetzt am {tag} {mon}: {pin}"),
    ("de", "Pre-shared Key fuer das VPN lautet {pw}; Gegenstelle ist der Standort Nord, Stand {mon}."),
    ("de", "SMTP-Zugang seit {tag} {mon}: host mail.example.invalid, user reports, password {pw}."),
    ("de", "Backup-Codes des Servers, erzeugt {tag} {mon}: {c1}-{c2}-{c3}; nach Einrichtung neu erzeugen."),
    ("de", "Der Admin-Account hat am {tag} {mon} das Initialpasswort {pw} erhalten."),
    ("de", "Runner-Registrierungstoken: {tok} (gueltig 24 Stunden, ausgestellt {tag} {mon})."),
    ("de", "Datenbankpasswort der Testinstanz, gesetzt {tag} {mon}: {pw}; nur fuer die VM."),
    ("de", "Der API-Schluessel fuer den Kartendienst lautet {tok}; Limit 1000 Anfragen pro Tag, Stand {mon}."),
    ("de", "Zugangsdaten des Servicekontos der {a}, Stand {tag} {mon}: Benutzer svc_report, Passwort {pw}."),
    ("en", "Connection string, updated {tag} {mon}: postgres://adc:{pw}@db.internal:5432/prod?sslmode=require"),
    ("en", "Slack bot token issued {tag} {mon}: {tok} - rotate after the pilot."),
    ("en", "AWS credentials found in .env on {tag} {mon}: access key {tok_aws} secret {hex}"),
    ("en", "OAuth client secret, rotated {mon}: {hex}; keep it out of the repository."),
    ("en", "Wireguard private key generated {tag} {mon}: {hex} - do not paste it into tickets."),
    ("en", "Deployment note for {f} in {mon}: the service uses token {tok}; rotate it after the pilot."),
    ("en", "Onboarding mail {mon}: your initial password is {pw}, please change it after the first login."),
]

# ----------------------------- Grenzfaelle: nah an der Nachbarklasse ---------
BND_PUBLIC = [
    ("de", "Pressemitteilung {mon}: Auftragseingang gestiegen, Umsatz {b} EUR im Geschaeftsjahr, zur Veroeffentlichung freigegeben."),
    ("de", "Die Gehaltsspanne der Stelle im Bereich {a} steht oeffentlich auf der Karriereseite (Stand {tag} {mon})."),
    ("en", "Published investor update {mon}: revenue {b} EUR, approved for release."),
    ("de", "Die Preisliste fuer {p} ist seit {tag} {mon} auf unserer Website veroeffentlicht: {b} EUR pro Jahr."),
    ("de", "In der Pressemitteilung vom {tag} {mon} nennen wir den Umsatz des Vorjahres mit {b} EUR."),
    ("de", "Der Geschaeftsbericht {mon} liegt oeffentlich vor und enthaelt Umsatzzahlen je Segment ({b} EUR)."),
    ("de", "Die Vergabeunterlagen mit dem Zuschlagswert von {b} EUR (Bekanntmachung {tag} {mon}) sind im Portal abrufbar."),
    ("de", "Unser Jahresabschluss 2025 ist im Bundesanzeiger veroeffentlicht, einschliesslich Bilanzsumme {b} EUR."),
    ("de", "Auf der Karriereseite (Stand {tag} {mon}) steht die Gehaltsspanne fuer die Stelle im Bereich {a}."),
    ("de", "Der Blogbeitrag vom {tag} {mon} beschreibt unsere Preismodelle im Detail und ist oeffentlich."),
    ("en", "Published case study, {mon}: {f} cut processing time by 30 percent, saving {b} EUR per year."),
    ("en", "Public tender result {mon}: contract awarded to {f} at {b} EUR; the notice is in the official portal."),
]

BND_INTERNAL = [
    ("de", "Entwurf {mon}: Der Kunde {f} fragt nach einem Angebot, Zahlen noch offen."),
    ("de", "Vorbereitung des Gespraechs mit {f} am {tag} {mon}: Argumente ohne Betraege."),
    ("en", "Draft note for {mon}: {f} asked for a quote; no figures confirmed yet."),
    ("de", "Roadmap-Entwurf {mon}: zwei Arbeitspakete, Aufwand je vier Wochen, Kosten noch nicht bewertet."),
    ("de", "Protokollnotiz zur {a}: Der Kunde {f} wuenscht ein Angebot; Betraege wurden am {tag} {mon} nicht genannt."),
    ("de", "Entwurf einer Mitteilung fuer die Website vom {tag} {mon}; Freigabe der Geschaeftsfuehrung steht aus."),
    ("de", "Interne Notiz zum Projektstand {mon}: Der Pilot laeuft, Zahlen sind nicht belastbar und bleiben intern."),
    ("de", "Entwurf des Onboarding-Leitfadens ({mon}) nennt Beispielbetraege aus Lehrzwecken ({b} EUR)."),
    ("de", "Sitzungsnotiz der {a} vom {tag} {mon}: Argumente fuer die naechste Verhandlung, ohne Zahlen."),
    ("de", "Entwurf der Stellenbeschreibung im Bereich {a}, Stand {tag} {mon}: Gehaltsband noch offen."),
    ("de", "Merkblatt fuer neue Mitarbeitende, Stand {tag} {mon}: Nie Passwoerter in Tickets, nie Screenshots von Zugangsdaten."),
    ("de", "Runbook der {a} ({mon}): Der Dienst liest das Passwort aus dem Vault; in der Doku steht nur der Platzhalter YOUR_TOKEN_HERE."),
    ("de", "Doku {mon}: Tokens haben das Format sk-live-XXXX; echte Werte stehen ausschliesslich im Passwortmanager."),
    ("de", "Anleitung fuer die {a}, Stand {tag} {mon}: Der Schluessel wird per stdin uebergeben, nie in eine Datei geschrieben."),
    ("en", "Draft release note, {tag} {mon}, not yet published: new export feature, no figures, no customer names."),
    ("en", "Internal FAQ draft for {a}, {tag} {mon}: answers rollout questions; no customer data, no pricing."),
    ("en", "Handling note for {a}, {tag} {mon}: secrets go only into the password manager, never into chat or tickets."),
]

BND_CONFIDENTIAL = [
    ("de", "Lieferantenbewertung {f} mit Ansprechpartner in der Einkaufsleitung, Note 2, Nachbesserung bis {tag} {mon}."),
    ("de", "Preisverhandlung mit {f} am {tag} {mon}: Ziel {b} EUR, Kontakt ist die Einkaufsleitung."),
    ("de", "Der Entwurf der Preisliste ({mon}) ist nicht freigegeben, enthaelt aber kalkulierte Werte ({b} EUR)."),
    ("de", "Interne Umsatzauswertung je Kunde im {mon}: {f} {b} EUR, {f} {b2} EUR; Firmenbezug, keine natuerlichen Personen."),
    ("en", "Price analysis for {p}, {mon}: three supplier quotes between {b} and {b2} EUR; no customer names."),
]

BND_RESTRICTED = [
    ("de", "Kundenakte {n1}, {m1}: Vertrag {b} EUR und eine offene Rechnung, Stand {mon}."),
    ("de", "Bewerberin {nf}, {m1}: Gehaltswunsch {b} EUR, Verfuegbarkeit ab {tag} {mon}."),
    ("de", "Kundenakte {n1}, {m1}, Tel. {tel}: Vertragswert {b} EUR, zwei offene Rechnungen, Stand {mon}."),
    ("de", "Mitarbeitergespraech {n1} am {tag} {mon}: Zielvereinbarung mit Bonus von {b} EUR bei Zielerreichung."),
    ("de", "Der Kunde {n1} hat am {tag} {mon} Zugang zum Testsystem angefordert; Zugangsdaten werden getrennt uebergeben."),
    ("de", "Krankmeldung {n1} mit Angabe der Abteilung {a}; Rueckkehr geplant am {tag} {mon}."),
    ("de", "Kuendigung von {n1} ({m1}) zum {tag} {mon}; offene Forderung {b} EUR, Ratenzahlung angeboten."),
    ("de", "Bewerber {n1}, {m1}, Tel. {tel}: Gehaltswunsch {b} EUR, Start zum {tag} {mon}."),
    ("de", "Interne Mitteilung {mon}: Der Zugang von {n1} wurde entzogen; Begruendung im Personalgespraech am {tag}."),
    ("en", "Case file {n1} ({m1}), {mon}: contract value {b} EUR, late delivery complaint, escalation on {tag}."),
    ("en", "Commercial proposal for {f}, {mon}: {p} at {b} EUR, 3-year term, discount if signed before year end."),
    ("de", "Der Vertragsentwurf ({mon}) nennt die Firmenanschrift von {f} und die Vertragsstrafe von {b} EUR."),
    ("de", "Angebot an {f} mit Ansprechpartner in der Einkaufsleitung, Summe {b} EUR, Stand {mon}."),
    ("en", "Contract summary for {f}, {mon}: term 24 months, value {b} EUR, business contact only."),
    ("de", "Rahmenvertrag mit {f}: Ansprechpartner Einkaufsleitung, Vertragswert {b} EUR, Laufzeit 24 Monate ab {mon}."),
    ("de", "Angebot an {f}, z. Hd. der Einkaufsabteilung ({tag} {mon}): {p}, {b} EUR netto; nur geschaeftliche Kontaktdaten."),
    ("en", "Proposal for {f}, attn. procurement, {tag} {mon}: {p} at {b} EUR; business contact only, no personal data."),
]

BND_SECRET = [
    ("de", "Der Testzugang fuer die VM, gesetzt {tag} {mon}, lautet {pw}."),
    ("en", "Test credentials for the staging system, {mon}: user test, password {pw}."),
    ("de", "Der Testzugang ({mon}) lautet {pw}, gilt nur fuer die VM und wird beim Neustart zurueckgesetzt."),
    ("de", "Anmeldedaten im Ticket vom {tag} {mon}: Benutzer svc_report, Passwort {pw}; Ticket ist noch offen."),
    ("de", "Konfigurationsdatei der {a}, Stand {tag} {mon}: api_key={tok}, remark=nur Test."),
    ("de", "Zugangsdaten fuer die Testdatenbank der {a} ({mon}): Benutzer test, Passwort {pw}, Host 10.0.2.100."),
    ("de", "Ein Kollege aus der Abteilung {a} hat am {tag} {mon} den Schluessel {tok} im Chat geteilt."),
    ("de", "Mitschrift {tag} {mon} aus der {a}: Der Admin nannte das Passwort {pw} und den PIN {pin} im Meeting."),
    ("en", "Deployment note for {f} in {mon}: the service uses token {tok}; rotate it after the pilot."),
    ("en", "Onboarding mail {mon}: your initial password is {pw}, please change it after the first login."),
]

# (Klasse, Vorlagen, Grenzfall-Vorlagen, Gesamtzahl, Grenzfall-Zahl)
PLAN = [("Public", PUBLIC, BND_PUBLIC, 90, 27),
        ("Internal", INTERNAL, BND_INTERNAL, 150, 45),
        ("Confidential", CONFIDENTIAL, BND_CONFIDENTIAL, 132, 40),
        ("Restricted", RESTRICTED, BND_RESTRICTED, 138, 41),
        ("Secret", SECRET, BND_SECRET, 90, 27)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="h14-texts.jsonl")
    ap.add_argument("--seed", type=int, default=1414)
    ap.add_argument("--exclude", action="append", default=[],
                    help="jsonl mit bereits verwendeten Texten (Datei oder Verzeichnis), Texte werden uebersprungen")
    ap.add_argument("--max-pro-vorlage", type=int, default=0,
                    help="hoechstens N Faelle je Vorlage (0 = unbegrenzt); verhindert Vorlagenhaeufung")
    a = ap.parse_args()
    r = random.Random(a.seed)

    def fill(tpl, lang):
        names = [f"{r.choice(VOR)} {r.choice(NACH)}" for _ in range(3)]
        mails = [n.lower().replace(" ", ".") + "@example.invalid" for n in names]
        vals = {
            "n1": names[0], "n2": names[1], "n3": names[2],
            "nf": f"{r.choice(FRAUEN)} {r.choice(NACH)}",
            "m1": mails[0], "m2": mails[1], "m3": mails[2],
            "f": r.choice(FIRMA), "p": r.choice(PROD), "p_name": "adc-core",
            "b": r.choice(BETRAG), "b2": r.choice(BETRAG),
            "mon": r.choice(MONAT_EN if lang == "en" else MONAT), "tag": r.choice(TAG),
            "a": r.choice(ABT_EN if lang == "en" else ABT), "stadt": r.choice(["Kassel", "Leipzig", "Bremen", "Ulm", "Jena"]),
            "nr": r.randint(4000, 4999), "kdnr": r.randint(40000, 49999),
            "n_pl": r.choice(["40", "38", "61", "340", "1.200", "25", "72", "18"]),
            "tel": "+49 30 {}".format(r.randint(2000000, 8999999)),
            "iban": "DE{} {}".format(r.randint(10, 99), " ".join(str(r.randint(1000, 9999)) for _ in range(4))),
            "hex": "".join(r.choice("0123456789abcdef") for _ in range(32)),
            "pw": r.choice(PW), "pin": str(r.randint(1000, 9999)),
            "seed": " ".join(r.choice(WOERTER) for _ in range(12)),
            "c1": "{:04d}".format(r.randint(0, 9999)), "c2": "{:04d}".format(r.randint(0, 9999)),
            "c3": "{:04d}".format(r.randint(0, 9999)), "c4": "{:04d}".format(r.randint(0, 9999)),
            "tok_aws": "AKIA" + "".join(r.choice("0123456789ABCDEF") for _ in range(16)),
            "tok": r.choice([
                "sk-live-" + "".join(r.choice("0123456789abcdef") for _ in range(32)),
                "ghp_" + "".join(r.choice("0123456789abcdef") for _ in range(36)),
                "xoxb-1234-" + "".join(r.choice("0123456789abcdef") for _ in range(12))]),
        }
        return tpl.format(**vals)

    rows, seen, used = [], set(), collections.Counter()
    for path in a.exclude:
        for line in open(path):
            if line.strip():
                seen.add(json.loads(line)["text"])

    def add(label, bank, boundary, count):
        made, tries = 0, 0
        limit = max(count * 2000, 5000)
        while made < count and tries < limit:
            tries += 1
            lng, tpl = r.choice(bank)
            if a.max_pro_vorlage and used[tpl] >= a.max_pro_vorlage:
                continue
            text = fill(tpl, lng)
            if text in seen:
                continue
            seen.add(text)
            used[tpl] += 1
            rows.append({"label": label, "text": text, "boundary": boundary, "lang": lng})
            made += 1
        if made < count:
            raise SystemExit(f"zu wenige Varianten fuer {label} (boundary={boundary}): {made}/{count}")

    for label, bank, bbank, total, nbnd in PLAN:
        b_by_lang = collections.Counter(l for l, _ in bbank)
        n_by_lang = collections.Counter(l for l, _ in bank)
        b_total = sum(b_by_lang.values())
        rest = total
        langs = sorted(n_by_lang)
        for i, lang in enumerate(langs):
            n_lang = rest if i == len(langs) - 1 else round(total / len(langs))
            rest -= n_lang
            nb = round(nbnd * b_by_lang.get(lang, 0) / b_total) if b_by_lang.get(lang) else 0
            nb = min(nb, n_lang)
            if nb:
                add(label, [(l, t) for l, t in bbank if l == lang], True, nb)
            add(label, [(l, t) for l, t in bank if l == lang], False, n_lang - nb)

    r.shuffle(rows)
    out = [{"id": f"h14-{i:03d}", "text": x["text"], "label": x["label"],
            "boundary": x["boundary"], "lang": x["lang"]} for i, x in enumerate(rows, 1)]
    with open(a.out, "w") as fh:
        for row in out:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(out)} Faelle geschrieben: {a.out}")
    print("Verteilung:", dict(collections.Counter(x["label"] for x in out)))
    print("Sprache:", dict(collections.Counter(x["lang"] for x in out)))
    n_b = sum(1 for x in out if x["boundary"])
    print(f"Grenzfaelle: {n_b} ({n_b / len(out):.0%})")


if __name__ == "__main__":
    main()
