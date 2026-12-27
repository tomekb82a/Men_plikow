"""PLIKI — punkt startu. Okno pywebview (WebView2) + lokalne API 127.0.0.1.

Użycie:
  python run.py                 okno programu (pywebview, fallback: przeglądarka)
  python run.py --no-window     sam serwer API/UI (testy)
  python run.py --path C:\\DATA_A katalog startowy
Dane wyłącznie w PLIKI-dane obok exe/projektu.
"""
import argparse
import json
import os
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as cfg
from core import dirsize, journal, tailscale_net, thumbs
from core.jobs import JobManager
from core.paths import app_root, data_dir, normalize
from providers import gdrive as gdrive_mod
from providers import sftp as sftp_mod
from providers.gdrive import GDriveProvider
from providers.local import LocalProvider, drives
from providers.sftp import SftpProvider

TOKEN = secrets.token_urlsafe(24)
LOCAL = LocalProvider()
PROVIDERS = {"local": LOCAL, "gdrive": GDriveProvider()}
JOBS = JobManager(PROVIDERS)
REMOTE_DIRSIZES = {}
START_PATH = ""


def provider(name: str):
    name = name or "local"
    if name not in PROVIDERS:
        raise ValueError(f"Źródło {name} nie jest połączone")
    return PROVIDERS[name]


def connections_state() -> dict:
    data = cfg.load()
    manual = data["profiles"]["tailscale"].get("manual_proxy", "")
    return {
        "tailscale": tailscale_net.status(manual),
        "sftp": [{"name": pr["name"], "host": pr.get("host", ""),
                  "user": pr.get("user", ""),
                  "connected": bool(PROVIDERS.get("sftp:" + pr["name"])
                                    and PROVIDERS["sftp:" + pr["name"]].connected)}
                 for pr in data["profiles"]["sftp"]],
        "gdrive": {"connected": PROVIDERS["gdrive"].connected,
                   "client_saved": bool(gdrive_mod.load_client().get("client_id"))},
    }


