"""Traegt die Broker-Umgebung (ADC_BRAIN_SOCKET, ADC_ROLES_FILE, ADC_TOOLS_FILE) in die adapterConfig der Demo-Agenten ein (Iteration 8).
Laeuft in der VM. Meldet sich mit dem Board-Konto an (Passwort aus ~/adc-wp6/board.pw, wird nie ausgegeben), liest die
bestehende adapterConfig, ergaenzt nur die zwei Variablen und schreibt sie zurueck. Aufruf: adc_agent_env.py add|remove [Rolle ...]
Standard-Rollen: research qm. Sicherung der alten Konfiguration: ~/adc-wp1b/run/broker/adapterconfig-<Rolle>.bak.json"""
import http.cookiejar
import json
import os
import sys
import urllib.request
from pathlib import Path

H = os.path.expanduser("~")
B = H + "/adc-wp1b"
BASE = "http://localhost:3100"
KEYS = {"ADC_BRAIN_SOCKET": B + "/run/broker/b.sock", "ADC_ROLES_FILE": B + "/run/broker/roles.json",
        "ADC_TOOLS_FILE": B + "/run/broker/tools.json"}

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(m, p, d=None):
    r = urllib.request.Request(BASE + p, method=m, data=json.dumps(d).encode() if d is not None else None,
                               headers={"Origin": BASE, "Content-Type": "application/json"})
    return json.load(op.open(r))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    roles = sys.argv[2:] or ["research", "qm"]
    if mode not in ("add", "remove"):
        sys.exit("Aufruf: adc_agent_env.py add|remove [Rolle ...]")
    pw = Path(H + "/adc-wp6/board.pw").read_text().strip()
    call("POST", "/api/auth/sign-in/email", {"email": "board@adc.invalid", "password": pw})
    company = Path(H + "/adc-wp6/company.id").read_text().strip()
    agents = {a["name"]: a for a in call("GET", f"/api/companies/{company}/agents")}
    for role in roles:
        a = agents[role]
        cfg = a["adapterConfig"]
        bak = f"{B}/run/broker/adapterconfig-{role}.bak.json"
        if not os.path.exists(bak):
            with open(os.open(bak, os.O_WRONLY | os.O_CREAT, 0o600), "w") as f:
                json.dump(cfg, f)
        env = dict(cfg.get("env", {}))
        for k, v in KEYS.items():
            if mode == "add":
                env[k] = {"type": "plain", "value": v}
            else:
                env.pop(k, None)
        cfg["env"] = env
        call("PATCH", f"/api/agents/{a['id']}", {"adapterConfig": cfg, "replaceAdapterConfig": True})
        print(role, mode, "ok; env-Schluessel:", sorted(env))


if __name__ == "__main__":
    main()
