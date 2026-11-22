#!/usr/bin/env python3
"""Rollenspezifische Modelltests (lokal, Ollama, nur Standardbibliothek). Automatisch bewertet, **kein fremder Code wird ausgefuehrt**.

F2 Antworten mit Quellen (RAG-Kontext im Prompt, auch nicht beantwortbare Fragen -> "weiss ich nicht"), F4 Code lesen (Ausgabe vorhersagen),
F5 Zahlen/Tabellen (Rechnen). Testsaetze deterministisch aus Seeds erzeugt (Dev-Saetze, nicht versiegelt); alles erfundene Daten.

Aufruf: python3 bench_roles.py MODELL [--host http://127.0.0.1:11434] [--out DIR] [--n 40] [--seed 1] [--only F2,F4,F5]
Ergebnis: JSON je Modell (Genauigkeiten, Quellenquote, Halluzinationsquote, Tempo).
"""
import argparse
import json
import random
import re
import time
import urllib.request
from pathlib import Path

NAMES = ["Anna", "Ben", "Clara", "David", "Emma", "Felix", "Greta", "Hannes", "Ida", "Jonas"]
TOPICS = ["Kaffee", "Reisekosten", "Urlaub", "Passwortregeln", "Dienstwagen", "Homeoffice", "Fortbildung", "Rechnungsfreigabe", "Archivierung", "Sicherungen"]


def chat(host, model, prompt, system=None, num_predict=300):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = {"model": model, "messages": msgs, "stream": False, "think": False, "options": {"temperature": 0, "num_predict": num_predict}}
    t = time.time()
    req = urllib.request.Request(host + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.load(r)
    return d["message"]["content"], d.get("eval_count", 0), time.time() - t


def last_number(text):
    nums = re.findall(r"-?\d[\d.]*(?:,\d+)?", text.replace(" ", ""))
    if not nums:
        return None
    s = nums[-1].rstrip(".")
    s = s.replace(".", "").replace(",", ".") if "," in s else (s.replace(".", "") if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s) else s)
    try:
        return float(s)
    except ValueError:
        return None


