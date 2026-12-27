"""Provider lokalny: napędy, długie ścieżki, Kosz (send2trash, etap 2)."""
import mimetypes
import os
import shutil
import string
import zipfile

from core.paths import long_path, normalize, safe_join
from providers.base import FileEntry, FsProvider

IMAGE = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".tif", ".tiff"}
TEXT = {".txt", ".md", ".py", ".js", ".ts", ".html", ".css", ".json", ".ini", ".cfg",
        ".bat", ".ps1", ".sh", ".log", ".xml", ".yml", ".yaml", ".toml", ".c", ".cpp", ".h"}
VIDEO = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv"}
AUDIO = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}


def hint_for(ext: str, is_dir: bool) -> str:
    if is_dir:
        return "dir"
    if ext in IMAGE:
        return "image"
    if ext in TEXT:
        return "text"
    if ext in VIDEO:
        return "video"
    if ext in AUDIO:
        return "audio"
    if ext == ".pdf":
        return "pdf"
    if ext == ".zip":
        return "zip"
    if ext == ".csv":
        return "csv"
    return "file"


def drives() -> list:
    if os.name == "nt":
        return [f"{c}:\\" for c in string.ascii_uppercase
                if os.path.exists(f"{c}:\\")]
    return ["/", os.path.expanduser("~")]


def _snippet(path: str, hint: str) -> str:
    """Jedna linijka treści/opisu — czyta tylko początek pliku."""
    try:
        if hint == "text":
            with open(long_path(path), "rb") as fh:
                raw = fh.read(4096)
            for line in raw.decode("utf-8", "replace").splitlines():
                if line.strip():
                    return line.strip()[:70]
        elif hint == "image":
            from PIL import Image
            with Image.open(long_path(path)) as im:
                return f"{im.width} × {im.height}"
        elif hint == "zip":
            with zipfile.ZipFile(long_path(path)) as zf:
                return f"{len(zf.namelist())} plików w środku"
        elif hint == "csv":
            with open(long_path(path), "rb") as fh:
                head = fh.read(65536)
            rows = head.count(b"\n")
            first = head.decode("utf-8", "replace").splitlines()
            label = first[0][:50] if first else ""
            return f"{label} · {rows}+ wierszy" if label else f"{rows}+ wierszy"
        elif hint == "pdf":
            try:
                import fitz
                with fitz.open(long_path(path)) as doc:
                    return f"{doc.page_count} stron"
            except Exception:
                return "dokument PDF"
    except Exception:
        return ""
    return ""


class LocalProvider(FsProvider):
    name = "local"

    def _entry(self, path: str, with_snippet: bool = True) -> FileEntry:
        st = os.stat(long_path(path))
        is_dir = os.path.isdir(long_path(path))
        name = os.path.basename(path.rstrip("\\/")) or path
        ext = "" if is_dir else os.path.splitext(name)[1].lower()
        hint = hint_for(ext, is_dir)
        return FileEntry(
            name=name, path=normalize(path), is_dir=is_dir,
            size=0 if is_dir else st.st_size, mtime=st.st_mtime,
            created=st.st_ctime,
            mime=mimetypes.guess_type(name)[0] or "", ext=ext,
            preview_hint=hint,
            snippet=_snippet(path, hint) if with_snippet and not is_dir else "",
            provider="local",
        )

    def list_dir(self, path, cancel_token=None):
        path = normalize(path)
        entries = []
        with os.scandir(long_path(path)) as it:
            for item in it:
                if cancel_token is not None and cancel_token.is_set():
                    break
                try:
                    entries.append(self._entry(os.path.join(path, item.name)))
                except OSError:
                    continue
        entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
        return entries

    def stat(self, path):
        return self._entry(path)

    def read_range(self, path, offset, length):
        with open(long_path(path), "rb") as fh:
            fh.seek(offset)
            return fh.read(length)

    def open_read(self, path):
        return open(long_path(path), "rb")

    def open_write(self, path, size=None):
        return open(long_path(path), "wb")

    def mkdir(self, path):
        os.mkdir(long_path(path))

    def rename(self, src, dst_name):
        dst = safe_join(os.path.dirname(normalize(src)), dst_name)
        if os.path.exists(long_path(dst)):
            raise FileExistsError(dst)
        os.rename(long_path(src), long_path(dst))
        return dst

    def trash(self, path):
        from send2trash import send2trash  # zależność etapu 2
        send2trash(normalize(path))

    def delete(self, path):
        p = long_path(path)
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)

    def join(self, directory, name):
        return os.path.join(directory, name)

    def exists(self, path) -> bool:
        return os.path.exists(long_path(path))

    def supports_trash(self) -> bool:
        return True
