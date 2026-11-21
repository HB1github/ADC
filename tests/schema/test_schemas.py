import copy
import json
import pathlib
import unittest
from typing import ClassVar

import jsonschema
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
load = lambda p: json.loads((ROOT / p).read_text())
yml = lambda p: yaml.safe_load((ROOT / p).read_text())

AGENT = load("AGENTS/schema/agent.schema.json")
ROLE = load("SECURITY/schema/role.schema.json")
POLICY = load("SECURITY/schema/policy.schema.json")
VAL = jsonschema.Draft202012Validator


def valid(schema, doc):
    return VAL(schema).is_valid(doc)


def semantic_agent_errors(a):
    e = []
    if not a["audit_log_stream"].endswith("." + a["role_id"]):
        e.append("stream")
    if a.get("mvp_active") and any(t["access"] != "read" for t in a["allowed_tools"]):
        e.append("mvp_write")
    t = a["model_tier"]
    if a["data_classification_clearance"] == "Confidential" and t["allowed"] != ["T0"]:
        e.append("confidential_tier")
    if "T1" in t["allowed"] and a["data_classification_clearance"] != "Public":
        e.append("t1_nonpublic")
    if t["default"] not in t["allowed"]:
        e.append("default_not_allowed")
    return e


def semantic_policy_errors(p):
    return [
        r for r in p["rules"]
        if r["data_class"] in ("Confidential", "Restricted")
        and r["tier"] != "T0" and r["decision"] != "deny"
    ]


def mutate(doc, fn):
    d = copy.deepcopy(doc)
    fn(d)
    return d


class SchemaMeta(unittest.TestCase):
    def test_metaschema(self):
        for s in (AGENT, ROLE, POLICY):
            VAL.check_schema(s)


class AgentExamples(unittest.TestCase):
    names: ClassVar[list[str]] = ["AGENTS/examples/research.yaml", "AGENTS/examples/qm.yaml"]

    def test_valid(self):
        for n in self.names:
            d = yml(n)
            self.assertTrue(valid(AGENT, d), n)
            self.assertTrue(valid(ROLE, d), n)
            self.assertEqual(semantic_agent_errors(d), [], n)

    def test_all_existing_agents_valid(self):
        for p in (ROOT / "AGENTS").glob("*.yaml"):
            self.assertTrue(valid(AGENT, yaml.safe_load(p.read_text())), p.name)

    NEG: ClassVar[dict] = {
        "missing_goal": lambda d: d.pop("goal"),
        "bad_role_id": lambda d: d.update(role_id="Bad-ID"),
        "extra_field": lambda d: d.update(admin=True),
        "restricted_clearance": lambda d: d.update(data_classification_clearance="Restricted"),
        "bad_access": lambda d: d["allowed_tools"][0].update(access="delete"),
        "empty_tools": lambda d: d.update(allowed_tools=[]),
        "too_few_forbidden": lambda d: d.update(forbidden_actions=["nur eins"]),
        "bad_currency": lambda d: d["budget_limit"].update(currency="USD"),
        "negative_budget": lambda d: d["budget_limit"].update(amount=-1),
        "bad_tier": lambda d: d["model_tier"].update(default="T9"),
        "bad_stream": lambda d: d.update(audit_log_stream="foo"),
        "bad_escalation_target": lambda d: d["escalation_rules"][0].update(target="agent"),
    }

    def test_negative_schema(self):
        base = yml("AGENTS/examples/research.yaml")
        for name, fn in self.NEG.items():
            with self.subTest(name):
                self.assertFalse(valid(AGENT, mutate(base, fn)))

    def test_negative_semantic(self):
        base = yml("AGENTS/examples/research.yaml")
        cases = {
            "stream_mismatch": lambda d: d.update(audit_log_stream="adc.audit.other"),
            "write_in_mvp": lambda d: d["allowed_tools"][0].update(access="write"),
            "confidential_with_t1": lambda d: d.update(
                data_classification_clearance="Confidential",
                model_tier={"default": "T0", "allowed": ["T0", "T1"], "external_requires": "x"}),
            "t1_for_internal": lambda d: d["model_tier"].update(allowed=["T0", "T1"]),
            "default_not_allowed": lambda d: d["model_tier"].update(default="T1"),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                self.assertNotEqual(semantic_agent_errors(mutate(base, fn)), [])


class RoleSchema(unittest.TestCase):
    NEG: ClassVar[dict] = {
        "missing_tools": lambda d: d.pop("allowed_tools"),
        "missing_budget": lambda d: d.pop("budget_limit"),
        "secret_clearance": lambda d: d.update(data_classification_clearance="Secret"),
        "bad_tier": lambda d: d["model_tier"].update(allowed=["T3"]),
        "dup_tiers": lambda d: d["model_tier"].update(allowed=["T0", "T0"]),
        "bad_role_id": lambda d: d.update(role_id="1x"),
        "few_forbidden": lambda d: d.update(forbidden_actions=[]),
        "bad_period": lambda d: d["budget_limit"].update(period="year"),
    }

    def test_negative(self):
        base = yml("AGENTS/examples/qm.yaml")
        for name, fn in self.NEG.items():
            with self.subTest(name):
                self.assertFalse(valid(ROLE, mutate(base, fn)))


class PolicySchema(unittest.TestCase):
    def test_example_valid(self):
        p = yml("SECURITY/policy.example.yaml")
        self.assertTrue(valid(POLICY, p))
        self.assertEqual(semantic_policy_errors(p), [])

    NEG: ClassVar[dict] = {
        "default_allow": lambda d: d.update(default_decision="allow"),
        "missing_rules": lambda d: d.pop("rules"),
        "empty_rules": lambda d: d.update(rules=[]),
        "bad_data_class": lambda d: d["rules"][0].update(data_class="Secret"),
        "bad_tier": lambda d: d["rules"][0].update(tier="T5"),
        "bad_action": lambda d: d["rules"][0].update(action="delete"),
        "hitl_without_level": lambda d: d["rules"][0].update(decision="hitl"),
        "allow_with_level": lambda d: d["rules"][0].update(hitl_level="H1"),
        "extra_field": lambda d: d["rules"][0].update(foo=1),
        "bad_version": lambda d: d.update(version=0),
    }

    def test_negative_schema(self):
        base = yml("SECURITY/policy.example.yaml")
        for name, fn in self.NEG.items():
            with self.subTest(name):
                self.assertFalse(valid(POLICY, mutate(base, fn)))

    def test_negative_semantic(self):
        base = yml("SECURITY/policy.example.yaml")
        bad = mutate(base, lambda d: d["rules"].append(
            {"data_class": "Confidential", "tier": "T1", "action": "route", "decision": "allow"}))
        self.assertTrue(valid(POLICY, bad))
        self.assertNotEqual(semantic_policy_errors(bad), [])


if __name__ == "__main__":
    unittest.main()
