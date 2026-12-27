"""SSH/SFTP: paramiko + PySocks (ruch przez SOCKS5 z tailscale_net).

Dwa kanały SFTP: listowanie/miniatury i transfery kolejki.
Hasło pytane przy łączeniu, nigdy nie zapisywane. Klucz ED25519
generowany w PLIKI-dane\\ssh, klucz publiczny do skopiowania na serwer.
"""
import io
import os
import posixpath
import stat as statmod

from core.paths import sub_dir
from providers.base import FileEntry, FsProvider
from providers.local import hint_for


def key_paths():
    folder = sub_dir("ssh")
    return (os.path.join(folder, "id_ed25519"),
            os.path.join(folder, "id_ed25519.pub"))


def ensure_key() -> str:
    """Generuje klucz ED25519, jeśli brak. Zwraca klucz publiczny."""
    import paramiko
    private_path, public_path = key_paths()
    if not os.path.exists(private_path):
        key = paramiko.Ed25519Key.generate()
        key.write_private_key_file(private_path)
        with open(public_path, "w", encoding="utf-8") as fh:
            fh.write(f"{key.get_name()} {key.get_base64()} pliki\n")
    with open(public_path, encoding="utf-8") as fh:
        return fh.read().strip()


class SftpProvider(FsProvider):
    def __init__(self, profile: dict):
        self.name = "sftp:" + profile.get("name", "serwer")
        self.profile = profile
        self._list_client = None
        self._transfer_client = None
        self._transport = None

    def connect(self, password: str = "", proxy: str = ""):
        import paramiko
        host = self.profile.get("host", "").strip()
        user = self.profile.get("user", "").strip()
        if not host or not user:
            raise ValueError("Uzupełnij host i użytkownika SSH.")
        sock = None
        if proxy:
            import socks
            phost, _, pport = proxy.rpartition(":")
            sock = socks.socksocket()
            sock.set_proxy(socks.SOCKS5, phost, int(pport or 1080))
            sock.connect((host, int(self.profile.get("port", 22))))
        transport = paramiko.Transport(sock or (host, int(self.profile.get("port", 22))))
        private_path, _ = key_paths()
        if password:
            transport.connect(username=user, password=password)
        elif os.path.exists(private_path):
            key = paramiko.Ed25519Key.from_private_key_file(private_path)
            transport.connect(username=user, pkey=key)
        else:
            raise ValueError("Brak hasła i klucza SSH — wygeneruj klucz albo podaj hasło.")
        self._transport = transport
        self._list_client = paramiko.SFTPClient.from_transport(transport)
        self._transfer_client = paramiko.SFTPClient.from_transport(transport)
        return self

    @property
    def connected(self) -> bool:
        return self._transport is not None and self._transport.is_active()

    def _client(self, transfer=False):
        if not self.connected:
            raise ConnectionError(f"{self.name}: brak połączenia SSH")
        return self._transfer_client if transfer else self._list_client

    def _entry(self, directory, attr) -> FileEntry:
        is_dir = statmod.S_ISDIR(attr.st_mode)
        ext = "" if is_dir else os.path.splitext(attr.filename)[1].lower()
        return FileEntry(
            name=attr.filename, path=posixpath.join(directory, attr.filename),
            is_dir=is_dir, size=0 if is_dir else attr.st_size,
            mtime=attr.st_mtime, created=attr.st_mtime, ext=ext, preview_hint=hint_for(ext, is_dir),
            provider=self.name)

    def list_dir(self, path, cancel_token=None):
        path = path or "/"
        entries = [self._entry(path, a) for a in self._client().listdir_attr(path)]
        entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
        return entries

    def stat(self, path):
        attr = self._client().stat(path)
        attr.filename = posixpath.basename(path.rstrip("/")) or path
        return self._entry(posixpath.dirname(path.rstrip("/")) or "/", attr)

    def read_range(self, path, offset, length):
        with self._client().open(path, "rb") as fh:
            fh.seek(offset)
            return fh.read(length)

    def open_read(self, path):
        return self._client(transfer=True).open(path, "rb")

    def open_write(self, path, size=None):
        return self._client(transfer=True).open(path, "wb")

    def mkdir(self, path):
        self._client().mkdir(path)

    def rename(self, src, dst_name):
        dst = posixpath.join(posixpath.dirname(src), dst_name)
        if self.exists(dst):
            raise FileExistsError(dst)
        self._client().rename(src, dst)
        return dst

    def trash(self, path):
        raise NotImplementedError("SSH nie ma Kosza — kasowanie wymaga potwierdzenia")

    def delete(self, path):
        client = self._client(transfer=True)
        try:
            attr = client.stat(path)
        except OSError:
            return
        if statmod.S_ISDIR(attr.st_mode):
            for child in client.listdir_attr(path):
                self.delete(posixpath.join(path, child.filename))
            client.rmdir(path)
        else:
            client.remove(path)

    def supports_trash(self) -> bool:
        return False

    def join(self, directory, name):
        return posixpath.join(directory or "/", name)

    def home(self) -> str:
        return self._client().normalize(".")
