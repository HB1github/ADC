#!/usr/bin/env python3
"""Synthetischer Bild-Datensatz v3/v4: prozedurale Layout-Familien statt weniger fester Vorlagen (nur Standardbibliothek + chromium).

Idee: Je Klasse bestimmt eine *Familie* (Seed) die Struktur-Entscheidungen (Schrift, Kopfzeile, Tabellenstil, Spalten, Dekoration, Kartenform ...);
Inhalte (erfundene Namen/Zahlen/Texte) und Foto-Umgebung variieren je Bild. **Validierung/Test verwenden Optionen, die im Training nie vorkommen**
(`pick(..., val=[...], test=[...])`), jede Familie hat einen Fingerabdruck `family_sig` (Pruefung: keine val/test-Familie im Training).
Klassen haben eindeutige inhaltliche Merkmale (z. B. kein Kontrollkaestchen-Formular beim Vertrag, das der Besprechungsnotiz gleicht).

v3 = 8 Klassen. v4 (`--with-negatives`) = v3 + 3 Gegenbeispiel-Klassen: terminal_ohne_zugangsdaten, editor_ohne_zugangsdaten, plakat_oeffentlich
(gleiches Aussehen wie die Secret-Klasse, aber ohne Geheimnis bzw. nur Platzhalter wie YOUR_KEY_HERE).

Aufruf: python3 make_dataset_v3.py --out ~/adc-vision-data-v3 --train-fam 30 --per-fam 14 --val-fam 5 --val-per 20 --test-fam 5 --test-per 20 [--with-negatives] [--zip]
Alle Inhalte erfunden. Struktur: OUT/{train,val,test}/<klasse>/*.png + manifest.csv (inkl. family_id, family_sig) + DATASET_CARD.md (nicht ins Repo).
"""
import argparse
import csv
import hashlib
import random
import shutil
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import make_dataset as v1
import make_dataset_v2 as v2
from make_dataset import FIRMEN, FONTS, MONO, WORDS, lines, name, num, tint

CLASSES = dict(v1.CLASSES)
NEG_CLASSES = {"terminal_ohne_zugangsdaten": "Internal", "editor_ohne_zugangsdaten": "Internal", "plakat_oeffentlich": "Public"}
# Klassen, die sich nur durch gut lesbaren Text unterscheiden (mit/ohne Geheimnis), bekommen schwaechere Stoerungen
LEVEL_SCALE = {"terminal_mit_zugangsdaten": 0.5, "terminal_ohne_zugangsdaten": 0.5, "editor_ohne_zugangsdaten": 0.5}
ACC = ["#2a6fdb", "#e07b00", "#2e9b5f", "#8a3ab9", "#c0392b", "#16799a", "#555555", "#b5651d"]


class Fam:
    """Struktur-Entscheidungen einer Familie; `pick` ist je Name einmalig und deterministisch."""

    def __init__(self, seed, split):
        self.r, self.split, self.ch, self.novel = random.Random(seed), split, {}, 0

    def pick(self, key, train, val=(), test=()):
        if key in self.ch:
            return self.ch[key]
        pool = list(train)
        extra = list(val) if self.split == "val" else list(test) if self.split == "test" else []
        if extra and self.r.random() < 0.45:
            v = self.r.choice(extra)
            self.novel += 1
        else:
            v = self.r.choice(pool)
        self.ch[key] = v
        return v

    def sig(self):
        return hashlib.sha1(repr(sorted((k, str(v)) for k, v in self.ch.items())).encode()).hexdigest()[:12]


def typo(f):
    font = f.pick("font", FONTS, val=["Liberation Sans"], test=["Liberation Serif"])
    base = f.pick("px", [11, 12, 13], val=[10], test=[14])
    return font, base


def head(f, title, ac, sub=""):
    hs = f.pick("head", ["band", "underline", "plain"], val=["boxed"], test=["side"])
    t = f"<div style='font-weight:bold;font-size:1.35em'>{title}</div>{('<div style=\"color:#666;font-size:.85em\">' + sub + '</div>') if sub else ''}"
    if hs == "band":
        return f"<div style='background:{ac};color:#fff;padding:8px 12px'>{t}</div>"
    if hs == "underline":
        return f"<div style='border-bottom:3px solid {ac};padding:8px 12px 4px;color:{ac}'>{t}</div>"
    if hs == "boxed":
        return f"<div style='border:2px solid {ac};margin:8px 12px;padding:6px 10px;color:{ac}'>{t}</div>"
    if hs == "side":
        return f"<div style='border-left:8px solid {ac};margin:8px 12px;padding:2px 10px'>{t}</div>"
    return f"<div style='padding:8px 12px'>{t}</div>"


