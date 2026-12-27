"""Testy etapu 1: provider lokalny, miniatury, dirsize, ścieżki portable."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import dirsize, thumbs
from core.paths import app_root, data_dir, is_within, safe_join
from providers.local import LocalProvider


class Stage1Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        os.mkdir(os.path.join(root, "podkatalog"))
        with open(os.path.join(root, "podkatalog", "a.txt"), "wb") as fh:
            fh.write(b"x" * 1000)
        with open(os.path.join(root, "notatka.txt"), "w", encoding="utf-8") as fh:
            fh.write("pierwsza linia tresci\ndruga linia\n")
        with open(os.path.join(root, "dane.csv"), "w", encoding="utf-8") as fh:
            fh.write("nazwa,wartosc\na,1\nb,2\n")
        from PIL import Image
        Image.new("RGB", (64, 48), (200, 100, 40)).save(
            os.path.join(root, "obraz.png"))
        self.root = root
        self.local = LocalProvider()

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_and_snippets(self):
        entries = {e.name: e for e in self.local.list_dir(self.root)}
        self.assertTrue(entries["podkatalog"].is_dir)
        self.assertEqual(entries["notatka.txt"].snippet, "pierwsza linia tresci")
        self.assertEqual(entries["obraz.png"].snippet, "64 × 48")
        self.assertIn("nazwa,wartosc", entries["dane.csv"].snippet)

    def test_read_range(self):
        data = self.local.read_range(
            os.path.join(self.root, "notatka.txt"), 0, 8)
        self.assertEqual(data, b"pierwsza")

    def test_dirsize_and_cache(self):
        size, count = dirsize.compute(os.path.join(self.root, "podkatalog"))
        self.assertEqual((size, count), (1000, 1))
        self.assertEqual(
            dirsize.get_cached(os.path.join(self.root, "podkatalog")), (1000, 1))

    def test_thumbs_real_content_and_cache(self):
        entry = self.local.stat(os.path.join(self.root, "obraz.png"))
        data = thumbs.thumb_bytes(entry)
        self.assertTrue(data[:4] == b"RIFF")  # WebP
        self.assertEqual(thumbs.thumb_bytes(entry), data)  # z cache

    def test_portable_data_dir(self):
        self.assertTrue(is_within(data_dir(), app_root()))
        self.assertTrue(data_dir().endswith("PLIKI-dane"))

    def test_path_traversal_blocked(self):
        with self.assertRaises(ValueError):
            safe_join(self.root, "..\\poza.txt")
        with self.assertRaises(ValueError):
            safe_join(self.root, "..")


if __name__ == "__main__":
    unittest.main(verbosity=2)
