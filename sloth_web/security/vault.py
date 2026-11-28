"""Encrypted password vault using Fernet (AES-128-GCM).

Replaces plaintext JSON password storage.  Passwords are encrypted at rest
with a key derived from a user passphrase + random salt via PBKDF2-SHA256.
"""

from __future__ import annotations

import json
import os
import base64
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class Vault:
    """Encrypts password entries at rest; key derived from user passphrase + salt."""

    SALT_FILE = Path.home() / ".sloth_web" / "vault.salt"
    DATA_FILE = Path.home() / ".sloth_web" / "vault.enc"
    ITERATIONS = 600_000

    def __init__(self, passphrase: str | None = None):
        self._fernet: Fernet | None = None
        if passphrase:
            self.unlock(passphrase)

    @staticmethod
    def _derive_key(passphrase: str, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=Vault.ITERATIONS,
        )
        raw = kdf.derive(passphrase.encode())
        # Fernet requires a URL-safe base64-encoded 32-byte key
        return base64.urlsafe_b64encode(raw)

    def unlock(self, passphrase: str) -> bool:
        """Derive the Fernet key from passphrase + stored salt."""
        if not self.SALT_FILE.exists():
            self.SALT_FILE.parent.mkdir(parents=True, exist_ok=True)
            salt = os.urandom(16)
            self.SALT_FILE.write_bytes(salt)
        else:
            salt = self.SALT_FILE.read_bytes()
        key = self._derive_key(passphrase, salt)
        self._fernet = Fernet(key)
        return True

    def _read_encrypted(self) -> dict:
        if not self.DATA_FILE.exists() or not self._fernet:
            return {}
        try:
            data = self._fernet.decrypt(self.DATA_FILE.read_bytes())
            return json.loads(data)
        except Exception:
            return {}

    def _write_encrypted(self, data: dict) -> None:
        if not self._fernet:
            raise RuntimeError("Vault locked — call unlock() first")
        self.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        self.DATA_FILE.write_bytes(self._fernet.encrypt(json.dumps(data).encode()))

    def add(self, site: str, username: str, password: str, note: str = "") -> None:
        data = self._read_encrypted()
        data.setdefault(site, []).append(
            {"user": username, "pass": password, "note": note}
        )
        self._write_encrypted(data)

    def find(self, site: str) -> list[dict]:
        data = self._read_encrypted()
        return data.get(site, [])

    def delete(self, site: str, index: int) -> bool:
        data = self._read_encrypted()
        if site in data and 0 <= index < len(data[site]):
            data[site].pop(index)
            if not data[site]:
                del data[site]
            self._write_encrypted(data)
            return True
        return False

    def clear(self) -> None:
        self._write_encrypted({})
