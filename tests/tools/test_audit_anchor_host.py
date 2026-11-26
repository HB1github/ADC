"""Audit-Anker auf dem Host: echte `adc-core`-Befehle, Wegwerf-Ketten, keine VM."""
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import audit_anchor_host as host

CORE = os.environ.get("ADC_CORE_BIN", "")
pytestmark = pytest.mark.skipif(not os.path.exists(CORE), reason="ADC_CORE_BIN (adc-core) fehlt")


class Chain:
    """Eine Kette, wie sie in der VM laege."""

    def __init__(self, directory: Path, seed: str | None = None):
        directory.mkdir()
        self.db = directory / "audit.db"
        self.key = directory / "audit.key"
        self.key.write_text(seed or os.urandom(32).hex())
        self.pub = host.public_key(CORE, self.key)

    def append(self, n: int, actor: str = "a"):
        for i in range(n):
            subprocess.run([CORE, "audit-append", "--db", str(self.db), "--audit-key-file", str(self.key),
                            "--event-type", "ev", "--actor", actor, "--payload", json.dumps({"i": i})],
                           check=True, capture_output=True)

    def fetch(self, dest: Path):
        subprocess.run([sys.executable, "-c", host.SNAPSHOT, str(self.db), str(dest)], check=True)


@pytest.fixture
def setup(tmp_path):
    chain = Chain(tmp_path / "vm")
    chain.append(3)
    cfg = host.Config(tmp_path / "anchor", tmp_path / "secrets" / "anchor.seed")
    host.init(cfg, CORE, chain.pub)
    return cfg, chain, tmp_path


def anchors(cfg):
    return [json.loads(line) for line in cfg.anchors.read_text().splitlines()] if cfg.anchors.exists() else []


def test_init_creates_private_key_once(setup):
    cfg, chain, _ = setup
    assert stat.S_IMODE(cfg.key.stat().st_mode) == 0o600
    assert stat.S_IMODE(cfg.directory.stat().st_mode) == 0o700
    assert cfg.anchor_pub.read_text().strip() != chain.pub
    before = cfg.key.read_text()
    with pytest.raises(FileExistsError):
        host.init(cfg, CORE, chain.pub)
    assert cfg.key.read_text() == before


def test_anchors_only_when_the_chain_grew(setup):
    cfg, chain, _ = setup
    assert host.run(cfg, chain.fetch)[0] == 0
    assert host.run(cfg, chain.fetch)[0] == 0
    assert [a["n"] for a in anchors(cfg)] == [3]
    chain.append(2)
    assert host.run(cfg, chain.fetch)[0] == 0
    assert [a["n"] for a in anchors(cfg)] == [3, 5]


def test_truncated_chain_is_reported_and_not_anchored(setup):
    cfg, chain, _ = setup
    host.run(cfg, chain.fetch)
    with sqlite3.connect(chain.db) as con:  # Angreifer mit Schreibrecht entfernt das Ende
        con.execute("DROP TRIGGER audit_no_delete")
        con.execute("DELETE FROM audit WHERE seq = 3")
    code, message = host.run(cfg, chain.fetch)
    assert (code, "truncated" in message) == (1, True)
    assert [a["n"] for a in anchors(cfg)] == [3]


def test_rewritten_chain_with_the_same_audit_key_is_reported(setup):
    cfg, chain, tmp = setup
    host.run(cfg, chain.fetch)
    forged = Chain(tmp / "forged", seed=chain.key.read_text())
    forged.append(4, actor="jemand-anderes")
    code, message = host.run(cfg, forged.fetch)
    assert (code, "does not match anchor" in message) == (1, True)
    assert len(anchors(cfg)) == 1


def test_chain_signed_with_another_key_is_reported(setup):
    cfg, _, tmp = setup
    other = Chain(tmp / "other")
    other.append(3)
    assert host.run(cfg, other.fetch)[0] == 1
    assert anchors(cfg) == []


def test_unreachable_vm_is_not_a_tamper_alarm(setup):
    cfg, _, _ = setup

    def fetch(dest):
        raise subprocess.CalledProcessError(255, "ssh")

    assert host.run(cfg, fetch)[0] == 2


def test_manipulated_anchor_file_is_reported(setup):
    cfg, chain, _ = setup
    host.run(cfg, chain.fetch)
    cfg.anchors.write_text(cfg.anchors.read_text().replace('"n":3', '"n":2'))
    assert host.run(cfg, chain.fetch)[0] == 1


def test_missing_setup_is_an_error(tmp_path):
    cfg = host.Config(tmp_path / "leer", tmp_path / "kein.seed")
    assert host.run(cfg, lambda dest: shutil.copy("x", dest))[0] == 2
