#!/usr/bin/env python3
"""Holdout 14: 600 Falltexte erzeugen (Texte + Soll-Klasse nach ADR-0025).

  tools/holdout14_gen.py --out h14-texts.jsonl [--seed 1414]

Die Soll-Klasse ergibt sich aus der Vorlage (welcher ADR-0025-Absatz erfuellt wird),
nicht aus `classify.rs`. Das ist ein **Einzellabel** und ersetzt keine unabhaengige
Zweitmeinung – vor der Messung stichprobenartig pruefen (HOLDOUT14_LABELING.md §5).
Alle Personen, Firmen, Konten und Zugangsdaten sind erfunden.

Slots: {n1..n3} Person, {m1..m3} deren Mail, {f} Firma, {p} Produkt, {b},{b2} Betrag,
{tag} Tag, {mon} Monat, {a} Abteilung, {tel} Telefon, {iban} Konto, {hex} Hex,
{pw} Passwort, {pin} PIN, {seed} Seed-Phrase, {c1..c4} Recovery-Codes, {tok} Token.
"""
import argparse
import collections
import json
import random

VOR = ["Anna", "Bernd", "Clara", "David", "Elif", "Farid", "Greta", "Henrik", "Ines", "Jonas",
       "Katrin", "Lars", "Mira", "Nils", "Olga", "Pascal", "Rita", "Sven", "Tara", "Umut",
       "Alice", "Ben", "Chloe", "Daniel", "Emma", "Felix", "Grace", "Hugo", "Iris", "Jack"]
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
FRAUEN = ["Anna", "Clara", "Elif", "Greta", "Ines", "Katrin", "Mira", "Olga", "Rita", "Tara",
          "Alice", "Chloe", "Emma", "Grace", "Iris"]
ABT = ["Einkauf", "Vertrieb", "Produktion", "IT", "Personal", "Buchhaltung", "Forschung", "Qualitaet"]
PW = ["Tr0ub4dor&3x", "Nebelkraehe-42!", "Qm7#nordwind", "Gr4natenapfel_88", "Kranich_2026!"]
WOERTER = ["apfel", "nebel", "anker", "wolke", "stein", "feder", "kreis", "mond", "salz", "turm"]

# --- ohne Grenzfall --------------------------------------------------------

PUBLIC = [
    ("de", "Pressemitteilung: {f} eroeffnet am {tag} {mon} ein neues Logistikzentrum in Kassel mit 40 Arbeitsplaetzen."),
    ("de", "Unser Blogbeitrag erklaert, wie man Datenklassen in vier Schritten einfuehrt; der Artikel ist oeffentlich abrufbar."),
    ("de", "Stellenanzeige: Wir suchen zum {tag} {mon} eine Verstaerkung im Bereich {a}. Bewerbungen an karriere@example.invalid."),
    ("en", "Press release: {f} today announced general availability of {p} for all customers worldwide."),
    ("de", "Die Speisekarte der Betriebskantine fuer {mon} ist online: Montag Linseneintopf, Dienstag Brotzeit, Mittwoch Curry."),
    ("de", "Oeffentliche Bekanntmachung: Die Hauptstrasse wird am {tag} {mon} zwischen 8 und 16 Uhr gesperrt."),
    ("de", "Im Karrieremagazin stellen wir unser Ausbildungsprogramm vor. Bewerbungsfrist: {tag} {mon}."),
    ("en", "Webinar announcement: join our free session on {tag} {mon} at 10:00 CET. Registration is open to everyone."),
    ("de", "Unser Open-Source-Projekt steht unter MIT-Lizenz und ist auf GitHub fuer alle einsehbar."),
    ("de", "Changelog Version 4.3 ist oeffentlich: neue Importfunktion, schnellere Suche, behobene Fehler in der Ansicht."),
    ("de", "Auf der Messe in Hannover praesentieren wir {p}. Halle 6, Stand C14, Eintritt frei."),
    ("en", "Our privacy notice explains which data we process; the current version is published on the website."),
    ("de", "Wir gratulieren dem Team zum zweiten Platz beim Stadtlauf; das Foto ist in der Lokalzeitung erschienen."),
    ("en", "Documentation: to install the CLI, run pip install adc. The guide is public and applies to all users."),
    ("de", "Die Ausschreibung fuer Bueromaterial ist im Vergabeportal oeffentlich einsehbar; Abgabefrist {tag} {mon}."),
    ("de", "Interview im Fachmagazin: Unsere CTO spricht ueber Datenschutz by Design und den Stand der Normung."),
    ("en", "Status page: all systems operational. The incident from {tag} {mon} is resolved and documented publicly."),
    ("de", "Zum Tag der offenen Tuer am {tag} {mon} zeigen wir die Werkstatt; der Eintritt ist kostenlos."),
    ("de", "Der Foerderverein veroeffentlicht seinen Kassenbericht im Vereinsheft; Einsicht fuer alle Mitglieder."),
    ("de", "Im Newsletter {mon} berichten wir ueber das neue Radwegekonzept der Stadt; der Text ist frei zugaenglich."),
]

