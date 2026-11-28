"""Re-export Browser from the root-level bwsr.py module.

This keeps the sloth_web package importable while Browser remains
in bwsr.py during the incremental module split.  Once Browser is
fully migrated into sloth_web/browser.py, this re-export can be
removed.
"""

from bwsr import Browser  # noqa: F401

__all__ = ["Browser"]
