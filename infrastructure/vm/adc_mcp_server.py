#!/usr/bin/env python3
"""Read-only MCP-Server (stdio, JSON-RPC 2.0, stateless) fuer ADC.

Stellt drei Werkzeuge bereit, ohne eigene Schreibpfade:

  adc_brain_search  Suche im Second-Brain-Index, ausschliesslich ueber den Broker-Socket
                    (ADC_BRAIN_SOCKET). Rolle und Klassengrenze kommen aus der Umgebung,
                    nie aus dem Werkzeugaufruf.
  adc_brain_read    Eine Notiz lesen, ebenfalls ueber den Broker.
  adc_classify      Datenklasse eines Textes ueber `adc-core classify` (schreibt classify_decision
                    in die Audit-Kette; ohne ADC_AUDIT_DB/ADC_AUDIT_KEY_FILE verweigert).

Sicherheitsmodell: fail-closed. Fehlt der Broker, die Rolle oder die Klassengrenze, wird
abgelehnt. Der Broker prueft Rolle, Tool-Recht und Klassengrenze zusaetzlich selbst.

Aufruf (Client startet den Prozess, Kommunikation ueber stdin/stdout):
  ADC_BRAIN_SOCKET=... ADC_ROLES_FILE=... ADC_MCP_ROLE=research_innovation adc_mcp_server.py

Nur stdout ist Protokoll; Diagnose geht nach stderr.
"""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

try:
    import tool_registry
except ImportError:  # pragma: no cover - deploy ohne Repo-Checkout
    tool_registry = None

NAME = "adc-core-mcp"
VERSION = "1.0.0"
DEFAULT_PROTOCOL = "2026-07-28"
ORDER = ["Public", "Internal", "Confidential", "Restricted", "Secret"]