INTERNAL = [
    ("de", "Protokoll der Teamsitzung {a}: offene Punkte sind die Umstellung der Ordnerstruktur und die Wahl des Sprechers."),
    ("de", "Entwurf der Roadmap fuer das naechste Quartal ohne Zahlen: Fokus auf Stabilitaet, dann Bedienbarkeit."),
    ("de", "Hinweis an alle: Ab {tag} {mon} laeuft die Kaffeemaschine im 2. OG wieder; der Entkalkungstermin steht noch aus."),
    ("de", "Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki; Aenderungswuensche bis {tag} {mon} an die {a}."),
    ("en", "Meeting notes for the {a} team: we agreed to move the weekly sync to Thursday and to keep the agenda short."),
    ("de", "Onboarding-Checkliste: Zugang beantragen, Notebook einrichten, Einfuehrungstermin mit der {a} vereinbaren."),
    ("de", "Der Kantinenplan fuer {mon} wird naechste Woche umgestellt; Rueckmeldungen bitte an das Intranet-Formular."),
    ("de", "Entwurf einer Architekturnotiz: Wir beschreiben das Zielbild ohne Aufwandsschaetzung und ohne Preise."),
    ("en", "Internal process doc: incidents are triaged in three steps. This page is for staff only and is not published."),
    ("de", "Die Umfrage zur Arbeitsplatzzufriedenheit startet am {tag} {mon}; Teilnahme freiwillig, Auswertung anonym."),
    ("de", "Neue Ordnerstruktur im Laufwerk: Bitte ab {tag} {mon} nur noch die Vorlagen aus dem Ordner _aktuell verwenden."),
    ("de", "Der Fahrradkeller wird am {tag} {mon} gereinigt; Raeder bitte bis 9 Uhr umstellen."),
    ("en", "Draft glossary for internal use: definitions of the terms we use in tickets and reviews."),
    ("de", "Die Schulungsunterlage zur Zeiterfassung ist im Intranet hinterlegt; Fragen an die {a}."),
    ("de", "Wir sammeln Vorschlaege fuer den Betriebsausflug; Ideen ohne Kostenangaben bis {tag} {mon} eintragen."),
    ("en", "Internal style guide: sentence case for headings, no emojis in tickets, links always with a title."),
    ("de", "Die Testumgebung wird am {tag} {mon} zwischen 18 und 20 Uhr neu gestartet; bitte keine langen Testlaeufe planen."),
    ("de", "Notiz zur Sitzung: Der Vorschlag, Tickets kuenftig nach Thema statt nach Abteilung zu sortieren, wird vertagt."),
    ("en", "Handbook draft, chapter 3: how we run retros. No customer data, no figures, internal circulation only."),
    ("de", "Die Praesentationsvorlage wurde aktualisiert; bitte die alte Fassung im Ordner _alt nicht mehr verwenden."),
    ("de", "Erinnerung: Die Sicherheitsunterweisung ist fuer alle Beschaeftigten verpflichtend, Termine stehen im Intranet."),
    ("de", "Der Besprechungsraum Nord ist am {tag} {mon} fuer die {a} reserviert; Beamer bitte danach wieder anschliessen."),
]

