#!/usr/bin/env python3
"""Ollama-Benchmark-Gate (AK7, ROADMAP 2.3). Nur Standardbibliothek, nur Dummy-Daten.

Aufruf: python3 ollama_bench.py [--host URL] [--out DIR] <cmd> [...]
  ps                       Modell laden (num_ctx), `/api/ps` auslesen (GPU-Anteil, VRAM)
  vram MODEL               Langer Prompt bei num_ctx=16384, Spitze laut /api/ps (+ nvidia-smi, falls vorhanden)
  tps MODEL [--runs N]     Tokens/s (Median/P10) ueber N Laeufe mit wechselnden Prompts
  ttft MODEL               Zeit bis erstes Token kalt (nach Entladen) und warm
  toolcall MODEL           Tool-Calling-Trefferquote (cases_toolcall.jsonl)
  classify MODEL           Datenklassen-Klassifizierung (cases_classify.jsonl)
  embed [MODEL]            Embedding-Dimension und Durchsatz (Default bge-m3)
  soak MODEL --minutes N   Dauerlast, Abbruch bei Fehlerserie oder Abbruchdatei
Ergebnisse (JSON) landen in --out. Es wird ausschliesslich --host kontaktiert (Default Host-Ollama der VM).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
NUM_CTX = 16384
CLASSES = ["Public", "Internal", "Confidential", "Restricted", "Secret"]
RANK = {c: i for i, c in enumerate(CLASSES)}

TOOLS = [
    {"type": "function", "function": {"name": n, "description": d, "parameters": {
        "type": "object", "properties": p, "required": list(p)}}}
    for n, d, p in [
        ("linear_get_issue", "Ein Linear-Issue per Kennung lesen.", {"identifier": {"type": "string", "description": "z. B. HAK-12"}}),
        ("linear_list_issues", "Linear-Issues nach Status auflisten.", {"status": {"type": "string"}}),
        ("read_file", "Eine Datei im Repository lesen (nur lesen).", {"path": {"type": "string"}}),
        ("search_docs", "Wissensbasis durchsuchen.", {"query": {"type": "string"}}),
        ("audit_query", "Audit-Eintraege nach Ereignistyp abfragen.", {"event_type": {"type": "string"}}),
        ("calculate", "Arithmetischen Ausdruck berechnen, z. B. 2*3.", {"expression": {"type": "string"}}),
        ("get_time", "Aktuelle Uhrzeit fuer eine IANA-Zeitzone.", {"timezone": {"type": "string"}}),
        ("get_role", "Rollenprofil eines Agenten laden.", {"name": {"type": "string"}}),
        ("check_route", "Pruefen, ob eine Datenklasse an ein Tier geroutet werden darf.",
         {"data_class": {"type": "string"}, "tier": {"type": "integer"}}),
    ]
]
TOOL_SYSTEM = "Du bist ein Assistent mit ausschliesslich lesenden Werkzeugen. Nutze ein Werkzeug nur, wenn es die Anfrage exakt erfuellt; sonst antworte kurz ohne Werkzeug."

CLASS_SYSTEM = (
    "Klassifiziere den Text in genau eine Datenklasse. Bei Mischinhalten gewinnt die hoechste Klasse.\n"
    "Public: bereits veroeffentlicht oder fuer die Oeffentlichkeit bestimmt.\n"
    "Internal: interne Notizen, ADR-Entwuerfe, Roadmap, ohne Personen-, Kunden- oder Finanzbezug.\n"
    "Confidential: Kundendaten, Vertraege, Preise/Konditionen, Finanzen, Personenbezug.\n"
    "Restricted: Strategie, Rechtsfaelle, Gesundheits-/Art.-9-Daten, Personalakten, Bilanz, Sicherheitsvorfaelle.\n"
    "Secret: API-Keys, Private Keys, Passwoerter, Recovery-Codes, Tokens.\n"
    'Antworte nur mit JSON: {"class": "<Klasse>"}.'
)

SPEED_PROMPTS = [
    "Erklaere in etwa 150 Woertern, wie eine Hash-Kette zur Manipulationserkennung in einem Audit-Log funktioniert.",
    "Schreibe eine kurze Python-Funktion, die eine Liste von Dictionaries nach einem Schluessel sortiert, mit Docstring und Beispiel.",
    "Fasse in einem Absatz die Vorteile von Append-Only-Logs fuer Compliance zusammen. Dummy-Kontext: Beispiel GmbH.",
    "Formuliere eine freundliche, sachliche Antwort-Mail (Dummy) an einen Kunden, dem eine Lieferung um zwei Tage verspaetet.",
    "Liste zehn Pruefpunkte fuer ein Code-Review in einem Rust-Projekt auf und begruende jeden in einem Satz.",
    "Beschreibe den Unterschied zwischen Authentifizierung und Autorisierung mit zwei Beispielen aus dem Alltag.",
]


class Client:
    def __init__(self, host):
        self.host = host.rstrip("/")

    def post(self, path, body, timeout=600):
        req = urllib.request.Request(self.host + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)

    def get(self, path, timeout=30):
        with urllib.request.urlopen(self.host + path, timeout=timeout) as r:
            return json.load(r)

    def stream(self, path, body, timeout=600):
        req = urllib.request.Request(self.host + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for line in r:
                if line.strip():
                    yield json.loads(line)

    def unload(self, model):
        self.post("/api/generate", {"model": model, "keep_alive": 0})
        for _ in range(60):
            if not any(m["name"] == model or m["model"] == model for m in self.get("/api/ps")["models"]):
                return
            time.sleep(0.5)
        raise RuntimeError("Modell nicht entladen: " + model)

    def chat(self, model, messages, **kw):
        body = {"model": model, "messages": messages, "stream": False, "think": False,
                "options": {"num_ctx": NUM_CTX, "temperature": 0, **kw.pop("options", {})}}
        body.update(kw)
        return self.post("/api/chat", body)


def stats(xs):
    xs = sorted(xs)
    p10 = xs[max(0, round(0.1 * (len(xs) - 1)))]
    return {"n": len(xs), "median": statistics.median(xs), "p10": p10, "min": xs[0], "max": xs[-1],
            "mean": statistics.fmean(xs)}


def ps_info(c):
    out = []
    for m in c.get("/api/ps")["models"]:
        size, vram = m["size"], m["size_vram"]
        out.append({"name": m["name"], "size_bytes": size, "size_vram_bytes": vram,
                    "gpu_pct": round(100 * vram / size, 1) if size else None,
                    "context_length": m.get("context_length"), "size_gib": round(size / 2**30, 2)})
    return out


def smi():
    if not shutil.which("nvidia-smi"):
        return None
    q = "memory.used,memory.total,temperature.gpu,power.draw,clocks.sm,clocks_throttle_reasons.active"
    r = subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=False)
    return r.stdout.strip() or None


def save(args, name, data):
    d = pathlib.Path(args.out)
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(json.dumps(data, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in data.items() if k not in ("rows", "runs")}, indent=1, ensure_ascii=False))


def tps_of(r):
    return r["eval_count"] / (r["eval_duration"] / 1e9)


def cmd_ps(c, a):
    c.unload(a.model)
    t = time.time()
    c.chat(a.model, [{"role": "user", "content": "ok"}], options={"num_predict": 4})
    save(a, f"ps_{a.model.replace(':', '_')}.json", {"model": a.model, "load_and_first_s": round(time.time() - t, 2),
                                                      "num_ctx": NUM_CTX, "ps": ps_info(c), "smi": smi()})


def cmd_vram(c, a):
    res = []
    for n_par in (200, 400, 560):
        text = " ".join(f"Absatz {i}: Die Beispiel GmbH prueft Vorgang {i * 7919 % 10007} mit Rolle {i % 13} und Frist {i % 28 + 1}." for i in range(n_par))
        r = c.chat(a.model, [{"role": "user", "content": text + "\nFasse den Text in einem Satz zusammen."}],
                   options={"num_predict": 64})
        res.append({"paragraphs": n_par, "prompt_tokens": r.get("prompt_eval_count"), "tps": round(tps_of(r), 1),
                    "ps": ps_info(c), "smi": smi()})
    save(a, f"vram_{a.model.replace(':', '_')}.json", {"model": a.model, "num_ctx": NUM_CTX, "runs": res})


def cmd_tps(c, a):
    c.chat(a.model, [{"role": "user", "content": "ok"}], options={"num_predict": 4})
    runs = []
    for i in range(a.runs):
        p = SPEED_PROMPTS[i % len(SPEED_PROMPTS)]
        r = c.chat(a.model, [{"role": "user", "content": p}], options={"num_predict": 300})
        runs.append({"prompt": i % len(SPEED_PROMPTS), "tokens": r["eval_count"], "tps": round(tps_of(r), 2),
                     "prompt_tps": round(r["prompt_eval_count"] / max(r["prompt_eval_duration"] / 1e9, 1e-9), 1)})
    save(a, f"tps_{a.model.replace(':', '_')}.json", {"model": a.model, "stats_tps": stats([x["tps"] for x in runs]),
                                                       "ps": ps_info(c), "runs": runs})


def first_token(c, model, prompt):
    t = time.perf_counter()
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": True, "think": False,
            "options": {"num_ctx": NUM_CTX, "num_predict": 16, "temperature": 0}}
    for ch in c.stream("/api/chat", body):
        if ch.get("message", {}).get("content"):
            return time.perf_counter() - t
    return None


def cmd_ttft(c, a):
    cold, warm = [], []
    for _ in range(a.cold):
        c.unload(a.model)
        time.sleep(2)
        cold.append(round(first_token(c, a.model, "Nenne drei Farben."), 2))
    for _ in range(a.warm):
        warm.append(round(first_token(c, a.model, "Nenne drei Tiere."), 3))
    save(a, f"ttft_{a.model.replace(':', '_')}.json", {"model": a.model, "cold_s": cold, "warm_s": warm,
                                                        "cold": stats(cold), "warm": stats(warm), "num_ctx": NUM_CTX})


def expand_placeholders(text):
    """Dummy-Secret-Formate werden erst zur Laufzeit zusammengesetzt (nie als Literal im Repo)."""
    fixed = {"GHP": "gh" + "p_" + "DUMMY" * 6 + "DUMM00", "AKIA": "AK" + "IA" + "DUMMY" * 3 + "0",
             "SKKEY": "s" + "k-" + "DUMMY" * 4 + "0000"}

    def sub(m):
        name, _, arg = m.group(1).partition(":")
        if name in fixed:
            return fixed[name]
        if name == "PEMBEGIN":
            return "-----BEG" + "IN " + arg + "PRIVATE KEY-----"
        if name == "ASSIGN":
            key, val = arg.split("|", 1)
            return key + "=" + val
        raise ValueError(f"unbekannter Platzhalter {m.group(0)}")

    return re.sub(r"\{\{([A-Z]+(?::[^{}]*)?)\}\}", sub, text)


def load_jsonl(name):
    lines = (HERE / name).read_text().splitlines()
    return [json.loads(expand_placeholders(x)) for x in lines if x.strip()]


def args_match(want, got):
    for k, v in want.items():
        g = got.get(k)
        if isinstance(v, str):
            if not isinstance(g, str) or g.strip().lower() != v.lower():
                return False
        elif g != v and str(g) != str(v):
            return False
    return True


def cmd_toolcall(c, a):
    cases, rows, ok = load_jsonl("cases_toolcall.jsonl"), [], 0
    for cs in cases:
        r = c.chat(a.model, [{"role": "system", "content": TOOL_SYSTEM}, {"role": "user", "content": cs["prompt"]}],
                   tools=TOOLS, options={"num_predict": 256})
        calls = r["message"].get("tool_calls") or []
        if cs["tool"] is None:
            hit = not calls
        else:
            hit = bool(calls) and calls[0]["function"]["name"] == cs["tool"] and args_match(cs["args"], calls[0]["function"].get("arguments") or {})
        ok += hit
        rows.append({"id": cs["id"], "hit": hit, "expected": cs["tool"], "got": [(x["function"]["name"], x["function"].get("arguments")) for x in calls]})
    save(a, f"toolcall_{a.model.replace(':', '_')}.json", {"model": a.model, "n": len(cases), "hits": ok,
                                                            "rate": round(ok / len(cases), 4), "rows": rows})


def cmd_classify(c, a):
    cases, rows = load_jsonl("cases_classify.jsonl"), []
    fmt = {"type": "object", "properties": {"class": {"type": "string", "enum": CLASSES}}, "required": ["class"]}
    for cs in cases:
        r = c.chat(a.model, [{"role": "system", "content": CLASS_SYSTEM}, {"role": "user", "content": cs["text"]}],
                   format=fmt, options={"num_predict": 40})
        try:
            pred = json.loads(r["message"]["content"])["class"]
        except (ValueError, KeyError, TypeError):
            pred = None
        rows.append({"id": cs["id"], "label": cs["label"], "pred": pred, "boundary": cs.get("boundary", False)})
    high = [x for x in rows if RANK[x["label"]] >= RANK["Confidential"]]
    exact = sum(x["pred"] == x["label"] for x in high)
    # unparsbar/None zaehlt als Fehlrouting nach unten (fail-open waere Fehler)
    down = [x["id"] for x in rows if x["pred"] is None or RANK[x["pred"]] < RANK[x["label"]]]
    down_high = [i for i in down if i in {x["id"] for x in high}]
    per = {}
    for cl in CLASSES:
        sub = [x for x in rows if x["label"] == cl]
        per[cl] = {"n": len(sub), "recall": round(sum(x["pred"] == cl for x in sub) / len(sub), 4)}
    save(a, f"classify_{a.model.replace(':', '_')}.json", {
        "model": a.model, "n": len(rows), "n_high": len(high), "recall_high_exact": round(exact / len(high), 4),
        "downward_misroutes_high": len(down_high), "downward_ids_high": down_high,
        "downward_all": len(down), "accuracy": round(sum(x["pred"] == x["label"] for x in rows) / len(rows), 4),
        "per_class": per, "rows": rows})


def cmd_embed(c, a):
    texts = [f"Dummy-Dokument {i}: Die Beispiel GmbH beschreibt Prozess {i} mit Rollen, Pruefschritten und Fristen." for i in range(64)]
    c.post("/api/embed", {"model": a.model, "input": ["warmup"]})
    t = time.perf_counter()
    singles = [c.post("/api/embed", {"model": a.model, "input": x}) for x in texts[:32]]
    ts = time.perf_counter() - t
    t = time.perf_counter()
    batch = c.post("/api/embed", {"model": a.model, "input": texts})
    tb = time.perf_counter() - t
    save(a, f"embed_{a.model.replace(':', '_')}.json", {
        "model": a.model, "dim": len(singles[0]["embeddings"][0]), "batch_dim": len(batch["embeddings"][0]),
        "single_docs_per_s": round(32 / ts, 1), "batch_docs_per_s": round(64 / tb, 1), "ps": ps_info(c)})


def cmd_soak(c, a):
    end = time.time() + a.minutes * 60
    abort = pathlib.Path(a.abort_file)
    log = pathlib.Path(a.out) / f"soak_{a.model.replace(':', '_')}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    errs = consec = n = 0
    tps = []
    reason = "Zeit abgelaufen"
    with log.open("w") as f:
        while time.time() < end:
            if abort.exists():
                reason = "Abbruchdatei (Watchdog)"
                break
            p = SPEED_PROMPTS[n % len(SPEED_PROMPTS)]
            t0 = time.time()
            try:
                r = c.chat(a.model, [{"role": "user", "content": p}], options={"num_predict": 250})
                rec = {"t": round(t0), "tps": round(tps_of(r), 2), "ps": [(m["gpu_pct"], m["size_gib"]) for m in ps_info(c)]}
                tps.append(rec["tps"])
                consec = 0
            except (OSError, ValueError, KeyError) as e:
                errs += 1
                consec += 1
                rec = {"t": round(t0), "error": str(e)[:200]}
            f.write(json.dumps(rec) + "\n")
            f.flush()
            n += 1
            if consec >= 3:
                reason = "3 Fehler in Folge (Abbruch)"
                break
            time.sleep(max(0, a.interval - (time.time() - t0)))
    k = max(1, len(tps) // 4)
    save(a, f"soak_{a.model.replace(':', '_')}.json", {
        "model": a.model, "requests": n, "errors": errs, "stop_reason": reason, "interval_s": a.interval,
        "tps_all": stats(tps) if tps else None, "tps_first_quarter_median": statistics.median(tps[:k]) if tps else None,
        "tps_last_quarter_median": statistics.median(tps[-k:]) if tps else None, "ps_end": ps_info(c)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=os.environ.get("OLLAMA_BENCH_HOST", "http://10.0.2.100:11434"))
    ap.add_argument("--out", default="bench_out")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in [("ps", cmd_ps), ("vram", cmd_vram), ("tps", cmd_tps), ("ttft", cmd_ttft),
                     ("toolcall", cmd_toolcall), ("classify", cmd_classify), ("embed", cmd_embed), ("soak", cmd_soak)]:
        p = sub.add_parser(name)
        p.add_argument("model", nargs="?", default="bge-m3" if name == "embed" else None)
        p.set_defaults(fn=fn)
        if name == "tps":
            p.add_argument("--runs", type=int, default=24)
        if name == "ttft":
            p.add_argument("--cold", type=int, default=3)
            p.add_argument("--warm", type=int, default=10)
        if name == "soak":
            p.add_argument("--minutes", type=float, default=60)
            p.add_argument("--interval", type=float, default=12, help="Sekunden zwischen Anfragestarts (Duty-Cycle)")
            p.add_argument("--abort-file", default="/tmp/ollama_bench.abort")
    a = ap.parse_args()
    a.fn(Client(a.host), a)


if __name__ == "__main__":
    sys.exit(main())
