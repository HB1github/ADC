#!/usr/bin/env python3
"""Prueft PROCESSES/kpis.json gegen die BPMN-Dateien und die Metriken des KPI-Reports.

Aufruf: PROCESSES/validate_kpis.py [PROCESSES/kpis.json]
Exit 1 bei Befund. Prueft bewusst nur Verweise und Pflichtfelder, keine Zielwerte.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools"))
from kpi_report import METRICS  # gemeinsame Liste, keine Doppelpflege

PFLICHT = ("id", "name", "definition", "formel", "quelle", "ziel", "owner")
QUELLEN = {"audit", "stichprobe"}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "kpis.json"
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        print(f"FEHLER: {path}: {e}")
        return 1
    befunde = []
    if data.get("version") != 1:
        befunde.append("version muss 1 sein")
    ids = set()
    elemente_mit_metrik = set()
    for gruppe in ("prozesse", "piloten"):
        eintraege = data.get(gruppe)
        if not isinstance(eintraege, list) or not eintraege:
            befunde.append(f"{gruppe}: Liste fehlt oder ist leer")
            continue
        for k in eintraege:
            kid = k.get("id", "?")
            for f in PFLICHT:
                if not k.get(f):
                    befunde.append(f"{gruppe}/{kid}: Pflichtfeld '{f}' fehlt")
            if kid in ids:
                befunde.append(f"{gruppen_name(gruppe)}/{kid}: doppelte id")
            ids.add(kid)
            if k.get("quelle") not in QUELLEN:
                befunde.append(f"{gruppe}/{kid}: quelle muss audit oder stichprobe sein")
            if k.get("quelle") == "audit" and k.get("metrik") not in METRICS:
                befunde.append(f"{gruppe}/{kid}: metrik '{k.get('metrik')}' kennt der Report nicht")
            if gruppe == "prozesse":
                bpmn = k.get("bpmn")
                element = k.get("element")
                if not bpmn or not element:
                    befunde.append(f"{gruppe}/{kid}: bpmn und element sind Pflicht")
                    continue
                pfad = (ROOT / bpmn).resolve()
                if not str(pfad).startswith(str(HERE.resolve()) + "/"):
                    befunde.append(f"{gruppe}/{kid}: bpmn muss unter PROCESSES/ liegen")
                    continue
                if not pfad.is_file():
                    befunde.append(f"{gruppe}/{kid}: {bpmn} fehlt")
                    continue
                xml = pfad.read_text()
                if not re.search(rf'id="{re.escape(element)}"', xml):
                    befunde.append(f"{gruppe}/{kid}: Element '{element}' fehlt in {bpmn}")
                if k.get("quelle") == "audit":
                    schluessel = (bpmn, element, k.get("metrik"))
                    if schluessel in elemente_mit_metrik:
                        befunde.append(f"{gruppe}/{kid}: Metrik doppelt am selben Element")
                    elemente_mit_metrik.add(schluessel)
    prozesse = data.get("prozesse") if isinstance(data.get("prozesse"), list) else []
    if not any(k.get("quelle") == "audit" for k in prozesse):
        befunde.append("prozesse: mindestens eine KPI muss aus dem Audit messbar sein")
    for b in befunde:
        print(f"FEHLER: {b}")
    if befunde:
        return 1
    n = len(data["prozesse"]) + len(data["piloten"])
    print(f"OK: {n} KPIs ({len(data['prozesse'])} Prozess, {len(data['piloten'])} Pilot)")
    return 0


def gruppen_name(gruppe):
    return "prozesse" if gruppe == "prozesse" else "piloten"


if __name__ == "__main__":
    sys.exit(main())