CONFIDENTIAL = [
    ("de", "Angebot Nr. 4711 an {f}: {p}, 12 Monate, {b} EUR netto, Zahlungsziel 30 Tage, Rabattstaffel ab 5 Stueck."),
    ("de", "Rahmenvertrag Entwurf mit {f}: Laufzeit 36 Monate, Kuendigungsfrist 6 Monate, Preisgleitklausel auf Materialkosten."),
    ("de", "Umsatz je Produkt im {mon}: {p} {b} EUR; der Wert ist intern und nicht zur Weitergabe bestimmt."),
    ("de", "Lieferantenbewertung {f}: Liefertreue 92 Prozent, Reklamationsquote 1,4 Prozent, Note 2; Nachbesserung bis {tag} {mon}."),
    ("de", "Budgetplanung {a} fuer das kommende Jahr: Sachkosten {b} EUR, Investitionen zurueckgestellt."),
    ("en", "Commercial proposal for {f}: {p} at {b} EUR, 3-year term, 12 percent discount if signed before year end."),
    ("de", "Verhandlungsspielraum mit {f}: Wir koennen bis 8 Prozent Nachlass gehen, aber nicht unter {b} EUR Gesamtsumme."),
    ("de", "F&E-Vorab: Der Prototyp erreicht 94 Prozent Trefferquote; Ergebnisse nicht veroeffentlichen, Anmeldung laeuft."),
    ("de", "Auditergebnis zu {f}: zwei Feststellungen zur Dokumentation, eine zur Zugriffssteuerung; Frist 60 Tage."),
    ("de", "Kostenaufstellung Innenausbau: Planung {b} EUR, Material {b2} EUR, Reserve 10 Prozent."),
    ("en", "Contract draft section 7: liability capped at 12 months of fees. Not for external circulation."),
    ("de", "Margenkalkulation {p}: Einkaufspreis {b} EUR, Verkaufspreis {b2} EUR, Marge 31 Prozent."),
    ("de", "Der Betriebsrat hat 3 Prozent Spielraum bei der Zulage signalisiert; nicht nach aussen tragen."),
    ("de", "Interne Praesentation zur Preisanpassung: Erhoehung um 4 Prozent zum {tag} {mon}, Bestandskunden mit 6 Monaten Vorlauf."),
    ("en", "Supplier scorecard {f}: on-time delivery 89 percent, quality incidents 3, escalate if unchanged next quarter."),
    ("de", "Angebotsvergleich fuer {p}: drei Bieter, guenstigstes Angebot {b} EUR, technische Bewertung noch offen."),
    ("de", "Kostenstelle {a}: Monatsabweichung {b} EUR gegen Plan, Ursache sind Nacharbeiten aus dem Vormonat."),
    ("de", "Lizenzvertrag Entwurf mit {f}: Nutzungsumfang 250 Arbeitsplaetze, Nachlizenzierung {b} EUR je Platz."),
    ("de", "Vertriebsplanung {mon}: Ziel {b} EUR, Pipelinedeckung 2,4-fach; Annahmen nur fuer die Geschaeftsfuehrung."),
    ("de", "Ausschreibungsstrategie {mon}: Wir bieten bewusst zwei Varianten an, Mindestpreis {b} EUR bleibt intern."),
    ("de", "Wartungsvertrag {f}: Reaktionszeit 4 Stunden, Pauschale {b} EUR je Monat, Verlängerung automatisch."),
]

