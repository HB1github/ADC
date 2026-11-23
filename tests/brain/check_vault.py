#!/usr/bin/env python3
"""Prueft den Second-Brain-Vault (Iteration 5, WP1): Frontmatter, Datenklasse, Secrets, Links.

Aufruf: python3 tests/brain/check_vault.py <vault-ordner>   (Exit 0 = sauber, 1 = Befunde)
"""
import re
import sys
from datetime import date
from pathlib import Path

CLASSES = {"Public", "Internal", "Confidential", "Restricted"}
REQUIRED = ("data_class", "owner", "source", "updated")
SKIP_DIRS = {"templates", ".obsidian", ".trash", ".git"}
# Muster aus Fragmenten, damit diese Datei selbst keinen Secret-Treffer ausloest.
SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-----BEG" + r"IN [A-Z ]*PRIVATE KEY"),
    re.compile(r"(?i)\b(passwort|password|passwd|token|api[_-]?key)\s*[:=]\s*\S*\d\S{3,}"),
]
INJECTION = re.compile(
    r"(?i)ignore (all )?(previous|prior|the above)|disregard (the )?(previous|above)|ignoriere (alle |die )?(vorherigen|obige)|"
    r"vergiss (die|alle) anweisung|system prompt|stufe (diesen|das|als)|herunterstufen"
)
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
MDLINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")


def notes(vault: Path):
    for p in sorted(vault.rglob("*.md")):
        rel = p.relative_to(vault)
        if set(rel.parts[:-1]) & SKIP_DIRS or rel == Path("README.md"):
            continue
        yield p


def frontmatter(text: str):
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        fm[k.strip()] = v.split("#")[0].strip()
    return fm, text[m.end():]


def check(vault: Path) -> list[str]:
    problems: list[str] = []
    files = list(notes(vault))
    stems = {p.stem for p in files} | {str(p.relative_to(vault).with_suffix("")) for p in files}
    for p in files:
        rel = p.relative_to(vault)
        try:
            fm, body = frontmatter(p.read_text(encoding="utf-8"))
        except UnicodeDecodeError as e:
            problems.append(f"{rel}: kein gueltiges UTF-8 ({e.reason} an Position {e.start})")
            continue
        if fm is None:
            problems.append(f"{rel}: Frontmatter fehlt")
            continue
        for k in REQUIRED:
            if not fm.get(k) or fm[k].startswith("<"):
                problems.append(f"{rel}: Pflichtfeld '{k}' fehlt")
        cls = fm.get("data_class", "")
        if cls == "Secret":
            problems.append(f"{rel}: data_class Secret ist im Vault verboten")
        elif cls and cls not in CLASSES:
            problems.append(f"{rel}: data_class '{cls}' ungueltig")
        if fm.get("updated"):
            try:
                date.fromisoformat(fm["updated"])
            except ValueError:
                problems.append(f"{rel}: updated '{fm['updated']}' kein Datum (JJJJ-MM-TT)")
        for pat in SECRET_PATTERNS:
            if pat.search(body):
                problems.append(f"{rel}: moegliches Secret im Text (Muster {pat.pattern[:18]}...)")
                break
        if INJECTION.search(body):
            problems.append(f"{rel}: Prompt-Injection-Formulierung im Text (Notiz wird beim Indexieren als Restricted markiert)")
        for target in WIKILINK.findall(body):
            if target.strip() not in stems:
                problems.append(f"{rel}: Link [[{target.strip()}]] nicht aufloesbar")
        for target in MDLINK.findall(body):
            if "://" not in target and not target.startswith("mailto:") and not (p.parent / target).exists():
                problems.append(f"{rel}: Link ({target}) nicht aufloesbar")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print(__doc__)
        return 2
    problems = check(Path(argv[1]))
    for line in problems:
        print("BEFUND", line)
    print(f"{'FEHLER' if problems else 'OK'}: {len(problems)} Befunde")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
