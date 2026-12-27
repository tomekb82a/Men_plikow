"""Wspólny interfejs źródeł plików: local / sftp / gdrive."""
from dataclasses import asdict, dataclass


@dataclass
class FileEntry:
    name: str
    path: str
    is_dir: bool
    size: int = 0
    mtime: float = 0.0
    created: float = 0.0
    mime: str = ""
    ext: str = ""
    preview_hint: str = ""   # image|text|video|pdf|audio|zip|csv|dir|file
    snippet: str = ""        # 1 linijka treści/opisu przy pliku
    provider: str = "local"

    def to_dict(self) -> dict:
        return asdict(self)


class FsProvider:
    name = "base"

    def list_dir(self, path, cancel_token=None):
        raise NotImplementedError

    def stat(self, path):
        raise NotImplementedError

    def read_range(self, path, offset, length):
        raise NotImplementedError

    def open_read(self, path):
        raise NotImplementedError

    def open_write(self, path, size=None):
        raise NotImplementedError

    def mkdir(self, path):
        raise NotImplementedError

    def rename(self, src, dst_name):
        raise NotImplementedError

    def trash(self, path):
        raise NotImplementedError

    def delete(self, path):
        raise NotImplementedError

    def supports_trash(self) -> bool:
        return False

    def join(self, directory, name):
        return directory.rstrip("/") + "/" + name

    def exists(self, path) -> bool:
        try:
            self.stat(path)
            return True
        except Exception:
            return False