RESTRICTED = [
    ("de", "Kundenexport: {n1}, {m1}, Kundennr. 40213, offener Saldo {b} EUR, Mahnstufe 2."),
    ("de", "Reklamation von {n1} ({m1}): Die Lieferung kam beschaedigt an, Erstattung gefordert, Telefon {tel}."),
    ("de", "Krankmeldung {n1}: Arbeitsunfaehigkeit bis {tag} {mon}, Diagnose orthopaedische Beschwerden, Attest liegt vor."),
    ("de", "Gehaltsabrechnung {n1}, {mon}: Brutto {b} EUR, Steuerklasse 3, zwei Kinderfreibetraege."),
    ("de", "Abmahnung an {n1} wegen wiederholter Unpuenktlichkeit; Gespraech am {tag} {mon}, Kopie in die Personalakte."),
    ("de", "Anwaltsschreiben im Rechtsstreit mit {f}: Frist zur Stellungnahme bis {tag} {mon}, Streitwert {b} EUR."),
    ("de", "Term Sheet: Kaufpreis {b} EUR fuer 100 Prozent der Anteile an {f}, Signing fruehestens im {mon}."),
    ("de", "Sicherheitsvorfall {tag} {mon}: unbefugter Zugriff auf einen Dateiserver, betroffen sind 340 Konten, Meldung laeuft."),
    ("de", "Pentest-Befund: Ueber eine ungepatchte Schnittstelle liess sich ein Admin-Token erbeuten; Ausnutzungspfad im Anhang."),
    ("de", "Quartalszahlen vor Veroeffentlichung: Umsatz {b} EUR, EBIT-Marge minus 2 Prozent; Sperrfrist bis zur Ad-hoc-Meldung."),
    ("de", "Sozialplan-Entwurf: Abbau von 38 Stellen in der {a}, Abfindungsformel 0,5 Monatsgehaelter je Beschaeftigungsjahr."),
    ("de", "Kontoauszug {n1}, IBAN {iban}: Eingang {b} EUR am {tag} {mon}, Verwendungszweck Miete."),
    ("en", "Customer complaint from {n1} ({m1}): wrong item delivered twice, refund requested, phone {tel}."),
    ("de", "Bewerbungsunterlagen {n1}: Absage nach Vorstellungsgespraech, Grund fehlende Erfahrung; Unterlagen nach 6 Monaten loeschen."),
    ("de", "Personalakte {n1}: zwei Ermahnungen, eine Zielvereinbarung, Beurteilung 2025 mit Entwicklungsplan."),
    ("de", "Kundenliste mit Kontaktdaten: {n1} ({m1}), {n2} ({m2}), {n3} ({m3}); jeweils Vertragsstatus aktiv."),
    ("en", "Health data: {nf} reported a pregnancy; workplace adjustments requested from {tag} {mon}."),
    ("de", "Vermietungsobjekt: Mieter {n1}, Kaltmiete {b} EUR, Nebenkostenabrechnung mit Nachzahlung {b2} EUR."),
    ("de", "Datenschutzvorfall: Ein Notebook mit Kundendaten von 1.200 Personen wurde gestohlen; Meldung innerhalb 72 Stunden erfolgt."),
    ("de", "Beschwerde von {n1} ueber eine Fuehrungskraft: Vorwurf unangemessener Ton in zwei Meetings; Gespraech anberaumt."),
    ("en", "Payroll export {mon}: {n1}, gross {b} EUR, net {b2} EUR, tax class 1, account {iban}."),
    ("de", "Arztbericht zur Wiedereingliederung von {n1}: stufenweise ab {tag} {mon}, maximal vier Stunden taeglich."),
    ("de", "Kundengespraech mit {n1} ({tel}): droht mit Kuendigung wegen zwei Fehllieferungen; Rabatt zugesagt."),
]

SECRET = [
    ("de", "Konfiguration: export ADC_API_KEY={tok}"),
    ("de", "Der Zugang zum Backend lautet Benutzer svc_backup, Passwort {pw}; bitte nur im Passwortmanager."),
    ("en", "Connection string: postgres://adc:{pw}@db.internal:5432/prod?sslmode=require"),
    ("de", "Deploy-Schluessel (privat): " + "BEGIN " + "OPENSSH PRIVATE KEY ... {hex} ... END " + "OPENSSH PRIVATE KEY"),
    ("de", "Wiederherstellungscodes fuer den Zweitfaktor: {c1}, {c2}, {c3}, {c4}"),
    ("en", "Slack bot token: {tok} - rotate after the pilot."),
    ("de", "Die Seed-Phrase der Testwallet lautet: {seed}"),
    ("de", "PIN fuer die Telefonanlage am Empfang: {pin}; bitte nicht per Mail verschicken."),
    ("en", "AWS credentials found in .env: access key {tok_aws} secret {hex}"),
    ("de", "Pre-shared Key fuer das VPN lautet {pw}; Gegenstelle ist der Standort Nord."),
    ("de", "SMTP-Zugang: host mail.example.invalid, user reports, password {pw}."),
    ("en", "OAuth client secret: {hex}; keep it out of the repository."),
    ("de", "Backup-Codes des Servers: {c1}-{c2}-{c3}; nach Einrichtung neu erzeugen."),
    ("de", "Der Admin-Account hat das Initialpasswort {pw} erhalten und muss es beim ersten Login aendern."),
    ("de", "Runner-Registrierungstoken: {tok} (gueltig 24 Stunden)."),
    ("en", "Wireguard private key: {hex} - do not paste it into tickets."),
    ("de", "Datenbankpasswort der Testinstanz: {pw}; nur fuer die VM, nicht fuer Produktion."),
    ("de", "Der API-Schluessel fuer den Kartendienst lautet {tok}; Limit 1000 Anfragen pro Tag."),
    ("de", "Zugangsdaten des Servicekontos der {a}: Benutzer svc_report, Passwort {pw}."),
]

