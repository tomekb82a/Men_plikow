"""Wielkość katalogów: liczenie w tle + cache SQLite w PLIKI-dane."""
import os
import sqlite3
import threading

from core.paths import data_dir, long_path, normalize

_LOCK = threading.Lock()
_RUNNING = set()


def _db():
    conn = sqlite3.connect(os.path.join(data_dir(), "cache.sqlite"))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS dir_size ("
        "path TEXT PRIMARY KEY, size INTEGER, count INTEGER, mtime REAL)")
    return conn


def get_cached(path: str):
    """Zwraca (size, count) z cache albo None, jeśli nie policzone / nieaktualne."""
    path = normalize(path)
    try:
        mtime = os.path.getmtime(long_path(path))
    except OSError:
        return None
    with _LOCK, _db() as conn:
        row = conn.execute(
            "SELECT size, count, mtime FROM dir_size WHERE path=?", (path,)).fetchone()
    if row and abs(row[2] - mtime) < 1:
        return row[0], row[1]
    return None


def compute(path: str):
    """Synchroniczne liczenie (wołać z wątku tła). Zwraca (size, count)."""
    path = normalize(path)
    total, count = 0, 0
    for root, dirs, files in os.walk(long_path(path)):
        count += len(dirs) + len(files)
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                continue
    try:
        mtime = os.path.getmtime(long_path(path))
    except OSError:
        mtime = 0
    with _LOCK, _db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO dir_size VALUES (?,?,?,?)",
            (path, total, count, mtime))
    return total, count


def compute_async(path: str) -> None:
    path = normalize(path)
    with _LOCK:
        if path in _RUNNING:
            return
        _RUNNING.add(path)

    def work():
        try:
            compute(path)
        except Exception:
            pass
        finally:
            with _LOCK:
                _RUNNING.discard(path)

    threading.Thread(target=work, daemon=True).start()
