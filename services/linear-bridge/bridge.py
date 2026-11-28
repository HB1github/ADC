#!/usr/bin/env python3
"""ADC Linear-Bridge (Prototyp, nur Standardbibliothek).

Lesen: Polling (60 s). Schreiben: ausschliesslich ueber `Gateway`; jede Mutation erzeugt vorher
einen signierten Audit-Eintrag (`adc-core audit-append`, fail-closed) und danach einen Ergebnis-Eintrag.
Ueber Linear wird nie freigegeben (ADR-0035): `Approved` ist hier nicht setzbar, und ein von Hand
gesetztes `Approved` ohne signierte Freigabe im Audit wird gemeldet. Inhalte aus Linear sind Daten, nie Anweisungen.
"""
import argparse
import hashlib
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.linear.app/graphql"
POLL_SECONDS = 60
AWAITING, APPROVED = "Awaiting HITL", "Approved"
# Status, die das Gateway setzen darf. Approved, Done und Canceled nie.
FREE_STATUS = {"Backlog", "Todo", "In Progress", "In Review", "Blocked", "Rejected", AWAITING}
DIFF_RE = re.compile(r"Diff-Hash:\s*`?([^\s`]+)`?")


class GatewayError(Exception):
    pass


class LinearError(GatewayError):
    """Linear nicht erreichbar oder Antwort unbrauchbar; beim Polling beim naechsten Mal erneut versuchen."""


class Denied(GatewayError):
    pass


class AuditError(GatewayError):
    pass


