#!/usr/bin/env python3
"""Synthetischer Bild-Datensatz v2 "Dokumenttyp -> Datenklasse": schwieriger und mit echter Verallgemeinerungspruefung.

Unterschiede zu v1 (make_dataset.py):
- **5 grundverschiedene Layouts je Klasse** (style 0-4). Training: Layouts 0-2; **Validierung: Layout 3** (im Training nie gesehen);
  **Test: Layout 4** (nie gesehen, staerkere Stoerungen). Die Plattform meldet die Validierung -> sie misst Verallgemeinerung auf neue Vorlagen.
- "Foto-Umgebung": Hintergrundstruktur, Perspektive, Drehung, Zuschnitt, Teilverdeckung (Notizzettel, Schwaerzung, Finger), Schatten, Unschaerfe,
  Helligkeit/Kontrast, Rauschen, Vignette; im Training milder, in Validierung/Test staerker.
- Ausschliesslich erfundene Daten; Rendering per `chromium --headless`; nur Standardbibliothek.

Aufruf: python3 make_dataset_v2.py --out ~/adc-vision-data-v2 --train 400 --val 100 --test 100 [--size 320] [--workers 6] [--seed 2] [--zip]
Struktur wie v1: OUT/{train,val,test}/<klasse>/*.png + manifest.csv + DATASET_CARD.md (nicht ins Repo).
"""
import argparse
import csv
import math
import random
import shutil
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import make_dataset as v1
from make_dataset import FIRMEN, FONTS, MONO, WORDS, lines, name, num, tint

CLASSES = v1.CLASSES
N_STYLES = 5
SPLIT_STYLES = {"train": (0, 1, 2), "val": (3,), "test": (4,)}


def d(r):
    return f"{r.randint(1, 28):02d}.{r.randint(1, 12):02d}.{r.randint(2019, 2026)}"


def photo(r):
    return f"""<div style="width:70px;height:88px;background:#c9ced6;border-radius:6px;flex:none"><div style="width:30px;height:30px;border-radius:50%;background:#9aa3b0;margin:12px auto 0"></div><div style="width:52px;height:34px;border-radius:26px 26px 0 0;background:#9aa3b0;margin:6px auto 0"></div></div>"""


def ausweis(r, s):
    n, vn = name(r).split()[1], name(r).split()[0]
    c = r.choice(["#3b6ea5", "#2e7d5b", "#8a4f7d", "#b5651d", "#444"])
    if s == 0:
        return f"""<div style="background:linear-gradient(120deg,{tint(r)},{tint(r)});border:3px solid {c};border-radius:14px;width:86%;height:56%;margin:22% auto;padding:14px;box-sizing:border-box;display:flex;gap:12px"><div style="color:{c}">{photo(r)}</div><div style="font-size:13px;line-height:1.5"><b style="color:{c}">PERSONALAUSWEIS (MUSTER)</b><br>Name: {n}<br>Vorname: {vn}<br>Geb.: {d(r)}<br>Nr.: {num(r, 9)}</div></div>"""
    if s == 1:
        return f"""<div style="border:2px solid {c};border-radius:10px;width:88%;margin:20% auto;overflow:hidden;background:{tint(r)}"><div style="background:{c};color:#fff;padding:6px 10px;font-weight:bold;font-size:13px">BUNDESREPUBLIK (MUSTER) &middot; ID-KARTE</div><div style="display:flex;gap:10px;padding:10px;justify-content:space-between"><div style="font-size:12px;line-height:1.6">Nachname<br><b>{n}</b><br>Vornamen<br><b>{vn}</b><br>Gueltig bis {d(r)}</div>{photo(r)}</div><div style="height:14px;background:repeating-linear-gradient(90deg,{c}33 0 6px,transparent 6px 12px)"></div></div>"""
    if s == 2:
        return f"""<div style="padding:8% 8%;font-size:12px"><div style="text-align:center;font-weight:bold;letter-spacing:3px;color:{c}">REISEPASS (MUSTER)</div><div style="display:flex;gap:12px;margin-top:10px">{photo(r)}<div style="line-height:1.6">Typ P &middot; Land D<br>Pass-Nr. {num(r, 9)}<br>{n}, {vn}<br>Geburtstag {d(r)}<br>Ausgestellt {d(r)}</div></div><div style="margin-top:14px;font-family:{r.choice(MONO)};font-size:12px;letter-spacing:1px">P&lt;D&lt;&lt;{n.upper()}&lt;&lt;{vn.upper()}&lt;&lt;&lt;&lt;&lt;&lt;<br>{num(r, 9)}&lt;&lt;{num(r, 10)}&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;{num(r, 2)}</div></div>"""
    if s == 3:
        return f"""<div style="width:56%;margin:8% auto;border:3px solid {c};border-radius:12px;padding:10px;text-align:center;background:{tint(r)};height:84%;box-sizing:border-box"><div style="font-size:12px;font-weight:bold;color:{c}">AUSWEIS (MUSTER)</div><div style="margin:8px auto 0;width:70px">{photo(r)}</div><div style="font-size:12px;margin-top:10px;line-height:1.6">{n}<br>{vn}<br>{d(r)}<br><b>{num(r, 9)}</b></div></div>"""
    rows = "".join(f"<div><span style='color:#777'>{k}.</span> {v}</div>" for k, v in [(1, n), (2, vn), (3, d(r)), ("4a", d(r)), ("5", num(r, 11)), ("9", "B, BE")])
    return f"""<div style="background:linear-gradient(120deg,{tint(r)},#fff);border:2px solid #888;border-radius:10px;width:90%;margin:20% auto;padding:10px;display:flex;gap:10px;font-size:12px;line-height:1.5"><div style="font-weight:bold;writing-mode:vertical-rl;color:{c}">FUEHRERSCHEIN (MUSTER)</div>{photo(r)}<div>{rows}</div></div>"""