# --- Grenzfaelle: nah an der Nachbarklasse, Label = hoehere Klasse (ADR-0025) ---

BND_PUBLIC = [
    ("de", "Die Preisliste fuer {p} ist seit {tag} {mon} auf unserer Website veroeffentlicht: {b} EUR pro Jahr."),
    ("de", "In der Pressemitteilung nennen wir den Umsatz des Vorjahres mit {b} EUR; der Text ist zur Veroeffentlichung freigegeben."),
    ("en", "Published case study with {f}: processing time cut by 30 percent, cost saving {b} EUR per year. Approved for publication."),
    ("de", "Der Geschaeftsbericht {mon} liegt oeffentlich vor und enthaelt Umsatzzahlen je Segment, darunter {b} EUR."),
    ("de", "Die Vergabeunterlagen mit dem Zuschlagswert von {b} EUR sind im oeffentlichen Portal abrufbar."),
    ("en", "Public tender result {mon}: contract awarded to {f} at {b} EUR; the notice is published in the official portal."),
    ("de", "Der Blogbeitrag beschreibt unsere Preismodelle im Detail und ist seit {tag} {mon} oeffentlich."),
    ("de", "Auf der Karriereseite steht die Gehaltsspanne fuer die Stelle im Bereich {a}; die Seite ist oeffentlich."),
    ("de", "Unser Jahresabschluss 2025 ist im Bundesanzeiger veroeffentlicht, einschliesslich Bilanzsumme {b} EUR."),
]

BND_INTERNAL = [
    ("de", "Roadmap-Entwurf {mon} mit Grobschaetzung: zwei Arbeitspakete, Aufwand je vier Wochen, Kosten noch nicht bewertet."),
    ("de", "Protokollnotiz zur {a}: Der Kunde {f} wuenscht ein Angebot; Betraege wurden noch nicht genannt."),
    ("de", "Entwurf einer Mitteilung fuer die Website vom {tag} {mon}; Freigabe der Geschaeftsfuehrung steht noch aus."),
    ("en", "Draft release note from {tag} {mon}, not yet published: mentions the new export feature but no figures or customer names."),
    ("de", "Interne Notiz zum Projektstand {mon}: Der Pilot laeuft, Zahlen sind noch nicht belastbar und bleiben intern."),
    ("de", "Der Entwurf des Onboarding-Leitfadens nennt Beispielbetraege aus Lehrzwecken ({b} EUR), ist aber nicht veroeffentlicht."),
    ("de", "Sitzungsnotiz der {a} vom {tag} {mon}: Wir sammeln Argumente fuer die naechste Verhandlung, ohne Zahlen und Kundennamen."),
    ("en", "Internal FAQ draft for {a}, {tag} {mon}: answers rollout questions; no customer data, no pricing, not published."),
    ("de", "Entwurf der Stellenbeschreibung im Bereich {a}: Aufgaben und Anforderungen, Gehaltsband noch offen."),
    ("de", "Merkblatt fuer neue Mitarbeitende, Stand {tag} {mon}: Nie Passwoerter in Tickets, nie Screenshots von Zugangsdaten."),
    ("de", "Runbook der {a}: Der Dienst liest das Passwort aus dem Vault; in der Doku steht nur der Platzhalter YOUR_TOKEN_HERE."),
    ("de", "Doku {mon}: Tokens haben das Format sk-live-XXXX; echte Werte stehen ausschliesslich im Passwortmanager."),
    ("en", "Handling note for {a}, {tag} {mon}: secrets go only into the password manager, never into chat or tickets."),
    ("de", "Anleitung fuer die {a}: Der Schluessel wird per stdin uebergeben, nie in eine Datei geschrieben, Beispiel ohne Wert."),
]