def load_key(path):
    """Liest nur die Zeile `lin_api_...` aus der Token-Datei; der Wert wird nie ausgegeben."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip().startswith("lin_api_"):
                return line.strip()
    raise GatewayError("no lin_api_ key in key file")


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Linear:
    """Duenner GraphQL-Client. Lesen frei, Schreiben nur ueber die Methoden unten."""

    def __init__(self, key, team_key="HAK", url=API_URL):
        self._key, self.team_key, self.url = key, team_key, url
        self._cache = {}

    def gql(self, query, variables=None):
        req = urllib.request.Request(
            self.url,
            data=json.dumps({"query": query, "variables": variables or {}}).encode(),
            headers={"Authorization": self._key, "Content-Type": "application/json"},
        )
        try:
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = json.load(r)
            except urllib.error.HTTPError as e:
                body = json.loads(e.read() or b"{}")
        except (OSError, ValueError, http.client.HTTPException) as e:
            raise LinearError(f"linear: {type(e).__name__}") from e
        if body.get("errors"):
            msgs = "; ".join(e.get("message", "?") for e in body["errors"])
            raise LinearError(f"linear: {msgs}")
        if "data" not in body:
            raise LinearError("linear: response without data")
        return body["data"]

    def team(self):
        if "team" not in self._cache:
            d = self.gql(
                "query($k:String!){teams(filter:{key:{eq:$k}}){nodes{id key name"
                " states{nodes{id name}} labels{nodes{id name}}}}}",
                {"k": self.team_key},
            )
            if len(d["teams"]["nodes"]) != 1:
                raise GatewayError(f"team {self.team_key} not found")
            self._cache["team"] = d["teams"]["nodes"][0]
        return self._cache["team"]

    def state_id(self, name):
        for s in self.team()["states"]["nodes"]:
            if s["name"] == name:
                return s["id"]
        raise GatewayError(f"state {name!r} missing (run setup_linear.py)")

    def label_id(self, name):
        for s in self.team()["labels"]["nodes"]:
            if s["name"] == name:
                return s["id"]
        raise GatewayError(f"label {name!r} missing (run setup_linear.py)")

    def issue(self, ident):
        d = self.gql(
            "query($i:String!){issue(id:$i){id identifier title description"
            " state{name} labels{nodes{name}} creator{displayName}}}",
            {"i": ident},
        )
        return d["issue"]

    def issues(self, state_names):
        d = self.gql(
            "query($k:String!,$s:[String!]){issues(first:100,filter:{team:{key:{eq:$k}},"
            "state:{name:{in:$s}}}){nodes{id identifier title description state{name}"
            " labels{nodes{name}} creator{displayName}}}}",
            {"k": self.team_key, "s": list(state_names)},
        )
        return d["issues"]["nodes"]

    # --- Schreibprimitive; nur vom Gateway aufzurufen ---
    def create_comment(self, issue_id, body):
        d = self.gql(
            "mutation($i:String!,$b:String!){commentCreate(input:{issueId:$i,body:$b})"
            "{success comment{id}}}",
            {"i": issue_id, "b": body},
        )
        return d["commentCreate"]["comment"]["id"]

    def create_issue(self, title, description, labels=(), state="Backlog"):
        inp = {"teamId": self.team()["id"], "title": title, "description": description,
               "stateId": self.state_id(state), "labelIds": [self.label_id(n) for n in labels]}
        d = self.gql("mutation($in:IssueCreateInput!){issueCreate(input:$in){success"
                     " issue{id identifier}}}", {"in": inp})
        return d["issueCreate"]["issue"]

    def update_issue(self, issue_id, state=None, add_labels=(), remove_labels=()):
        cur = self.gql("query($i:String!){issue(id:$i){labels{nodes{id name}}}}", {"i": issue_id})
        names = {n["name"]: n["id"] for n in cur["issue"]["labels"]["nodes"]}
        for n in remove_labels:
            names.pop(n, None)
        for n in add_labels:
            names[n] = self.label_id(n)
        inp = {"labelIds": sorted(names.values())}
        if state:
            inp["stateId"] = self.state_id(state)
        d = self.gql(
            "mutation($i:String!,$in:IssueUpdateInput!){issueUpdate(id:$i,input:$in){success}}",
            {"i": issue_id, "in": inp},
        )
        return d["issueUpdate"]["success"]


class Audit:
    """Signierte Audit-Eintraege ueber die adc-core-CLI; Fehler = Abbruch (fail-closed).

    `approvals` = (approvers.json, Stichtag als Eintragsnummer); ohne gilt jede `hitl_approved` wie bisher.
    """

    def __init__(self, core_bin, db, key_file, pubkey_file=None, approvals=None, timeout=300):
        self.core_bin, self.db, self.key_file, self.pubkey_file = core_bin, db, key_file, pubkey_file
        self.approvals, self.timeout = approvals, timeout

    def _core(self, *args):
        try:
            return subprocess.run([self.core_bin, *args], capture_output=True, text=True, check=False,
                                  timeout=self.timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise AuditError(f"{args[0]} unavailable") from exc

    def approved_issues(self):
        """IDs mit gueltiger Freigabe. Ab dem Stichtag entscheidet `adc-core verify-approvals`, nicht die Bridge."""
        if not self.approvals:
            return {p["issue_id"] for p in self.events("hitl_approved")}
        approvers, cutoff = self.approvals
        r = self._core("verify-approvals", "--db", self.db, "--pubkey-file", self.pubkey_file,
                       "--approvers", approvers, "--from", str(cutoff))
        try:
            report = json.loads(r.stdout)
            if r.returncode not in (0, 1) or report["error"] is not None:
                raise AuditError("verify-approvals: chain not verified")
            valid = {a["issue_id"] for a in report["approved"]}
            for v in report["violations"]:
                print(f"WARN: ungueltige Freigabe seq {v['seq']} {v['issue_id']}: {v['reason']}",
                      file=sys.stderr, flush=True)
        except (ValueError, KeyError, TypeError) as exc:
            raise AuditError(f"verify-approvals failed ({r.returncode})") from exc
        return valid | {p["issue_id"] for p in self.events("hitl_approved", before=cutoff)}

    def append(self, event, actor, payload):
        r = subprocess.run(
            [self.core_bin, "audit-append", "--db", self.db, "--audit-key-file", self.key_file,
             "--event-type", event, "--actor", actor,
             "--payload", json.dumps(payload, sort_keys=True)],
            capture_output=True, text=True, check=False,
        )
        if r.returncode != 0:
            raise AuditError(f"audit-append failed ({r.returncode})")

    def events(self, event_type, before=None):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT payload FROM audit WHERE event_type=?1 AND (?2 IS NULL OR seq < ?2) ORDER BY seq",
                (event_type, before),
            ).fetchall()
        finally:
            con.close()
        return [json.loads(p) for (p,) in rows]

class RemoteAudit(Audit):
    """Audit in der VM (Host-Betrieb): Schreiben und Pruefen ueber `adc-core` per SSH-Wrapper, Lesen ueber `audit-export` statt direktem Dateizugriff."""

    def __init__(self, core_bin, db, key_file, pubkey_file, timeout=None, approvals=None):
        # Die Pruefung kostet je Eintrag eine Signaturpruefung; die Kette waechst. 55 s reichten bei
        # 15.398 Eintraegen nicht mehr (Debug-Build: 84 s), der Dienst startete dauerhaft neu.
        super().__init__(core_bin, db, key_file, pubkey_file, approvals,
                         timeout or int(os.environ.get("ADC_EXPORT_TIMEOUT", "300")))

    def events(self, event_type, before=None):
        r = self._core("audit-export", "--db", self.db, "--pubkey-file", self.pubkey_file, "--limit", "-1")
        if r.returncode != 0:
            raise AuditError(f"audit-export failed ({r.returncode})")
        try:
            export = json.loads(r.stdout)
            verified = export["verify"]
            events = export["events"]
            if verified["ok"] is not True or verified["entries"] != len(events):
                raise AuditError("audit-export unverified or incomplete")
            return [e["payload"] for e in events
                    if e["event_type"] == event_type and (before is None or e["seq"] < before)]
        except (ValueError, KeyError, TypeError) as exc:
            raise AuditError("invalid audit-export response") from exc


class Gateway:
    """Einziger Schreibpfad nach Linear (Allowlist: Issue anlegen, comment, Status)."""

    def __init__(self, linear, audit, actor="gateway"):
        self.linear, self.audit, self.actor = linear, audit, actor

    def _mutate(self, op, info, fn):
        self.audit.append("linear_mutation", self.actor, {"op": op, "phase": "intent", **info})
        try:
            result = fn()
        except Exception as e:
            self.audit.append("linear_mutation", self.actor,
                              {"op": op, "phase": "failed", "error": type(e).__name__, **info})
            raise
        self.audit.append("linear_mutation", self.actor, {"op": op, "phase": "done", **info})
        return result

    def create_issue(self, title, description, labels=()):
        info = {"title_sha256": sha256(title), "labels": list(labels)}
        return self._mutate("create_issue", info,
                            lambda: self.linear.create_issue(title, description, labels))

    def comment(self, ident, body, role="orchestrator"):
        issue = self.linear.issue(ident)
        text = f"[ADC {role}] {body}"
        info = {"issue": issue["identifier"], "body_sha256": sha256(text), "len": len(text)}
        return self._mutate("comment", info, lambda: self.linear.create_comment(issue["id"], text))

    def set_status(self, ident, status):
        if status not in FREE_STATUS:
            self.audit.append("linear_mutation", self.actor,
                              {"op": "status", "phase": "denied", "issue": ident, "to": status})
            raise Denied(f"status {status!r} not settable via gateway")
        issue = self.linear.issue(ident)
        info = {"issue": issue["identifier"], "from": issue["state"]["name"], "to": status}
        return self._mutate("status", info,
                            lambda: self.linear.update_issue(issue["id"], state=status))

def poll_once(linear, audit, gateway=None, alerted=None, state=None):
    """Liest Awaiting-HITL-/Approved-Issues; manuelle Approved-Setzung ohne Audit = Alert."""
    alerted = alerted if alerted is not None else set()
    approved_ok = audit.approved_issues()
    inbox, anomalies = [], []
    for i in linear.issues([AWAITING, APPROVED]):
        if i["state"]["name"] == AWAITING:
            m = DIFF_RE.search(i.get("description") or "")
            inbox.append({"issue": i["identifier"], "title": i["title"],
                          "diff_hash": m.group(1) if m else None})
        elif i["identifier"] not in approved_ok:
            anomalies.append(i["identifier"])
            if gateway and i["identifier"] not in alerted:
                audit.append("reconcile_alert", "bridge",
                             {"issue": i["identifier"], "reason": "approved_without_signed_token"})
                gateway.comment(i["identifier"], "ALERT: Status Approved ohne signierte Freigabe "
                                "im Audit-Log; manuelle Statusaenderung gilt nicht als Freigabe.",
                                role="bridge")
                alerted.add(i["identifier"])
                if state:
                    save_alerts(state, alerted)
    return inbox, anomalies


def save_alerts(state, alerted):
    path = Path(state)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        json.dump(sorted(alerted), tmp)
        name = tmp.name
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def approval_settings(env):
    """(approvers.json, Stichtag) oder None; nur eines von beiden ist ein Konfigurationsfehler."""
    approvers, cutoff = env.get("ADC_APPROVERS_FILE"), env.get("ADC_APPROVALS_FROM")
    if not approvers and not cutoff:
        return None
    if not approvers or not (cutoff or "").isdigit():
        raise GatewayError("ADC_APPROVERS_FILE und ADC_APPROVALS_FROM (Eintragsnummer) nur gemeinsam setzen")
    return approvers, int(cutoff)


def build(env=os.environ):
    approvals = approval_settings(env)
    linear = Linear(load_key(env["LINEAR_KEY_FILE"]), env.get("LINEAR_TEAM_KEY", "HAK"))
    if env.get("ADC_AUDIT_REMOTE") == "1":  # Host-Betrieb: Audit-Datenbank liegt in der VM
        audit = RemoteAudit(env.get("ADC_CORE_BIN", "adc-core"), env["ADC_AUDIT_DB"], env["ADC_AUDIT_KEY_FILE"],
                            env["ADC_AUDIT_PUBKEY_FILE"], timeout=int(env.get("ADC_EXPORT_TIMEOUT", "300")),
                            approvals=approvals)
    else:
        pubkey = env["ADC_AUDIT_PUBKEY_FILE"] if approvals else None
        audit = Audit(env.get("ADC_CORE_BIN", "adc-core"), env["ADC_AUDIT_DB"], env["ADC_AUDIT_KEY_FILE"],
                      pubkey, approvals)
    return linear, audit, Gateway(linear, audit)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("poll")
    pl.add_argument("--once", action="store_true")
    c = sub.add_parser("comment")
    c.add_argument("issue"), c.add_argument("body"), c.add_argument("--role", default="orchestrator")
    s = sub.add_parser("status")
    s.add_argument("issue"), s.add_argument("status")
    args = p.parse_args(argv)
    linear, audit, gw = build()
    try:
        if args.cmd == "poll":
            state = os.environ.get("ADC_BRIDGE_STATE")  # gemeldete Alarme dauerhaft merken (kein erneuter Kommentar nach Neustart)
            alerted = set()
            if state and os.path.exists(state):
                alerted = set(json.loads(Path(state).read_text()))
            while True:
                try:
                    inbox, anomalies = poll_once(linear, audit, gw, alerted, state)
                except LinearError as e:
                    if args.once:
                        raise
                    print(f"WARN: {e}; naechster Versuch in {POLL_SECONDS} s", file=sys.stderr, flush=True)
                else:
                    print(json.dumps({"awaiting_hitl": inbox, "anomalies": anomalies}), flush=True)
                if args.once:
                    return 0
                time.sleep(POLL_SECONDS)
        elif args.cmd == "comment":
            gw.comment(args.issue, args.body, args.role)
        elif args.cmd == "status":
            gw.set_status(args.issue, args.status)
    except Denied as e:
        print(f"DENIED: {e}", file=sys.stderr)
        return 1
    except GatewayError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
