"""Tests for signed update verification."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from sloth_web.update import UpdateManager


def test_update_verifies_valid_signature():
    """A correctly signed payload passes verification."""
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    code = b"print('hello from update')"
    sig = priv.sign(code)

    with tempfile.TemporaryDirectory() as tmp:
        app_path = Path(tmp) / "app.py"
        app_path.write_bytes(b"old version")
        mgr = UpdateManager(app_path, public_key_b64=pub_b64)
        assert mgr._verify(code, sig) is True


def test_update_rejects_invalid_signature():
    """A tampered or wrongly signed payload fails verification."""
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    code = b"print('hello')"
    sig = priv.sign(code)
    bad_sig = b"\x00" * 64  # garbage signature

    with tempfile.TemporaryDirectory() as tmp:
        app_path = Path(tmp) / "app.py"
        app_path.write_bytes(b"old")
        mgr = UpdateManager(app_path, public_key_b64=pub_b64)
        assert mgr._verify(code, bad_sig) is False


def test_update_detects_same_version():
    """Identical payload is detected as already-up-to-date."""
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    code = b"version 1"
    sig = priv.sign(code)

    with tempfile.TemporaryDirectory() as tmp:
        app_path = Path(tmp) / "app.py"
        app_path.write_bytes(code)  # local matches remote
        mgr = UpdateManager(app_path, public_key_b64=pub_b64)
        assert mgr._same_version(code) is True


def test_update_detects_different_version():
    """Different payload is detected as needing update."""
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    old_code = b"version 0"
    new_code = b"version 1"
    sig = priv.sign(new_code)

    with tempfile.TemporaryDirectory() as tmp:
        app_path = Path(tmp) / "app.py"
        app_path.write_bytes(old_code)
        mgr = UpdateManager(app_path, public_key_b64=pub_b64)
        assert mgr._same_version(new_code) is False


def test_update_rejects_missing_local_file():
    """_same_version returns False when no local file exists."""
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    code = b"version 1"
    sig = priv.sign(code)

    with tempfile.TemporaryDirectory() as tmp:
        app_path = Path(tmp) / "nonexistent.py"
        mgr = UpdateManager(app_path, public_key_b64=pub_b64)
        assert mgr._same_version(code) is False
