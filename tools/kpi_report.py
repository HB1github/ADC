#!/usr/bin/env python3
"""Kennzahlen aus der ADC-Audit-Kette (nur lesend).

Beantwortet die Frage, die der Klassifizierer-Holdout nicht beantwortet: Wie oft laufen
Aufgaben, wie lange dauern sie, wie oft scheitern sie, wie oft eskaliert der Mensch, wie oft
lehnt der Broker ab, und wie oft findet die Wissenssuche nichts.

Aufruf: tools/kpi_report.py --db ~/adc-wp1b/run/audit.db [--json] [--since 2026-11-01]

Grundsatz: Nur Kennzahlen ausgeben, die aus Audit-Eintraegen tatsaechlich ableitbar sind.
Alles andere (Akzeptanzrate, Zeitersparnis, Korrektheit) braucht eine Stichprobe mit
Menschen und wird hier ausdruecklich nicht geschaetzt.
"""
import argparse
import json
import sqlite3
import sys
from datetime import UTC, datetime

METRICS = {
    "runs_started": "Anzahl gestarteter Agentenlaeufe (run_start)",
    "runs_completed": "Anzahl erfolgreich beendeter Laeufe (run_end)",
    "runs_failed": "Anzahl fehlgeschlagener Laeufe (run_failed)",
    "runs_skipped": "Anzahl Laeufe ohne Eingaben (kein Modellaufruf, zaehlen nicht in die Dauer)",
    "run_duration_p50_sec": "Median Dauer je Lauf in Sekunden (ohne uebersprungene Laeufe)",
    "run_duration_p90_sec": "90-Prozent-Dauer je Lauf in Sekunden (ohne uebersprungene Laeufe)",
    "model_calls": "Anzahl Modellaufrufe",
    "model_call_error_rate": "Anteil Modellaufrufe mit Fehler",
    "class_distribution": "Verteilung der ermittelten Datenklassen",
    "hitl_requests": "Anzahl an den Menschen gestellter Freigabeanfragen",
    "hitl_approved": "Anteil angenommener Freigaben",
    "hitl_rejected": "Anteil abgelehnter Freigaben",
    "broker_calls": "Anzahl Broker-Aufrufe",
    "broker_denied_rate": "Anteil abgelehnter Broker-Aufrufe",
    "broker_denied_reasons": "Ablehnungsgruende im Broker",
    "brain_searches": "Anzahl Wissenssuchen",
    "brain_searches_without_hits_rate": "Anteil Wissenssuchen ohne Treffer",
}

NOT_FROM_AUDIT = {
    "akzeptanzrate": "Anteil KI-Entwuerfe ohne wesentliche Aenderung (Mensch vergleicht)",
    "zeitersparnis": "Zeit je Vorgang vorher/nachher (Stichprobe)",
    "korrektheit": "fachliche Richtigkeit (Golden Set mit Soll-Ergebnis)",
}


class KpiError(Exception):
    pass


def _payload(raw):
    try:
        p = json.loads(raw)
        return p if isinstance(p, dict) else {}
    except (TypeError, ValueError):
        return {}


def _pct(part, total):
    return round(100.0 * part / total, 1) if total else None


def _percentile(values, q):
    """Lineare Interpolation zwischen den Nachbarwerten (Standardperzentil)."""
    if not values:
        return None
    v = sorted(values)
    pos = q * (len(v) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (pos - lo), 1)


