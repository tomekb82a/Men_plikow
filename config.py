"""Ustawienia, ulubione i profile połączeń — JSON w PLIKI-dane obok exe."""
import json
import os
import threading

from core.paths import data_dir

_LOCK = threading.Lock()

DEFAULTS = {
    "settings": {
        "view": "floating",          # dial | floating
        "layout": "circle",          # circle | filter
        "sort": "date",              # date | size | name | type
        "show_size": True,
        "show_date": True,
        "show_snippet": True,
        "float_motion": False,
        "float_strength": 1.0,
        "last_path": "",
        "panel2_path": "",
    },
    "favorites": [],                 # [{name, provider, path}]
    "profiles": {                    # etap 3: sftp / gdrive / tailscale
        "sftp": [
            {"name": "stanowisko3", "host": "100.91.164.94", "port": 22, "user": ""},
            {"name": "NAS1", "host": "", "port": 22, "user": ""},
        ],
        "tailscale": {"mode": "sidecar_socks5", "device_name": "pliki", "manual_proxy": ""},
        "gdrive": {"connected": False},
    },
}


def _file() -> str:
    return os.path.join(data_dir(), "config.json")


def load() -> dict:
    with _LOCK:
        try:
            with open(_file(), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        merged = json.loads(json.dumps(DEFAULTS))
        for key, value in data.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key].update(value)
            else:
                merged[key] = value
        return merged


def save(data: dict) -> None:
    with _LOCK:
        tmp = _file() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, _file())
