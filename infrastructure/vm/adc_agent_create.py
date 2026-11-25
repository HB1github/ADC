"""Beantragt weitere ADC-Agenten in Paperclip (Iteration 8). Laeuft in der VM.
Paperclip verlangt eine Board-Freigabe (`/agent-hires`): Das Skript stellt nur den Antrag, **freigeben muss das Board (Hakan) in der
Oberflaeche** (Approvals); es gibt sich nie selbst frei.
Baut die adapterConfig selbst (Wrapper, Audit, Broker-Umgebung); Paperclip liefert Umgebungswerte beim Lesen geschwaerzt, sie lassen sich nicht kopieren.
Aufruf: adc_agent_create.py [Rolle ...]   (Standard: ceo project_management). Vorhandene Agenten bleiben unveraendert.
Board-Anmeldung wie bei adc_agent_env.py (Passwort aus ~/adc-wp6/board.pw, wird nie ausgegeben)."""
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

H = str(Path.home())
BASE = "http://localhost:3100"
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(m, p, d=None):
    r = urllib.request.Request(BASE + p, method=m, data=json.dumps(d).encode() if d is not None else None,
                               headers={"Origin": BASE, "Content-Type": "application/json"})
    return json.load(op.open(r))


def agent_config(role):
    b = H + "/adc-wp1b"
    plain = lambda v: {"type": "plain", "value": v}
    env = {"ADC_WP6_DIR": plain(H + "/adc-wp6"), "DO_NOT_TRACK": plain("1"), "PAPERCLIP_TELEMETRY_DISABLED": plain("1"),
           "ADC_AUDIT_DB": plain(b + "/run/audit.db"), "ADC_AUDIT_KEY_FILE": plain(b + "/run/audit.key"),
           "ADC_CORE_BIN": plain(b + "/bin/adc-core"), "ADC_AGENT": plain(b + "/infrastructure/vm/adc_ollama_agent.py"),
           "ADC_DATA_CLASS": plain("Internal"), "ADC_BRAIN_SOCKET": plain(b + "/run/broker/b.sock"),
           "ADC_ROLES_FILE": plain(b + "/run/broker/roles.json"),
           "ADC_TOOLS_FILE": plain(b + "/run/broker/tools.json")}
    return {"cwd": H + "/adc-wp6", "command": "/usr/bin/python3",
            "args": [b + "/infrastructure/vm/adc_audited_run.py", "--role", role], "timeoutSec": 300, "env": env}


def main():
    roles = sys.argv[1:] or ["ceo", "project_management"]
    call("POST", "/api/auth/sign-in/email",
         {"email": "board@adc.invalid", "password": Path(H + "/adc-wp6/board.pw").read_text().strip()})
    company = Path(H + "/adc-wp6/company.id").read_text().strip()
    agents = {a["name"]: a for a in call("GET", f"/api/companies/{company}/agents")}
    for role in roles:
        if role in agents:
            print(role, "vorhanden, unveraendert")
            continue
        cfg = agent_config(role)
        body = {"name": role, "role": "general", "adapterType": "process", "adapterConfig": cfg,
                "runtimeConfig": {"heartbeat": {"enabled": False, "maxConcurrentRuns": 20}}}
        try:
            a = call("POST", f"/api/companies/{company}/agent-hires", body)
        except urllib.error.HTTPError as e:
            sys.exit(f"{role}: HTTP {e.code} {e.read()[:300]!r}")
        print(role, "Antrag gestellt (wartet auf Board-Freigabe):", json.dumps(a)[:200])


if __name__ == "__main__":
    main()
