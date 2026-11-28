#!/usr/bin/env python3
"""E2E-Test HITL-Inbox + Steuerung (Iteration 4 WP1/WP2) gegen eine laufende Paperclip-Instanz mit installiertem ADC-Plugin.

Nur Wegwerf-Schluessel (Audit-Key = Server, Approver-Key = Hakan-Ersatz) und eine Wegwerf-Audit-DB.
Env: PC_URL (Default http://127.0.0.1:3100), PC_COOKIE (curl-Cookiedatei der Board-Session), PC_COMPANY_ID, ADC_CORE_BIN,
     PLUGIN_DIR (Pfad zum gebauten Plugin), WORK (Arbeitsverzeichnis).
"""
import http.cookiejar
import json
import os
import subprocess
import sys
import unittest
import urllib.request
from pathlib import Path

# E2E gegen eine laufende Paperclip-Instanz: ohne die Umgebung sauber ueberspringen statt die Sammlung abzubrechen.
MISSING = [k for k in ("ADC_CORE_BIN", "PC_COMPANY_ID", "PC_COOKIE", "PLUGIN_DIR") if not os.environ.get(k)]
if MISSING:
    raise unittest.SkipTest(f"E2E-Umgebung fehlt: {', '.join(MISSING)}")

URL = os.environ.get("PC_URL", "http://127.0.0.1:3100")
CORE = os.environ["ADC_CORE_BIN"]
CID = os.environ["PC_COMPANY_ID"]
PLUGIN_DIR = os.environ["PLUGIN_DIR"]
WORK = Path(os.environ.get("WORK", "/tmp/adc-inbox-e2e"))
WORK.mkdir(parents=True, exist_ok=True)

jar = http.cookiejar.MozillaCookieJar()
for line in Path(os.environ["PC_COOKIE"]).read_text().splitlines():  # curl -c Format ("#HttpOnly_"-Praefix)
    line = line.removeprefix("#HttpOnly_")
    if line.strip() and not line.startswith("#"):
        p = line.split("\t")
        if len(p) == 7:
            jar.set_cookie(http.cookiejar.Cookie(0, p[5], p[6], None, False, p[0], True, False, p[2], True, p[3] == "TRUE", None, False, None, None, {}))
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
fails = []


def api(method, path, body=None):
    req = urllib.request.Request(URL + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Origin": URL, "Content-Type": "application/json"})
    try:
        with op.open(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return {"_http": e.code, "_body": e.read().decode()[:300]}


def core(*args, inp=None):
    p = subprocess.run([CORE, *args], input=inp, capture_output=True, text=True, check=False)
    return p.returncode, (p.stdout + p.stderr).strip()


def wait_status(agent_id, want_paused, tries=20):
    """Status-Aenderungen werden von Paperclip asynchron uebernommen: kurz abfragen."""
    import time
    for _ in range(tries):
        st = next(x for x in data("agents", {"companyId": CID})["agents"] if x["id"] == agent_id)["status"]
        if (st == "paused") == want_paused:
            return True
        time.sleep(0.5)
    return False


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if not cond and detail else ""))
    if not cond:
        fails.append(name)


def seed():
    return os.urandom(32).hex()


audit_key, appr_key = WORK / "audit.key", WORK / "approver.key"
for k in (audit_key, appr_key):
    k.write_text(seed())
    k.chmod(0o600)
_, appr_pub = core("pubkey", "--key-stdin", inp=appr_key.read_text())
_, audit_pub = core("pubkey", "--key-stdin", inp=audit_key.read_text())
(WORK / "approver.pub").write_text(appr_pub)
(WORK / "approvers.json").write_text(json.dumps({"rp_id": "localhost", "origin": "http://localhost:3100",
                                                 "approvers": {"hakan": {"ed25519": appr_pub}}}))
(WORK / "audit.pub").write_text(audit_pub)
db = WORK / "audit.db"
if db.exists():
    db.unlink()
for s in ("-wal", "-shm"):
    Path(str(db) + s).unlink(missing_ok=True)

# Plugin neu installieren (Capabilities) und konfigurieren
uid = api("GET", "/api/auth/get-session")["user"]["id"]
for p in api("GET", "/api/plugins"):
    if p.get("pluginKey") == "adc.audit-view":
        api("DELETE", f"/api/plugins/{p['id']}?purge=true")
pid = api("POST", "/api/plugins/install", {"packageName": PLUGIN_DIR, "isLocalPath": True})["id"]


def configure(allowed):
    api("POST", f"/api/plugins/{pid}/config", {"companyId": CID, "configJson": {
        "auditDb": str(db), "pubkeyFile": str(WORK / "audit.pub"), "coreBin": CORE, "auditKeyFile": str(audit_key),
        "approverPubkeyFile": str(WORK / "approver.pub"), "approversFile": str(WORK / "approvers.json"), "approverId": "hakan", "allowedUserIds": allowed}})


def data(key, params=None):
    r = api("POST", f"/api/plugins/{pid}/data/{key}", {"companyId": CID, "params": params or {}})
    return r.get("data", r)


def action(key, params):
    r = api("POST", f"/api/plugins/{pid}/actions/{key}", {"companyId": CID, "params": params})
    return r.get("data", r)


def resume(agent_id, reason, with_token=True):
    """Fortsetzen: erst die Anfrage in der Kette anlegen, dann mit Token ueber sie entscheiden."""
    rq = action("resume-request", {"agentId": agent_id})
    token = sign(appr_key, rq["issue_id"], rq["diff_hash"]) if with_token else ""
    return action("agent-resume", {"agentId": agent_id, "reason": reason, "issue_id": rq["issue_id"],
                                   "diff_hash": rq["diff_hash"], "token": token})