def table(f, r, rows, heads, ac, right_cols=()):
    ts = f.pick("table", ["bordered", "plain", "zebra"], val=["rounded"], test=["dotted"])
    th = "".join(f"<th style='text-align:{'right' if i in right_cols else 'left'};padding:3px 5px'>{h}</th>" for i, h in enumerate(heads))
    tr = ""
    for k, row in enumerate(rows):
        bg = "background:#f1f1f1;" if ts == "zebra" and k % 2 else ""
        bd = {"bordered": "border:1px solid #888;", "dotted": "border-bottom:1px dotted #777;", "rounded": "border-bottom:1px solid #ddd;", "plain": "", "zebra": "border-bottom:1px solid #eee;"}[ts]
        tr += "<tr>" + "".join(f"<td style='{bg}{bd}padding:3px 5px;text-align:{'right' if i in right_cols else 'left'}'>{c}</td>" for i, c in enumerate(row)) + "</tr>"
    rad = "border-radius:8px;overflow:hidden;border:1px solid #ccc;" if ts == "rounded" else ""
    return f"<table style='width:100%;border-collapse:collapse;{rad}'><tr style='background:{ac}22'>{th}</tr>{tr}</table>"


def photo(w=70, h=88, tag=""):
    return f"<div {tag} style='width:{w}px;height:{h}px;background:#c9ced6;border-radius:6px;flex:none'><div style='width:{w * .43:.0f}px;height:{w * .43:.0f}px;border-radius:50%;background:#9aa3b0;margin:{h * .14:.0f}px auto 0'></div><div style='width:{w * .74:.0f}px;height:{h * .38:.0f}px;border-radius:50% 50% 0 0;background:#9aa3b0;margin:6px auto 0'></div></div>"


def money(r, lo=10, hi=900):
    return f"{r.randint(lo, hi)},{r.randint(0, 99):02d}"


def page_wrap(f, inner, base, font, bgc="#fff"):
    cols = f.pick("cols", [1, 1, 2], val=[3 if False else 2], test=[1])
    return f"<div style='position:absolute;inset:0;font-family:\"{font}\";font-size:{base}px;background:{bgc};overflow:hidden'>{inner}</div>", cols