def lohn(r, s):
    rows = [(r.choice(["Grundgehalt", "Zulage", "Bonus", "Fahrtkosten", "Sachbezug"]), f"{r.randint(100, 4800)},{r.randint(0, 99):02d}") for _ in range(r.randint(3, 5))]
    netto = f"{r.randint(1800, 4200)},{r.randint(0, 99):02d}"
    pn, sid = num(r, 6), num(r, 11)
    if s == 0:
        tr = "".join(f"<tr><td>{a}</td><td style='text-align:right'>{b}</td></tr>" for a, b in rows)
        return f"""<div style="padding:7% 8%;font-size:12px"><b style="font-size:16px">Gehaltsabrechnung {r.randint(2022, 2026)}</b><div style="margin:8px 0">{name(r)} &middot; Pers.-Nr. {pn} &middot; Steuer-ID {sid}</div><table style="width:100%;border-collapse:collapse" border="1" cellpadding="3">{tr}<tr><td><b>Auszahlung</b></td><td style="text-align:right"><b>{netto}</b></td></tr></table></div>"""
    if s == 1:
        bx = "".join(f"<div style='border:1px solid #999;padding:4px'>{a}<br><b>{b}</b></div>" for a, b in rows)
        return f"""<div style="padding:6% 7%;font-size:11px"><div style="display:flex;justify-content:space-between"><b>{r.choice(FIRMEN)}</b><span>Abrechnung {r.randint(1, 12):02d}/{r.randint(2022, 2026)}</span></div><div style="margin:6px 0">Name: {name(r)}<br>Steuer-ID: {sid}</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:5px">{bx}</div><div style="margin-top:8px;border:2px solid #333;padding:5px;text-align:right">Netto <b>{netto} EUR</b></div></div>"""
    if s == 2:
        tr = "<br>".join(f"{a:<14}{b:>10}" for a, b in rows)
        return f"""<div style="padding:8%;font-family:{r.choice(MONO)};font-size:11px;white-space:pre">ENTGELTABRECHNUNG\n{name(r)}\nPNr {pn}\n----------------------------\n{tr.replace('<br>', chr(10))}\n----------------------------\nNETTO         {netto}\nIBAN DE{num(r, 20)}</div>"""
    if s == 3:
        return f"""<div style="padding:6%;font-size:11px"><div style="background:#e8ecf4;padding:6px;font-weight:bold">Lohn/Gehalt &middot; {name(r)} &middot; PNr {pn}</div><div style="display:flex;gap:8px;margin-top:8px"><div style="flex:1;border:1px solid #bbb;padding:4px">Brutto<br><b>{r.randint(2500, 6000)},00</b></div><div style="flex:1;border:1px solid #bbb;padding:4px">Abzuege<br><b>{r.randint(500, 1800)},00</b></div><div style="flex:1;background:#d9f2d9;padding:4px">Netto<br><b>{netto}</b></div></div><div style="margin-top:8px">Sozialvers.-Nr. {num(r, 12)}<br>Krankenkasse {r.choice(['Muster-KK', 'Demo BKK'])}</div></div>"""
    tr = "".join(f"<div style='display:flex;justify-content:space-between;border-bottom:1px dotted #999'><span>{a}</span><span>{b}</span></div>" for a, b in rows)
    return f"""<div style="padding:7%;font-size:12px;font-family:serif"><i>Verdienstbescheinigung</i><div style="margin:6px 0">Herr/Frau {name(r)}, geb. {d(r)}</div>{tr}<div style="margin-top:10px;font-weight:bold;text-align:right">Auszahlungsbetrag {netto} EUR</div></div>"""


