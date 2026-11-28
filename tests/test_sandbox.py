"""Tests for Chromium sandbox security (Finding #4).

Verifies that QTWEBENGINE_DISABLE_SANDBOX and --disable-features=RendererCodeIntegrity
are not set, keeping the Chromium sandbox enabled.
"""

from __future__ import annotations

from pathlib import Path

BWsr_PATH = Path(__file__).resolve().parent.parent / "bwsr.py"


def test_no_sandbox_disable_env_var():
    """QTWEBENGINE_DISABLE_SANDBOX must not be set (disables Chromium sandbox)."""
    source = BWsr_PATH.read_text(encoding="utf-8")
    assert "QTWEBENGINE_DISABLE_SANDBOX" not in source, (
        "QTWEBENGINE_DISABLE_SANDBOX found in bwsr.py — Chromium sandbox is disabled"
    )


def test_no_renderer_code_integrity_disable():
    """--disable-features=RendererCodeIntegrity must not appear (weakens sandbox)."""
    source = BWsr_PATH.read_text(encoding="utf-8")
    assert "RendererCodeIntegrity" not in source, (
        "--disable-features=RendererCodeIntegrity found in bwsr.py — "
        "RendererCodeIntegrity mitigation is disabled"
    )


def test_chromium_flags_no_sandbox_disable():
    """QTWEBENGINE_CHROMIUM_FLAGS must not disable sandbox mitigations."""
    source = BWsr_PATH.read_text(encoding="utf-8")
    # Extract QTWEBENGINE_CHROMIUM_FLAGS assignments
    import re

    matches = re.findall(
        r'QTWEBENGINE_CHROMIUM_FLAGS[^=]*=\s*["\']([^"\']+)["\']', source
    )
    for flags in matches:
        assert "RendererCodeIntegrity" not in flags, (
            f"QTWEBENGINE_CHROMIUM_FLAGS disables RendererCodeIntegrity: {flags}"
        )
