"""Google Drive API v3: OAuth2 kreator własnego klienta użytkownika.

Zero zahardkodowanych kluczy: użytkownik wkleja własny client_id/secret,
loguje się w przeglądarce, token ląduje w PLIKI-dane\\gdrive.
Ścieżki providera to ID plików/katalogów Google; root = "root".
"""
import io
import json
import os
import time
import urllib.parse
import urllib.request

from core.paths import sub_dir
from providers.base import FileEntry, FsProvider
from providers.local import hint_for

API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3"
SCOPE = "https://www.googleapis.com/auth/drive"
FOLDER_MIME = "application/vnd.google-apps.folder"
REDIRECT = "http://127.0.0.1:8765/oauth"


def _folder():
    return sub_dir("gdrive")


def save_client(client_id: str, client_secret: str) -> None:
    with open(os.path.join(_folder(), "client.json"), "w", encoding="utf-8") as fh:
        json.dump({"client_id": client_id.strip(),
                   "client_secret": client_secret.strip()}, fh)


def load_client() -> dict:
    try:
        with open(os.path.join(_folder(), "client.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def auth_url() -> str:
    client = load_client()
    if not client.get("client_id"):
        raise ValueError("Najpierw wklej własny client_id i client_secret.")
    params = {"client_id": client["client_id"], "redirect_uri": REDIRECT,
              "response_type": "code", "scope": SCOPE,
              "access_type": "offline", "prompt": "consent"}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)


def _post_form(url, data):
    req = urllib.request.Request(
        url, data=urllib.parse.urlencode(data).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def exchange_code(code: str) -> None:
    client = load_client()
    token = _post_form("https://oauth2.googleapis.com/token", {
        "code": code.strip(), "client_id": client["client_id"],
        "client_secret": client["client_secret"], "redirect_uri": REDIRECT,
        "grant_type": "authorization_code"})
    token["obtained"] = time.time()
    with open(os.path.join(_folder(), "token.json"), "w", encoding="utf-8") as fh:
        json.dump(token, fh)


def disconnect() -> None:
    for name in ("token.json",):
        path = os.path.join(_folder(), name)
        if os.path.exists(path):
            os.remove(path)


class GDriveProvider(FsProvider):
    name = "gdrive"

    def _token(self) -> str:
        try:
            with open(os.path.join(_folder(), "token.json"), encoding="utf-8") as fh:
                token = json.load(fh)
        except (OSError, ValueError):
            raise ConnectionError("Google Drive: brak logowania")
        if time.time() - token.get("obtained", 0) > token.get("expires_in", 3600) - 120:
            client = load_client()
            fresh = _post_form("https://oauth2.googleapis.com/token", {
                "refresh_token": token["refresh_token"],
                "client_id": client["client_id"],
                "client_secret": client["client_secret"],
                "grant_type": "refresh_token"})
            token.update(fresh)
            token["obtained"] = time.time()
            with open(os.path.join(_folder(), "token.json"), "w", encoding="utf-8") as fh:
                json.dump(token, fh)
        return token["access_token"]

    @property
    def connected(self) -> bool:
        return os.path.exists(os.path.join(_folder(), "token.json"))

    def _request(self, method, url, data=None, ctype="application/json"):
        headers = {"Authorization": "Bearer " + self._token()}
        body = None
        if data is not None:
            body = data if isinstance(data, bytes) else json.dumps(data).encode()
            headers["Content-Type"] = ctype
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=60) as res:
            raw = res.read()
            return json.loads(raw) if raw else {}

    def _entry(self, item) -> FileEntry:
        is_dir = item.get("mimeType") == FOLDER_MIME
        ext = "" if is_dir else os.path.splitext(item["name"])[1].lower()
        mtime = 0.0
        if item.get("modifiedTime"):
            mtime = time.mktime(time.strptime(
                item["modifiedTime"][:19], "%Y-%m-%dT%H:%M:%S"))
        return FileEntry(
            name=item["name"], path=item["id"], is_dir=is_dir,
            size=int(item.get("size", 0)), mtime=mtime, created=mtime,
            mime=item.get("mimeType", ""), ext=ext,
            preview_hint=hint_for(ext, is_dir),
            snippet=item.get("thumbnailLink", ""), provider="gdrive")

    def list_dir(self, path, cancel_token=None):
        parent = path or "root"
        query = urllib.parse.quote(f"'{parent}' in parents and trashed=false")
        fields = "files(id,name,mimeType,size,modifiedTime,thumbnailLink)"
        data = self._request(
            "GET", f"{API}/files?q={query}&fields={fields}&pageSize=200")
        entries = [self._entry(i) for i in data.get("files", [])]
        entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
        return entries

    def stat(self, path):
        if path in ("", "root"):
            return FileEntry(name="Google Drive", path="root", is_dir=True,
                             preview_hint="dir", provider="gdrive")
        fields = "id,name,mimeType,size,modifiedTime,thumbnailLink"
        return self._entry(self._request("GET", f"{API}/files/{path}?fields={fields}"))

    def read_range(self, path, offset, length):
        req = urllib.request.Request(
            f"{API}/files/{path}?alt=media",
            headers={"Authorization": "Bearer " + self._token(),
                     "Range": f"bytes={offset}-{offset + length - 1}"})
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.read()

    def open_read(self, path):
        req = urllib.request.Request(
            f"{API}/files/{path}?alt=media",
            headers={"Authorization": "Bearer " + self._token()})
        return urllib.request.urlopen(req, timeout=120)

    def open_write(self, path, size=None):
        """path w formacie katalog_id/nazwa — buforuje i wysyła przy close()."""
        parent, _, name = path.rpartition("/")
        provider = self

        class Writer(io.RawIOBase):
            def __init__(self):
                self.buffer = io.BytesIO()

            def write(self, chunk):
                return self.buffer.write(chunk)

            def close(self):
                if not self.closed:
                    provider._upload(parent or "root", name, self.buffer.getvalue())
                super().close()
        return Writer()

    def _upload(self, parent, name, data: bytes):
        boundary = "pliki-boundary-7f3a"
        meta = json.dumps({"name": name, "parents": [parent]}).encode()
        body = (f"--{boundary}\r\nContent-Type: application/json\r\n\r\n".encode()
                + meta + f"\r\n--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n".encode()
                + data + f"\r\n--{boundary}--".encode())
        return self._request(
            "POST", f"{UPLOAD}/files?uploadType=multipart", body,
            ctype=f"multipart/related; boundary={boundary}")

    def mkdir(self, path):
        parent, _, name = path.rpartition("/")
        self._request("POST", f"{API}/files",
                      {"name": name, "mimeType": FOLDER_MIME,
                       "parents": [parent or "root"]})

    def rename(self, src, dst_name):
        self._request("PATCH", f"{API}/files/{src}", {"name": dst_name})
        return src

    def trash(self, path):
        self._request("PATCH", f"{API}/files/{path}", {"trashed": True})

    def delete(self, path):
        self._request("DELETE", f"{API}/files/{path}")

    def supports_trash(self) -> bool:
        return True

    def join(self, directory, name):
        return f"{directory or 'root'}/{name}"

    def exists(self, path) -> bool:
        parent, _, name = path.rpartition("/")
        try:
            return any(e.name == name for e in self.list_dir(parent or "root"))
        except Exception:
            return False