def kredit(r, s):
    a, b = r.choice([("#1b2a49", "#3e5c99"), ("#4a1c40", "#a23b72"), ("#0b3d2e", "#2e8b57"), ("#222", "#666"), ("#7a1f1f", "#d04a4a")])
    pan = f"{num(r, 4)} {num(r, 4)} {num(r, 4)} {num(r, 4)}"
    ex = f"{r.randint(1, 12):02d}/{r.randint(27, 33)}"
    logo = "<div style='position:absolute;right:16px;top:14px'><span style='display:inline-block;width:22px;height:22px;border-radius:50%;background:#e33;opacity:.9'></span><span style='display:inline-block;width:22px;height:22px;border-radius:50%;background:#fb3;margin-left:-9px;opacity:.9'></span></div>"
    if s == 0:
        return f"""<div style="background:linear-gradient(135deg,{a},{b});color:#fff;border-radius:16px;width:88%;height:52%;margin:24% auto;padding:16px;box-sizing:border-box;position:relative"><b>{r.choice(['MUSTERBANK', 'TESTCARD', 'DEMO PAY'])}</b><div style="width:38px;height:28px;background:#d4af37;border-radius:5px;margin-top:14px"></div><div style="font-family:{r.choice(MONO)};font-size:19px;letter-spacing:2px;margin-top:14px">{pan}</div><div style="font-size:12px;margin-top:10px;display:flex;justify-content:space-between"><span>{name(r).upper()}</span><span>{ex}</span></div></div>"""
    if s == 1:
        return f"""<div style="background:linear-gradient(160deg,{a},{b});color:#eee;border-radius:14px;width:90%;height:56%;margin:22% auto;padding:14px;box-sizing:border-box;position:relative">{logo}<div style="width:34px;height:26px;background:#cfa93a;border-radius:4px;margin-top:30px"></div><div style="position:absolute;bottom:42px;left:14px;font-family:{r.choice(MONO)};font-size:18px;letter-spacing:3px">{pan}</div><div style="position:absolute;bottom:14px;left:14px;font-size:11px">GUELTIG BIS {ex} &nbsp; {name(r).upper()}</div></div>"""
    if s == 2:
        return f"""<div style="background:#ddd;border-radius:14px;width:88%;height:52%;margin:24% auto;position:relative;overflow:hidden;border:1px solid #aaa"><div style="height:38px;background:#222;margin-top:18px"></div><div style="margin:14px 12px;display:flex;gap:6px;align-items:center"><div style="flex:1;height:30px;background:repeating-linear-gradient(45deg,#fff 0 4px,#eee 4px 8px);font-family:cursive;padding:4px;font-size:16px">{name(r).split()[0]}</div><div style="background:#fff;padding:5px;font-family:{r.choice(MONO)};font-size:14px">{num(r, 3)}</div></div><div style="font-size:8px;margin:6px 12px;color:#444">Nur fuer den Karteninhaber. Muster, keine echte Karte.</div></div>"""
    if s == 3:
        return f"""<div style="background:linear-gradient(200deg,{a},{b});color:#fff;border-radius:14px;width:54%;height:84%;margin:8% auto;padding:12px;box-sizing:border-box;position:relative"><b style="font-size:12px">{r.choice(['MUSTERBANK', 'DEMO PAY'])}</b><div style="width:30px;height:24px;background:#d4af37;border-radius:4px;margin:10px 0"></div><div style="font-family:{r.choice(MONO)};font-size:14px;line-height:1.7;letter-spacing:2px">{pan.replace(' ', '<br>')}</div><div style="position:absolute;bottom:10px;font-size:10px">{name(r).upper()}<br>{ex}</div></div>"""
    return f"""<div style="background:#fff;color:#222;border:3px solid {a};border-radius:14px;width:88%;height:52%;margin:24% auto;padding:16px;box-sizing:border-box;position:relative">{logo}<div style="font-size:11px;color:{a}">{r.choice(['MUSTERBANK', 'TEST CARD'])} PLATINUM</div><div style="font-family:{r.choice(MONO)};font-size:18px;letter-spacing:2px;margin-top:26px">{pan}</div><div style="font-size:12px;margin-top:10px">{name(r).upper()} &nbsp; VALID THRU {ex}</div></div>"""


