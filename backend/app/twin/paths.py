"""Filesystem locations used by the Solver Twin (overridable with env vars)."""
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]          # .../backend
REPO_ROOT = BACKEND_DIR.parent                              # repo root

DATA_DIR = Path(os.environ.get("SPAR_DATA_DIR", REPO_ROOT / "data"))
DEMO_DIR = Path(os.environ.get("SPAR_DEMO_DIR", REPO_ROOT / "demo"))
CF_CACHE_DIR = Path(os.environ.get("SPAR_CF_CACHE_DIR", BACKEND_DIR / ".cache" / "cf"))


def demo_mode() -> bool:
    return os.environ.get("DEMO_MODE", "0") == "1"
