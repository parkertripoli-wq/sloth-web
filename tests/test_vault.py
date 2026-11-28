"""Tests for the encrypted Vault."""

from __future__ import annotations

import json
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


def test_migrate_legacy_plaintext_passwords(tmp_path: Path) -> None:
    """Legacy plaintext passwords.json is imported into vault then shredded."""
    from sloth_web.security.vault import Vault

    _tmp_home(tmp_path)

    # Create legacy plaintext passwords.json
    legacy_dir = tmp_path / ".sloth_web"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    legacy_path = legacy_dir / "passwords.json"
    legacy_data = {
        "example.com": [
            {"user": "alice", "pass": "secret123", "note": "work"},
            {"user": "bob", "pass": "pass456", "note": ""},
        ],
        "test.com": [{"user": "carol", "pass": "pass789", "note": "personal"}],
    }
    legacy_path.write_text(json.dumps(legacy_data, indent=2))

    # Initialize vault (simulating first-run setup)
    vault = Vault()
    vault.initialize("migration-test-pass")

    # Import legacy entries into vault (simulating _migrate_legacy_passwords)
    legacy = json.loads(legacy_path.read_text())
    for site, entries in legacy.items():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict):
                vault.add(site, entry.get("user", ""), entry.get("pass", ""), entry.get("note", ""))

    # Verify entries migrated
    assert len(vault.find("example.com")) == 2
    assert vault.find("example.com")[0]["pass"] == "secret123"
    assert vault.find("example.com")[1]["pass"] == "pass456"
    assert len(vault.find("test.com")) == 1
    assert vault.find("test.com")[0]["pass"] == "pass789"

    # Shred and delete legacy file (simulating _migrate_legacy_passwords cleanup)
    with open(legacy_path, "r+b") as f:
        length = f.seek(0, 2)
        f.seek(0)
        f.write(os.urandom(length))
        f.flush()
        os.fsync(f.fileno())
    os.remove(legacy_path)

    # Verify legacy file is gone and no plaintext remains
    assert not legacy_path.exists()
    raw = Vault.DATA_FILE.read_bytes()
    assert b"secret123" not in raw
    assert b"pass456" not in raw
    assert b"pass789" not in raw
