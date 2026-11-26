import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import tool_registry as tr


def reg(**tools):
    return tr.from_dict({"version": 1, "tools": tools})


def tool(kind="read", risk="low", approval=False, aliases=None):
    return {"kind": kind, "risk": risk, "approval": approval, "aliases": aliases or []}


def test_produktive_registry_passt_zu_den_rollen():
    r = tr.load(ROOT / "AGENTS" / "tools.json")
    roles = json.loads((ROOT / "AGENTS" / "roles.json").read_text(encoding="utf-8"))
    assert tr.check_roles(r, roles) == []


def test_unbekanntes_werkzeug_ist_fail_closed():
    r = reg(a=tool())
    with pytest.raises(tr.ToolError, match="tool_unknown"):
        tr.authorize(r, {"tools": {"a": "read"}}, "b")


def test_rolle_ohne_das_werkzeug_wird_abgelehnt():
    r = reg(a=tool())
    with pytest.raises(tr.ToolError, match="tool_not_in_role"):
        tr.authorize(r, {"tools": {"x": "read"}}, "a")


def test_alias_erlaubt_aufruf():
    r = reg(a=tool(aliases=["brain.search"]))
    d = tr.authorize(r, {"tools": {"brain.search": "read"}}, "a")
    assert d["risk"] == "low"
    assert tr.authorize(r, {"tools": {"brain.search": "read"}}, "brain.search")["tool"] == "a"


def test_schreibwerkzeug_mit_leserecht_wird_abgelehnt():
    r = reg(a=tool(kind="write", risk="medium"))
    with pytest.raises(tr.ToolError, match="permission_too_weak"):
        tr.authorize(r, {"tools": {"a": "read"}}, "a")
    assert tr.authorize(r, {"tools": {"a": "write"}}, "a")["kind"] == "write"


def test_exec_und_write_sind_nicht_gegenseitig_erlaubt():
    r = reg(a=tool(kind="exec", risk="medium"))
    with pytest.raises(tr.ToolError, match="permission_too_weak"):
        tr.authorize(r, {"tools": {"a": "write"}}, "a")


def test_hohes_risiko_ohne_freigabe_ist_ungueltig():
    with pytest.raises(tr.ToolError, match="hohes Risiko"):
        reg(a=tool(kind="write", risk="high", approval=False))


def test_lesewerkzeug_mit_freigabepflicht_ist_ungueltig():
    with pytest.raises(tr.ToolError, match="Lesewerkzeug"):
        reg(a=tool(kind="read", approval=True))


def test_doppelter_alias_ist_ungueltig():
    with pytest.raises(tr.ToolError, match="doppelt"):
        reg(a=tool(aliases=["x"]), b=tool(aliases=["x"]))


def test_rollenpruefung_meldet_unbekanntes_und_falsche_art():
    r = reg(a=tool(kind="write", risk="medium"))
    errors = tr.check_roles(r, {"roles": {"r": {"tools": {"a": "read", "z": "read"}}}})
    assert any("unbekanntes Werkzeug" in e for e in errors)
    assert any("passt nicht zu Art" in e for e in errors)


def test_allowed_tools_listet_nur_die_rolle():
    r = reg(a=tool(), b=tool(), c=tool(aliases=["alt"]))
    assert tr.allowed_tools(r, {"tools": {"a": "read", "alt": "read"}}) == ["a", "c"]


def test_risk_at_least_fail_closed_bei_unbekanntem_werkzeug():
    r = reg(a=tool(risk="medium"))
    assert tr.risk_at_least(r, "a", "medium")
    assert not tr.risk_at_least(r, "a", "high")
    assert tr.risk_at_least(r, "fehlt", "low")