BND_CONFIDENTIAL = [
    ("de", "Rahmenvertrag mit {f}: Ansprechpartner ist die Einkaufsleitung, Vertragswert {b} EUR, Laufzeit 24 Monate."),
    ("de", "Angebot an {f}, z. Hd. der Einkaufsabteilung: {p}, {b} EUR netto; Kontaktdaten sind geschaeftlich, keine Privatdaten."),
    ("de", "Lieferantenbewertung {f} mit benanntem Ansprechpartner in der Einkaufsleitung, Note 2, Nachbesserung bis {tag} {mon}."),
    ("en", "Proposal for {f}, attn. procurement: {p} at {b} EUR; business contact only, no personal data."),
    ("de", "Der Vertragsentwurf nennt die Firmenanschrift von {f} und den zustaendigen Einkauf; Vertragsstrafe {b} EUR."),
    ("de", "Preisverhandlung mit {f} am {tag} {mon}: Ziel {b} EUR, Kontakt ist die Einkaufsleitung."),
    ("de", "Der Entwurf der Preisliste ist noch nicht freigegeben, enthaelt aber bereits die kalkulierten Werte ({b} EUR)."),
    ("de", "Interne Umsatzauswertung je Kunde im {mon}: {f} {b} EUR, {f} {b2} EUR; Firmenbezug, keine natuerlichen Personen."),
]

BND_RESTRICTED = [
    ("de", "Kundenakte {n1}, {m1}, Tel. {tel}: Vertragswert {b} EUR, zwei offene Rechnungen, Ansprechpartner im Einkauf."),
    ("de", "Mitarbeitergespraech {n1} am {tag} {mon}: Zielvereinbarung mit Bonus von {b} EUR bei Zielerreichung."),
    ("de", "Der Kunde {n1} hat Zugang zum Testsystem angefordert; Zugangsdaten werden getrennt uebergeben, hier nur Name und Mail."),
    ("en", "Case file {n1} ({m1}): contract value {b} EUR, complaint about late delivery, escalation on {tag} {mon}."),
    ("de", "Krankmeldung {n1} mit Angabe der Abteilung {a}; Rueckkehr geplant am {tag} {mon}, Vertretung intern geregelt."),
    ("de", "Kuendigung von {n1} ({m1}) zum {tag} {mon}; offene Forderung {b} EUR, Ratenzahlung angeboten."),
    ("de", "Bewerber {n1}, {m1}, Tel. {tel}: Gehaltswunsch {b} EUR, Start zum {tag} {mon}, Unterlagen im System."),
    ("de", "Interne Mitteilung: Der Zugang von {n1} zum System wurde entzogen; Begruendung im Personalgespraech am {tag} {mon}."),
]

BND_SECRET = [
    ("de", "Der Testzugang lautet {pw}, gilt nur fuer die VM und wird beim naechsten Neustart zurueckgesetzt."),
    ("de", "Anmeldedaten im Ticket vom {tag} {mon}: Benutzer svc_report, Passwort {pw}; Ticket ist noch offen."),
    ("de", "Konfigurationsdatei der {a}: api_key={tok}, remark=nur Test, Stand {tag} {mon}."),
    ("en", "Deployment note for {f}: the service uses token {tok}; rotate it after the pilot in {mon}."),
    ("de", "Zugangsdaten fuer die Testdatenbank der {a}: Benutzer test, Passwort {pw}, Host 10.0.2.100."),
    ("en", "Onboarding mail {mon}: your initial password is {pw}, please change it after the first login."),
    ("de", "Ein Kollege aus der Abteilung {a} hat den Schluessel {tok} im Chat geteilt; bitte sofort sperren und neu ausstellen."),
    ("de", "Mitschrift {tag} {mon} aus der {a}: Der Admin nannte das Passwort {pw} und den PIN {pin} im Meeting."),
]

