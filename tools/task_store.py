"""Session- und Aufgabenablage des Assistenten (P0.4, Plan Par. 4).

Eine Aufgabe ist ein Verzeichnis: `task.json` (Zustand nach `tools/task_state.py`)
und `events.jsonl` (Gesprächs- und Schrittspur, nur anhängen). Schreiben ist
atomar, IDs werden geprüft; die Audit-Kette bleibt die beweisende Quelle, diese
Ablage ist die Arbeitskopie für Wiederaufnahme.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from task_state import Task, TaskError

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class StoreError(ValueError):
    """Ungueltige ID oder kaputter Bestand (kein fachlicher Ausgang)."""


@dataclass(frozen=True)
class Summary:
    task_id: str
    goal: str
    state: str
    cls: str
    role: str
    steps: int
    open_steps: int


class Store:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    # -- Pfade ------------------------------------------------------------
    def _dir(self, task_id: str) -> Path:
        if not isinstance(task_id, str) or not _ID_RE.match(task_id):
            raise StoreError(f"ungueltige task_id {task_id!r}")
        p = (self.root / task_id).resolve()
        if self.root.resolve() not in p.parents:
            raise StoreError("task_id verlaesst das Verzeichnis")
        return p

    def _task_file(self, task_id: str) -> Path:
        return self._dir(task_id) / "task.json"

    def _events_file(self, task_id: str) -> Path:
        return self._dir(task_id) / "events.jsonl"

    # -- Aufgaben ---------------------------------------------------------
    def create(self, task: Task) -> Task:
        d = self._dir(task.task_id)
        if (d / "task.json").exists():
            raise StoreError(f"aufgabe {task.task_id} existiert schon")
        d.mkdir(parents=True, exist_ok=True)
        self._write(self._task_file(task.task_id), task.to_dict())
        self.append_event(task.task_id, "task_created", {"goal": task.goal, "class": task.cls})
        return task

    def save(self, task: Task) -> Task:
        """Validiert und schreibt den Zustand; nur fuer bestehende Aufgaben."""
        self._dir(task.task_id)
        task.validate()
        if not self._task_file(task.task_id).exists():
            raise StoreError(f"aufgabe {task.task_id} existiert nicht")
        self._write(self._task_file(task.task_id), task.to_dict())
        return task

    def load(self, task_id: str) -> Task:
        p = self._task_file(task_id)
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise StoreError(f"aufgabe {task_id} nicht gefunden") from None
        except (OSError, ValueError) as e:
            raise StoreError(f"aufgabe {task_id} unlesbar: {e}") from e
        try:
            return Task.from_dict(raw)
        except TaskError as e:
            raise StoreError(f"aufgabe {task_id} ungueltig: {e}") from e

    def list(self) -> list[Summary]:
        if not self.root.is_dir():
            return []
        out = []
        for d in sorted(self.root.iterdir()):
            if not d.is_dir() or not (d / "task.json").is_file():
                continue
            try:
                t = self.load(d.name)
            except StoreError:
                continue
            out.append(
                Summary(
                    task_id=t.task_id,
                    goal=t.goal,
                    state=t.state,
                    cls=t.cls,
                    role=t.role,
                    steps=len(t.steps),
                    open_steps=sum(1 for s in t.steps if s.status != "done"),
                )
            )
        return out

    def resume(self, task_id: str) -> tuple[Task, int | None]:
        """Aufgabe plus Nummer des naechsten offenen Schritts (None = fertig)."""
        t = self.load(task_id)
        nxt = t.next_open()
        return t, (nxt.n if nxt else None)

    # -- Ereignisse -------------------------------------------------------
    def append_event(self, task_id: str, kind: str, payload: dict[str, Any] | None = None) -> None:
        if not isinstance(kind, str) or not kind.strip():
            raise StoreError("event braucht eine Art")
        d = self._dir(task_id)
        d.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"kind": kind, "payload": payload or {}}, ensure_ascii=False, sort_keys=True)
        with open(self._events_file(task_id), "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

    def events(self, task_id: str) -> Iterator[dict[str, Any]]:
        p = self._events_file(task_id)
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return
        for lineno, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except ValueError as e:
                raise StoreError(f"ereignis {lineno} unlesbar: {e}") from e

    # -- Schreiben --------------------------------------------------------
    @staticmethod
    def _write(path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