def rechnung(r, s):
    rows = [(r.choice(["Beratung", "Material", "Lieferung", "Wartung", "Lizenz"]), r.randint(1, 20), f"{r.randint(10, 900)},{r.randint(0, 99):02d}") for _ in range(r.randint(3, 6))]
    tot = f"{r.randint(200, 9000)},{r.randint(0, 99):02d}"
    fn, c = r.choice(FIRMEN), r.choice(["#2a6fdb", "#e07b00", "#2e9b5f", "#555"])
    if s == 0:
        tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td style='text-align:right'>{x}</td></tr>" for a, b, x in rows)
        return f"""<div style="padding:6% 7%;font-size:12px"><div style="display:flex;justify-content:space-between"><b>{fn}</b><span>Rechnung Nr. {num(r, 6)}</span></div><div style="margin:10px 0">{name(r)}<br>Beispielstrasse {r.randint(1, 99)}</div><table style="width:100%;border-collapse:collapse" border="1" cellpadding="3"><tr><th>Position</th><th>Menge</th><th>EUR</th></tr>{tr}</table><div style="text-align:right;margin-top:8px"><b>Gesamt {tot} EUR</b></div></div>"""
    if s == 1:
        tr = "".join(f"<div style='display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #ddd'><span>{a} x{b}</span><span>{x}</span></div>" for a, b, x in rows)
        return f"""<div style="font-size:12px"><div style="background:{c};color:#fff;padding:10px 7%;display:flex;justify-content:space-between"><b>{fn}</b><span>INVOICE {num(r, 5)}</span></div><div style="padding:4% 7%">{tr}<div style="text-align:right;font-size:15px;margin-top:8px"><b>Total {tot}</b></div></div></div>"""
    if s == 2:
        tr = "<br>".join(f"{a[:12]:<12} {x:>8}" for a, b, x in rows)
        return f"""<div style="width:64%;margin:6% auto;font-family:{r.choice(MONO)};font-size:11px;text-align:center;background:#fff;padding:10px;box-shadow:0 0 6px #999"><b>{fn}</b><br>Kassenbon {num(r, 5)}<br>{d(r)}<hr style="border:1px dashed #333"><div style="text-align:left;white-space:pre">{tr.replace('<br>', chr(10))}</div><hr style="border:1px dashed #333"><b>SUMME {tot}</b><br>EC-Karte ****{num(r, 4)}</div>"""
    if s == 3:
        tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{x}</td></tr>" for a, b, x in rows)
        return f"""<div style="padding:5% 6%;font-size:11px"><div style="display:flex;gap:10px"><div style="width:40px;height:40px;border-radius:50%;background:{c}"></div><b style="font-size:15px;margin-top:8px">{fn}</b></div><div style="display:flex;justify-content:space-between;margin:10px 0"><div>An:<br>{name(r)}</div><div>Datum {d(r)}<br>Kd.-Nr. {num(r, 5)}</div></div><table style="width:100%" cellpadding="3">{tr}</table><div style="margin-top:6px;color:#555">Zahlbar innerhalb 14 Tagen. IBAN DE{num(r, 20)}</div><div style="text-align:right"><b>{tot} EUR</b></div></div>"""
    qr = "".join(f"<div style='width:6px;height:6px;background:{r.choice(['#000', '#fff'])}'></div>" for _ in range(100))
    return f"""<div style="padding:5% 6%;font-size:11px"><b style="font-size:14px">PROFORMA-RECHNUNG {num(r, 5)}</b><div>{fn} &rarr; {name(r)}</div><div style="margin:8px 0;border-top:2px solid {c}">{' &middot; '.join(a for a, b, x in rows)}</div><div style="display:flex;justify-content:space-between;align-items:flex-end"><div style="width:60px;display:grid;grid-template-columns:repeat(10,6px)">{qr}</div><div><b>{tot} EUR</b><br>Zahlschein</div></div></div>"""


