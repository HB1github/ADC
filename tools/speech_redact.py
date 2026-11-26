"""Ausgabe-Redaktion vor dem Vorlesen (P0.3, ADR-0034 Par. 2).

Sprache ist nicht loeschbar: ein vorgelesenes Passwort ist ein Vorfall. Diese
Stufe laeuft deshalb **nach** der Antwort und **vor** TTS und entfernt Secrets,
Kontonummern und Kontaktdaten. Erkannt wird deterministisch; ein Treffer ist
kein Hinweis, sondern eine Sperre fuer die betroffene Stelle.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    # Zuweisung: "Passwort: geheim123", "api_key=abc"
    (
        "secret_assignment",
        re.compile(
            r"\b(passwort|kennwort|password|token|bearer|api[ _-]?key|secret|pin)\b"
            r"\s*(?:ist|lautet|:|=-?|=)?\s*[:\"]?\s*([^\s,;\"']{3,})",
            re.IGNORECASE,
        ),
    ),
    # IBAN: DE89 3704 0044 0532 0130 00
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,30})?\b")),
    # Karten-/Kontonummer: 13-19 Ziffern, optional gruppiert
    ("account_number", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]{2,}\b")),
]

# Zusaetzliche Wort-Muster, die im Satz ohne Zuweisung auftreten.
_PHRASES = [re.compile(r"\b(?:das\s+)?passwort\s+ist\s+\S+", re.IGNORECASE)]


@dataclass
class Redaction:
    text: str
    findings: list[str] = field(default_factory=list)
    blocked: bool = False


def redact(text: str) -> Redaction:
    out = text
    findings: list[str] = []
    for kind, pattern in _PATTERNS:
        def repl(m: re.Match[str], kind: str = kind) -> str:
            findings.append(kind)
            if kind == "secret_assignment":
                return m.group(1) + " [entfernt]"
            return "[entfernt: " + kind + "]"
        out = pattern.sub(repl, out)
    for phrase in _PHRASES:
        def repl_phrase(m: re.Match[str]) -> str:
            findings.append("secret_phrase")
            return "[entfernt: Passwort]"
        out = phrase.sub(repl_phrase, out)
    return Redaction(text=out, findings=sorted(set(findings)), blocked=bool(findings))


def speakable(text: str) -> str:
    """Was tatsaechlich vorgelesen wird: bei Treffern nur der Sperrhinweis."""
    r = redact(text)
    if not r.blocked:
        return text
    return "Diese Antwort enthaelt Daten, die ich nicht vorlesen darf."
