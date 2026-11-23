"""Paperclip-Aufgaben lesen und beantworten (Iteration 8). Laeuft in der VM, wird vom Host-Worker per SSH aufgerufen.
Meldet sich mit dem Board-Konto an (Passwort aus ~/adc-wp6/board.pw, wird nie ausgegeben).
  adc_tasks.py list                       offene Aufgaben (keine Chats) als JSON: id, identifier, title, description, role, status, comments
  adc_tasks.py fetch <anhang-id> <zieldatei>   Anhang einer Aufgabe herunterladen
  adc_tasks.py comment <issue-id> <datei>  Kommentar mit dem Dateiinhalt anlegen
  adc_tasks.py status <issue-id> <status>  Status setzen (done, cancelled, blocked, ...)
  adc_tasks.py create <rolle> <titel> [beschreibung]   Test-Aufgabe anlegen und dem Agenten zuweisen
Kommentare erscheinen unter dem Board-Konto; der Worker kennzeichnet sie im Text."""
import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

H = str(Path.home())
BASE = "http://localhost:3100"
OPEN = {"todo", "in_progress", "backlog", "blocked"}
COOKIES = Path(H + "/adc-wp6/tasks.cookies")  # Sitzung, Rechte 0600; verhindert wiederholte Anmeldungen (Paperclip begrenzt sie)
jar = http.cookiejar.MozillaCookieJar(str(COOKIES))
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(m, p, d=None):
    r = urllib.request.Request(BASE + p, method=m, data=json.dumps(d).encode() if d is not None else None,
                               headers={"Origin": BASE, "Content-Type": "application/json"})
    return json.load(op.open(r))


def login() -> str:
    company = Path(H + "/adc-wp6/company.id").read_text().strip()
    try:
        jar.load(ignore_discard=True, ignore_expires=True)
        call("GET", f"/api/companies/{company}/agents")  # Sitzung noch gueltig?
        return company
    except (OSError, urllib.error.HTTPError) as e:
        if isinstance(e, urllib.error.HTTPError) and e.code not in (401, 403):
            raise
    pw = Path(H + "/adc-wp6/board.pw").read_text().strip()
    call("POST", "/api/auth/sign-in/email", {"email": "board@adc.invalid", "password": pw})
    if not COOKIES.exists():
        os.close(os.open(COOKIES, os.O_WRONLY | os.O_CREAT, 0o600))
    jar.save(ignore_discard=True, ignore_expires=True)
    return company


def items(r):
    return r if isinstance(r, list) else r.get("items", [])


def visible(raw: list[dict]) -> list[str]:
    """Kommentartexte von Nutzern und Agenten, aelteste zuerst; Systemkommentare von Paperclip (ohne Autor) werden ausgeblendet."""
    ordered = sorted(raw, key=lambda c: c.get("createdAt", ""))
    return [c.get("body", "") for c in ordered if c.get("authorUserId") or c.get("authorAgentId")][-3:]


def attachments(issue_id: str) -> list[dict]:
    return [{"id": a["id"], "name": a.get("originalFilename") or "datei", "type": a.get("contentType") or "", "size": a.get("byteSize") or 0}
            for a in items(call("GET", f"/api/issues/{issue_id}/attachments"))]


def list_tasks(company: str) -> list[dict]:
    agents = {a["id"]: a["name"] for a in call("GET", f"/api/companies/{company}/agents")}
    out = []
    for i in items(call("GET", f"/api/companies/{company}/issues")):
        if i.get("conversationAgentId") or i.get("hiddenAt") or i.get("status") not in OPEN:
            continue
        role = agents.get(i.get("assigneeAgentId"))
        if not role:
            continue
        comments = visible(items(call("GET", f"/api/issues/{i['id']}/comments")))
        out.append({"id": i["id"], "identifier": i.get("identifier"), "title": i.get("title", ""),
                    "description": i.get("description") or "", "role": role, "status": i["status"], "comments": comments[-3:], "attachments": attachments(i["id"])})
    return out


def main() -> int:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    company = login()
    if cmd == "list":
        print(json.dumps(list_tasks(company)))
    elif cmd == "fetch" and len(args) == 2:
        data = op.open(urllib.request.Request(f"{BASE}/api/attachments/{args[0]}/content", headers={"Origin": BASE}), timeout=60).read()
        Path(args[1]).write_bytes(data)
    elif cmd == "comment" and len(args) == 2:
        call("POST", f"/api/issues/{args[0]}/comments", {"body": Path(args[1]).read_text()})
    elif cmd == "status" and len(args) == 2:
        print(call("PATCH", f"/api/issues/{args[0]}", {"status": args[1]}).get("status"))
    elif cmd == "create" and len(args) >= 2:
        agents = {a["name"]: a["id"] for a in call("GET", f"/api/companies/{company}/agents")}
        r = call("POST", f"/api/companies/{company}/issues",
                 {"title": args[1], "description": args[2] if len(args) > 2 else "", "assigneeAgentId": agents[args[0]],
                  "status": "todo"})
        print(r.get("identifier"), r.get("id"))
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
