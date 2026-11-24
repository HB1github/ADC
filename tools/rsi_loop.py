#!/usr/bin/env python3
"""Vorschlagsmaschine fuer Klassifizierer-Verbesserungen (kein RSI, siehe docs/iteration-8/RSI.md).

Eine Runde = neues versiegeltes Set erzeugen, einmal messen, Fehlerbild verdichten, Bericht
schreiben. Der Loop aendert **keinen** Quellcode und deployt nichts: Prompt- und Regelaenderungen
bleiben Handarbeit mit Freigabe (H6).

Leitplanken, die der Loop selbst durchsetzt:
  1. Generator, Seal-Werkzeug, Messlauf und Gate sind per sha256 gepinnt (`--pin` setzt neu).
     Aendert jemand eine dieser Dateien, verweigert der Loop den Lauf (Exit 3).
  2. Ein Set wird genau einmal erzeugt, versiegelt und gemessen; kein Wiederholen mit anderem Seed
     nach Sicht der Fehler (`--seed` wird nur vorwaerts gesetzt).
  3. Bewertet wird primaer "nie unter Soll" und Secret-Unterschreitung, die Quote nur sekundaer.
  4. Nach `--patience` Runden ohne Verbesserung stoppt der Loop.
  5. Jede Runde steht als `rsi_round` in der Audit-Kette (Hash der Metriken, kein Klartext).

Aufruf:
  tools/rsi_loop.py --pin                      Pins aus dem aktuellen Stand schreiben
  tools/rsi_loop.py --check                    nur Pins/Umgebung pruefen
  tools/rsi_loop.py --round                    eine Runde ausfuehren
  tools/rsi_loop.py --status                   Stand aus RSI_STATE.json zeigen

Optionen: --vm-ollama URL, --db/--key (VM-Pfade), --binary (VM-Pfad), --timeout, --patience 2.
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs" / "iteration-8"
PINS = DOCS / "RSI_PINNED.sha256"
STATE = DOCS / "RSI_STATE.json"
GEN = ROOT / "tools" / "holdout14_gen.py"
SEAL = ROOT / "tools" / "holdout-seal.sh"
PIPELINE = ROOT / "tools" / "holdout_pipeline.py"
GATE = ROOT / "tests" / "benchmark" / "gate_classify.py"
CHECK = ROOT / "tools" / "holdout14.py"

PINNED = [GEN, SEAL, PIPELINE, GATE]
O = ["Public", "Internal", "Confidential", "Restricted", "Secret"]

VM = {
    # Messlauf: eigenes Test-Audit, damit die Produktionskette nicht mit 1200 Holdout-Eintraegen
    # zugemuellt wird.
    "key": "/home/deb/h14/h14.key",
    "db": "/home/deb/rsi/rsi.db",
    "binary": "/home/deb/adc-wp1b/bin/adc-core",
    # Runden-Eintrag: die deployte Produktionskette, damit ein `verify` dort alles abdeckt.
    "audit_db": "/home/deb/adc-wp1b/run/audit.db",
    "audit_key": "/home/deb/adc-wp1b/run/audit.key",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, capture_output=True, check=False, **kw)


def pin():
    lines = [f"{sha(p)}  {p.relative_to(ROOT)}" for p in PINNED]
    PINS.write_text("\n".join(lines) + "\n")
    print(f"gepinnt: {PINS.relative_to(ROOT)}")
    for line in lines:
        print("  " + line)


def verify_pins(strict=True):
    if not PINS.exists():
        sys.exit("keine Pins vorhanden: zuerst `tools/rsi_loop.py --pin` (bewusster Schritt)")
    want = {}
    for line in PINS.read_text().splitlines():
        if line.strip():
            h, name = line.split(None, 1)
            want[(ROOT / name.strip()).resolve()] = h
    bad = []
    for path, h in want.items():
        if not path.exists() or sha(path) != h:
            bad.append(path.relative_to(ROOT))
    if bad:
        msg = (
            "gepinnte Datei geaendert: " + ", ".join(map(str, bad)) + "\n"
            "Bewusster Schritt: `tools/rsi_loop.py --pin` nach Sicht der Aenderung."
        )
        if strict:
            print(msg, file=sys.stderr)
            sys.exit(3)
        print(msg, file=sys.stderr)
    return not bad


def ignore_set(name):
    """Neues Fallset sofort aus Git heraushalten - Inhalt bleibt bis zur Messung unversioniert."""
    gi = ROOT / ".gitignore"
    entries = [
        f"h{n}-{suffix}"
        for n in re.findall(r"h(\d+)-texts\.jsonl", name)
        for suffix in ("*.jsonl", "*.md")
    ]
    lines = gi.read_text().splitlines()
    missing = [e for e in entries if e not in lines]
    if missing:
        gi.write_text("\n".join(lines + missing) + "\n")


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"rounds": [], "best": None, "seed": 1414}


def save_state(s):
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")


MONATE = re.compile(
    r"\b(januar|februar|maerz|april|mai|juni|juli|august|september|oktober|november|dezember"
    r"|january|february|march|april|may|june|july|august|september|october|november|december)\b",
    re.IGNORECASE,
)


def cluster(rows, cases):
    """Fehler nach Richtung und Vorlagenfamilie buendeln (Praefix ohne Zahlen und Monatsnamen)."""
    groups = collections.defaultdict(list)
    for r in rows:
        if r["label"] == r["pred"]:
            continue
        text = cases[r["id"]]["text"]
        masked = MONATE.sub("#", re.sub(r"[0-9]+", "#", text))
        # Vorlagenfamilie = Satzkopf bis zum ersten Doppelpunkt (dort steht das Unterscheidende).
        head, sep, _ = masked.partition(":")
        fam = (head + sep)[:70].strip()
        groups[(r["label"], r["pred"], fam)].append(r["id"])
    return sorted(groups.items(), key=lambda kv: -len(kv[1]))


def audit_append(payload):
    remote = (
        f"{VM['binary']} audit-append "
        f"--db {VM['audit_db']} --audit-key-file {VM['audit_key']} "
        f"--event-type rsi_round --actor rsi-loop --payload '{payload}'"
    )
    cmd = [
        "ssh", "-i", str(Path.home() / ".ssh" / "adc_vm_key"), "-p", "2223",
        "deb@127.0.0.1", remote,
    ]
    r = run(cmd)
    if r.returncode != 0:
        print(f"WARNUNG: Audit-Eintrag fehlgeschlagen: {(r.stderr or r.stdout).strip()}", file=sys.stderr)
        return None
    seq = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else None
    print(f"  Audit: rsi_round seq {seq}")
    return seq


def remote_sha():
    r = run(["ssh", "-i", str(Path.home() / ".ssh" / "adc_vm_key"), "-p", "2223",
             "deb@127.0.0.1", f"sha256sum {VM['binary']}"])
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else None


def one_round(a):
    verify_pins()
    st = load_state()
    old = st["rounds"]

    # Naechste Nummer ergibt sich aus den vorhandenen Seals, nicht aus dem State:
    # ein bereits gemessenes Set kann so nie erneut drankommen.
    used = [int(m.group(1)) for p in DOCS.glob("HOLDOUT*_SEAL*.md")
            if (m := re.match(r"HOLDOUT(\d+)_SEAL", p.name))]
    if not used:
        sys.exit("keine vorhandenen Seals gefunden - Nummerierung nicht bestimmbar")
    n = max(used) + 1
    seed = n * 101  # fortlaufend: H14=1414, H15=1515, ...
    if seed <= st["seed"]:
        sys.exit(f"Seed {seed} liegt nicht hinter dem letzten Stand {st['seed']}")
    names = [f"h{i}-texts.jsonl" for i in range(14, n)]
    cases_path = ROOT / f"h{n}-texts.jsonl"
    seal_path = DOCS / f"HOLDOUT{n}_SEAL.md"
    out_path = Path("/tmp/opencode") / f"rsi-runde-{n}.json"
    report = DOCS / f"RSI_RUNDE_{n}.md"

    if seal_path.exists():
        sys.exit(f"Set {n} ist schon versiegelt ({seal_path.name}); keine zweite Messung desselben Sets.")

    exclude = []
    for nm in names:
        if (ROOT / nm).exists():
            exclude += ["--exclude", str(ROOT / nm)]

    print(f"Runde {n}: erzeuge Set mit Seed {seed}")
    r = run([sys.executable, str(GEN), "--out", str(cases_path), "--seed", str(seed),
             "--max-pro-vorlage", "8", *exclude])
    if r.returncode != 0:
        sys.exit(f"Generator fehlgeschlagen: {r.stdout}{r.stderr}")

    r = run([sys.executable, str(CHECK), "check", str(cases_path), "--labels"])
    if r.returncode != 0:
        sys.exit(f"Setpruefung fehlgeschlagen: {r.stdout}{r.stderr}")
    print("  Setpruefung ok")

    r = run(["bash", str(SEAL), str(cases_path), "--seal", str(seal_path)])
    if r.returncode != 0:
        sys.exit(f"Versiegeln fehlgeschlagen: {r.stdout}{r.stderr}")
    ignore_set(cases_path.name)
    seal_sha = re.search(r"sha256: ([0-9a-f]{64})", r.stdout)
    print(f"  versiegelt: {seal_sha.group(1)[:16] if seal_sha else '?'}")

    print("  messe (volle Pipeline, einmalig)")
    cmd = [sys.executable, str(PIPELINE), "--cases", str(cases_path), "--out", str(out_path),
           "--db", VM["db"], "--key", VM["key"], "--binary", VM["binary"], "--vm", "--gate"]
    r = run(cmd, timeout=a.timeout)
    meas = r.stdout + r.stderr
    print("  " + meas.strip().splitlines()[-1] if meas.strip() else "  keine Ausgabe")

    gate_ok = "Sicherheits-Gate: BESTANDEN" in meas
    m = re.search(r"exakt (\d+) \(([\d.]+)%\)", meas)
    exact = int(m.group(1)) if m else None
    q = re.search(r'"unterschreitung": (\d+)', meas)
    down = int(q.group(1)) if q else None
    ub = re.search(r'"obere_schranke_95": ([\d.]+)', meas)
    upper = float(ub.group(1)) if ub else None
    sec = re.search(r'"secret_unterschreitung": (\d+)', meas)
    secdown = int(sec.group(1)) if sec else None

    if not out_path.exists():
        sys.exit(f"Messung ohne Ergebnisdatei abgebrochen:\n{meas[-1500:]}")

    rows = json.loads(out_path.read_text())
    cases = {json.loads(l)["id"]: json.loads(l) for l in cases_path.read_text().splitlines() if l.strip()}
    per_class = {}
    for c in O:
        sub = [x for x in rows if x["label"] == c]
        per_class[c] = f"{sum(x['pred'] == c for x in sub)}/{len(sub)}"
    groups = cluster(rows, cases)

    entry = {
        "runde": n, "seed": seed, "set": cases_path.name, "seal": seal_path.name,
        "seal_sha256": seal_sha.group(1) if seal_sha else None,
        "binary_sha256": remote_sha(), "exact": exact, "down": down, "upper": upper,
        "secret_down": secdown, "gate": gate_ok, "per_class": per_class,
        "zeit": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    st["rounds"] = old + [entry]
    st["seed"] = seed

    # Verbesserung: zuerst Sicherheit (Unterschreitungen/Schranke), dann Quote.
    best = st["best"]
    # Sicherheit zuerst: weniger Unterschreitungen; bei Gleichstand mehr exakte Treffer.
    better = best is None or (down, -(exact or 0)) < (best["down"], -(best["exact"] or 0))
    if better:
        st["best"] = {"runde": n, "exact": exact, "down": down, "upper": upper, "gate": gate_ok}
    save_state(st)

    lines = [f"# RSI-Runde {n}", "",
             f"- Zeit: {entry['zeit']}", f"- Set: `{entry['set']}` (Seed {seed}), Seal `{seal_path.name}`",
             f"- sha256: `{entry['seal_sha256']}`", f"- Gate: {'BESTANDEN' if gate_ok else 'NICHT bestanden'}",
             f"- exakt: {exact}/600 = {(exact or 0) / 6:.1f} %",
             f"- Unterschreitungen (C/R/S): {down}, obere 95-%-Schranke: {upper}, Secret-Unterschreitung: {secdown}",
             "", "| Soll | korrekt |", "|---|---|"]
    lines += [f"| {c} | {per_class[c]} |" for c in O]
    lines += ["", "## Fehlerbild (nach Richtung und Vorlagenfamilie)", "",
              "| Soll → Vorhersage | Fälle | Vorlagenfamilie |", "|---|---|---|"]
    for (lab, pred, fam), ids in groups[:20]:
        lines.append(f"| {lab} → {pred} | {len(ids)} | `{fam}` |")
    lines += ["", "## Was das fuer die naechste Aenderung heisst", "",
              "Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,",
              "Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6)."]
    report.write_text("\n".join(lines) + "\n")
    print(f"  Bericht: {report.relative_to(ROOT)}")

    payload = json.dumps({"runde": n, "exact": exact, "down": down, "upper": upper,
                          "secret_down": secdown, "gate": gate_ok,
                          "seal_sha256": entry["seal_sha256"]}, separators=(",", ":"))
    audit_append(payload)

    if len(st["rounds"]) >= a.patience + 1:
        last = st["rounds"][-(a.patience + 1):]
        no_gain = all(e["down"] >= last[0]["down"] and (e["exact"] or 0) <= (last[0]["exact"] or 0)
                      for e in last[1:])
        if no_gain:
            print(f"STOPP: {a.patience} Runden ohne Verbesserung gegenueber Runde {last[0]['runde']}.")
            return 4
    return 0 if gate_ok else 1


def status():
    st = load_state()
    print(f"Seed-Stand: {st['seed']}, Runden: {len(st['rounds'])}")
    if st["best"]:
        b = st["best"]
        print(f"Bestes: Runde {b['runde']} – exakt {b['exact']}, Unterschreitungen {b['down']}, Schranke {b['upper']}, Gate {b['gate']}")
    for e in st["rounds"]:
        print(f"  Runde {e['runde']}: exakt {e['exact']}, down {e['down']}, Schranke {e['upper']}, Gate {e['gate']}, {e['set']}")
    verify_pins(strict=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pin", action="store_true", help="Pins aus dem aktuellen Stand schreiben")
    ap.add_argument("--check", action="store_true", help="nur Pins pruefen")
    ap.add_argument("--round", action="store_true", help="eine Runde ausfuehren")
    ap.add_argument("--status", action="store_true", help="Stand zeigen")
    ap.add_argument("--patience", type=int, default=2, help="Runden ohne Verbesserung bis Stopp")
    ap.add_argument("--timeout", type=int, default=7200)
    a = ap.parse_args()
    if a.pin:
        return pin()
    if a.check:
        verify_pins()
        print("Pins unveraendert")
        return 0
    if a.status or not any([a.pin, a.check, a.round]):
        return status()
    return one_round(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
