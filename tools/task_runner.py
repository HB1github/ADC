"""Aufgabenlauf ueber MCP (P0.4, Plan Par. 4).

Fuehrt genau die Schritte aus, die der read-only MCP-Server kann: suchen und
lesen. Alles andere (Entscheiden, Entwerfen, Freigeben) bleibt beim Menschen
oder Modell. Der Runner schreibt Zustand und Ereignisse in `tools/task_store.py`
und bricht bei fehlender Grundlage ab, statt zu raten.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from task_state import Step, Task, TaskError
from task_store import Store

MCP_TOOL = {"retrieve": "adc_brain_search", "read": "adc_brain_read"}


class McpError(RuntimeError):
    pass


class McpClient:
    """Minimaler stdio-Client; spricht nur initialisieren und tools/call."""

    def __init__(self, cmd: list[str], env: dict[str, str] | None = None):
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={**os.environ, **(env or {})},
        )
        self._id = 0
        self._rpc("initialize", {
            "protocolVersion": "2026-07-28",
            "capabilities": {},
            "clientInfo": {"name": "adc-task-runner", "version": "0.1"},
        })

    def _rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.proc.stdin and self.proc.stdout
        self._id += 1
        msg = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}}
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise McpError("mcp_no_response")
        resp = json.loads(line)
        if "error" in resp:
            raise McpError(str(resp["error"].get("message", "mcp_error")))
        return resp["result"]

    def call(self, name: str, arguments: dict[str, Any]) -> str:
        result = self._rpc("tools/call", {"name": name, "arguments": arguments})
        text = "\n".join(c.get("text", "") for c in result.get("content", []) if isinstance(c, dict))
        if result.get("isError"):
            raise McpError(text.strip() or "mcp_tool_error")
        return text

    def close(self) -> None:
        if self.proc.stdin:
            self.proc.stdin.close()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)


def _step_args(task: Task, step: Step) -> dict[str, Any]:
    if step.kind == "retrieve":
        return {"query": (step.note or task.goal)[:1000], "k": 5}
    path = step.note or ""
    if not path:
        raise TaskError(f"schritt {step.n}: lesen braucht einen Pfad in note")
    return {"path": path[:400]}


def run_step(store: Store, client: McpClient, task_id: str) -> dict[str, Any]:
    """Einen Schritt ausfuehren. Ergebnis ist ein Bericht, kein zweiter Wahrheitsstand."""
    task = store.load(task_id)
    step = task.next_open()
    if step is None:
        return {"task_id": task_id, "state": task.state, "done": True}
    if step.kind == "approve":
        store.append_event(task_id, "approval_required", {"step": step.n})
        return {"task_id": task_id, "state": "awaiting_approval", "step": step.n,
                "reason": "hitl", "done": False}
    tool = MCP_TOOL.get(step.kind)
    if tool is None:
        store.append_event(task_id, "step_needs_model", {"step": step.n, "kind": step.kind})
        return {"task_id": task_id, "state": task.state, "step": step.n,
                "reason": "needs_model", "done": False}
    args = _step_args(task, step)
    try:
        text = client.call(tool, args)
    except McpError as e:
        task.abort(f"{tool}: {e}")
        store.save(task)
        store.append_event(task_id, "step_failed", {"step": step.n, "tool": tool, "error": str(e)})
        return {"task_id": task_id, "state": task.state, "step": step.n,
                "reason": str(e), "done": True}
    hits = len([b for b in text.split("\n\n") if b.strip()]) if step.kind == "retrieve" else None
    task.complete_step(step.n, tool=tool, hits=hits, note=step.note or None)
    store.save(task)
    store.append_event(task_id, "step_done", {
        "step": step.n, "tool": tool, "hits": hits, "chars": len(text),
    })
    out = {"task_id": task_id, "state": task.state, "step": step.n,
           "reason": "ok", "done": False}
    if step.kind == "retrieve":
        # Quellzeilen fuer die Antwort; der Text selbst wird nicht abgelegt (nur Trefferzahl).
        out["text"] = text
    return out


def run_until_blocked(store: Store, client: McpClient, task_id: str, max_steps: int = 20) -> list[dict[str, Any]]:
    """Mehrere Schritte, bis ein Bericht nicht mehr `reason: ok` liefert. Endlosschleife ausgeschlossen."""
    reports = []
    for _ in range(max_steps):
        r = run_step(store, client, task_id)
        reports.append(r)
        if r.get("reason") != "ok":
            break
    return reports


def default_client(root: str | Path) -> McpClient:
    script = Path(root) / "infrastructure" / "vm" / "adc_mcp_server.py"
    if not script.is_file():
        raise McpError(f"mcp_server_missing:{script}")
    return McpClient(["python3", str(script)])