def request(rid, text, risk):
    _rc, out = core("hitl-request", "--db", str(db), "--audit-key-file", str(audit_key), "--id", rid, "--author", "agent:research",
                   "--action", text, "--class", "Confidential", "--tier", "T1", "--policy", "tier_rule: Confidential -> T1 Deny (HITL)",
                   "--context-sha256", "ab" * 32, "--risk", risk)
    return json.loads(out)


def sign(key, rid, dh, ttl=900):
    return core("sign-approval", "--issue", rid, "--diff-hash", dh, "--approver", "hakan", "--ttl-secs", str(ttl), "--key-stdin", inp=key.read_text())[1]


configure(uid)
a, b = request("req-A", "Daten an Tier 1 senden", "high"), request("req-B", "Datei schreiben /docs/x.md", "low")
inbox = data("inbox")
check("Inbox: 2 offen, Risiko hoch zuerst", [x["issue_id"] for x in inbox["pending"]] == ["req-A", "req-B"], str(inbox)[:200])

r = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": "kein-token"})
check("Muell-Token abgelehnt", r.get("ok") is False and "malformed" in r.get("message", ""), str(r))
r = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": sign(audit_key, "req-A", a["diff_hash"])})
check("Selbstfreigabe mit Agent-/Server-Key abgelehnt", r.get("ok") is False, str(r))
r = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": sign(appr_key, "req-A", "sha256:" + "00" * 32)})
check("Token fuer falschen Diff-Hash abgelehnt", r.get("ok") is False, str(r))
r = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": sign(appr_key, "req-A", a["diff_hash"], ttl=0)})
check("abgelaufenes Token abgelehnt", r.get("ok") is False, str(r))
check("nach Fehlversuchen weiter offen", len(data("inbox")["pending"]) == 2)
tok = sign(appr_key, "req-A", a["diff_hash"])
r = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": tok})
check("gueltiges Token: freigegeben", r.get("ok") is True, str(r))
r2 = action("approve", {"issue_id": "req-A", "diff_hash": a["diff_hash"], "token": tok})
check("Replay/Doppelfreigabe abgelehnt", r2.get("ok") is False, str(r2))
inbox = data("inbox")
check("req-A entschieden: freigegeben", any(x["issue_id"] == "req-A" and x["status"] == "freigegeben" for x in inbox["decided"]))
check("Fehlversuche in der Ansicht", len(inbox["attempts"]) >= 1)

check("Ablehnen ohne Begruendung verweigert", action("deny", {"issue_id": "req-B", "reason": ""}).get("ok") is False)
check("Ablehnen mit Begruendung", action("deny", {"issue_id": "req-B", "reason": "Ziel unklar, bitte praezisieren"}).get("ok") is True)
check("req-B abgelehnt", any(x["issue_id"] == "req-B" and x["status"] == "abgelehnt" for x in data("inbox")["decided"]))

configure("anderer-nutzer")
check("Nicht erlaubter Nutzer: Schreiben verweigert", action("deny", {"issue_id": "x", "reason": "nur Test"}).get("message") == "user_not_allowed")
configure("")
check("Ohne Konfiguration: Schreiben gesperrt", action("agent-pause", {"agentId": "x", "reason": "nur Test"}).get("message") == "allowedUserIds_not_configured")
configure(uid)

# Steuerung
ag = data("agents", {"companyId": CID})["agents"]
tgt = ag[0]
check("Agentenansicht: Statistikfelder je Agent", all({"runs_24h", "failed_24h", "last_run"} <= x.keys() for x in ag), str(ag)[:200])
r = action("agent-pause", {"agentId": tgt["id"], "reason": ""})
check("Pause ohne Begruendung verweigert", r.get("ok") is False)
r = action("agent-pause", {"agentId": tgt["id"], "reason": "Test: Pause per Plugin"})
check("Pause wirkt", r.get("ok") is True and wait_status(tgt["id"], True), str(r))
r = resume(tgt["id"], "Test: ohne Token", with_token=False)
check("Resume ohne Token abgelehnt", r.get("ok") is False and wait_status(tgt["id"], True, 4), str(r))
r = resume(tgt["id"], "Test: mit Token")
check("Resume mit Hakan-Token wirkt", r.get("ok") is True and wait_status(tgt["id"], False), str(r))
r = action("kill-switch", {"reason": "Test: Kill-Switch"})
agents_after = data("agents", {"companyId": CID})["agents"]
check("Kill-Switch pausiert alle", r.get("ok") is True and all(wait_status(x["id"], True) for x in agents_after), str(r))
for x in agents_after:  # aufraeumen: einzeln mit Token fortsetzen
    resume(x["id"], "Test: aufraeumen")
check("Aufraeumen: keiner pausiert", all(wait_status(x["id"], False) for x in agents_after))
check("control_action-Eintraege sichtbar", len(data("agents", {"companyId": CID})["actions"]) >= 4)

rc, out = core("verify", "--db", str(db), "--pubkey-file", str(WORK / "audit.pub"))
check("Audit-Kette verifiziert", rc == 0, out)
ev = json.loads(core("audit-export", "--db", str(db), "--pubkey-file", str(WORK / "audit.pub"), "--limit", "500")[1])["events"]
kinds = {e["event_type"] for e in ev}
check("Ereignisse hitl_request/approved/denied/rejected/control_action vorhanden", {"hitl_request", "hitl_approved", "hitl_denied", "hitl_rejected", "control_action"} <= kinds, str(kinds))
print("ERGEBNIS:", "ALLE TESTS BESTANDEN" if not fails else f"{len(fails)} FEHLER: {fails}")
sys.exit(1 if fails else 0)