TOOLS = [
    {
        "name": "adc_brain_search",
        "description": (
            "Sucht im freigegebenen Second Brain (Vektorsuche ueber den Broker). "
            "Liefert Treffer mit Pfad, Abschnitt, Datenklasse und Text. "
            "Die Klassengrenze der Rolle wird vor der Suche erzwungen."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "minLength": 1, "maxLength": 1000},
                "k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "adc_brain_read",
        "description": (
            "Liest eine Notiz aus dem freigegebenen Second Brain ueber den Broker. "
            "Notizen oberhalb der Rollenfreigabe werden abgelehnt."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "minLength": 1, "maxLength": 400}},
            "required": ["path"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "adc_classify",
        "description": (
            "Bestimmt die ADC-Datenklasse (Public/Internal/Confidential/Restricted/Secret) "
            "eines Textes nach ADR-0025 und schreibt die Entscheidung ins Audit. "
            "Read-only: der Text wird nicht gespeichert."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "minLength": 1, "maxLength": 20000}},
            "required": ["text"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
]
TOOL_NAMES = {t["name"] for t in TOOLS}


def role_clearance():
    """Freigabe der konfigurierten Rolle (AGENTS/roles.json), zusaetzlich durch ADC_MCP_MAX_CLASS gedeckelt.

    Fehlt alles, gilt Public (niedrigste Stufe); der Broker lehnt dann ohnehin ab.
    """
    clearance = "Public"
    path = os.environ.get("ADC_ROLES_FILE")
    role = os.environ.get("ADC_MCP_ROLE", "")
    if path and role:
        try:
            with open(path, encoding="utf-8") as f:
                clearance = json.load(f)["roles"][role]["clearance"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
    cap = os.environ.get("ADC_MCP_MAX_CLASS")
    if cap:
        if cap not in ORDER:
            return None
        if ORDER.index(cap) < ORDER.index(clearance):
            clearance = cap
    return clearance


def tools_registry():
    """Versionierte Werkzeug-Registry; ohne Datei wird nichts erlaubt (fail-closed)."""
    if tool_registry is None:
        raise RuntimeError("tools_registry_missing")
    path = os.environ.get("ADC_TOOLS_FILE")
    if not path:
        roles = os.environ.get("ADC_ROLES_FILE")
        path = str(Path(roles).with_name("tools.json")) if roles else ""
    if not path or not Path(path).is_file():
        raise RuntimeError("tools_registry_missing")
    try:
        return tool_registry.load(path)
    except (OSError, ValueError) as e:
        raise RuntimeError(f"tools_registry_invalid:{e}") from e


def role_entry():
    """Vollstaendiger Rolleneintrag (nicht nur Clearance) fuer die Werkzeugpruefung."""
    path = os.environ.get("ADC_ROLES_FILE")
    role = os.environ.get("ADC_MCP_ROLE", "")
    if not path or not role:
        raise RuntimeError("role_unknown")
    try:
        with open(path, encoding="utf-8") as f:
            entry = json.load(f)["roles"][role]
    except (OSError, ValueError, KeyError, TypeError):
        raise RuntimeError("role_unknown") from None
    if not isinstance(entry, dict) or not entry.get("active", False):
        raise RuntimeError("role_inactive")
    return entry


def authorize(name):
    """Werkzeug gegen Registry und Rolle pruefen; Freigabepflicht wird hier abgelehnt."""
    decision = tool_registry.authorize(tools_registry(), role_entry(), name)
    if decision["approval_required"]:
        raise RuntimeError(f"approval_required:{decision['tool']}")
    return decision


def run_id():
    return os.environ.get("ADC_MCP_RUN_ID") or f"mcp-{os.getpid()}-{int(time.time())}"


def broker(req):
    """Eine Anfrage an den Broker (Unix-Socket, eine JSON-Zeile). Fehler -> Ausnahme."""
    path = os.environ.get("ADC_BRAIN_SOCKET")
    if not path:
        raise RuntimeError("broker_unconfigured")
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(120)
        s.connect(path)
        s.sendall((json.dumps(req) + "\n").encode())
        line = s.makefile().readline()
    if not line:
        raise RuntimeError("broker_no_response")
    resp = json.loads(line)
    if not resp.get("ok"):
        raise RuntimeError(str(resp.get("error", "broker_error")))
    return resp


def brain_request(tool, **args):
    role = os.environ.get("ADC_MCP_ROLE", "")
    clearance = role_clearance()
    if not role or not clearance:
        raise RuntimeError("role_unknown")
    req = {"tool": tool, "role": role, "class": clearance, "run_id": run_id(), **args}
    return broker(req)


def classify(text):
    db = os.environ.get("ADC_AUDIT_DB")
    key = os.environ.get("ADC_AUDIT_KEY_FILE")
    if not db or not key:
        raise RuntimeError("classify_unavailable")
    core = os.environ.get("ADC_CORE_BIN", "adc-core")
    p = subprocess.run(
        [core, "classify", "--db", db, "--audit-key-file", key,
         "--actor", f"agent:{os.environ.get('ADC_MCP_ROLE', 'mcp')}", "--run-id", run_id()],
        input=text, capture_output=True, text=True, timeout=300, check=False,
    )
    if p.returncode != 0:
        raise RuntimeError("classify_failed")
    out = json.loads(p.stdout.strip().splitlines()[-1])
    return {"class": out["class"], "reason": out.get("reason")}


def call_tool(name, args):
    if name not in TOOL_NAMES:
        raise RuntimeError("tools_unknown")
    authorize(name)
    if name == "adc_brain_search":
        q = args.get("query")
        if not isinstance(q, str) or not q:
            raise RuntimeError("query_missing")
        k = args.get("k", 5)
        if not isinstance(k, int) or not 1 <= k <= 20:
            raise RuntimeError("k_invalid")
        hits = brain_request("brain.search", query=q[:1000], k=k).get("hits", [])
        lines = [
            f"[{h.get('class')}] {h.get('path')}#{h.get('heading')} (score {h.get('score'):.3f})\n{h.get('text')}"
            for h in hits if isinstance(h, dict) and isinstance(h.get("score"), (int, float))
        ]
        return "\n\n".join(lines) if lines else "Keine Treffer innerhalb der Rollenfreigabe."
    if name == "adc_brain_read":
        path = args.get("path")
        if not isinstance(path, str) or not path:
            raise RuntimeError("path_missing")
        resp = brain_request("brain.read", path=path[:400])
        return f"[{resp.get('class')}] {path}\n{resp.get('body', '')}"
    out = classify(str(args.get("text", "")))
    return f"{out['class']} ({out.get('reason')})"


def handle(msg):
    """Eine JSON-RPC-Nachricht verarbeiten; Rueckgabe None bedeutet: keine Antwort (Notification)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
    method = msg.get("method")
    mid = msg.get("id")
    params = msg.get("params") or {}
    if mid is None and isinstance(method, str) and method.startswith("notifications/"):
        return None
    if method == "initialize":
        asked = params.get("protocolVersion") if isinstance(params, dict) else None
        version = asked if isinstance(asked, str) and asked.startswith("20") else DEFAULT_PROTOCOL
        return {
            "jsonrpc": "2.0", "id": mid,
            "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": NAME, "version": VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        try:
            allowed = set(tool_registry.allowed_tools(tools_registry(), role_entry()))
        except (RuntimeError, ValueError):
            allowed = set()
        return {"jsonrpc": "2.0", "id": mid,
                "result": {"tools": [t for t in TOOLS if t["name"] in allowed]}}
    if method == "tools/call":
        if not isinstance(params, dict):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "invalid params"}}
        name = params.get("name")
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "invalid params"}}
        try:
            text = call_tool(name, args)
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"content": [{"type": "text", "text": text}], "isError": False}}
        except (RuntimeError, ValueError, OSError, KeyError, IndexError) as e:
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"content": [{"type": "text", "text": f"denied:{e}"}], "isError": True}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            try:
                resp = handle(msg)
            except Exception as e:  # noqa: BLE001 - letzte Absicherung: nie abstuerzen, nie Interna leaken
                mid = msg.get("id") if isinstance(msg, dict) else None
                resp = {"jsonrpc": "2.0", "id": mid,
                        "error": {"code": -32603, "message": f"internal error: {type(e).__name__}"}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
