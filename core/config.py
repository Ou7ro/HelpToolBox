import json
import sys
from pathlib import Path


def base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


CONFIG_PATH = base_dir() / "config.json"

DEFAULTS = {
    "scripts": [],
    "disabled_services": {},
    "kkm_services": [],
}


def _defaults() -> dict:
    return {
        "scripts": [],
        "disabled_services": {},
        "kkm_services": [],
    }


def load() -> dict:
    if not CONFIG_PATH.exists():
        data = _defaults()
        save(data)
        return data
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        for k, v in _defaults().items():
            data.setdefault(k, v)
        return data
    except Exception:
        return _defaults()


def save(data: dict) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)