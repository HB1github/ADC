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


def approve(chain, issue: str, hakan: str):
    """Echte Anfrage und Token-Freigabe, wie `adc-core` sie in der VM schreibt."""
    def core(*args, stdin=None):
        return subprocess.run([CORE, *args], input=stdin, capture_output=True, text=True, check=True).stdout.strip()

    db, key = ["--db", str(chain.db)], ["--audit-key-file", str(chain.key)]
    rq = json.loads(core("hitl-request", *db, *key, "--id", issue, "--author", "agent:qm", "--action", "deploy",
                         "--class", "Internal", "--tier", "T0", "--policy", "p1"))
    token = core("sign-approval", "--issue", issue, "--diff-hash", rq["diff_hash"], "--approver", "hakan",
                 "--ttl-secs", "900", "--key-stdin", stdin=hakan)
    pub = core("pubkey", "--key-stdin", stdin=hakan)
    core("approve", *db, *key, "--approver-pubkey", pub, "--issue", issue, "--diff-hash", rq["diff_hash"],
         "--token-stdin", stdin=token)
    return pub


def trust(cfg, ed25519: str):
    cfg.approvers.write_text(json.dumps({"rp_id": "localhost", "origin": "http://localhost:3100",
                                         "approvers": {"hakan": {"ed25519": ed25519}}}))


def test_without_a_cutoff_approvals_are_not_checked(setup):
    cfg, chain, _ = setup
    approve(chain, "HAK-1", os.urandom(32).hex())
    code, message = host.run(cfg, chain.fetch)
    assert (code, "Freigaben ungeprueft" in message) == (0, True)


def test_approvals_are_checked_against_the_keys_on_the_host(setup):
    cfg, chain, _ = setup
    trust(cfg, approve(chain, "HAK-1", os.urandom(32).hex()))
    cfg.cutoff.write_text("1\n")
    code, message = host.run(cfg, chain.fetch)
    assert (code, "Freigaben ok (1 geprueft)" in message) == (0, True), message


def test_an_approval_the_host_does_not_trust_is_an_alarm_and_still_anchored(setup):
    cfg, chain, _ = setup
    trusted = approve(chain, "HAK-1", os.urandom(32).hex())
    approve(chain, "HAK-2", os.urandom(32).hex())  # die VM hat einem fremden Schluessel vertraut
    trust(cfg, trusted)
    cfg.cutoff.write_text("1")
    for _ in range(2):  # der Alarm bleibt, auch wenn die Kette nicht mehr waechst
        code, message = host.run(cfg, chain.fetch)
        assert code == 1, message
        assert "HAK-2" in message and "invalid_signature" in message and "HAK-1" not in message
    assert len(anchors(cfg)) == 1  # der Beleg ist gegen spaeteres Entfernen geschuetzt


def test_entries_before_the_cutoff_are_not_an_alarm(setup):
    cfg, chain, _ = setup
    approve(chain, "ALT-1", os.urandom(32).hex())
    trust(cfg, approve(chain, "HAK-1", os.urandom(32).hex()))
    cfg.cutoff.write_text("6")  # 3 Eintraege, dann ALT-1 (4, 5), dann HAK-1 (6, 7)
    code, message = host.run(cfg, chain.fetch)
    assert (code, "(1 geprueft)" in message) == (0, True), message


@pytest.mark.parametrize("cutoff", ["1", "", "gestern", "0"])
def test_a_cutoff_without_usable_settings_is_an_error_not_a_silent_pass(setup, cutoff):
    cfg, chain, _ = setup
    if cutoff != "1":
        trust(cfg, chain.pub)
    cfg.cutoff.write_text(cutoff)
    assert host.run(cfg, chain.fetch)[0] == 2


def test_an_outdated_core_cannot_pass_the_approval_check(setup):
    cfg, chain, _ = setup
    trust(cfg, approve(chain, "HAK-1", os.urandom(32).hex()))
    cfg.cutoff.write_text("1")
    cfg.core.unlink()
    cfg.core.write_text(f'#!/bin/sh\n[ "$1" = verify-approvals ] && {{ echo usage >&2; exit 2; }}\nexec {CORE} "$@"\n')
    cfg.core.chmod(0o755)
    code, message = host.run(cfg, chain.fetch)
    assert (code, "Freigaben nicht pruefbar" in message) == (2, True), message


def test_fingerprints_of_the_host_approvers(tmp_path):
    vector = json.loads((ROOT / "services/adc-core/tests/fixtures/passkey_vector.json").read_text())
    path = tmp_path / "approvers.json"
    path.write_text(json.dumps({"approvers": {"hakan": {
        "ed25519": "00" * 32, "passkeys": [{"credential_id": "cred-1", "spki": vector["spki"]}]}}}))
    assert host.fingerprints(path) == [
        "hakan  token    66687aadf862bd776c8fc18b8e9f8e20089714856ee233b3902a591d0d5f2925",
        "hakan  passkey  bf201a9020bf8ed938291fcd1dcaf3e1a4af3b49ea233e6aa9dbf38021dd06d0  cred-1",
    ]
