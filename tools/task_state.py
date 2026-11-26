"""Aufgaben-Zustand des Assistenten (P0.1, PLAN_CHAT_VOICE_ASSISTANT.md Par. 4).

Reine Logik, keine Ein-/Ausgabe, keine Abhaengigkeit: pruefen, fortschreiben,
wiederaufnehmen. Die Audit-Kette bleibt die Quelle der Wahrheit; dieses Modul
beschreibt nur, welche Schritte ein Auftrag hat und was als naechstes erlaubt ist.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

CLASSES = ["Public", "Internal", "Confidential", "Restricted", "Secret"]
STEP_KINDS = ["retrieve", "read", "decide", "draft", "approve", "notify"]
STATES = ["planning", "running", "awaiting_approval", "done", "escalated", "aborted"]
OUTCOMES = ["done", "awaiting", "failed", "skipped"]
ARTIFACT_KINDS = ["answer_draft", "check_report", "note", "summary"]


class TaskError(ValueError):
    """Verletzung des Aufgabenmodells (nicht: ein fachlicher Ausgang)."""


@dataclass
class Step:
    n: int
    kind: str
    tool: str | None = None
    status: str = "open"
    outcome: str | None = None
    artifact: str | None = None
    hits: int | None = None
    note: str | None = None


@dataclass
class Artifact:
    id: str
    kind: str
    sha256: str
    cls: str


@dataclass
class Task:
    task_id: str
    goal: str
    role: str
    cls: str
    state: str = "planning"
    steps: list[Step] = field(default_factory=list)
    artifacts: list[Artifact] = field(default_factory=list)
    abort_reason: str | None = None

    # -- Konstruktion -----------------------------------------------------
    @staticmethod
    def from_dict(d: dict[str, Any]) -> Task:
        if not isinstance(d, dict):
            raise TaskError("task muss ein Objekt sein")
        for k in ("task_id", "goal", "role", "class"):
            if not isinstance(d.get(k), str) or not d[k].strip():
                raise TaskError(f"feld {k} fehlt oder ist leer")
        t = Task(
            task_id=d["task_id"],
            goal=d["goal"],
            role=d["role"],
            cls=d["class"],
            state=d.get("state", "planning"),
            abort_reason=d.get("abort_reason"),
        )
        for i, raw in enumerate(d.get("steps") or [], start=1):
            if not isinstance(raw, dict):
                raise TaskError(f"schritt {i} ist kein Objekt")
            t.steps.append(
                Step(
                    n=raw.get("n", i),
                    kind=raw.get("kind", ""),
                    tool=raw.get("tool"),
                    status=raw.get("status", "open"),
                    outcome=raw.get("outcome"),
                    artifact=raw.get("artifact"),
                    hits=raw.get("hits"),
                    note=raw.get("note"),
                )
            )
        for raw in d.get("artifacts") or []:
            if not isinstance(raw, dict):
                raise TaskError("artefakt ist kein Objekt")
            t.artifacts.append(Artifact(raw.get("id", ""), raw.get("kind", ""), raw.get("sha256", ""), raw.get("class", "")))
        t.validate()
        return t

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "goal": self.goal,
            "role": self.role,
            "class": self.cls,
            "state": self.state,
            "abort_reason": self.abort_reason,
            "steps": [
                {k: v for k, v in vars(s).items() if v is not None} for s in self.steps
            ],
            "artifacts": [
                {"id": a.id, "kind": a.kind, "sha256": a.sha256, "class": a.cls} for a in self.artifacts
            ],
        }

    # -- Pruefung ---------------------------------------------------------
    def validate(self) -> None:
        if self.cls not in CLASSES:
            raise TaskError(f"unbekannte Klasse {self.cls!r}")
        if self.state not in STATES:
            raise TaskError(f"unbekannter Zustand {self.state!r}")
        if not self.steps:
            raise TaskError("aufgabe braucht mindestens einen schritt")
        seen = set()
        for s in self.steps:
            if s.n in seen:
                raise TaskError(f"schrittnummer {s.n} doppelt")
            seen.add(s.n)
            if s.kind not in STEP_KINDS:
                raise TaskError(f"unbekannte Schrittart {s.kind!r}")
            if s.status not in ("open", "done"):
                raise TaskError(f"unbekannter Schrittstatus {s.status!r}")
            if s.outcome is not None and s.outcome not in OUTCOMES:
                raise TaskError(f"unbekannter Ausgang {s.outcome!r}")
            if s.kind in ("retrieve", "read") and s.status == "done" and s.outcome == "done" and not s.tool:
                raise TaskError(f"schritt {s.n}: Werkzeug fehlt bei erledigtem {s.kind}")
            if s.artifact is not None and s.artifact not in {a.id for a in self.artifacts}:
                raise TaskError(f"schritt {s.n}: artefakt {s.artifact!r} nicht deklariert")
        for a in self.artifacts:
            if a.kind not in ARTIFACT_KINDS:
                raise TaskError(f"unbekannte Artefaktart {a.kind!r}")
            if a.cls not in CLASSES:
                raise TaskError(f"artefakt {a.id!r}: unbekannte Klasse {a.cls!r}")
            if rank(a.cls) > rank(self.cls):
                raise TaskError(f"artefakt {a.id!r} ist hoeher eingestuft als die Aufgabe ({a.cls} > {self.cls})")
            if not a.sha256.startswith("sha256:") or len(a.sha256) != 71:
                raise TaskError(f"artefakt {a.id!r}: sha256 fehlt oder ist ungueltig")
        if self.state == "aborted" and not self.abort_reason:
            raise TaskError("abgebrochene Aufgabe braucht einen Grund")
        if self.state == "awaiting_approval" and not any(
            s.kind == "approve" and s.status == "open" for s in self.steps
        ):
            raise TaskError("awaiting_approval ohne offenen Freigabeschritt")
        if self.state == "done":
            if any(s.status != "done" for s in self.steps):
                raise TaskError("done, aber Schritte sind offen")
            for s in self.steps:
                if s.kind == "approve" and s.outcome not in ("done", "skipped"):
                    raise TaskError("done ohne abgeschlossene Freigabe")
        if self.state in ("planning", "running", "awaiting_approval") and self.next_open() is None:
            raise TaskError(f"zustand {self.state}, aber kein offener schritt")
        if self.state == "escalated" and not self.abort_reason:
            raise TaskError("eskalierte Aufgabe braucht einen Grund")
        if self.state == "done" and not self.artifacts:
            raise TaskError("done ohne Artefakt ist nicht belegbar")

    # -- Fortschritt ------------------------------------------------------
    def next_open(self) -> Step | None:
        """Naechster offener Schritt in Reihenfolge (Wiederaufnahme)."""
        for s in sorted(self.steps, key=lambda x: x.n):
            if s.status != "done":
                return s
        return None

    def complete_step(self, n: int, outcome: str = "done", *, tool: str | None = None,
                      artifact: str | None = None, hits: int | None = None,
                      note: str | None = None) -> Task:
        """Schritt abschliessen und Zustand nachziehen. Gibt eine neue Aufgabe zurueck."""
        if self.state in ("done", "aborted"):
            raise TaskError(f"aufgabe ist {self.state}, kein Schritt mehr erlaubt")
        if outcome not in OUTCOMES:
            raise TaskError(f"unbekannter Ausgang {outcome!r}")
        step = next((s for s in self.steps if s.n == n), None)
        if step is None:
            raise TaskError(f"schritt {n} existiert nicht")
        if step.status == "done":
            raise TaskError(f"schritt {n} ist schon abgeschlossen")
        for s in sorted(self.steps, key=lambda x: x.n):
            if s.n < n and s.status != "done":
                raise TaskError(f"schritt {s.n} ist noch offen (Reihenfolge)")
        step.status = "done"
        step.outcome = outcome
        if tool:
            step.tool = tool
        if artifact:
            if artifact not in {a.id for a in self.artifacts}:
                raise TaskError(f"artefakt {artifact!r} nicht deklariert")
            step.artifact = artifact
        if hits is not None:
            step.hits = hits
        if note:
            step.note = note
        self._advance()
        self.validate()
        return self

    def abort(self, reason: str) -> Task:
        if not reason or not reason.strip():
            raise TaskError("Abbruch braucht einen Grund")
        if self.state in ("done", "aborted"):
            raise TaskError(f"aufgabe ist {self.state}")
        self.state = "aborted"
        self.abort_reason = reason.strip()
        self.validate()
        return self

    def escalate(self, reason: str) -> Task:
        if not reason or not reason.strip():
            raise TaskError("Eskalation braucht einen Grund")
        if self.state in ("done", "aborted"):
            raise TaskError(f"aufgabe ist {self.state}")
        self.state = "escalated"
        self.abort_reason = reason.strip()
        self.validate()
        return self

    def _advance(self) -> None:
        nxt = self.next_open()
        if nxt is None:
            self.state = "done"
            return
        self.state = "awaiting_approval" if nxt.kind == "approve" else "running"


def rank(cls: str) -> int:
    """Klassenrang; unbekannt ist ein Fehler, nie stillschweigend 0 (fail-closed)."""
    if cls not in CLASSES:
        raise TaskError(f"unbekannte Klasse {cls!r}")
    return CLASSES.index(cls)


def load(path: str) -> Task:
    with open(path, encoding="utf-8") as f:
        return Task.from_dict(json.load(f))