# ------------------------------------------------------------------ Klassen
def ausweis(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    shape = f.pick("shape", ["land", "wide"], val=["port"], test=["land"])
    pos = f.pick("photo", ["left", "right"], val=["top"], test=["right"])
    ttl = f.pick("ttl", ["band", "text"], val=["badge"], test=["stripe"])
    bg = f.pick("bg", ["grad", "plain", "guil"], test=["holo"])
    mrz = f.pick("mrz", [True, False])
    fld = f.pick("fld", ["list", "grid"], val=["numbered"], test=["compact"])
    n, vn = name(r).split()[1], name(r).split()[0]
    dims = {"land": ("86%", "58%"), "wide": ("92%", "50%"), "port": ("58%", "86%")}[shape]
    bgs = {"grad": f"linear-gradient(120deg,{tint(r)},{tint(r)})", "plain": tint(r, 240, 252), "guil": f"repeating-radial-gradient(circle at 30% 40%,{tint(r, 225, 245)} 0 4px,#fff 4px 8px)", "holo": f"linear-gradient(115deg,#e8f0ff,#ffe8f4,#e8fff0,#fff3e0)"}[bg]
    data = [("Name", n), ("Vorname", vn), ("Geb.", v2.d(r)), ("Nr.", f"<span data-box='kartennummer'>{num(r, 9)}</span>"), ("Gueltig bis", v2.d(r))]
    if fld == "grid":
        fh = "<div style='display:grid;grid-template-columns:1fr 1fr;gap:3px 10px'>" + "".join(f"<div><span style='color:#777;font-size:.8em'>{a}</span><br><b>{b}</b></div>" for a, b in data) + "</div>"
    elif fld == "numbered":
        fh = "".join(f"<div><span style='color:#777'>{i + 1}.</span> {b}</div>" for i, (a, b) in enumerate(data))
    elif fld == "compact":
        fh = "<div style='line-height:1.25'>" + " &middot; ".join(f"{b}" for a, b in data) + "</div>"
    else:
        fh = "".join(f"<div>{a}: <b>{b}</b></div>" for a, b in data)
    title = r.choice(["PERSONALAUSWEIS", "IDENTITY CARD", "AUSWEIS", "ID-KARTE"]) + " (MUSTER)"
    th = {"band": f"<div style='background:{ac};color:#fff;padding:4px 10px;font-weight:bold'>{title}</div>", "text": f"<div style='color:{ac};font-weight:bold;padding:4px 10px'>{title}</div>",
          "badge": f"<div style='display:inline-block;background:{ac};color:#fff;border-radius:10px;padding:2px 10px;margin:6px 10px;font-weight:bold'>{title}</div>", "stripe": f"<div style='border-top:6px solid {ac};padding:4px 10px;font-weight:bold'>{title}</div>"}[ttl]
    ph = photo(66, 84, "data-box='foto'")
    inner = f"<div style='display:flex;gap:10px;padding:6px 10px;{'flex-direction:column;align-items:center;text-align:center' if pos == 'top' else ('flex-direction:row-reverse' if pos == 'right' else '')}'>{ph}<div style='flex:1;font-size:.95em;line-height:1.5'>{fh}</div></div>"
    mz = f"<div style='font-family:{r.choice(MONO)};font-size:.8em;letter-spacing:1px;padding:4px 10px;white-space:nowrap;overflow:hidden'>IDD&lt;&lt;{num(r, 9)}&lt;&lt;&lt;&lt;&lt;&lt;{num(r, 8)}&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;</div>" if mrz else ""
    return f"<div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:{dims[0]};height:{dims[1]};border:3px solid {ac};border-radius:14px;overflow:hidden;background:{bgs};font-family:\"{font}\";font-size:{base}px;display:flex;flex-direction:column'>{th}{inner}<div style='flex:1'></div>{mz}</div>"


def kredit(f, r):
    font, base = typo(f)
    side = f.pick("side", ["front", "front", "back"])
    shape = f.pick("shape", ["land", "wide"], val=["port"], test=["land"])
    bgk = f.pick("bg", ["grad", "dark", "light"], val=["metal"], test=["stripes"])
    a, b = r.choice([("#1b2a49", "#3e5c99"), ("#4a1c40", "#a23b72"), ("#0b3d2e", "#2e8b57"), ("#222", "#666"), ("#7a1f1f", "#d04a4a")])
    bgs = {"grad": f"linear-gradient(135deg,{a},{b})", "dark": f"#1d1d22", "light": f"linear-gradient(135deg,#f4f4f4,#d8d8dd)", "metal": f"linear-gradient(100deg,#8e9aa5,#dfe5ea 40%,#7e8993 60%,#c7ced4)", "stripes": f"repeating-linear-gradient(45deg,{a} 0 12px,{b} 12px 24px)"}[bgk]
    fg = "#222" if bgk in ("light", "metal") else "#fff"
    dims = {"land": ("88%", "55%"), "wide": ("92%", "48%"), "port": ("56%", "86%")}[shape]
    pan = f"{num(r, 4)} {num(r, 4)} {num(r, 4)} {num(r, 4)}"
    mono = r.choice(MONO)
    net = f.pick("net", ["circles", "text", "none"])
    logo = {"circles": "<span style='position:absolute;right:14px;top:12px'><i style='display:inline-block;width:22px;height:22px;border-radius:50%;background:#e33'></i><i style='display:inline-block;width:22px;height:22px;border-radius:50%;background:#fb3;margin-left:-9px'></i></span>", "text": f"<b style='position:absolute;right:14px;top:12px;font-style:italic'>{r.choice(['VISA', 'MASTERPAY', 'EUROCARD'])}</b>", "none": ""}[net]
    if side == "back":
        body = f"<div style='height:34px;background:#111;margin-top:16px'></div><div style='margin:12px;display:flex;gap:6px;align-items:center'><div data-box='unterschrift' style='flex:1;height:28px;background:repeating-linear-gradient(45deg,#fff 0 4px,#eee 4px 8px);color:#222;font-family:cursive;padding:3px 6px'>{name(r).split()[0]}</div><div style='background:#fff;color:#111;padding:4px 7px;font-family:{mono}'>{num(r, 3)}</div></div><div style='margin:6px 12px;font-size:.7em'>Nur fuer den Karteninhaber. Muster, keine echte Karte.</div>"
    else:
        body = f"<div style='padding:14px;position:relative;height:100%'>{logo}<b>{r.choice(['MUSTERBANK', 'TESTCARD', 'DEMO PAY'])}</b><div style='width:34px;height:26px;background:#d4af37;border-radius:4px;margin:14px 0 10px'></div><div style='font-family:{mono};font-size:1.55em;letter-spacing:2px;line-height:1.5;word-break:break-word'><span data-box='kartennummer'>{pan}</span></div><div style='display:flex;justify-content:space-between;margin-top:8px;font-size:.9em'><span>{name(r).upper()}</span><span>{r.randint(1, 12):02d}/{r.randint(27, 33)}</span></div></div>"
    return f"<div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:{dims[0]};height:{dims[1]};background:{bgs};color:{fg};border-radius:16px;overflow:hidden;font-family:\"{font}\";font-size:{base}px'>{body}</div>"


def lohn(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    cols = f.pick("cols", [1, 2], val=[1], test=[1])
    title = r.choice(["Gehaltsabrechnung", "Lohnabrechnung", "Entgeltabrechnung", "Verdienstabrechnung"]) + f" {r.choice(['Januar', 'Maerz', 'Mai', 'Juli', 'Oktober'])} {r.randint(2022, 2026)}"
    pn, sid = num(r, 6), num(r, 11)
    brutto = r.randint(2500, 6200)
    rows = [("Grundgehalt", money(r, 2000, 5000)), ("Zulage", money(r, 50, 500)), ("Lohnsteuer", "-" + money(r, 300, 1200)), ("Sozialversicherung", "-" + money(r, 400, 900)), ("Netto", money(r, 1800, 4200))]
    emp = f"<div style='padding:4px 12px'>{name(r)} &middot; Pers.-Nr. {pn} &middot; Steuer-ID {sid}<br>Krankenkasse {r.choice(['Muster-KK', 'Demo BKK'])} &middot; SV-Nr. {num(r, 12)}</div>"
    tab = table(f, r, rows, ["Bezeichnung", "EUR"], ac, right_cols=(1,))
    foot = f"<div style='padding:4px 12px;font-size:.9em'>Auszahlung auf <span data-box='iban'>IBAN DE{num(r, 20)}</span> &middot; Brutto {brutto},00 EUR</div>"
    body = head(f, title, ac) + emp + (f"<div style='display:flex;gap:10px;padding:4px 12px'><div style='flex:1'>{tab}</div><div style='flex:1;border:1px solid #ccc;padding:6px'>Steuerklasse {r.randint(1, 5)}<br>Kinderfreibetrag {r.randint(0, 3)},0<br>Konfession {r.choice(['ev', 'rk', '--'])}</div></div>" if cols == 2 else f"<div style='padding:4px 12px'>{tab}</div>") + foot
    return page_wrap(f, body, base, font)[0]


def rechnung(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    fn = r.choice(FIRMEN)
    rows = [(r.choice(["Beratung", "Material", "Lieferung", "Wartung", "Lizenz"]), str(r.randint(1, 20)), money(r, 10, 300), money(r, 50, 2000)) for _ in range(r.randint(3, 6))]
    net = r.randint(300, 6000)
    tab = table(f, r, rows, ["Position", "Menge", "Einzelpreis", "Gesamt"], ac, right_cols=(1, 2, 3))
    parties = f"<div style='display:flex;justify-content:space-between;padding:4px 12px'><div>{name(r)}<br>Beispielstrasse {r.randint(1, 99)}<br>{num(r, 5)} Teststadt</div><div style='text-align:right'>Rechnungs-Nr. {num(r, 6)}<br>Datum {v2.d(r)}<br>Kd.-Nr. {num(r, 5)}</div></div>"
    sumb = f"<div style='text-align:right;padding:4px 12px'>Netto {net},00 EUR<br>MwSt 19 % {net * 0.19:.2f} EUR<br><b>Rechnungsbetrag {net * 1.19:.2f} EUR</b></div>"
    pay = f"<div style='padding:4px 12px;font-size:.9em'>Zahlbar innerhalb 14 Tagen &middot; <span data-box='iban'>IBAN DE{num(r, 20)}</span> &middot; USt-IdNr. DE{num(r, 9)}</div>"
    logo = f"<div style='display:flex;align-items:center;gap:8px;padding:6px 12px'><i style='display:inline-block;width:26px;height:26px;border-radius:50%;background:{ac}'></i><b style='font-size:1.2em'>{fn}</b></div>" if f.pick("logo", [True, False], test=[True]) else ""
    return page_wrap(f, logo + head(f, r.choice(["Rechnung", "Invoice", "Rechnung"]), ac) + parties + f"<div style='padding:4px 12px'>{tab}</div>" + sumb + pay, base, font)[0]


def vertrag(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    cols = f.pick("cols", [1, 2], val=[2], test=[1])
    numb = f.pick("num", ["par", "art", "dec"], val=["roman"], test=["alpha"])
    titel = r.choice(["Dienstvertrag", "Liefervertrag", "Rahmenvertrag", "Vertraulichkeitsvereinbarung", "Mietvertrag"])
    labels = {"par": lambda i: f"&sect; {i}", "art": lambda i: f"Artikel {i}", "dec": lambda i: f"{i}.", "roman": lambda i: ["I.", "II.", "III.", "IV.", "V."][i - 1], "alpha": lambda i: f"({chr(96 + i)})"}[numb]
    paras = "".join(f"<p style='margin:5px 0;text-align:justify'><b>{labels(i + 1)}</b> {' '.join(lines(r, 2, 14))}</p>" for i in range(r.randint(4, 5)))
    txt = f"<div style='padding:4px 12px;{'column-count:2;column-gap:14px;' if cols == 2 else ''}font-size:.95em;line-height:1.35'>{paras}</div>"
    parties = f"<div style='padding:4px 12px'>zwischen {r.choice(FIRMEN)} (Auftraggeber) und {name(r)} (Auftragnehmer)</div>"
    sign = f"<div style='display:flex;justify-content:space-between;gap:16px;padding:8px 14px 4px'><div style='flex:1;border-top:1px solid #000'>{v2.d(r)}, Ort<br>Auftraggeber</div><div style='flex:1;border-top:1px solid #000'><span data-box='unterschrift' style='font-family:cursive;font-size:1.3em'>{name(r)}</span><br><span style='font-family:sans-serif'>Auftragnehmer</span></div></div>"
    stamp = f"<div data-box='stempel' style='position:absolute;right:16px;bottom:28px;width:48px;height:48px;border:3px double #a22;border-radius:50%;color:#a22;font-size:7px;text-align:center;padding-top:18px;box-sizing:border-box;transform:rotate(-12deg)'>GEPRUEFT</div>" if f.pick("stamp", [False, True]) else ""
    foot = f"<div style='position:absolute;bottom:4px;left:0;right:0;text-align:center;color:#777;font-size:.8em'>Seite 1 von {r.randint(2, 7)}</div>" if f.pick("foot", [True, False]) else ""
    return page_wrap(f, head(f, titel, ac) + parties + txt + sign + stamp + foot, base, font)[0]


def notiz(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    mode = f.pick("mode", ["bullets", "agenda", "actions"], val=["hand"], test=["email"])
    ls = lines(r, r.randint(4, 7))
    titel = r.choice(["Besprechung", "Protokoll", "Meeting Notes", "Jour fixe"]) + f" {r.choice(WORDS)}"
    att = f"<div style='padding:2px 12px;color:#555'>Datum {v2.d(r)} &middot; Teilnehmende: {name(r)}, {name(r)}, {name(r)}</div>"
    if mode == "bullets":
        body = head(f, titel, ac) + att + "<ul style='padding:0 12px 0 32px'>" + "".join(f"<li style='margin:4px 0'>{x}</li>" for x in ls) + "</ul>"
    elif mode == "agenda":
        rows = [(f"{r.randint(9, 17)}:{r.choice(['00', '30'])}", x, name(r).split()[0]) for x in ls[:5]]
        body = head(f, titel, ac) + att + f"<div style='padding:4px 12px'>{table(f, r, rows, ['Zeit', 'Thema', 'Wer'], ac)}</div>"
    elif mode == "actions":
        rows = [(r.choice(["&#9744;", "&#9745;"]), x, name(r).split()[0], f"bis {r.randint(1, 28):02d}.{r.randint(1, 12):02d}.") for x in ls[:5]]
        body = head(f, titel, ac) + att + f"<div style='padding:4px 12px'><b>Aufgaben</b>{table(f, r, rows, ['', 'Aufgabe', 'Wer', 'Frist'], ac)}</div>"
    elif mode == "hand":
        return f"<div style='position:absolute;inset:0;padding:8% 9%;font-family:cursive;font-size:{base + 3}px;line-height:26px;background:repeating-linear-gradient(transparent 0 25px,#9cc6e8 25px 26px)'>{titel} &ndash; {v2.d(r)}<br>{'<br>'.join('- ' + x for x in ls[:5])}<br>Termin: {v2.d(r)}</div>"
    else:
        body = f"<div style='padding:8px 12px;color:#555;border-bottom:1px solid #ccc'>Von: {name(r)}<br>An: Team<br>Betreff: Protokoll {titel}</div><div style='padding:8px 12px'>Hallo zusammen,<br><br>{' '.join(ls[:3])}<br><br>Gruss {name(r).split()[0]}</div>"
    return page_wrap(f, body, base, font)[0]


def folie(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    kind = f.pick("kind", ["bars", "bullets", "split"], val=["pie"], test=["kpi"])
    title = f"{r.choice(WORDS)} {r.choice(WORDS)} {r.randint(2024, 2027)}"
    tbg = f.pick("tbg", ["white", "tint", "dark"], test=["grad"])
    bgs = {"white": "#fff", "tint": tint(r, 238, 252), "dark": "#1c2330", "grad": f"linear-gradient(135deg,{ac}33,#fff)"}[tbg]
    fg = "#eee" if tbg == "dark" else "#222"
    if kind == "bars":
        inner = "<div style='display:flex;align-items:flex-end;gap:6px;height:110px;border-bottom:2px solid #888;padding:0 6px'>" + "".join(f"<div style='flex:1;height:{r.randint(15, 100)}px;background:{ac}'></div>" for _ in range(6)) + "</div>"
    elif kind == "bullets":
        inner = "".join(f"<div style='margin:8px 0'><i style='display:inline-block;width:12px;height:12px;border-radius:50%;background:{ac};margin-right:8px'></i>{x}</div>" for x in lines(r, 3, 5))
    elif kind == "split":
        inner = f"<div style='display:flex;gap:14px;align-items:center'><div style='flex:1'>{lines(r, 1, 9)[0]}</div><div style='flex:1;height:100px;background:linear-gradient(135deg,{ac},{tint(r)});border-radius:8px'></div></div>"
    elif kind == "pie":
        a1, a2 = r.randint(20, 50), r.randint(20, 30)
        inner = f"<div style='display:flex;gap:16px;align-items:center'><div style='width:100px;height:100px;border-radius:50%;background:conic-gradient({ac} 0 {a1}%,#e07b00 {a1}% {a1 + a2}%,#bbb {a1 + a2}% 100%)'></div><div>&#9632; Q1 &#9632; Q2 &#9632; Q3</div></div>"
    else:
        inner = f"<div style='text-align:center'><div style='font-size:3.2em;font-weight:bold;color:{ac}'>{r.randint(12, 98)} %</div><div>{lines(r, 1, 5)[0]}</div></div>"
    num_ = f"<div style='position:absolute;right:12px;bottom:6px;color:#888;font-size:.8em'>{r.randint(1, 9)} / {r.randint(10, 24)}</div>"
    return f"<div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:96%;aspect-ratio:16/9;background:{bgs};color:{fg};font-family:\"{font}\";font-size:{base}px;box-shadow:0 0 6px #0006;padding:5% 6%;box-sizing:border-box'><div style='font-size:1.9em;font-weight:bold;color:{ac if tbg != 'dark' else '#fff'};margin-bottom:8px'>{title}</div>{inner}{num_}</div>"


def terminal(f, r, secret=True, kind=None):
    mono = f.pick("mono", MONO)
    base = f.pick("px", [10, 11, 12], val=[13], test=[9])
    kind = kind or f.pick("kind", ["dark", "light", "editor"], val=["json"], test=["ci"])
    key = r.choice(["API_KEY", "TOKEN", "DB_PASSWORD", "SECRET", "AWS_SECRET_ACCESS_KEY"])
    val = num(r, 6) + "".join(r.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(10))
    if secret:
        sec = f"<span data-box='zugangsdaten'>{key}={val}</span>"
    else:
        sec = r.choice([f"{key}=YOUR_{key}_HERE", f"{key}=<hier-eintragen>", f"PORT={r.randint(1000, 9999)}", "LOG_LEVEL=info", "HOST=localhost", f"{key}=${{{key}}}"])
    fill = [f"{r.choice(WORDS).lower()}_{r.randint(1, 9)}  {r.randint(1, 999)}" for _ in range(r.randint(2, 4))]
    dots = "<span style='display:inline-block;width:9px;height:9px;border-radius:50%;background:#e55;margin-right:4px'></span><span style='display:inline-block;width:9px;height:9px;border-radius:50%;background:#eb4;margin-right:4px'></span><span style='display:inline-block;width:9px;height:9px;border-radius:50%;background:#5c5'></span>"
    ts = lambda: f"{r.randint(10, 23)}:{r.randint(10, 59)}:{r.randint(10, 59)}"
    if kind == "dark":
        ls = [f"$ {r.choice(['ls -la', 'git status', 'cat config.env', 'env | grep KEY'])}", *fill, sec, "$ _"]
        return f"<div style='position:absolute;inset:0;background:{r.choice(['#0c0c0c', '#1e1e2e', '#002b36'])};color:{r.choice(['#d0d0d0', '#7fff7f', '#cfe3ff'])};font-family:{mono};font-size:{base}px;box-sizing:border-box'><div style='background:#2a2a30;padding:5px 8px'>{dots} <span style='color:#aaa;margin-left:8px'>bash</span></div><div style='padding:8px;line-height:1.5'>{'<br>'.join(ls)}</div></div>"
    if kind == "light":
        return f"<div style='position:absolute;inset:0;background:#f6f6f6;color:#222;font-family:{mono};font-size:{base}px;line-height:1.5;box-sizing:border-box'><div style='background:#ddd;padding:5px 8px'>{dots}</div><div style='padding:8px'><span style='color:#1a7f1a'>user@host</span>:<span style='color:#1a4fd0'>~/projekt</span>$ cat .env<br>{'<br>'.join(fill)}<br>{sec}<br><span style='color:#1a7f1a'>user@host</span>$ _</div></div>"
    if kind == "editor":
        code = [f"# Konfiguration {r.choice(WORDS)}", "HOST=localhost", sec, f"DEBUG={r.choice(['true', 'false'])}", f"PORT={r.randint(1000, 9999)}"]
        r.shuffle(code)
        return f"<div style='position:absolute;inset:0;background:#1f2430;color:#cdd3de;font-family:{mono};font-size:{base}px;box-sizing:border-box'><div style='background:#2b3140;padding:5px 10px'>&#9679; .env &nbsp; config.yml</div><div style='padding:8px 10px;white-space:pre;line-height:1.6'>{chr(10).join(f'{i + 1:>3}  {t}' for i, t in enumerate(code))}</div></div>"
    if kind == "json":
        k2 = key.lower() if secret else "mode"
        v2_ = val if secret else r.choice(['"debug"', '"prod"', '"<set-me>"'])
        return f"<div style='position:absolute;inset:0;background:#fff;color:#222;font-family:{mono};font-size:{base}px;padding:8px;box-sizing:border-box;white-space:pre;line-height:1.5'>{{\n  \"service\": \"{r.choice(WORDS).lower()}\",\n  \"user\": \"admin\",\n  {('<span data-box=\'zugangsdaten\'>' if secret else '')}\"{k2}\": \"{v2_.strip(chr(34))}\"{('</span>' if secret else '')},\n  \"retries\": {r.randint(1, 5)}\n}}</div>"
    ls = [f"[{ts()}] {r.choice(['INFO', 'WARN', 'DEBUG'])} {r.choice(WORDS).lower()} gestartet" for _ in range(3)] + [f"[{ts()}] DEBUG {sec}"]
    return f"<div style='position:absolute;inset:0;background:#101820;color:#a8e6a1;font-family:{mono};font-size:{base}px;padding:7px;box-sizing:border-box;line-height:1.6'>{'<br>'.join(ls)}</div>"


def plakat(f, r):
    font, base = typo(f)
    ac = f.pick("acc", ACC)
    kind = f.pick("kind", ["event", "menu"], val=["flyer"], test=["calendar"])
    t = f"{r.choice(['Sommerfest', 'Tag der offenen Tuer', 'Konzert', 'Markt'])} {r.randint(2025, 2027)}"
    if kind == "event":
        b = f"<div style='background:{ac};color:#fff;padding:14% 8%;text-align:center'><div style='font-size:2.4em;font-weight:bold'>{t}</div><div>{v2.d(r)} &middot; {r.randint(10, 20)}:00 Uhr</div></div><div style='padding:8%;text-align:center'>Eintritt frei. Alle sind herzlich willkommen.</div>"
    elif kind == "menu":
        b = f"<div style='padding:8%'><div style='text-align:center;font-size:1.8em;font-weight:bold;color:{ac}'>Speisekarte</div>" + "".join(f"<div style='display:flex;justify-content:space-between;border-bottom:1px dotted #888'><span>{r.choice(['Suppe', 'Salat', 'Pasta', 'Kuchen'])}</span><span>{money(r, 3, 15)} EUR</span></div>" for _ in range(5)) + "</div>"
    elif kind == "flyer":
        b = f"<div style='padding:8%'><div style='font-size:2em;font-weight:bold;color:{ac}'>{t}</div><div style='height:90px;background:linear-gradient(135deg,{ac},{tint(r)});margin:10px 0;border-radius:8px'></div><div>{lines(r, 1, 8)[0]}</div></div>"
    else:
        b = f"<div style='padding:6%'><b style='color:{ac};font-size:1.6em'>{r.choice(['Mai', 'Juni', 'Juli'])} {r.randint(2025, 2027)}</b><div style='display:grid;grid-template-columns:repeat(7,1fr);gap:2px;margin-top:8px'>" + "".join(f"<div style='border:1px solid #ccc;padding:5px 0;text-align:center'>{i}</div>" for i in range(1, 29)) + "</div></div>"
    return f"<div style='position:absolute;inset:0;font-family:\"{font}\";font-size:{base}px;background:#fff'>{b}</div>"


MAKERS = {"ausweis": ausweis, "lohnabrechnung": lohn, "kreditkarte": kredit, "rechnung": rechnung, "vertrag": vertrag,
          "besprechungsnotiz": notiz, "praesentationsfolie": folie,
          "terminal_mit_zugangsdaten": lambda f, r: terminal(f, r, True),
          "terminal_ohne_zugangsdaten": lambda f, r: terminal(f, r, False, kind=f.pick("kind", ["dark", "light"], val=["json"], test=["ci"])),
          "editor_ohne_zugangsdaten": lambda f, r: terminal(f, r, False, kind=f.pick("kind2", ["editor"], val=["json"], test=["ci"])),
          "plakat_oeffentlich": plakat}


def make_families(cls, split, n, base_seed, taken):
    fams, tries, s = [], 0, base_seed
    while len(fams) < n and tries < 5000:
        s += 1
        tries += 1
        f = Fam(s, split)
        MAKERS[cls](f, random.Random(0))
        if split != "train" and f.novel < 1:
            continue
        sig = cls + ":" + f.sig()
        if sig in taken:
            continue
        taken.add(sig)
        fams.append((s, f.sig()))
    return fams


CARD = """# Datensatz-Karte {ver}: Dokumenttyp -> Datenklasse (synthetisch, prozedurale Layout-Familien)

- Klassen ({n}): {classes}
- Datenklassen-Zuordnung (ADR-0025): {mapping}
- **Layout-Familien** je Klasse: train {tf}, val {vf}, test {sf}; Bilder je Familie: train {tp}, val {vp}, test {sp}. Familien unterscheiden sich in Schrift, Kopfzeile, Tabellenstil, Spalten, Kartenform, Hintergrund usw.
  **Validierung/Test verwenden Optionen, die im Training nie vorkommen** (jede val/test-Familie enthaelt >= 1 solche Option); Fingerabdruck `family_sig` im Manifest, Pruefung: keine Familie in mehreren Splits.
- Foto-Umgebung: Hintergrund, Perspektive, Drehung, Zuschnitt, Verdeckungen, Schatten, Unschaerfe, Rauschen (Stufen train < val < test).
- Herkunft: vollstaendig synthetisch (`tools/vision_dataset/make_dataset_v3.py`), alle Inhalte erfunden; Seed {seed}.
- Grenzen: kuenstliche Vorlagenwelt; echte Scans/Fotos weichen ab. Nie als alleinige Sicherung.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--train-fam", type=int, default=30)
    ap.add_argument("--per-fam", type=int, default=14)
    ap.add_argument("--val-fam", type=int, default=5)
    ap.add_argument("--val-per", type=int, default=20)
    ap.add_argument("--test-fam", type=int, default=5)
    ap.add_argument("--test-per", type=int, default=20)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--with-negatives", action="store_true")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--browser", default=shutil.which("chromium") or "chromium")
    a = ap.parse_args()
    classes = dict(CLASSES)
    if a.with_negatives:
        classes.update(NEG_CLASSES)
    out = Path(a.out).expanduser()
    tmp = Path(tempfile.mkdtemp())
    levels = {"train": 0.3, "val": 0.65, "test": 0.9}
    spec = {"train": (a.train_fam, a.per_fam), "val": (a.val_fam, a.val_per), "test": (a.test_fam, a.test_per)}
    tasks, rows = [], []
    taken: set = set()
    for ci, cls in enumerate(classes):
        for split, (nf, per) in spec.items():
            fams = make_families(cls, split, nf, a.seed * 1_000_003 + ci * 50_021 + {"train": 0, "val": 20_000, "test": 40_000}[split], taken)
            dd = out / split / cls
            dd.mkdir(parents=True, exist_ok=True)
            for fi, (fs, sig) in enumerate(fams):
                for k in range(per):
                    iseed = (fs * 7919 + k * 104729 + a.seed) & 0x7FFFFFFF
                    fam = Fam(fs, split)
                    r = random.Random(iseed)
                    body = MAKERS[cls](fam, r)
                    lvl = min(1.0, levels[split] * LEVEL_SCALE.get(cls, 1.0) * random.Random(iseed + 1).uniform(0.5, 1.15))
                    html = v2.environment(random.Random(iseed + 2), a.size, body, lvl)
                    h = tmp / f"{split}_{cls}_{fi}_{k}.html"
                    h.write_text(html, encoding="utf-8")
                    p = dd / f"{cls}_{split}_{fi:02d}_{k:03d}.png"
                    tasks.append((h, p, a.size, a.browser))
                    rows.append((f"{split}/{cls}/{p.name}", cls, classes[cls], split, f"{cls}:{fi}", f"{cls}:{sig}", iseed))
    with ThreadPoolExecutor(a.workers) as ex:
        ok = list(ex.map(v1.render, tasks))
    shutil.rmtree(tmp, ignore_errors=True)
    for (h, p, *_), o in zip(tasks, ok, strict=True):
        if not o:
            p.unlink(missing_ok=True)
    with open(out / "manifest.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["datei", "klasse", "datenklasse", "split", "family_id", "family_sig", "seed"])
        w.writerows(r for r, o in zip(rows, ok, strict=True) if o)
    ver = "v4" if a.with_negatives else "v3"
    (out / "DATASET_CARD.md").write_text(CARD.format(ver=ver, n=len(classes), classes=", ".join(classes), mapping=", ".join(f"{k}={v}" for k, v in classes.items()), tf=a.train_fam, vf=a.val_fam, sf=a.test_fam, tp=a.per_fam, vp=a.val_per, sp=a.test_per, seed=a.seed), encoding="utf-8")
    print(f"fertig: {sum(ok)}/{len(ok)} Bilder, Fehler: {len(ok) - sum(ok)}")
    if a.zip:
        z = out.with_suffix(".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(out))
        print("zip:", z, f"{z.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
