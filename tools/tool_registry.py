"""Werkzeug-Registry mit Risikoklasse und fail-closed Erzwingung (P3).

Die Registry (`AGENTS/tools.json`) ist die versionierte Quelle: welches Werkzeug
existiert, ob es liest/schreibt/ausfuehrt, wie riskant es ist und ob es eine
menschliche Freigabe braucht. Rollen (`AGENTS/roles.json`) duerfen nur Werkzeuge
nutzen, die dort stehen **und** deren Art zur Rollen-Berechtigung passt.
Unbekanntes Werkzeug ist kein Freibrief, sondern ein Fehler.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KINDS = ("read", "write", "exec")
RISKS = ("low", "medium", "high")
_KIND_RANK = {"read": 0, "write": 1, "exec": 1}
_RISK_RANK = {r: i for i, r in enumerate(RISKS)}


class ToolError(ValueError):
    """Registry-Verstoss oder nicht erlaubter Aufruf (kein fachlicher Ausgang)."""


@dataclass(frozen=True)
class Tool:
    name: str
    kind: str
    risk: str
    approval: bool
    aliases: tuple[str, ...]

    def matches(self, name: str) -> bool:
        return name == self.name or name in self.aliases


@dataclass(frozen=True)
class Registry:
    version: int
    tools: dict[str, Tool]

    def get(self, name: str) -> Tool | None:
        if name in self.tools:
            return self.tools[name]
        return next((t for t in self.tools.values() if name in t.aliases), None)


def load(path: str | Path) -> Registry:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return from_dict(raw)


def from_dict(raw: dict[str, Any]) -> Registry:
    version = raw.get("version")
    if not isinstance(version, int) or version < 1:
        raise ToolError("registry: version fehlt oder ist ungueltig")
    entries = raw.get("tools")
    if not isinstance(entries, dict) or not entries:
        raise ToolError("registry: tools fehlt oder ist leer")
    tools: dict[str, Tool] = {}
    for name, e in entries.items():
        if not isinstance(e, dict):
            raise ToolError(f"{name}: eintrag ist kein Objekt")
        kind = e.get("kind")
        risk = e.get("risk")
        if kind not in KINDS:
            raise ToolError(f"{name}: unbekannte Art {kind!r}")
        if risk not in RISKS:
            raise ToolError(f"{name}: unbekannte Risikoklasse {risk!r}")
        approval = e.get("approval", False)
        if not isinstance(approval, bool):
            raise ToolError(f"{name}: approval muss true/false sein")
        if kind in ("write", "exec") and risk == "high" and not approval:
            raise ToolError(f"{name}: hohes Risiko ohne Freigabe ist nicht zulaessig")
        if kind == "read" and approval:
            raise ToolError(f"{name}: Lesewerkzeug mit Freigabepflicht ist nicht zulaessig")
        aliases = e.get("aliases", [])
        if not isinstance(aliases, list) or not all(isinstance(a, str) and a for a in aliases):
            raise ToolError(f"{name}: aliases muss eine Liste nicht-leerer Strings sein")
        tools[name] = Tool(name, kind, risk, approval, tuple(aliases))
    seen: dict[str, str] = {}
    for t in tools.values():
        for alias in (t.name, *t.aliases):
            if alias in seen and seen[alias] != t.name:
                raise ToolError(f"alias {alias!r} ist doppelt ({seen[alias]}, {t.name})")
            seen[alias] = t.name
    return Registry(version, tools)


def check_roles(registry: Registry, roles_doc: dict[str, Any]) -> list[str]:
    """Prueft Registry gegen Rollen; gibt eine Liste von Fehlern zurueck (leer = ok)."""
    errors: list[str] = []
    roles = roles_doc.get("roles")
    if not isinstance(roles, dict):
        return ["roles: 'roles' fehlt"]
    for role_id, role in roles.items():
        if not isinstance(role, dict):
            errors.append(f"{role_id}: kein Objekt")
            continue
        tools = role.get("tools")
        if not isinstance(tools, dict):
            errors.append(f"{role_id}: 'tools' fehlt")
            continue
        for name, perm in tools.items():
            tool = registry.get(name)
            if tool is None:
                errors.append(f"{role_id}: unbekanntes Werkzeug {name!r}")
                continue
            if perm not in KINDS:
                errors.append(f"{role_id}/{name}: unbekannte Berechtigung {perm!r}")
                continue
            if _KIND_RANK[perm] < _KIND_RANK[tool.kind] or (
                perm == "exec" and tool.kind != "exec"
            ) or (perm != "exec" and tool.kind == "exec"):
                errors.append(
                    f"{role_id}/{name}: Berechtigung {perm!r} passt nicht zu Art {tool.kind!r}"
                )
    return errors


def authorize(registry: Registry, role: dict[str, Any], tool_name: str) -> dict[str, Any]:
    """Entscheidung fuer einen Aufruf. Unbekanntes Werkzeug und fehlende Rollenfreigabe sind Fehler."""
    if not isinstance(role, dict):
        raise ToolError("role_unknown")
    tool = registry.get(tool_name)
    if tool is None:
        raise ToolError(f"tool_unknown:{tool_name}")
    role_tools = role.get("tools")
    if not isinstance(role_tools, dict):
        raise ToolError("role_without_tools")
    perm = next((p for n, p in role_tools.items() if tool.matches(n)), None)
    if perm is None:
        raise ToolError(f"tool_not_in_role:{tool.name}")
    if perm not in KINDS or _KIND_RANK[perm] < _KIND_RANK[tool.kind] or (
        (perm == "exec") != (tool.kind == "exec")
    ):
        raise ToolError(f"permission_too_weak:{tool.name}")
    return {
        "tool": tool.name,
        "kind": tool.kind,
        "risk": tool.risk,
        "approval_required": tool.approval,
    }


def risk_at_least(registry: Registry, tool_name: str, level: str) -> bool:
    """True, wenn das Werkzeug mindestens die Stufe hat; unbekannt zaehlt als hoechste (fail-closed)."""
    tool = registry.get(tool_name)
    if tool is None:
        return True
    if level not in _RISK_RANK:
        raise ToolError(f"unbekannte Risikostufe {level!r}")
    return _RISK_RANK[tool.risk] >= _RISK_RANK[level]


def allowed_tools(registry: Registry, role: dict[str, Any]) -> list[str]:
    """Namen, die die Rolle laut Registry nutzen darf (fuer tools/list)."""
    role_tools = role.get("tools") if isinstance(role, dict) else None
    if not isinstance(role_tools, dict):
        return []
    out = []
    for name in registry.tools:
        try:
            authorize(registry, role, name)
        except ToolError:
            continue
        out.append(name)
    return out


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Werkzeug-Registry pruefen")
    ap.add_argument("--registry", default="AGENTS/tools.json")
    ap.add_argument("--roles", default="AGENTS/roles.json")
    a = ap.parse_args()
    reg = load(a.registry)
    roles = json.loads(Path(a.roles).read_text(encoding="utf-8"))
    errors = check_roles(reg, roles)
    if errors:
        print("\n".join(errors))
        return 1
    print(f"OK: {len(reg.tools)} Werkzeuge, Rollen konsistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