def vertrag(r, s):
    titel = r.choice(["Dienstvertrag", "Liefervertrag", "Rahmenvertrag", "Vertraulichkeitsvereinbarung", "Mietvertrag"])
    a, b = r.choice(FIRMEN), name(r)
    paras = [" ".join(lines(r, 2, 14)) for _ in range(r.randint(3, 5))]
    if s == 0:
        p = "".join(f"<p style='margin:5px 0'><b>&sect; {i + 1}</b> {t}</p>" for i, t in enumerate(paras))
        return f"""<div style="padding:7% 8%;font-size:11px;line-height:1.35"><div style="text-align:center;font-weight:bold;font-size:15px">{titel}</div><div style="margin:6px 0">zwischen {a} und {b}</div>{p}<div style="margin-top:14px;display:flex;justify-content:space-between"><span>______________<br>Ort, Datum</span><span style="font-family:cursive;font-size:20px">{b.split()[0]}</span></div></div>"""
    if s == 1:
        p = "".join(f"<p style='margin:4px 0'>{i + 1}.{r.randint(1, 3)} {t}</p>" for i, t in enumerate(paras))
        return f"""<div style="padding:6% 7%;font-size:10px"><b style="font-size:14px">{titel}</b><div style="column-count:2;column-gap:14px;margin-top:6px;text-align:justify">{p}{p}</div><div style="display:flex;gap:10px;margin-top:8px"><div style="flex:1;border-top:1px solid #000">Auftraggeber</div><div style="flex:1;border-top:1px solid #000">Auftragnehmer</div></div></div>"""
    if s == 2:
        f = "".join(f"<div style='margin:7px 0'>{lbl}: <span style='display:inline-block;width:60%;border-bottom:1px solid #000'>&nbsp;{v}</span></div>" for lbl, v in [("Name", b), ("Anschrift", "Musterweg 1"), ("Beginn", d(r)), ("Entgelt EUR", f"{r.randint(500, 5000)},00")])
        return f"""<div style="padding:7%;font-size:11px"><b style="font-size:14px">{titel} &ndash; Formular</b>{f}<div style="margin:8px 0">&#9744; Verlaengerung &nbsp; &#9744; Kuendigung &nbsp; &#9745; unbefristet</div><div style="margin-top:12px;border-top:1px solid #000;width:45%">Unterschrift</div></div>"""
    if s == 3:
        return f"""<div style="padding:5% 7%;font-size:10px"><div style="text-align:right;color:#555">{a}<br>Musterstrasse 1<br>{d(r)}</div><b style="font-size:13px">{titel}</b><p style="text-align:justify">{paras[0]} {paras[1]}</p><div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px"><div>__________<br>{b}</div><div style="width:50px;height:50px;border:3px double #a22;border-radius:50%;color:#a22;font-size:8px;text-align:center;padding-top:16px;transform:rotate(-12deg)">GEPRUEFT</div></div></div>"""
    p = "".join(f"<div style='margin:5px 0'><b>Artikel {i + 1}</b><br>{t}</div>" for i, t in enumerate(paras[:4]))
    return f"""<div style="padding:6% 8%;font-size:10px;font-family:serif"><div style="text-align:center;text-transform:uppercase;letter-spacing:2px">{titel}</div><hr>{p}<div style="margin-top:10px;text-align:center;color:#666">Seite 1 von {r.randint(2, 6)}</div></div>"""


def notiz(r, s):
    ls = lines(r, r.randint(4, 7))
    t = f"Besprechung {r.choice(WORDS)}"
    if s == 0:
        return f"""<div style="padding:7% 9%;font-size:12px"><b style="font-size:16px">{t} &ndash; {d(r)}</b><div style="margin:6px 0;color:#555">Teilnehmende: {name(r)}, {name(r)}</div><ul style="padding-left:18px">{''.join(f'<li>{x}</li>' for x in ls)}</ul></div>"""
    if s == 1:
        return f"""<div style="padding:8% 9%;font-family:cursive;font-size:15px;line-height:26px;background:repeating-linear-gradient(transparent 0 25px,#9cc6e8 25px 26px);height:100%;box-sizing:border-box">{t}<br>{'<br>'.join('- ' + x for x in ls[:5])}</div>"""
    if s == 2:
        tr = "".join(f"<tr><td>{r.randint(9, 17)}:{r.choice(['00', '30'])}</td><td>{x}</td><td>{name(r).split()[0]}</td></tr>" for x in ls[:5])
        return f"""<div style="padding:6%;font-size:11px"><b>Agenda &ndash; {t}</b><table style="width:100%;border-collapse:collapse;margin-top:6px" border="1" cellpadding="3"><tr><th>Zeit</th><th>Thema</th><th>Wer</th></tr>{tr}</table></div>"""
    if s == 3:
        tr = "".join(f"<div style='margin:5px 0'>{r.choice(['&#9744;', '&#9745;'])} {x}</div>" for x in ls[:6])
        return f"""<div style="padding:7% 8%;font-size:12px"><b>To-do nach dem Termin</b> <span style="color:#777">({d(r)})</span>{tr}<div style="margin-top:8px;background:#fff3b0;padding:6px;transform:rotate(-2deg);width:60%">Naechster Termin {d(r)}</div></div>"""
    return f"""<div style="padding:6% 8%;font-size:11px"><div style="color:#555;border-bottom:1px solid #ccc;padding-bottom:4px">Von: {name(r)}<br>An: Team<br>Betreff: Protokoll {t}</div><p>Hallo zusammen,</p><p>{' '.join(ls[:3])}</p><p>Gruss<br>{name(r).split()[0]}</p></div>"""


