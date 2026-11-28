"""Pytest configuration."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path) -> None:
    """Redirect HOME to a temp dir for each test."""
    os.environ["HOME"] = str(tmp_path)
