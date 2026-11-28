"""Tests for extension script world isolation (Finding #3).

Verifies that all QWebEngineScript instances use IsolatedWorld instead of
MainWorld, preventing page JS from reaching extension scripts (XSS).
"""

from __future__ import annotations

from pathlib import Path

BWsr_PATH = Path(__file__).resolve().parent.parent / "bwsr.py"


def test_no_mainworld_in_bwsr():
    """No QWebEngineScript should use ScriptWorldId.MainWorld.

    MainWorld allows page JavaScript to reach extension scripts (CWE-79).
    All extension scripts must use IsolatedWorld.
    """
    source = BWsr_PATH.read_text(encoding="utf-8")
    assert "ScriptWorldId.MainWorld" not in source, (
        "Found ScriptWorldId.MainWorld in bwsr.py — extension scripts must use IsolatedWorld"
    )
    assert ".MainWorld" not in source, (
        "Found .MainWorld reference in bwsr.py — all script world IDs must be IsolatedWorld"
    )


def test_isolatedworld_used():
    """At least one QWebEngineScript uses ScriptWorldId.IsolatedWorld."""
    source = BWsr_PATH.read_text(encoding="utf-8")
    assert "ScriptWorldId.IsolatedWorld" in source, (
        "No ScriptWorldId.IsolatedWorld found — extension scripts are not sandboxed"
    )