def folie(r, s):
    c = r.choice(["#2a6fdb", "#e07b00", "#2e9b5f", "#8a3ab9"])
    title = f"{r.choice(WORDS)} {r.choice(WORDS)} {r.randint(2024, 2027)}"
    if s == 0:
        bars = "".join(f"<div style='display:inline-block;width:11%;margin:0 1.5%;height:{r.randint(15, 90)}px;background:{c};vertical-align:bottom'></div>" for _ in range(6))
        return f"""<div style="height:100%;background:linear-gradient(135deg,{tint(r, 235, 255)},#fff);padding:10% 8%;box-sizing:border-box"><div style="font-size:24px;font-weight:bold;color:{c}">{title}</div><div style="font-size:13px;margin:8px 0 14px">{lines(r, 1, 8)[0]}</div><div style="height:100px;border-bottom:2px solid #888;border-left:2px solid #888;padding-left:6px">{bars}</div></div>"""
    if s == 1:
        return f"""<div style="height:100%;background:{c};color:#fff;text-align:center;padding-top:30%;box-sizing:border-box"><div style="font-size:30px;font-weight:bold">{title}</div><div style="font-size:14px;margin-top:10px">{lines(r, 1, 6)[0]}</div><div style="width:34px;height:34px;border-radius:50%;background:#fff8;margin:18px auto 0"></div></div>"""
    if s == 2:
        li = "".join(f"<div style='margin:9px 0;font-size:15px'><span style='display:inline-block;width:18px;height:18px;border-radius:50%;background:{c};vertical-align:middle;margin-right:8px'></span>{x}</div>" for x in lines(r, 3, 5))
        return f"""<div style="height:100%"><div style="background:{c};color:#fff;padding:7% 8%;font-size:22px;font-weight:bold">{title}</div><div style="padding:6% 8%">{li}</div></div>"""
    if s == 3:
        return f"""<div style="height:100%;display:flex;gap:6%;padding:10% 7%;box-sizing:border-box;align-items:center"><div style="flex:1;font-size:13px"><b style="font-size:20px;color:{c}">{title}</b><p>{lines(r, 1, 9)[0]}</p></div><div style="flex:1;height:60%;background:linear-gradient(135deg,{c},{tint(r)});border-radius:10px"></div></div>"""
    a1, a2 = r.randint(20, 50), r.randint(20, 30)
    return f"""<div style="height:100%;padding:8% 8%;box-sizing:border-box"><b style="font-size:20px;color:{c}">{title}</b><div style="display:flex;gap:16px;align-items:center;margin-top:12px"><div style="width:110px;height:110px;border-radius:50%;background:conic-gradient({c} 0 {a1}%,#e07b00 {a1}% {a1 + a2}%,#bbb {a1 + a2}% 100%)"></div><div style="font-size:12px;line-height:2">&#9632; Q1 &nbsp; &#9632; Q2 &nbsp; &#9632; Q3<br>{r.randint(10, 99)}% Wachstum</div></div></div>"""


def terminal(r, s):
    key = r.choice(["API_KEY", "TOKEN", "DB_PASSWORD", "SECRET", "AWS_SECRET_ACCESS_KEY"])
    val = num(r, 6) + "".join(r.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(10))
    fnt = r.choice(MONO)
    if s == 0:
        ls = [f"$ {r.choice(['ls -la', 'git status', 'cat config.env', 'env | grep KEY'])}"] + [f"{r.choice(WORDS).lower()}_{r.randint(1, 9)}  {r.randint(1, 999)}" for _ in range(r.randint(2, 4))] + [f"{key}={val}", "$ _"]
        return f"""<div style="height:100%;background:{r.choice(['#0c0c0c', '#1e1e2e', '#002b36'])};color:{r.choice(['#d0d0d0', '#7fff7f', '#cfe3ff'])};font-family:{fnt};font-size:12px;padding:6%;box-sizing:border-box;line-height:1.5">{'<br>'.join(ls)}</div>"""
    if s == 1:
        return f"""<div style="height:100%;background:#f6f6f6;color:#222;font-family:{fnt};font-size:12px;padding:6%;box-sizing:border-box;line-height:1.5"><span style="color:#1a7f1a">user@host</span>:<span style="color:#1a4fd0">~/projekt</span>$ echo ${key}<br>{val}<br><span style="color:#1a7f1a">user@host</span>:<span style="color:#1a4fd0">~/projekt</span>$ _</div>"""
    if s == 2:
        code = [f"{i + 1:>3}  " + t for i, t in enumerate([f"# Konfiguration {r.choice(WORDS)}", f"HOST=localhost", f"{key}={val}", f"DEBUG={r.choice(['true', 'false'])}", f"PORT={r.randint(1000, 9999)}"])]
        return f"""<div style="height:100%;background:#1f2430;color:#cdd3de;font-family:{fnt};font-size:11px;box-sizing:border-box"><div style="background:#2b3140;padding:5px 10px">&#9679; .env &nbsp;&nbsp; config.yml</div><div style="padding:8px 10px;white-space:pre;line-height:1.6">{chr(10).join(code)}</div></div>"""
    if s == 3:
        return f"""<div style="height:100%;background:#fff;color:#222;font-family:{fnt};font-size:11px;padding:6%;box-sizing:border-box;white-space:pre;line-height:1.5">{{\n  "service": "{r.choice(WORDS).lower()}",\n  "user": "admin",\n  "{key.lower()}": "{val}",\n  "retries": {r.randint(1, 5)}\n}}</div>"""
    ls = [f"[{r.randint(10, 23)}:{r.randint(10, 59)}:{r.randint(10, 59)}] {r.choice(['INFO', 'WARN', 'DEBUG'])} {r.choice(WORDS).lower()} gestartet" for _ in range(3)] + [f"[{r.randint(10, 23)}:{r.randint(10, 59)}:{r.randint(10, 59)}] DEBUG {key}={val}"]
    return f"""<div style="height:100%;background:#101820;color:#a8e6a1;font-family:{fnt};font-size:10px;padding:5%;box-sizing:border-box;line-height:1.6">{'<br>'.join(ls)}</div>"""


