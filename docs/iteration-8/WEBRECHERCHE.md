# Kontrollierte Webrecherche fuer den Agenten `research` (2026-11-23)

Die VM hat kein Internet. Recherche laeuft deshalb in zwei getrennten Schritten: Der **Host** holt oeffentliche Quellen, der **Agent** fasst sie lokal zusammen.

```
adc-research "quantum machine learning" ["Wikipedia-Titel"]
```
1. `infrastructure/vm/adc_websource.py` holt ueber **offizielle Schnittstellen**: arXiv-API (bis 7 Abstracts je Anfrage) und Wikipedia-API (1 Artikel). Je Quelle eine Markdown-Datei mit Quelle, URL, Abrufdatum, Lizenzhinweis in `~/Projekte/adc-research/<thema>-<Zeit>/` (ausserhalb des Repos).
2. `adc-task research` fasst die Dateien lokal zusammen (Broker, Klassifizierer, Audit wie immer); Ergebnis `ergebnis.md` im selben Ordner.

Einzelaufrufe: `adc_websource.py arxiv "<Begriff>" --n 6`, `adc_websource.py wikipedia "<Titel>" --lang de`.

## Kontrollen
- In die Anfragen gehen nur Suchbegriffe, keine Daten aus ADC. Eigener User-Agent ohne Personenbezug, nur arXiv und Wikipedia (keine freie Suche, kein Scraping beliebiger Seiten).
- Quellen tragen Herkunft und Lizenz; Wikipedia-Inhalte (CC BY-SA) bei Weitergabe mit Namensnennung.
- Die Zusammenfassung laeuft wie jeder Lauf ueber Klassifizierung und Audit (Secret wird blockiert).

## Grenzen (ehrlich)
- Es sind **Abstracts und Artikelanfaenge**, keine Volltexte; das ist keine vollstaendige Literaturuebersicht und kein "Deep Dive". Ergebnisse dienen als Einstieg, die Quellen sind zu pruefen.
- Der Agent fasst je Aussage zusammen, er bewertet nicht, vergleicht keine Studien und kann Fachbegriffe verdrehen (kleines lokales Modell).
- Relevanz kommt von arXiv (Stichwortsuche, kein Qualitaetsurteil); aktuelle Ergebnisse koennen thematisch daneben liegen.
- Weitere Quellen (z. B. Fachverlage, Nachrichten) bitte nur auf Hakans Wort und ueber deren offizielle Schnittstellen/Lizenzen ergaenzen.
