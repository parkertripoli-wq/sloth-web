"""Tests for the encrypted Vault."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from sloth_web.security.vault import Vault


def _tmp_home(tmp_path: Path) -> None:
    """Redirect HOME so vault files land in a temp dir."""
    os.environ["HOME"] = str(tmp_path)
    Vault.SALT_FILE = tmp_path / ".sloth_web" / "vault.salt"
    Vault.DATA_FILE = tmp_path / ".sloth_web" / "vault.enc"
    Vault.VERIFIER_FILE = tmp_path / ".sloth_web" / "vault.verify"


def test_vault_encrypt_decrypt_roundtrip(tmp_path: Path) -> None:
    _tmp_home(tmp_path)
    vault = Vault()
    vault.initialize("test-passphrase")
    vault.add("example.com", "alice", "secret123", "note")
    entries = vault.find("example.com")
    assert len(entries) == 1
    assert entries[0]["user"] == "alice"
    assert entries[0]["pass"] == "secret123"
    assert entries[0]["note"] == "note"

    # Verify ciphertext is on disk (not plaintext)
    assert Vault.DATA_FILE.exists()
    raw = Vault.DATA_FILE.read_bytes()
    assert b"secret123" not in raw
    assert b"example.com" not in raw

    # Second vault instance with same passphrase can read
    vault2 = Vault()
    vault2.unlock("test-passphrase")
    assert vault2.find("example.com")[0]["pass"] == "secret123"


def test_vault_wrong_passphrase_fails(tmp_path: Path) -> None:
    _tmp_home(tmp_path)
    vault = Vault()
    vault.initialize("pass1")
    vault.add("site", "u", "p")
    vault2 = Vault()
    try:
        vault2.unlock("wrong-pass")
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    assert vault2.find("site") == []  # cannot decrypt with wrong passphrase


def test_vault_delete(tmp_path: Path) -> None:
    _tmp_home(tmp_path)
    vault = Vault()
    vault.initialize("p")
    vault.add("site", "u", "p1")
    vault.add("site", "u", "p2")
    assert len(vault.find("site")) == 2
    assert vault.delete("site", 0)
    remaining = vault.find("site")
    assert len(remaining) == 1
    assert remaining[0]["pass"] == "p2"


def test_vault_multiple_sites(tmp_path: Path) -> None:
    _tmp_home(tmp_path)
    vault = Vault()
    vault.initialize("p")
    vault.add("a.com", "ua", "pa")
    vault.add("b.com", "ub", "pb")
    assert len(vault.find("a.com")) == 1
    assert len(vault.find("b.com")) == 1
    assert len(vault.find("c.com")) == 0
