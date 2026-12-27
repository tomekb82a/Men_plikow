"""Audyt: miniatura wideo (ffmpeg), Google Drive na mocku, brak VNC/APPDATA."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import thumbs
from providers.gdrive import GDriveProvider
from providers.local import LocalProvider

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AuditTest(unittest.TestCase):
    def test_no_vnc_no_appdata_no_public_listen(self):
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in
                       ("PLIKI-dane", "__pycache__", "tools", "dist",
                        "build", ".venv")]
            for name in files:
                if name.endswith((".py", ".js", ".html", ".bat", ".go")) and name != "test_audit.py":
                    with open(os.path.join(base, name), encoding="utf-8",
                              errors="replace") as fh:
                        text = fh.read().lower()
                    self.assertNotIn("vnc", text.replace("brak vnc", ""), name)
                    self.assertNotIn("appdata", text, name)
                    self.assertNotIn("0.0.0.0", text, name)

    @unittest.skipUnless(shutil.which("ffmpeg"), "brak ffmpeg")
    def test_video_thumbnail_real_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = os.path.join(tmp, "test.mp4")
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi",
                 "-i", "color=c=orange:s=320x240:d=2", "-pix_fmt", "yuv420p",
                 video], check=True)
            entry = LocalProvider().stat(video)
            self.assertEqual(entry.preview_hint, "video")
            data = thumbs.thumb_bytes(entry)
            self.assertEqual(data[:4], b"RIFF")

    def test_gdrive_list_and_trash_mock(self):
        provider = GDriveProvider()
        calls = []

        def fake_request(method, url, data=None, ctype="application/json"):
            calls.append((method, url, data))
            if method == "GET":
                return {"files": [
                    {"id": "1", "name": "zdjecie.png",
                     "mimeType": "image/png", "size": "1234",
                     "modifiedTime": "2026-12-27T01:00:00.000Z",
                     "thumbnailLink": "https://example.invalid/thumb"},
                    {"id": "2", "name": "folder",
                     "mimeType": "application/vnd.google-apps.folder"}]}
            return {}

        provider._request = fake_request
        entries = provider.list_dir("root")
        self.assertEqual([e.name for e in entries], ["folder", "zdjecie.png"])
        self.assertEqual(entries[1].size, 1234)
        provider.trash("1")
        self.assertEqual(calls[-1][0], "PATCH")
        self.assertEqual(calls[-1][2], {"trashed": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)


class SftpMockTest(unittest.TestCase):
    def test_sftp_list_read_delete_mock(self):
        import stat as statmod
        from providers.sftp import SftpProvider

        class Attr:
            def __init__(self, name, is_dir, size=0):
                self.filename = name
                self.st_mode = statmod.S_IFDIR if is_dir else statmod.S_IFREG
                self.st_size = size
                self.st_mtime = 1700000000

        class FakeClient:
            def __init__(self):
                self.deleted = []

            def listdir_attr(self, path):
                return [Attr("plik.txt", False, 42), Attr("folder", True)]

            def stat(self, path):
                attr = Attr(os.path.basename(path), False, 42)
                return attr

            def open(self, path, mode):
                import io
                return io.BytesIO(b"tresc sftp")

            def remove(self, path):
                self.deleted.append(path)

        provider = SftpProvider({"name": "test", "host": "x", "user": "u"})
        fake = FakeClient()
        provider._list_client = fake
        provider._transfer_client = fake
        provider._transport = type("T", (), {"is_active": lambda self: True})()
        entries = provider.list_dir("/home/u")
        self.assertEqual([e.name for e in entries], ["folder", "plik.txt"])
        self.assertEqual(provider.read_range("/home/u/plik.txt", 0, 5), b"tresc")
        provider.delete("/home/u/plik.txt")
        self.assertEqual(fake.deleted, ["/home/u/plik.txt"])
        self.assertFalse(provider.supports_trash())
