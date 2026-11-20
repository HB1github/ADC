#!/usr/bin/env python3
"""Prüft BPMN-Dateien: Wohlgeformtheit, Flow-Referenzen, Shape/Edge je Element. Aufruf: python3 -I validate_bpmn.py *.bpmn"""
import sys
import xml.etree.ElementTree as ET
B = "{http://www.omg.org/spec/BPMN/20100524/MODEL}"
D = "{http://www.omg.org/spec/BPMN/20100524/DI}"
bad = 0
for path in sys.argv[1:]:
    root = ET.parse(path).getroot()
    proc = [e for e in root.iter() if e.tag == B + "process"]
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    nodes, flows = set(), []
    for p in proc:
        for e in p:
            t = e.tag.replace(B, "")
            if t == "sequenceFlow":
                flows.append(e)
            elif t not in ("laneSet", "documentation"):
                nodes.add(e.get("id"))
    errs = []
    for f in flows:
        for a in ("sourceRef", "targetRef"):
            if f.get(a) not in nodes:
                errs.append(f"{f.get('id')}: {a} unbekannt")
    for e in root.iter(B + "boundaryEvent"):
        if e.get("attachedToRef") not in nodes:
            errs.append(f"{e.get('id')}: attachedToRef unbekannt")
    for e in root.iter(B + "callActivity"):
        if e.get("calledElement") not in ids and e.get("calledElement") != "Process_HITL_Approval":
            errs.append(f"{e.get('id')}: calledElement unbekannt")
    shapes = {e.get("bpmnElement") for e in root.iter(D + "BPMNShape")}
    edges = {e.get("bpmnElement") for e in root.iter(D + "BPMNEdge")}
    lanes = {e.get("id") for e in root.iter(B + "lane")}
    for n in nodes | lanes:
        if n not in shapes:
            errs.append(f"{n}: BPMNShape fehlt")
    for f in flows:
        if f.get("id") not in edges:
            errs.append(f"{f.get('id')}: BPMNEdge fehlt")
    for x in (shapes | edges) - ids:
        errs.append(f"DI verweist auf unbekanntes Element {x}")
    for n in nodes:
        e = next(x for x in root.iter() if x.get("id") == n)
        if e.tag.endswith(("Task", "task", "Gateway", "Activity")) and not (
            any(f.get("targetRef") == n for f in flows) and any(f.get("sourceRef") == n for f in flows)
        ):
            errs.append(f"{n}: fehlender Ein-/Ausgang")
    print(path, "OK" if not errs else "FEHLER", f"({len(nodes)} Knoten, {len(flows)} Flows)")
    for m in errs:
        print("  ", m)
    bad += bool(errs)
sys.exit(bad)