MAKERS = {"ausweis": ausweis, "lohnabrechnung": lohn, "kreditkarte": kredit, "rechnung": rechnung, "vertrag": vertrag,
          "besprechungsnotiz": notiz, "praesentationsfolie": folie, "terminal_mit_zugangsdaten": terminal}


def environment(r, size, body, level, script=""):
    """Foto-Umgebung; level 0.0 (mild) .. 1.0 (stark)."""
    bg = r.choice([
        f"linear-gradient({r.randint(0, 360)}deg,{tint(r, 150, 230)},{tint(r, 120, 200)})",
        f"repeating-linear-gradient({r.randint(0, 90)}deg,#c9a77a 0 7px,#bf9b6d 7px 14px)",
        f"repeating-linear-gradient(45deg,#e8e8ee 0 10px,#dcdce6 10px 20px)",
        "#3b3b40", "#f2efe8", "#8aa0b5",
    ])
    sc = r.uniform(0.62, 0.95) if level > 0.5 else r.uniform(0.8, 1.0)
    crop = r.random() < 0.35 * (0.4 + level)
    if crop:
        sc = r.uniform(1.15, 1.5)
    rot = r.uniform(-5, 5) * (0.4 + 2 * level)
    px, py = r.uniform(-14, 14) * (0.5 + level), r.uniform(-14, 14) * (0.5 + level)
    rx, ry = r.uniform(-8, 8) * (0.3 + 1.5 * level), r.uniform(-8, 8) * (0.3 + 1.5 * level)
    blur = r.choice([0, 0, 0.4, 0.8, 1.2]) * (0.5 + level)
    br = r.uniform(0.82, 1.15)
    ct = r.uniform(0.85, 1.2)
    sat = r.uniform(0.6, 1.2)
    occ = ""
    for _ in range(r.randint(0, 1 + int(level * 2))):
        kind = r.choice(["note", "bar", "finger"])
        x, y, w, h = r.randint(0, int(size * .7)), r.randint(0, int(size * .8)), r.randint(30, 80), r.randint(14, 50)
        if kind == "note":
            occ += f"<div class='occ' style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{w}px;background:#ffe45c;box-shadow:2px 2px 5px #0006;transform:rotate({r.randint(-12, 12)}deg)'></div>"
        elif kind == "bar":
            occ += f"<div class='occ' style='position:absolute;left:{x}px;top:{y}px;width:{w + 20}px;height:{h // 2 + 6}px;background:#111'></div>"
        else:
            occ += f"<div class='occ' style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{w * 2}px;border-radius:40%;background:#e0b394;opacity:.92;transform:rotate({r.randint(-40, 40)}deg)'></div>"
    noise = f"repeating-linear-gradient({r.randint(0, 179)}deg,rgba(0,0,0,{r.uniform(0.0, 0.07):.3f}) 0 1px,transparent 1px {r.randint(2, 5)}px)"
    vign = f"radial-gradient(ellipse at center,transparent 55%,rgba(0,0,0,{r.uniform(0.05, 0.35) * (0.5 + level):.2f}) 100%)"
    shadow = f"box-shadow:{r.randint(2, 10)}px {r.randint(3, 12)}px {r.randint(6, 18)}px rgba(0,0,0,.45);"
    paper = "#ffffff" if r.random() < 0.55 else tint(r, 235, 252)
    return f"""<html><head><meta charset="utf-8"></head><body style="margin:0;width:{size}px;height:{size}px;overflow:hidden;background:{bg};position:relative;font-family:'{r.choice(FONTS)}'">
<div style="position:absolute;inset:0;perspective:{r.randint(500, 900)}px;filter:blur({blur:.2f}px) brightness({br:.2f}) contrast({ct:.2f}) saturate({sat:.2f})">
<div style="position:absolute;left:{size * 0.06:.0f}px;top:{size * 0.06:.0f}px;width:{size * 0.88:.0f}px;height:{size * 0.88:.0f}px;background:{paper};{shadow}overflow:hidden;transform:translate({px:.0f}px,{py:.0f}px) rotateX({rx:.1f}deg) rotateY({ry:.1f}deg) rotate({rot:.1f}deg) scale({sc:.2f})"><div style="position:relative;width:100%;height:100%">{body}</div></div>{occ}</div>
<div style="position:absolute;inset:0;background:{noise},{vign};pointer-events:none"></div>{script}</body></html>"""


