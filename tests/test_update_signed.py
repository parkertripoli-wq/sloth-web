"""Tests for Ed25519 signed update verification logic.

Tests the cryptographic verification without importing bwsr (which pulls
PyQt6 and crashes on headless CI).
"""

from __future__ import annotations

import base64

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def _make_keypair():
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode()
    return priv, pub_b64


def _verify_signature(code: bytes, sig: bytes, public_key_b64: str | None) -> bool:
    """Standalone copy of UpdateManager._verify_signature for testing."""
    if public_key_b64 is None:
        return False
    try:
        import binascii
        raw = base64.b64decode(public_key_b64)
        pubkey = Ed25519PublicKey.from_public_bytes(raw)
        pubkey.verify(sig, code)
        return True
    except InvalidSignature:
        return False
    except (binascii.Error, ValueError):
        return False


def test_verify_valid_signature():
    """A correctly signed payload verifies successfully."""
    priv, pub_b64 = _make_keypair()
    code = b"print('safe update')"
    sig = priv.sign(code)
    assert _verify_signature(code, sig, pub_b64) is True


def test_verify_invalid_signature():
    """A tampered signature fails verification."""
    priv, pub_b64 = _make_keypair()
    code = b"print('safe update')"
    sig = priv.sign(code)
    bad_sig = b"\x00" * 64
    assert _verify_signature(code, bad_sig, pub_b64) is False


def test_verify_wrong_key():
    """A signature made with a different key fails verification."""
    priv1, pub_b64_1 = _make_keypair()
    priv2, _ = _make_keypair()
    code = b"print('safe update')"
    sig2 = priv2.sign(code)
    assert _verify_signature(code, sig2, pub_b64_1) is False


def test_verify_none_key_rejects():
    """A None public key rejects all signatures (no updates until key configured)."""
    assert _verify_signature(b"code", b"sig", None) is False


def test_verify_placeholder_key_rejects():
    """The placeholder public key should reject any signature."""
    placeholder = "BASE64_ENCODED_ED25519_PUBLIC_KEY_HERE"
    assert _verify_signature(b"code", b"sig", placeholder) is False


def test_verify_empty_signature_rejects():
    """An empty signature fails verification."""
    _, pub_b64 = _make_keypair()
    assert _verify_signature(b"code", b"", pub_b64) is False