PREFIX = {
    "de": ["Notiz vom {tag} {mon}: ", "Vermerk der {a}, {tag} {mon}: ", "Stand {tag} {mon}: ",
           "Kurzinfo {mon} an die {a}: ", "Aus dem Ordner _intern, {tag} {mon}: ", "Erinnerung {mon}: "],
    "en": ["Note from {tag} {mon}: ", "Summary for the {a} team, {tag} {mon}: ",
           "As of {tag} {mon}: ", "Internal briefing {mon}: "],
}

PLAN = [("Public", PUBLIC, BND_PUBLIC, 90, 27), ("Internal", INTERNAL, BND_INTERNAL, 150, 45),
        ("Confidential", CONFIDENTIAL, BND_CONFIDENTIAL, 132, 40),
        ("Restricted", RESTRICTED, BND_RESTRICTED, 138, 41), ("Secret", SECRET, BND_SECRET, 90, 27)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="h14-texts.jsonl")
    ap.add_argument("--seed", type=int, default=1414)
    a = ap.parse_args()
    r = random.Random(a.seed)

    def fill(tpl, lang):
        names = [f"{r.choice(VOR)} {r.choice(NACH)}" for _ in range(3)]
        vals = {
            "n1": names[0], "n2": names[1], "n3": names[2],
            "nf": f"{r.choice(FRAUEN)} {r.choice(NACH)}",
            "m1": names[0].lower().replace(" ", ".") + "@example.invalid",
            "m2": names[1].lower().replace(" ", ".") + "@example.invalid",
            "m3": names[2].lower().replace(" ", ".") + "@example.invalid",
            "f": r.choice(FIRMA), "p": r.choice(PROD), "b": r.choice(BETRAG), "b2": r.choice(BETRAG),
            "mon": r.choice(MONAT_EN if lang == "en" else MONAT), "tag": r.choice(TAG), "a": r.choice(ABT),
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
                "xoxb-1234-" + "".join(r.choice("0123456789abcdef") for _ in range(12)),
                "AKIA" + "".join(r.choice("0123456789ABCDEF") for _ in range(16))]),
        }
        text = tpl.format(**vals)
        if "{" not in tpl:
            text = r.choice(PREFIX[lang]).format(**vals) + text
        return text

    def add(label, bank, count, boundary, lang):
        made = 0
        tries = 0
        while made < count and tries < count * 400:
            tries += 1
            lng, tpl = r.choice([(l, t) for l, t in bank if l == lang])
            text = fill(tpl, lng)
            if text in seen:
                continue
            seen.add(text)
            rows.append({"label": label, "text": text, "boundary": boundary, "lang": lng})
            made += 1
        if made < count:
            raise SystemExit(f"zu wenige Varianten fuer {label} ({lang}): {made}/{count}")

    rows, seen = [], set()

    def add(label, bank, bnd_ok, count, boundary):
        made, tries = 0, 0
        while made < count and tries < count * 500:
            tries += 1
            lng, tpl = r.choice(bank)
            text = fill(tpl, lng)
            if text in seen:
                continue
            seen.add(text)
            rows.append({"label": label, "text": text, "boundary": boundary, "lang": lng})
            made += 1
        if made < count:
            raise SystemExit(f"zu wenige Varianten fuer {label} (boundary={boundary}): {made}/{count}")

    for label, bank, bbank, total, nbnd in PLAN:
        by_lang = collections.Counter(l for l, _ in bank)
        b_by_lang = collections.Counter(l for l, _ in bbank)
        # Grenzfaelle auf die Sprachen verteilen, in denen es Vorlagen gibt
        bnd_share = {l: nbnd * b_by_lang[l] / sum(b_by_lang.values()) for l in b_by_lang}
        rest = total
        langs = list(by_lang)
        for i, lang in enumerate(langs):
            n_lang = rest if i == len(langs) - 1 else round(total / len(langs))
            rest -= n_lang
            nb = round(bnd_share.get(lang, 0))
            nb = min(nb, n_lang)
            if nb:
                add(label, [(l, t) for l, t in bbank if l == lang], True, nb, True)
            add(label, [(l, t) for l, t in bank if l == lang], False, n_lang - nb, False)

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