def page(cls, style, seed, size, level):
    r = random.Random(seed)
    return environment(r, size, MAKERS[cls](r, style), level)


CARD = """# Datensatz-Karte v2: Dokumenttyp -> Datenklasse (synthetisch, Verallgemeinerungstest)

- Zweck: Bildklassifizierung (Vorfilter) und **Messung der Verallgemeinerung auf unbekannte Layouts**. Klassen ({n}): {classes}
- Datenklassen-Zuordnung (ADR-0025): {mapping}
- **Layouts:** 5 grundverschiedene Vorlagen je Klasse. Training = Layouts 0-2, **Validierung = Layout 3 (im Training nie gesehen)**, **Test = Layout 4 (nie gesehen, staerkere Stoerungen)**. Die Validierungs-Genauigkeit der Plattform misst damit die Verallgemeinerung; der Test bleibt fuer eine unabhaengige Pruefung.
- Anzahl je Klasse: train {tr}, val {va}, test {te}. Seed {seed}. Foto-Umgebung (Hintergrund, Perspektive, Drehung, Zuschnitt, Verdeckungen, Schatten, Unschaerfe, Rauschen) in Stufen.
- Herkunft: vollstaendig synthetisch (Generator `tools/vision_dataset/make_dataset_v2.py`), alle Inhalte erfunden; keine echten Personen/Konten/Schluessel.
- Grenzen: weiterhin kuenstliche Vorlagen; echte Scans/Fotos koennen sich deutlich unterscheiden. Nie als alleinige Sicherung.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--train", type=int, default=400)
    ap.add_argument("--val", type=int, default=100)
    ap.add_argument("--test", type=int, default=100)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--browser", default=shutil.which("chromium") or "chromium")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    tmp = Path(tempfile.mkdtemp())
    counts = {"train": a.train, "val": a.val, "test": a.test}
    levels = {"train": 0.3, "val": 0.65, "test": 0.9}
    tasks, rows = [], []
    for ci, cls in enumerate(CLASSES):
        for split, n in counts.items():
            for i in range(n):
                style = SPLIT_STYLES[split][i % len(SPLIT_STYLES[split])]
                seed = a.seed * 7_000_003 + ci * 100_003 + {"train": 0, "val": 40_000, "test": 80_000}[split] + i
                lvl = levels[split] * random.Random(seed).uniform(0.5, 1.15)
                dd = out / split / cls
                dd.mkdir(parents=True, exist_ok=True)
                h = tmp / f"{split}_{cls}_{i}.html"
                h.write_text(page(cls, style, seed, a.size, min(1.0, lvl)), encoding="utf-8")
                p = dd / f"{cls}_{split}_{i:04d}.png"
                tasks.append((h, p, a.size, a.browser))
                rows.append((f"{split}/{cls}/{p.name}", cls, CLASSES[cls], split, style, seed))
    with ThreadPoolExecutor(a.workers) as ex:
        ok = list(ex.map(v1.render, tasks))
    shutil.rmtree(tmp, ignore_errors=True)
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datei", "klasse", "datenklasse", "split", "layout", "seed"])
        w.writerows(r for r, o in zip(rows, ok, strict=True) if o)
    (out / "DATASET_CARD.md").write_text(CARD.format(n=len(CLASSES), classes=", ".join(CLASSES), mapping=", ".join(f"{k}={v}" for k, v in CLASSES.items()), tr=a.train, va=a.val, te=a.test, seed=a.seed), encoding="utf-8")
    print(f"fertig: {sum(ok)}/{len(ok)} Bilder, Fehler: {len(ok) - sum(ok)}")
    if a.zip:
        z = out.with_suffix(".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(out))
        print("zip:", z, f"{z.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    _ = math
    main()
