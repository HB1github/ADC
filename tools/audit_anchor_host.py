#!/usr/bin/env python3
"""Signierte Audit-Anker auf dem Host (Schutz gegen Abschneiden und Ersetzen der Kette).

Der Host verlaesst sich nicht auf Pruefergebnisse aus der VM: Er holt eine Kopie der Audit-Datenbank, prueft
sie selbst (hinterlegter Public Key der Kette, hinterlegtes `adc-core`) gegen alle frueheren Anker und haengt
erst dann einen neuen an. Der Anker-Schluessel liegt nur auf dem Host und kommt nie in die VM.

Freigaben (ADR-0035): sobald `approvals.from` (Stichtag als Eintragsnummer) im Anker-Ordner liegt, prueft jeder
Lauf auf derselben Kopie alle Freigaben ab dort gegen die `approvers.json` des Hosts (nur von Hand pflegen).

Aufruf:  audit_anchor_host.py init     einmalig: Schluessel erzeugen, `adc-core` und Public Key der Kette hinterlegen
         audit_anchor_host.py run      pruefen und, falls die Kette gewachsen ist, ankern (Timer)
         audit_anchor_host.py status   letzter Anker
         audit_anchor_host.py fingerprints   Fingerabdruecke der Schluessel in approvers.json (zum Vergleichen)
Exit-Code von run: 0 ok, 1 Kette, Anker oder eine Freigabe passen nicht (untersuchen, nichts loeschen), 2 nicht pruefbar.
Grenzen: Eintraege nach dem letzten Anker sind noch ungeschuetzt; eine VM, die alte Staende ausliefert, faellt
erst auf, wenn die Kopie kuerzer als der letzte Anker ist.
Env: ADC_ANCHOR_DIR (~/adc-anchor), ADC_ANCHOR_KEY_FILE (~/adc-secrets/anchor.seed), ADC_VM_KEY.
"""
import base64
import fcntl
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VM_DB = "/home/deb/adc-wp1b/run/audit.db"
VM_PUB = "/home/deb/adc-wp1b/run/audit.pub"

# Konsistente Kopie trotz laufender Schreiber (SQLite-Backup-API), als einzelne Datei ohne WAL.
SNAPSHOT = """
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
dst.execute("PRAGMA journal_mode=DELETE")
dst.close()
"""


@dataclass
class Config:
    directory: Path
    key: Path

    @property
    def core(self) -> Path:
        return self.directory / "bin" / "adc-core"

    @property
    def audit_pub(self) -> Path:
        return self.directory / "audit.pub"

    @property
    def anchor_pub(self) -> Path:
        return self.directory / "anchor.pub"

    @property
    def anchors(self) -> Path:
        return self.directory / "anchors.jsonl"

    @property
    def approvers(self) -> Path:
        return self.directory / "approvers.json"

    @property
    def cutoff(self) -> Path:
        return self.directory / "approvals.from"

    @classmethod
    def from_env(cls) -> "Config":
        home = Path.home()
        return cls(Path(os.environ.get("ADC_ANCHOR_DIR", home / "adc-anchor")),
                   Path(os.environ.get("ADC_ANCHOR_KEY_FILE", home / "adc-secrets" / "anchor.seed")))


def public_key(core, key_file: Path) -> str:
    with open(key_file, "rb") as f:
        r = subprocess.run([str(core), "pubkey", "--key-stdin"], stdin=f, capture_output=True, text=True, check=True)
    return r.stdout.strip()


