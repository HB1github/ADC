import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_roles

CLASSES = {"Public", "Internal", "Confidential"}


def test_roles_json_is_in_sync_with_yaml():
    assert build_roles.OUT.exists()
    assert build_roles.OUT.read_text(encoding="utf-8") == build_roles.render(build_roles.build())


def test_every_role_has_clearance_tier_tools_and_budget():
    roles = json.loads(build_roles.OUT.read_text(encoding="utf-8"))["roles"]
    assert len(roles) == len(list(build_roles.AGENTS.glob("*.yaml")))
    for rid, r in roles.items():
        assert r["clearance"] in CLASSES, rid
        assert r["default_tier"] in r["tiers"], rid
        assert r["tools"] and r["forbidden_actions"], rid
        assert r["budget_eur_month"] >= 0, rid


def test_roles_allowing_external_tiers_declare_a_release_condition():
    roles = json.loads(build_roles.OUT.read_text(encoding="utf-8"))["roles"]
    for rid, r in roles.items():
        if set(r["tiers"]) - {"T0"}:
            assert r["external_requires"], f"{rid}: T1/T2 erlaubt ohne external_requires (HITL-Bedingung)"
        assert r["default_tier"] == "T0", rid
