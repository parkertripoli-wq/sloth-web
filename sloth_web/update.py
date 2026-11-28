"""Signed self-update with Ed25519 signature verification.

Replaces the unsigned remote code execution in the original self-update flow.
Every update payload is verified against an embedded Ed25519 public key before
being written to disk or executed.
"""

from __future__ import annotations

import base64
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import requests
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

# Base64-encoded Ed25519 public key — rotated via the release process.
# The corresponding private key signs each release; only the public key ships.
PUBLIC_KEY_B64 = "BASE64_ENCODED_ED25519_PUBLIC_KEY_HERE"

SOURCE_URL = (
    "https://raw.githubusercontent.com/parkertripoli-wq/sloth-web/"
    "refs/heads/main/bwsr.py"
)
SIG_URL = SOURCE_URL + ".sig"

HTTP_TIMEOUT = 30


class UpdateManager:
    """Fetch, verify, and atomically apply signed self-updates."""

    def __init__(self, app_path: Path, public_key_b64: str | None = None):
        self.app_path = Path(app_path)
        key_b64 = public_key_b64 or PUBLIC_KEY_B64
        raw = base64.b64decode(key_b64)
        self._pubkey = Ed25519PublicKey.from_public_bytes(raw)

    def check_and_apply(self) -> bool:
        """Return True if an update was downloaded, verified, and applied."""
        try:
            code = requests.get(SOURCE_URL, timeout=HTTP_TIMEOUT).content
            sig = requests.get(SIG_URL, timeout=HTTP_TIMEOUT).content
        except Exception:
            # Network failure — not an error, just no update this cycle
            return False

        if not self._verify(code, sig):
            return False

        if self._same_version(code):
            return False

        return self._atomic_replace(code)

    def _verify(self, code: bytes, sig: bytes) -> bool:
        """Verify Ed25519 signature over the update payload."""
        try:
            self._pubkey.verify(sig, code)
            return True
        except InvalidSignature:
            return False

    def _same_version(self, code: bytes) -> bool:
        """Return True if remote payload is identical to local file."""
        if not self.app_path.exists():
            return False
        local = self.app_path.read_bytes()
        return hashlib.sha256(code).digest() == hashlib.sha256(local).digest()

    def _atomic_replace(self, code: bytes) -> bool:
        """Write to temp file, compile-check, then atomically replace + restart."""
        tmp = self.app_path.with_suffix(".sloth-update")
        try:
            tmp.write_bytes(code)
            # Compile-check before swapping — catch syntax errors early
            compile(code.decode("utf-8", "replace"), str(self.app_path), "exec")
            os.replace(tmp, self.app_path)
            # Restart the application with the new code
            python = sys.executable
            subprocess.Popen([python, str(self.app_path)])
            sys.exit(0)
        except Exception:
            tmp.unlink(missing_ok=True)
            return False