def init(cfg: Config, core_source, audit_pub: str) -> None:
    if cfg.key.exists() or cfg.audit_pub.exists():
        raise FileExistsError(f"schon eingerichtet ({cfg.key} bzw. {cfg.audit_pub}); nichts ueberschrieben")
    cfg.directory.mkdir(parents=True, exist_ok=True)
    cfg.directory.chmod(0o700)  # Anker und hinterlegte Pruefschluessel darf niemand sonst aendern
    cfg.core.parent.mkdir(exist_ok=True)
    cfg.key.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    shutil.copy2(core_source, cfg.core)
    with os.fdopen(os.open(cfg.key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(secrets.token_hex(32))
    cfg.anchor_pub.write_text(public_key(cfg.core, cfg.key) + "\n")
    cfg.audit_pub.write_text(audit_pub.strip() + "\n")


def last_anchor(cfg: Config) -> dict | None:
    lines = cfg.anchors.read_text().strip().splitlines() if cfg.anchors.exists() else []
    return json.loads(lines[-1]) if lines else None


def check_approvals(cfg: Config, copy: Path) -> tuple[int, str]:
    """Prueft die Freigaben ab dem Stichtag mit den Schluesseln des Hosts; ohne Stichtag nur ein Hinweis."""
    if not cfg.cutoff.exists():
        return 0, "Freigaben ungeprueft (kein Stichtag)"
    cutoff = cfg.cutoff.read_text().strip()
    if not (cutoff.isdigit() and int(cutoff) > 0 and cfg.approvers.is_file()):
        return 2, f"Freigaben nicht pruefbar: {cfg.cutoff.name} braucht eine Eintragsnummer und {cfg.approvers.name}"
    r = subprocess.run([str(cfg.core), "verify-approvals", "--db", str(copy), "--pubkey-file", str(cfg.audit_pub),
                        "--approvers", str(cfg.approvers), "--from", cutoff], capture_output=True, text=True, check=False)
    try:
        report = json.loads(r.stdout)
        if r.returncode == 0 and report["ok"] is True:
            return 0, f"Freigaben ok ({report['checked']} geprueft)"
        if r.returncode == 1:
            found = "; ".join(f"seq {v['seq']} {v['issue_id']} {v['reason']}" for v in report["violations"])
            return 1, f"Freigaben ungueltig: {found or report['error']}"
    except (ValueError, KeyError, TypeError):
        pass
    return 2, f"Freigaben nicht pruefbar (Exit {r.returncode}): approvers.json und hinterlegtes adc-core pruefen"


def fingerprints(path: Path) -> list[str]:
    """SHA-256 je Schluessel: ueber die 32 Bytes (Ed25519) bzw. das SPKI in DER (Passkey, wie in der Oberflaeche)."""
    lines = []
    for name, entry in json.loads(path.read_text())["approvers"].items():
        if "ed25519" in entry:
            lines.append(f"{name}  token    {hashlib.sha256(bytes.fromhex(entry['ed25519'])).hexdigest()}")
        for k in entry.get("passkeys", []):
            der = base64.urlsafe_b64decode(k["spki"] + "=" * (-len(k["spki"]) % 4))
            lines.append(f"{name}  passkey  {hashlib.sha256(der).hexdigest()}  {k['credential_id']}")
    return lines


def run(cfg: Config, fetch) -> tuple[int, str]:
    """`fetch(pfad)` legt eine Kopie der Audit-Datenbank unter `pfad` ab."""
    if not (cfg.core.is_file() and cfg.audit_pub.is_file() and cfg.key.is_file()):
        return 2, f"nicht eingerichtet: zuerst `{Path(__file__).name} init`"
    cfg.anchors.touch()
    with open(cfg.directory / "lock", "w") as lock, tempfile.TemporaryDirectory(dir=cfg.directory) as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        copy = Path(tmp) / "audit.db"
        try:
            fetch(copy)
        except (OSError, subprocess.SubprocessError) as e:
            return 2, f"keine Kopie aus der VM: {type(e).__name__}"
        check = subprocess.run([str(cfg.core), "verify", "--db", str(copy), "--pubkey-file", str(cfg.audit_pub),
                                "--anchors", str(cfg.anchors), "--anchor-pubkey-file", str(cfg.anchor_pub)],
                               capture_output=True, text=True, check=False)
        if check.returncode != 0:
            return check.returncode, (check.stderr or check.stdout).strip()
        summary = check.stdout.strip()
        entries = int(summary.split()[1])
        code, approvals = check_approvals(cfg, copy)
        previous = last_anchor(cfg)
        if previous and previous["n"] == entries:
            return code, f"{summary}; unveraendert seit dem letzten Anker; {approvals}"
        # Auch bei ungueltiger Freigabe ankern: die Kette stimmt, und der Beleg soll nicht entfernbar sein.
        made = subprocess.run([str(cfg.core), "anchor", "--db", str(copy), "--key-file", str(cfg.key),
                               "--out", str(cfg.anchors)], capture_output=True, text=True, check=False)
        if made.returncode != 0:
            return 2, made.stderr.strip()
        return code, f"{summary}; neuer Anker bei {json.loads(made.stdout)['n']}; {approvals}"


def ssh(command: str, **kw) -> subprocess.CompletedProcess:
    key = os.environ.get("ADC_VM_KEY", str(Path.home() / ".ssh/adc_vm_key"))
    return subprocess.run(["ssh", "-i", key, "-p", "2223", "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
                           "deb@127.0.0.1", command], check=True, timeout=300, **kw)


def fetch_from_vm(dest: Path) -> None:
    command = ('set -e; umask 077; d=$(mktemp -d); trap \'rm -rf "$d"\' EXIT; '
               f'python3 - {VM_DB} "$d/audit.db"; cat "$d/audit.db"')
    with open(dest, "wb") as f:
        ssh(command, input=SNAPSHOT.encode(), stdout=f)


def main(argv: list[str]) -> int:
    cfg = Config.from_env()
    mode = argv[1] if len(argv) == 2 else ""
    if mode == "init":
        pub = ssh(f"cat {VM_PUB}", capture_output=True, text=True).stdout
        try:
            init(cfg, ROOT / "target/debug/adc-core", pub)
        except FileExistsError as e:
            print(e, file=sys.stderr)
            return 2
        print(f"eingerichtet in {cfg.directory}; Anker-Public-Key {cfg.anchor_pub.read_text().strip()}")
        return 0
    if mode == "run":
        code, message = run(cfg, fetch_from_vm)
        label = {0: "", 1: "ALARM: "}.get(code, "FEHLER: ")  # Erfolgsmeldungen beginnen schon mit "OK:"
        print(f"{time.strftime('%F %T')} {label}{message}", flush=True)
        if code == 1 and shutil.which("notify-send"):
            subprocess.run(["notify-send", "-u", "critical", "ADC: Audit-Alarm (Kette, Anker oder Freigabe)", message],
                           check=False)
        return code
    if mode == "status":
        a = last_anchor(cfg)
        print(f"letzter Anker: Eintrag {a['n']}, {time.strftime('%F %T', time.localtime(a['ts'] / 1000))}" if a
              else "noch kein Anker")
        return 0
    if mode == "fingerprints":
        try:
            print("\n".join(fingerprints(cfg.approvers)))
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"{cfg.approvers} nicht lesbar: {type(e).__name__}", file=sys.stderr)
            return 2
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
