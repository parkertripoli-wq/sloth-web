"""Encrypted password vault using Fernet (AES-128-GCM).

Replaces plaintext JSON password storage.  Passwords are encrypted at rest
with a key derived from a user passphrase + random salt via PBKDF2-SHA256.
"""

from __future__ import annotations

import json
import os
import base64
import hmac
import hashlib
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class Vault:
    """Encrypts password entries at rest; key derived from user passphrase + salt."""

    ITERATIONS = 600_000
    VERIFIER_INPUT = b"sloth-web-vault-verifier-v1"

    def __init__(
        self,
        passphrase: str | None = None,
        base_dir: Path | str | None = None,
    ):
        self._fernet: Fernet | None = None
        base = Path(base_dir) if base_dir else Path.home() / ".sloth_web"
        self.SALT_FILE = base / "vault.salt"
        self.DATA_FILE = base / "vault.enc"
        self.VERIFIER_FILE = base / "vault.verify"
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

    @staticmethod
    def _compute_verifier(passphrase: str, salt: bytes) -> bytes:
        """Compute HMAC-SHA256 of VERIFIER_INPUT using a key derived from passphrase+salt."""
        key = Vault._derive_key(passphrase, salt)
        # Use the Fernet key bytes (after b64decode) as HMAC key
        hmac_key = base64.urlsafe_b64decode(key)
        return hmac.new(hmac_key, Vault.VERIFIER_INPUT, hashlib.sha256).digest()

    def is_initialized(self) -> bool:
        """Return True if a passphrase has been set (verifier exists)."""
        return self.VERIFIER_FILE.exists()

    def initialize(self, passphrase: str) -> bool:
        """Set up vault with a user-supplied passphrase. Fails if already initialized."""
        if self.is_initialized():
            raise RuntimeError("Vault already initialized — use unlock() instead")
        self.SALT_FILE.parent.mkdir(parents=True, exist_ok=True)
        salt = os.urandom(16)
        self.SALT_FILE.write_bytes(salt)
        verifier = self._compute_verifier(passphrase, salt)
        self.VERIFIER_FILE.write_bytes(verifier)
        # Derive and store the Fernet key
        key = self._derive_key(passphrase, salt)
        self._fernet = Fernet(key)
        return True

    def unlock(self, passphrase: str) -> bool:
        """Derive the Fernet key from passphrase + stored salt, verify passphrase."""
        if not self.SALT_FILE.exists():
            raise RuntimeError("Vault not initialized — call initialize() first")
        salt = self.SALT_FILE.read_bytes()
        # Verify passphrase
        expected_verifier = self.VERIFIER_FILE.read_bytes() if self.VERIFIER_FILE.exists() else None
        computed_verifier = self._compute_verifier(passphrase, salt)
        if expected_verifier is not None and not hmac.compare_digest(expected_verifier, computed_verifier):
            raise ValueError("Incorrect passphrase")
        key = self._derive_key(passphrase, salt)
        self._fernet = Fernet(key)
        return True

    def _read_encrypted(self) -> dict:
        if not self.DATA_FILE.exists() or not self._fernet:
            return {}
        try:
            data = self._fernet.decrypt(self.DATA_FILE.read_bytes())
            return json.loads(data)
        except InvalidToken as exc:
            # Wrong key or tampered data — surface to caller
            raise RuntimeError(f"Failed to read vault: invalid or tampered data") from exc
        except json.JSONDecodeError as exc:
            # Corrupted JSON payload
            raise RuntimeError(f"Failed to read vault: corrupted data") from exc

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
