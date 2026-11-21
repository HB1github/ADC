#!/usr/bin/env python3
"""Erzeugt AGENTS/roles.json aus den Rollen-YAMLs (Iteration 6): die maschinenlesbare Fassung, die `adc-core` und die
Agenten zur Laufzeit lesen (keine YAML-Abhaengigkeit im Betrieb).

Aufruf: python3 tests/roles/build_roles.py          # schreibt AGENTS/roles.json
        python3 tests/roles/build_roles.py --check  # Exit 1, wenn roles.json nicht zu den YAMLs passt (CI)
"""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "AGENTS"
OUT = AGENTS / "roles.json"


def build() -> dict:
    roles = {}
    for f in sorted(AGENTS.glob("*.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        roles[d["role_id"]] = {
            "clearance": d["data_classification_clearance"],
            "tiers": d["model_tier"]["allowed"],
            "default_tier": d["model_tier"]["default"],
            "external_requires": d["model_tier"].get("external_requires"),
            "budget_eur_month": d["budget_limit"]["amount"],
            "active": bool(d.get("mvp_active", False)),
            "mode": d.get("mvp_mode", "inactive"),
            "tools": {t["name"]: t["access"] for t in d["allowed_tools"]},
            "forbidden_actions": d["forbidden_actions"],
        }
    return {"version": 1, "roles": roles}


def render(doc: dict) -> str:
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    text = render(build())
    if "--check" in argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("AGENTS/roles.json ist veraltet: python3 tests/roles/build_roles.py ausfuehren und committen")
            return 1
        print("OK: AGENTS/roles.json passt zu den Rollen-YAMLs")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"geschrieben: {OUT.relative_to(ROOT)} ({len(build()['roles'])} Rollen)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
