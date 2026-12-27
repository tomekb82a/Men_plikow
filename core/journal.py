"""Dziennik operacji PLIKI-dane/journal.jsonl (pełne użycie: etap 2)."""
import json
import os
import threading
import time

from core.paths import data_dir

_LOCK = threading.Lock()


def log(action: str, src: str = "", dst: str = "", result: str = "ok", error: str = ""):
    record = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "action": action,
              "src": src, "dst": dst, "result": result, "error": error}
    with _LOCK:
        with open(os.path.join(data_dir(), "journal.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record
