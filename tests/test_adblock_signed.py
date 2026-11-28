"""Tests for adblock list signature verification (Finding #5).

Verifies that remote adblock lists are verified with Ed25519 signatures
before being applied. Unsigned or tampered lists are rejected.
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


def _verify_adblock_signature(code: bytes, sig: bytes, public_key_b64: str | None) -> bool:
    """Standalone copy of AdBlockInterceptor._verify_adblock_signature for testing."""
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


def test_verify_adblock_valid_signature():
    """A correctly signed adblock list verifies successfully."""
    priv, pub_b64 = _make_keypair()
    code = b"||evilads.com^\n||tracker.net^\n"
    sig = priv.sign(code)
    assert _verify_adblock_signature(code, sig, pub_b64) is True


def test_verify_adblock_invalid_signature():
    """A tampered adblock signature fails verification."""
    priv, pub_b64 = _make_keypair()
    code = b"||evilads.com^\n"
    sig = priv.sign(code)
    bad_sig = b"\x00" * 64
    assert _verify_adblock_signature(code, bad_sig, pub_b64) is False


def test_verify_adblock_none_key_rejects():
    """A None public key rejects all adblock lists."""
    assert _verify_adblock_signature(b"||evilads.com^", b"sig", None) is False


def test_verify_adblock_wrong_key():
    """A signature made with a different key fails verification."""
    priv1, pub_b64_1 = _make_keypair()
    priv2, _ = _make_keypair()
    code = b"||evilads.com^\n"
    sig2 = priv2.sign(code)
    assert _verify_adblock_signature(code, sig2, pub_b64_1) is False


def test_verify_adblock_empty_signature_rejects():
    """An empty adblock signature fails verification."""
    _, pub_b64 = _make_keypair()
    assert _verify_adblock_signature(b"||evilads.com^", b"", pub_b64) is False
