"""Tests for typed Settings configuration."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from sloth_web.config import Settings


def test_settings_defaults():
    """Default values match expected browser configuration."""
    s = Settings()
    assert s.theme == "dark"
    assert s.accent_color == "#4a9eff"
    assert s.font_size == 16
    assert s.ad_block_enabled is True
    assert s.block_trackers is True
    assert s.restore_session is True
    assert s.ai_enabled is True


def test_settings_roundtrip():
    """Settings persist to JSON and load back correctly."""
    with tempfile.TemporaryDirectory() as tmp:
        config_dir = Path(tmp)
        s = Settings(config_dir=config_dir)
        s.theme = "light"
        s.font_size = 14
        s.ad_block_enabled = False
        s.save()

        loaded = Settings.load(config_dir=config_dir)
        assert loaded.theme == "light"
        assert loaded.font_size == 14
        assert loaded.ad_block_enabled is False


def test_settings_json_structure():
    """Saved JSON contains expected keys with correct types."""
    with tempfile.TemporaryDirectory() as tmp:
        config_dir = Path(tmp)
        s = Settings(config_dir=config_dir)
        s.save()

        raw = json.loads((config_dir / "config.json").read_text(encoding="utf-8"))
        assert raw["theme"] == "dark"
        assert raw["font_size"] == 16
        assert raw["ad_block_enabled"] is True
        assert raw["ai_enabled"] is True


def test_settings_env_override(monkeypatch):
    """SLOTH_ prefixed environment variables override defaults."""
    monkeypatch.setenv("SLOTH_THEME", "light")
    monkeypatch.setenv("SLOTH_FONT_SIZE", "12")
    s = Settings.from_env()
    assert s.theme == "light"
    assert s.font_size == 12
