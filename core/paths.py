"""Ścieżki portable: dane zawsze w PLIKI-dane obok exe (lub projektu w dev)."""
import os
import sys


def app_root() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir() -> str:
    path = os.path.join(app_root(), "PLIKI-dane")
    os.makedirs(path, exist_ok=True)
    return path


def sub_dir(name: str) -> str:
    path = os.path.join(data_dir(), name)
    os.makedirs(path, exist_ok=True)
    return path


def normalize(path: str) -> str:
    path = os.path.expandvars(os.path.expanduser((path or "").strip()))
    if not path:
        path = os.path.expanduser("~")
    return os.path.abspath(path)


def long_path(path: str) -> str:
    """Windows: prefiks \\\\?\\ dla ścieżek dłuższych niż 260 znaków."""
    path = normalize(path)
    if os.name == "nt" and len(path) > 240 and not path.startswith("\\\\?\\"):
        if path.startswith("\\\\"):
            return "\\\\?\\UNC\\" + path[2:]
        return "\\\\?\\" + path
    return path


def is_within(path: str, root: str) -> bool:
    path, root = normalize(path), normalize(root)
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:
        return False


def safe_join(root: str, name: str) -> str:
    """Łączy root+name i odrzuca wyjście poza root (path traversal)."""
    if not name or name in (".", "..") or "/" in name or "\\" in name:
        raise ValueError(f"Niedozwolona nazwa: {name!r}")
    result = normalize(os.path.join(root, name))
    if not is_within(result, root):
        raise ValueError(f"Ścieżka poza katalogiem: {name!r}")
    return result