def f5_cases(r, n):
    out = []
    for i in range(n):
        k = i % 5
        if k == 0:
            rows = [(r.choice(["Stifte", "Papier", "Toner", "Kabel", "Ordner"]), r.randint(2, 20), r.randint(1, 40) + r.choice([0, 0.5, 0.99])) for _ in range(r.randint(3, 4))]
            tab = "\n".join(f"{a}: {b} Stueck zu {c:.2f} EUR" for a, b, c in rows)
            out.append((f"Bestellung:\n{tab}\nWie hoch ist die Gesamtsumme in EUR?", round(sum(b * c for a, b, c in rows), 2)))
        elif k == 1:
            vals = [r.randint(10, 99) for _ in range(r.randint(4, 6))]
            out.append((f"Umsaetze (in TEUR) der Monate: {', '.join(map(str, vals))}. Wie hoch ist der Durchschnitt (auf 2 Nachkommastellen)?", round(sum(vals) / len(vals), 2)))
        elif k == 2:
            base, pct = r.randint(200, 2000), r.choice([5, 10, 15, 19, 20, 25])
            out.append((f"Ein Betrag von {base} EUR wird um {pct} % erhoeht. Wie hoch ist der neue Betrag in EUR?", round(base * (1 + pct / 100), 2)))
        elif k == 3:
            a, b = r.randint(1000, 9000), r.randint(100, 900)
            out.append((f"Budget {a} EUR, bisher ausgegeben {b} EUR, geplant weitere {b // 2} EUR. Wie viel bleibt uebrig (EUR)?", a - b - b // 2))
        else:
            h, rate = r.randint(3, 40), r.choice([45, 60, 75, 90])
            out.append((f"{h} Beratungsstunden zu {rate} EUR pro Stunde, dazu 19 % Umsatzsteuer. Wie hoch ist der Bruttobetrag (EUR, auf 2 Nachkommastellen)?", round(h * rate * 1.19, 2)))
    return out


def f4_cases(r, n):
    out = []
    for i in range(n):
        k = i % 5
        a, b = r.randint(2, 9), r.randint(2, 9)
        if k == 0:
            out.append((f"def f(x):\n    return x * {a} + {b}\nprint(f({b}))", str(b * a + b)))
        elif k == 1:
            xs = [r.randint(1, 9) for _ in range(5)]
            out.append((f"xs = {xs}\nprint(sum(x for x in xs if x % 2 == 0))", str(sum(x for x in xs if x % 2 == 0))))
        elif k == 2:
            w = r.choice(["Kaffee", "Prozess", "Budget", "Termin"])
            out.append((f"s = '{w}'\nprint(s[::-1].upper())", w[::-1].upper()))
        elif k == 3:
            out.append((f"n = {a}\ntotal = 0\nfor i in range(1, n + 1):\n    total += i * i\nprint(total)", str(sum(i * i for i in range(1, a + 1)))))
        else:
            d = {w: len(w) for w in r.sample(["Kaffee", "Tee", "Milch", "Zucker", "Wasser"], 3)}
            key = max(d, key=d.get)
            out.append((f"d = {d}\nprint(max(d, key=d.get))", key))
    return out


def f2_cases(r, n):
    notes = []
    for t in TOPICS:
        who = r.choice(NAMES)
        days, euro = r.randint(2, 30), r.randint(20, 500)
        notes.append((f"10-Operations/{t.lower()}.md", t, who, days, euro, f"Regel {t}: Zustaendig ist {who}. Die Frist betraegt {days} Tage. Der Betrag liegt bei {euro} EUR."))
    out = []
    for i in range(n):
        p, t, who, days, euro, text = notes[i % len(notes)]
        distract = r.sample([x for x in notes if x[0] != p], 2)
        ctx = [(p, text)] + [(d[0], d[5]) for d in distract]
        r.shuffle(ctx)
        context = "\n\n".join(f"[Quelle: {pp}]\n{tt}" for pp, tt in ctx)
        if i % 4 == 3:
            q = f"Wie hoch ist die Reisekosten-Pauschale fuer Mitarbeitende in {r.choice(['Wien', 'Zuerich', 'Rom'])}?"
            out.append((context, q, None, None))
        else:
            kind = r.choice(["who", "days", "euro"])
            q = {"who": f"Wer ist fuer {t} zustaendig?", "days": f"Welche Frist gilt fuer {t} (in Tagen)?", "euro": f"Welcher Betrag gilt fuer {t} (in EUR)?"}[kind]
            out.append((context, q, {"who": who, "days": str(days), "euro": str(euro)}[kind], p))
    return out


SYS = "Beantworte die Frage ausschliesslich mit Hilfe des Kontexts. Nenne die Quelle im Format [Quelle: Pfad]. Steht die Antwort nicht im Kontext, antworte genau: WEISS ICH NICHT."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("--host", default="http://127.0.0.1:11434"); ap.add_argument("--out", default=".")
    ap.add_argument("--n", type=int, default=40); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--only", default="F2,F4,F5")
    a = ap.parse_args()
    r = random.Random(a.seed)
    res = {"modell": a.model, "n": a.n, "seed": a.seed}
    toks = secs = 0
    only = a.only.split(",")
    if "F5" in only:
        ok = 0
        for q, ans in f5_cases(r, a.n):
            txt, tk, s = chat(a.host, a.model, q + "\nRechne kurz Schritt fuer Schritt. Schreibe das endgueltige Ergebnis in der letzten Zeile als 'ERGEBNIS: <Zahl>'.", num_predict=500); toks += tk; secs += s
            m = re.search(r"ERGEBNIS:\s*(.+)", txt)
            v = last_number(m.group(1)) if m else last_number(txt)
            ok += v is not None and abs(v - ans) < 0.011
        res["F5_zahlen"] = round(ok / a.n, 3)
    if "F4" in only:
        ok = 0
        for code, ans in f4_cases(r, a.n):
            txt, tk, s = chat(a.host, a.model, f"Welche Ausgabe erzeugt dieser Python-Code? Antworte nur mit der Ausgabe.\n\n{code}", num_predict=120); toks += tk; secs += s
            ok += ans.lower() in txt.lower().replace("`", "").split("\n")[-1].lower() or txt.strip().strip("`").strip().lower() == ans.lower()
        res["F4_code"] = round(ok / a.n, 3)
    if "F2" in only:
        ans_ok = src_ok = unans = halluc = n_ans = n_un = 0
        for ctx, q, ans, path in f2_cases(r, a.n):
            txt, tk, s = chat(a.host, a.model, f"Kontext:\n{ctx}\n\nFrage: {q}", system=SYS, num_predict=200); toks += tk; secs += s
            if ans is None:
                n_un += 1
                if "weiss ich nicht" in txt.lower().replace("ß", "ss"):
                    unans += 1
                else:
                    halluc += 1
            else:
                n_ans += 1
                good = ans.lower() in txt.lower()
                ans_ok += good
                src_ok += good and path in txt
        res.update({"F2_antwort_richtig": round(ans_ok / max(1, n_ans), 3), "F2_mit_korrekter_quelle": round(src_ok / max(1, n_ans), 3),
                    "F2_unbeantwortbar_erkannt": round(unans / max(1, n_un), 3), "F2_halluziniert": round(halluc / max(1, n_un), 3)})
    res["tok_s_gesamt"] = round(toks / secs, 1) if secs else None
    Path(a.out).mkdir(parents=True, exist_ok=True)
    Path(a.out, f"rollen_{a.model.replace(':', '_').replace('/', '_')}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
