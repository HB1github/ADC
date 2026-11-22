#!/usr/bin/env python3
"""Rollen-Benchmark (F2/F4/F5 aus bench_roles.py) gegen einen OpenAI-kompatiblen Endpunkt (OpenRouter, DeepSeek, Gemini, EVREN, lokales Ollama /v1).

Nur synthetische Testsaetze (siehe bench_roles.py): keine Firmendaten, keine Notizen aus dem Second Brain. Der Schluessel kommt nur aus der Umgebungsvariable
(Name per --key-env, Standard ADC_CLOUD_KEY) und wird nie ausgegeben oder gespeichert. Harter Ausgabendeckel: Abbruch, sobald --max-usd erreicht ist.

Aufruf: ADC_CLOUD_KEY=... python3 bench_cloud.py MODELL --base-url https://openrouter.ai/api/v1 --price-in 0.09 --price-out 0.18 --max-usd 0.50 [--extra-json '{"reasoning_effort":"none"}'] [--out DIR] [--n 40] [--only F2,F4,F5]
Preise in USD je 1 Mio. Token. Ohne --price-in/--price-out gilt 0 (nur fuer kostenlose Endpunkte/lokal).
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

import bench_roles as b

state = {"usd": 0.0, "max_usd": 0.0, "pin": 0.0, "pout": 0.0, "key_env": "ADC_CLOUD_KEY", "calls": 0, "extra": {}}


class BudgetExceeded(Exception):
    pass


def cloud_chat(host, model, prompt, system=None, num_predict=300):
    if state["usd"] >= state["max_usd"]:
        raise BudgetExceeded(f"Deckel erreicht: {state['usd']:.4f} USD von {state['max_usd']:.2f} USD, {state['calls']} Aufrufe")
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = {"model": model, "messages": msgs, "temperature": 0, "max_tokens": num_predict, "stream": False, **state["extra"]}
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(state["key_env"])
    if key:
        headers["Authorization"] = f"Bearer {key}"
    t = time.time()
    req = urllib.request.Request(host.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} vom Endpunkt (Antworttext wird nicht ausgegeben)")
    u = d.get("usage", {})
    state["usd"] += (u.get("prompt_tokens", 0) * state["pin"] + u.get("completion_tokens", 0) * state["pout"]) / 1e6
    state["calls"] += 1
    return d["choices"][0]["message"]["content"] or "", u.get("completion_tokens", 0), time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--key-env", default="ADC_CLOUD_KEY")
    ap.add_argument("--price-in", type=float, default=0.0)
    ap.add_argument("--price-out", type=float, default=0.0)
    ap.add_argument("--extra-json", default="{}", help='anbieterspezifische Felder, z. B. {"reasoning_effort":"none"} (Denkmodus aus) oder {"reasoning":{"enabled":false}} bei OpenRouter')
    ap.add_argument("--max-usd", type=float, required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", default="F2,F4,F5")
    a = ap.parse_args()
    state.update(max_usd=a.max_usd, pin=a.price_in, pout=a.price_out, key_env=a.key_env, extra=json.loads(a.extra_json))
    b.chat = cloud_chat
    sys.argv = [sys.argv[0], a.model, "--host", a.base_url, "--out", a.out, "--n", str(a.n), "--seed", str(a.seed), "--only", a.only]
    try:
        b.main()
    except BudgetExceeded as e:
        print(f"ABBRUCH: {e}", file=sys.stderr)
        sys.exit(2)
    print(f"Kosten gesamt: {state['usd']:.4f} USD, {state['calls']} Aufrufe", file=sys.stderr)


if __name__ == "__main__":
    main()
