"""Tiny JSON storage for person C's features. Works on Windows, Mac and Linux (no fcntl)."""
import json, os, re, threading
from pathlib import Path

_LOCK = threading.RLock()
DEFAULT_USER = {"notes": [], "genome": [], "reviews": []}


def data_dir() -> Path:
    env = os.environ.get("SPAR_DATA_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[2] / ".data"


def _safe(handle: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", handle or ""):
        raise ValueError("invalid handle")
    return handle


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)  # atomic on all platforms


def user_path(handle: str) -> Path:
    return data_dir() / "users" / f"{_safe(handle)}.json"


def load(handle: str) -> dict:
    with _LOCK:
        data = _read(user_path(handle), {})
    for k, v in DEFAULT_USER.items():
        data.setdefault(k, list(v))
    return data


def save(handle: str, data: dict) -> None:
    with _LOCK:
        _write(user_path(handle), data)


def update(handle: str, fn):
    """Load -> fn(data) -> save, all under the lock. Returns fn's return value."""
    with _LOCK:
        data = load(handle)
        result = fn(data)
        save(handle, data)
        return result


def load_cache(name: str) -> dict:
    with _LOCK:
        return _read(data_dir() / f"{name}_cache.json", {})


def save_cache(name: str, obj: dict) -> None:
    with _LOCK:
        _write(data_dir() / f"{name}_cache.json", obj)