def start_path() -> str:
    if START_PATH and os.path.isdir(START_PATH):
        return normalize(START_PATH)
    saved = cfg.load()["settings"].get("last_path", "")
    if saved and os.path.isdir(saved):
        return normalize(saved)
    for candidate in (r"C:\DATA_A", os.path.expanduser("~")):
        if os.path.isdir(candidate):
            return normalize(candidate)
    return normalize(os.getcwd())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authed(self, query) -> bool:
        return (self.headers.get("X-Token") == TOKEN
                or query.get("token", [""])[0] == TOKEN)

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        try:
            if url.path in ("/", "/index.html"):
                return self._static("index.html", "text/html; charset=utf-8")
            if url.path == "/style.css":
                return self._static("style.css", "text/css; charset=utf-8")
            if url.path == "/app.js":
                return self._static("app.js", "text/javascript; charset=utf-8")
            if not self._authed(query):
                return self._send(403, {"error": "brak tokenu sesji"})
            if url.path == "/api/state":
                data = cfg.load()
                return self._send(200, {
                    "drives": drives(), "favorites": data["favorites"],
                    "settings": data["settings"], "start_path": start_path(),
                    "platform": sys.platform, "data_dir": data_dir(),
                    "connections": connections_state(),
                })
            if url.path == "/api/list":
                prov = provider(query.get("provider", ["local"])[0])
                raw = query.get("path", [""])[0]
                if prov.name == "local":
                    path = normalize(raw or start_path())
                    parent = os.path.dirname(path.rstrip("\\/")) or path
                elif prov.name == "gdrive":
                    path = raw or "root"
                    parent = "root"
                else:
                    path = raw or prov.home()
                    parent = path.rstrip("/").rsplit("/", 1)[0] or "/"
                entries = prov.list_dir(path)
                return self._send(200, {
                    "path": path, "parent": parent,
                    "entries": [e.to_dict() for e in entries],
                    "summary": {
                        "dirs": sum(e.is_dir for e in entries),
                        "files": sum(not e.is_dir for e in entries),
                        "images": sum(e.preview_hint == "image" for e in entries),
                        "size": sum(e.size for e in entries),
                    }})
            if url.path == "/api/thumb":
                prov = provider(query.get("provider", ["local"])[0])
                entry = prov.stat(query["path"][0])
                if prov.name == "local":
                    return self._send(200, thumbs.thumb_bytes(entry), "image/webp")
                if entry.snippet.startswith("http"):  # thumbnailLink Google
                    import urllib.request
                    with urllib.request.urlopen(entry.snippet, timeout=20) as res:
                        return self._send(200, res.read(), "image/jpeg")
                if entry.preview_hint == "text":
                    entry.snippet = prov.read_range(
                        entry.path, 0, 4096).decode("utf-8", "replace")
                    lines = [entry.ext.lstrip(".").upper() or "TEKST"] + [
                        ln for ln in entry.snippet.splitlines() if ln.strip()]
                    import io as _io
                    buf = _io.BytesIO()
                    thumbs._tile(lines).save(buf, "WEBP", quality=80)
                    return self._send(200, buf.getvalue(), "image/webp")
                import io as _io
                buf = _io.BytesIO()
                thumbs._tile([entry.ext.lstrip(".").upper() or "PLIK",
                              entry.name]).save(buf, "WEBP", quality=80)
                return self._send(200, buf.getvalue(), "image/webp")
            if url.path == "/api/dirsize":
                prov = provider(query.get("provider", ["local"])[0])
                if prov.name == "local":
                    path = normalize(query["path"][0])
                    cached = dirsize.get_cached(path)
                    if cached is None:
                        dirsize.compute_async(path)
                        return self._send(200, {"ready": False})
                    return self._send(200, {"ready": True, "size": cached[0],
                                            "count": cached[1]})
                key = prov.name + ":" + query["path"][0]
                if key not in REMOTE_DIRSIZES:
                    REMOTE_DIRSIZES[key] = None
                    def compute_remote():
                        total = JOBS._source_size(
                            {"provider": prov.name, "path": query["path"][0],
                             "is_dir": True})
                        REMOTE_DIRSIZES[key] = total
                    threading.Thread(target=compute_remote, daemon=True).start()
                    return self._send(200, {"ready": False})
                if REMOTE_DIRSIZES[key] is None:
                    return self._send(200, {"ready": False})
                return self._send(200, {"ready": True,
                                        "size": REMOTE_DIRSIZES[key], "count": 0})
            if url.path == "/api/text":
                prov = provider(query.get("provider", ["local"])[0])
                raw = prov.read_range(query["path"][0], 0, 262144)
                return self._send(200, {
                    "text": raw.decode("utf-8", "replace"),
                    "truncated": len(raw) >= 262144})
            if url.path == "/api/file":
                prov = provider(query.get("provider", ["local"])[0])
                entry = prov.stat(query["path"][0])
                total = entry.size
                range_header = self.headers.get("Range", "")
                start, end = 0, max(total - 1, 0)
                status = 200
                if range_header.startswith("bytes=") and total:
                    spec = range_header[6:].split("-", 1)
                    start = int(spec[0]) if spec[0] else 0
                    end = int(spec[1]) if len(spec) > 1 and spec[1] else total - 1
                    end = min(end, total - 1)
                    status = 206
                length = max(end - start + 1, 0)
                data = prov.read_range(entry.path, start, length) if length else b""
                self.send_response(status)
                self.send_header("Content-Type",
                                 entry.mime or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Accept-Ranges", "bytes")
                if status == 206:
                    self.send_header("Content-Range",
                                     f"bytes {start}-{end}/{total}")
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path == "/api/jobs":
                return self._send(200, {"jobs": JOBS.list()})
            if url.path == "/api/connections":
                return self._send(200, connections_state())
            return self._send(404, {"error": "nie ma takiej strony"})
        except Exception as exc:  # czytelny błąd do UI, bez wywracania serwera
            return self._send(500, {"error": str(exc)})

    def _static(self, name, ctype):
        ui_dir = os.path.join(app_root(), "ui")
        if getattr(sys, "frozen", False):
            ui_dir = os.path.join(sys._MEIPASS, "ui")  # tylko pliki UI, nie dane
        with open(os.path.join(ui_dir, name), encoding="utf-8") as fh:
            return self._send(200, fh.read(), ctype)

    def do_POST(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if not self._authed(query):
            return self._send(403, {"error": "brak tokenu sesji"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            data = cfg.load()
            if url.path == "/api/settings":
                data["settings"].update(payload)
                cfg.save(data)
                return self._send(200, {"ok": True})
            if url.path == "/api/favorite":
                path = normalize(payload["path"])
                if payload.get("action") == "reorder":
                    data["favorites"] = payload.get("favorites", [])
                    cfg.save(data)
                    return self._send(200, {"ok": True,
                                            "favorites": data["favorites"]})
                favs = [f for f in data["favorites"]
                        if not (f.get("path") == path and
                                f.get("provider", "local") ==
                                payload.get("provider", "local"))]
                if payload.get("action") == "add":
                    favs.append({"name": payload.get("name") or
                                 os.path.basename(path.rstrip("\\/")) or path,
                                 "provider": payload.get("provider", "local"),
                                 "path": path})
                data["favorites"] = favs
                cfg.save(data)
                return self._send(200, {"ok": True, "favorites": favs})
            if url.path == "/api/jobs":
                job = JOBS.add(payload["op"], payload["sources"],
                               payload.get("dest_provider", ""),
                               payload.get("dest_dir", ""),
                               payload.get("trash", True))
                return self._send(200, {"ok": True, "job": job.to_dict()})
            if url.path.startswith("/api/jobs/"):
                _, _, _, job_id, action = url.path.split("/", 4)
                if action == "pause":
                    ok = JOBS.pause(job_id, True)
                elif action == "resume":
                    ok = JOBS.pause(job_id, False)
                elif action == "remove":
                    ok = JOBS.remove(job_id)
                elif action == "resolve":
                    ok = JOBS.resolve_conflict(
                        job_id, payload.get("action", "skip"),
                        bool(payload.get("apply_all")))
                else:
                    ok = False
                return self._send(200, {"ok": ok, "jobs": JOBS.list()})
            if url.path == "/api/rename":
                if not payload.get("name") or "/" in payload["name"] or "\\" in payload["name"] or payload["name"] in (".", ".."):
                    raise ValueError("Niedozwolona nazwa")
                prov = provider(payload.get("provider", "local"))
                dst = prov.rename(payload["path"], payload["name"])
                journal.log("rename", payload["path"], str(dst))
                return self._send(200, {"ok": True, "path": dst})
            if url.path == "/api/mkdir":
                if not payload.get("name") or "/" in payload["name"] or "\\" in payload["name"] or payload["name"] in (".", ".."):
                    raise ValueError("Niedozwolona nazwa katalogu")
                prov = provider(payload.get("provider", "local"))
                target = prov.join(payload["parent"], payload["name"])
                if prov.exists(target):
                    raise FileExistsError(target)
                prov.mkdir(target)
                journal.log("mkdir", "", target)
                return self._send(200, {"ok": True, "path": target})
            if url.path == "/api/connect/sftp":
                profile = {"name": payload["name"], "host": payload.get("host", ""),
                           "port": int(payload.get("port", 22)),
                           "user": payload.get("user", "")}
                profiles = data["profiles"]["sftp"]
                profiles[:] = [x for x in profiles if x["name"] != profile["name"]]
                profiles.append(profile)
                cfg.save(data)  # bez hasła — hasło nigdy na dysk
                manual = data["profiles"]["tailscale"].get("manual_proxy", "")
                prov = SftpProvider(profile).connect(
                    payload.get("password", ""),
                    tailscale_net.proxy_address(manual))
                PROVIDERS[prov.name] = prov
                return self._send(200, {"ok": True, "provider": prov.name,
                                        "home": prov.home()})
            if url.path == "/api/ssh/key":
                return self._send(200, {"ok": True,
                                        "public_key": sftp_mod.ensure_key()})
            if url.path == "/api/tailscale":
                action = payload.get("action")
                if action == "save":
                    data["profiles"]["tailscale"].update(
                        {k: payload[k] for k in
                         ("mode", "device_name", "manual_proxy") if k in payload})
                    cfg.save(data)
                elif action == "start":
                    tailscale_net.start_sidecar(
                        data["profiles"]["tailscale"].get("device_name", "pliki"))
                elif action == "logout":
                    tailscale_net.logout_and_wipe()
                return self._send(200, {"ok": True,
                                        "connections": connections_state()})
            if url.path == "/api/gdrive":
                action = payload.get("action")
                if action == "save_client":
                    gdrive_mod.save_client(payload["client_id"],
                                           payload["client_secret"])
                    return self._send(200, {"ok": True,
                                            "auth_url": gdrive_mod.auth_url()})
                if action == "auth_url":
                    return self._send(200, {"ok": True,
                                            "auth_url": gdrive_mod.auth_url()})
                if action == "code":
                    gdrive_mod.exchange_code(payload["code"])
                elif action == "disconnect":
                    gdrive_mod.disconnect()
                return self._send(200, {"ok": True,
                                        "connections": connections_state()})
            if url.path == "/api/cache":
                import shutil as _shutil
                thumbs_dir = os.path.join(data_dir(), "thumbs")
                size = sum(os.path.getsize(os.path.join(thumbs_dir, f))
                           for f in os.listdir(thumbs_dir)) \
                    if os.path.isdir(thumbs_dir) else 0
                if payload.get("action") == "clear":
                    _shutil.rmtree(thumbs_dir, ignore_errors=True)
                    for name in ("cache.sqlite",):
                        target = os.path.join(data_dir(), name)
                        if os.path.exists(target):
                            os.remove(target)
                    size = 0
                return self._send(200, {"ok": True, "cache_bytes": size})
            if url.path == "/api/open":
                path = normalize(payload["path"])
                if os.name == "nt":
                    os.startfile(path)  # noqa: S606 - świadome otwarcie przez użytkownika
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", path])
                else:
                    subprocess.Popen(["xdg-open", path])
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "nie ma takiej operacji"})
        except Exception as exc:
            return self._send(500, {"error": str(exc)})


def main():
    global START_PATH
    parser = argparse.ArgumentParser(description="PLIKI — portable przeglądarka plików")
    parser.add_argument("--no-window", action="store_true", help="sam serwer (testy)")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--path", default="", help="katalog startowy")
    args = parser.parse_args()
    START_PATH = args.path
    data_dir()  # PLIKI-dane obok exe/projektu

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/?token={TOKEN}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"PLIKI: {url}", flush=True)

    if args.no_window:
        try:
            thread.join()
        except KeyboardInterrupt:
            server.shutdown()
        return
    try:
        import webview
        webview.create_window("PLIKI", url, width=1500, height=950,
                              background_color="#13130E")
        webview.start()
    except Exception as exc:
        print(f"pywebview niedostępne ({exc}); otwieram przeglądarkę: {url}")
        import webbrowser
        webbrowser.open(url)
        try:
            thread.join()
        except KeyboardInterrupt:
            pass
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