def collect(db, since=None):
    """Liest die Audit-Kette (read-only) und liefert die Kennzahlen als dict."""
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    except sqlite3.Error as e:
        raise KpiError(f"db_unreadable: {e}") from e
    try:
        rows = list(conn.execute(
            "SELECT seq, ts, event_type, payload FROM audit ORDER BY seq"))
    except sqlite3.Error as e:
        raise KpiError(f"schema_unreadable: {e}") from e
    finally:
        conn.close()

    events = {}          # event_type -> Anzahl
    classes = {}         # class -> Anzahl
    denied = {}          # reason -> Anzahl
    start_ts = {}        # run_id -> ts (ms)
    durations = []       # Sekunden
    runs_skipped = 0
    model_calls = model_errors = 0
    hitl_req = hitl_ok = hitl_rej = 0
    broker_calls = broker_denied = 0
    searches = searches_empty = 0

    for seq, ts, ev, raw in rows:
        if since is not None and ts < since:
            continue
        p = _payload(raw)
        events[ev] = events.get(ev, 0) + 1
        if ev == "run_start":
            rid = p.get("run_id")
            if isinstance(rid, str):
                start_ts[rid] = ts
        elif ev == "run_end" and p.get("skipped"):
            runs_skipped += 1
        elif ev in ("run_end", "run_failed"):
            rid = p.get("run_id")
            secs = p.get("secs")
            if isinstance(secs, (int, float)) and secs > 0:
                durations.append(float(secs))
            elif isinstance(rid, str) and rid in start_ts:
                durations.append((ts - start_ts[rid]) / 1000.0)
        elif ev == "model_call":
            model_calls += 1
            if p.get("ok") is False or p.get("error"):
                model_errors += 1
        elif ev == "classify_decision":
            cls = p.get("class")
            if isinstance(cls, str):
                classes[cls] = classes.get(cls, 0) + 1
        elif ev == "hitl_request":
            hitl_req += 1
        elif ev == "hitl_approved":
            hitl_ok += 1
        elif ev == "hitl_rejected":
            hitl_rej += 1
        elif ev == "broker_call":
            broker_calls += 1
            if p.get("decision") == "deny":
                broker_denied += 1
                reason = str(p.get("reason", "unknown"))
                denied[reason] = denied.get(reason, 0) + 1
        elif ev == "brain_search":
            searches += 1
            if p.get("hits") == 0:
                searches_empty += 1

    return {
        "entries": sum(events.values()),
        "since": datetime.fromtimestamp(since / 1000, UTC).isoformat() if since else None,
        "runs_started": events.get("run_start", 0),
        "runs_completed": events.get("run_end", 0),
        "runs_failed": events.get("run_failed", 0),
        "runs_skipped": runs_skipped,
        "run_duration_p50_sec": _percentile(durations, 0.5),
        "run_duration_p90_sec": _percentile(durations, 0.9),
        "model_calls": model_calls,
        "model_call_error_rate": _pct(model_errors, model_calls),
        "class_distribution": dict(sorted(classes.items())),
        "hitl_requests": hitl_req,
        "hitl_approved": _pct(hitl_ok, hitl_ok + hitl_rej),
        "hitl_rejected": _pct(hitl_rej, hitl_ok + hitl_rej),
        "broker_calls": broker_calls,
        "broker_denied_rate": _pct(broker_denied, broker_calls),
        "broker_denied_reasons": dict(sorted(denied.items())),
        "brain_searches": searches,
        "brain_searches_without_hits_rate": _pct(searches_empty, searches),
        "event_counts": dict(sorted(events.items())),
        "not_from_audit": NOT_FROM_AUDIT,
    }


def render(r):
    lines = [
        f"Audit-Eintraege: {r['entries']}" + (f" (seit {r['since']})" if r["since"] else ""),
        (f"Laeufe: {r['runs_started']} gestartet, {r['runs_completed']} beendet, "
         f"{r['runs_failed']} fehlgeschlagen, {r['runs_skipped']} uebersprungen"),
        f"Dauer je Lauf: p50 {r['run_duration_p50_sec']} s, p90 {r['run_duration_p90_sec']} s",
        f"Modellaufrufe: {r['model_calls']}, Fehlerquote {r['model_call_error_rate']} %",
        f"Klassen: {r['class_distribution'] or '-'}",
        (f"HITL: {r['hitl_requests']} Anfragen, {r['hitl_approved']} % angenommen, "
         f"{r['hitl_rejected']} % abgelehnt"),
        f"Broker: {r['broker_calls']} Aufrufe, {r['broker_denied_rate']} % abgelehnt"
        + (f" {r['broker_denied_reasons']}" if r["broker_denied_reasons"] else ""),
        (f"Wissenssuche: {r['brain_searches']} Suchen, "
         f"{r['brain_searches_without_hits_rate']} % ohne Treffer"),
        "",
        "Nicht aus dem Audit ableitbar (nur per Stichprobe): " + ", ".join(r["not_from_audit"]),
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Kennzahlen aus der ADC-Audit-Kette (nur lesend)")
    ap.add_argument("--db", required=True, help="Pfad zur audit.db")
    ap.add_argument("--since", help="nur Eintraege ab Datum (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true", help="JSON statt Tabelle")
    a = ap.parse_args()
    since = None
    if a.since:
        try:
            since = int(datetime.strptime(a.since, "%Y-%m-%d")
                        .replace(tzinfo=UTC).timestamp() * 1000)
        except ValueError:
            print("ERROR: --since erwartet YYYY-MM-DD", file=sys.stderr)
            return 2
    try:
        r = collect(a.db, since)
    except KpiError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
