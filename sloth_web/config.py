"""Typed configuration with JSON persistence.

Replaces ad-hoc dict-based config access with a validated, typed Settings
dataclass. Supports JSON persistence, environment variable overrides, and
default values for all browser settings. No external dependencies required.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields, asdict
from pathlib import Path


@dataclass
class SearchEngine:
    """A configured search engine entry."""

    key: str
    name: str
    template: str


@dataclass
class Settings:
    """Browser-wide configuration with JSON persistence and env overrides."""

    # --- Appearance ---
    theme: str = "dark"
    accent_color: str = "#4a9eff"
    font_size: int = 16
    ui_density: str = "comfortable"
    ui_radius: int = 16

    # --- Privacy ---
    ad_block_enabled: bool = True
    block_trackers: bool = True
    mask_ip: bool = False
    ip_label: str = "slothwebiscool!"

    # --- Behavior ---
    restore_session: bool = True
    auto_sleep_tabs: bool = True
    sleep_after_min: int = 5
    combined_chrome: bool = False
    zen_compact: bool = False

    # --- AI ---
    ai_enabled: bool = True
    ai_endpoint: str = ""

    # --- Paths ---
    config_dir: Path = field(default_factory=lambda: Path.home() / ".sloth_web")

    def config_path(self) -> Path:
        """Return the config file path, creating the config dir if needed."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        return self.config_dir / "config.json"

    @classmethod
    def load(cls, config_dir: Path | str | None = None) -> "Settings":
        """Load settings from config.json, falling back to defaults."""
        if config_dir is None:
            config_dir = Path.home() / ".sloth_web"
        else:
            config_dir = Path(config_dir)
        path = config_dir / "config.json"
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                # Only keep fields that exist on the dataclass
                valid_fields = {f.name for f in fields(cls)}
                filtered = {k: v for k, v in data.items() if k in valid_fields}
                # config_dir is stored as str in JSON — convert back to Path
                if "config_dir" in filtered:
                    filtered["config_dir"] = Path(filtered["config_dir"])
                return cls(**filtered)
            except (json.JSONDecodeError, OSError, TypeError):
                pass
        return cls(config_dir=config_dir)

    def save(self) -> None:
        """Persist settings to config.json."""
        data = asdict(self)
        # Path is not JSON serializable — convert to str
        data["config_dir"] = str(data["config_dir"])
        self.config_path().write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from SLOTH_ prefixed environment variables."""
        import typing as _typing

        s = cls()
        hints = _typing.get_type_hints(cls)
        for f in fields(cls):
            env_name = f"SLOTH_{f.name.upper()}"
            if env_name in os.environ:
                raw = os.environ[env_name]
                field_type = hints.get(f.name, f.type)
                origin = getattr(field_type, "__origin__", None)
                if origin is not None:
                    args = getattr(field_type, "__args__", ())
                    field_type = args[0] if args else str
                if field_type is bool:
                    setattr(s, f.name, raw.lower() in ("1", "true", "yes", "on"))
                elif field_type is int:
                    setattr(s, f.name, int(raw))
                else:
                    setattr(s, f.name, raw)
        return s
