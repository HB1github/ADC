"""Sprach-Vorverarbeitung (P0.2, PLAN_CHAT_VOICE_ASSISTANT.md Par. 5).

Deterministisch, ohne Modell: Fuelllaute entfernen, Zahlwoerter in Ziffern
uebersetzen, buchstabierte Namen zusammenziehen. Das Ergebnis geht danach durch
die Klassifizierung; diese Funktion entscheidet nichts ueber Datenklassen.
"""

from __future__ import annotations

import re

FILLERS = {"äh", "ähm", "ähh", "aeh", "aehm", "hm", "hmm", "mhm", "öh", "öhm"}

_UNITS = {
    "null": 0, "eins": 1, "ein": 1, "eine": 1, "zwei": 2, "zwo": 2, "drei": 3,
    "vier": 4, "fünf": 5, "fuenf": 5, "sechs": 6, "sieben": 7, "acht": 8,
    "neun": 9,
}
_TEENS = {
    "zehn": 10, "elf": 11, "zwölf": 12, "zwoelf": 12, "dreizehn": 13,
    "vierzehn": 14, "fünfzehn": 15, "fuenfzehn": 15, "sechzehn": 16,
    "siebzehn": 17, "achtzehn": 18, "neunzehn": 19,
}
_TENS = {
    "zwanzig": 20, "dreißig": 30, "dreissig": 30, "vierzig": 40,
    "fünfzig": 50, "fuenfzig": 50, "sechzig": 60, "siebzig": 70,
    "achtzig": 80, "neunzig": 90,
}
_SCALES = {"hundert": 100, "tausend": 1000, "million": 1_000_000, "mio": 1_000_000}

_WORD_RE = re.compile(r"[A-Za-zÄÖÜäöüß]+")


def _parse_compound(word: str) -> int | None:
    """Eine zusammengeschriebene deutsche Zahl ('eintausendzweihundertfünfzig')."""
    w = word.lower()
    if w in _UNITS:
        return _UNITS[w]
    if w in _TEENS:
        return _TEENS[w]
    if w in _TENS:
        return _TENS[w]
    # einundzwanzig, zweiundvierzig ...
    m = re.fullmatch(r"([a-zäöüß]+)und([a-zäöüß]+)", w)
    if m and m.group(1) in _UNITS and m.group(2) in _TENS:
        return _UNITS[m.group(1)] + _TENS[m.group(2)]
    # Rest zerlegen: ...hundert..., ...tausend...
    total, rest, found = 0, w, False
    for scale_word, scale in (("million", 1_000_000), ("tausend", 1000), ("hundert", 100)):
        idx = rest.find(scale_word)
        if idx < 0:
            continue
        head, rest = rest[:idx], rest[idx + len(scale_word):]
        value = _parse_compound(head) if head else 1
        if value is None:
            return None
        total += value * scale
        found = True
    if found:
        if rest:
            tail = _parse_compound(rest)
            if tail is None:
                return None
            total += tail
        return total
    return None


def _join_digits(words: list[str]) -> str | None:
    digits = []
    for w in words:
        v = _parse_compound(w)
        if v is None or not 0 <= v <= 9:
            return None
        digits.append(str(v))
    return "".join(digits)


def normalise_numbers(text: str) -> str:
    """Ersetzt Zahlwoerter durch Ziffern; unklare Folgen bleiben unveraendert."""
    tokens = re.split(r"(\s+)", text)
    out: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if not _WORD_RE.fullmatch(tok or ""):
            out.append(tok)
            i += 1
            continue
        # Gruppe aufeinanderfolgender Zahlwoerter (durch Leerzeichen getrennt)
        group = [tok]
        j = i + 1
        while j < len(tokens) and tokens[j].isspace() and j + 1 < len(tokens) and _WORD_RE.fullmatch(tokens[j + 1] or ""):
            nxt = tokens[j + 1]
            if _parse_compound(nxt) is None and nxt.lower() not in _SCALES:
                break
            group.append(nxt)
            j += 2
        if len(group) == 1:
            v = _parse_compound(tok)
            if v is None:
                out.append(tok)
            else:
                out.append(str(v))
            i += 1
            continue
        value = _reduce_group(group)
        if value is None:
            out.append(tok)
            i += 1
        else:
            out.append(str(value))
            i = j
    return "".join(out)


def _reduce_group(group: list[str]) -> int | None:
    words = [w.lower() for w in group]
    # 'zwei drei tausend' -> 23 * 1000
    if words[-1] in _SCALES:
        scale = _SCALES[words[-1]]
        head = words[:-1]
        joined = _join_digits(head)
        if joined is not None:
            return int(joined) * scale
        value = _reduce_group(head) if head else 1
        return None if value is None else value * scale
    # reine Ziffernfolge ('zwei drei') -> 23
    joined = _join_digits(words)
    if joined is not None and len(words) > 1:
        return int(joined)
    if len(words) == 1:
        return _parse_compound(words[0])
    return None


def strip_fillers(text: str) -> str:
    words = text.split()
    kept = [w for w in words if w.lower().strip(",.!?") not in FILLERS]
    joined = " ".join(kept)
    # Stottern: 'die die' -> 'die'
    joined = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", joined, flags=re.IGNORECASE)
    return joined


def join_spelled_names(text: str) -> str:
    """'N o r d' -> 'Nord'; nur Folgen aus mindestens drei Einzelbuchstaben."""
    def repl(m: re.Match[str]) -> str:
        letters = m.group(0).split()
        return "".join(letters).capitalize()
    return re.sub(r"\b(?:[A-Za-zÄÖÜäöü]\s+){2,}[A-Za-zÄÖÜäöü]\b", repl, text)


def prepare(text: str) -> str:
    """Gesamte Vorverarbeitung, in fester Reihenfolge."""
    s = join_spelled_names(text)
    s = strip_fillers(s)
    s = normalise_numbers(s)
    s = re.sub(r"\s+([,.!?;:])", r"\1", s)
    return re.sub(r"[ \t]{2,}", " ", s).strip()
