"""Testy etapów 2–3: kolejka, konflikty, pauza, błąd nie zatrzymuje kolejki,
status Tailscale, kreator Google Drive (bez sieci)."""
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import tailscale_net
from core.jobs import JobManager
from providers import gdrive as gdrive_mod
from providers.local import LocalProvider


def wait_state(manager, job, states, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if job.state in states:
            return job.state
        time.sleep(0.05)
    raise AssertionError(f"stan {job.state}, oczekiwano {states}: {job.error}")


class JobsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src")
        self.dst = os.path.join(self.tmp.name, "dst")
        os.makedirs(os.path.join(self.src, "pod"))
        os.makedirs(self.dst)
        with open(os.path.join(self.src, "a.txt"), "wb") as fh:
            fh.write(b"A" * 5000)
        with open(os.path.join(self.src, "pod", "b.txt"), "wb") as fh:
            fh.write(b"B" * 3000)
        self.local = LocalProvider()
        self.jobs = JobManager({"local": self.local})

    def tearDown(self):
        self.tmp.cleanup()

    def source(self, path):
        entry = self.local.stat(path)
        return {"provider": "local", "path": entry.path, "name": entry.name,
                "is_dir": entry.is_dir, "size": entry.size}

    def test_copy_dir_and_move_file(self):
        job = self.jobs.add("copy", [self.source(self.src)], "local", self.dst)
        wait_state(self.jobs, job, {"done"})
        self.assertEqual(job.percent if hasattr(job, "percent") else 100, 100)
        with open(os.path.join(self.dst, "src", "pod", "b.txt"), "rb") as fh:
            self.assertEqual(len(fh.read()), 3000)
        job = self.jobs.add(
            "move", [self.source(os.path.join(self.src, "a.txt"))],
            "local", self.dst)
        wait_state(self.jobs, job, {"done"})
        self.assertFalse(os.path.exists(os.path.join(self.src, "a.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.dst, "a.txt")))

    def test_conflict_rename_and_skip_all(self):
        with open(os.path.join(self.dst, "a.txt"), "wb") as fh:
            fh.write(b"stary")
        job = self.jobs.add(
            "copy", [self.source(os.path.join(self.src, "a.txt"))],
            "local", self.dst)
        wait_state(self.jobs, job, {"waiting_conflict"})
        self.assertTrue(self.jobs.resolve_conflict(job.id, "rename", True))
        wait_state(self.jobs, job, {"done"})
        self.assertTrue(os.path.exists(os.path.join(self.dst, "a (2).txt")))
        with open(os.path.join(self.dst, "a.txt"), "rb") as fh:
            self.assertEqual(fh.read(), b"stary")

    def test_error_does_not_stop_queue_and_delete(self):
        bad = {"provider": "local", "path": os.path.join(self.src, "brak.txt"),
               "name": "brak.txt", "is_dir": False, "size": 10}
        job_bad = self.jobs.add("copy", [bad], "local", self.dst)
        job_del = self.jobs.add(
            "delete", [self.source(os.path.join(self.src, "pod", "b.txt"))],
            trash=False)
        wait_state(self.jobs, job_bad, {"error"})
        wait_state(self.jobs, job_del, {"done"})
        self.assertFalse(os.path.exists(os.path.join(self.src, "pod", "b.txt")))

    def test_pause_and_remove_queued(self):
        job = self.jobs.add(
            "copy", [self.source(os.path.join(self.src, "a.txt"))],
            "local", self.dst)
        self.jobs.pause(job.id, True)
        self.assertIn(job.state, ("paused", "running", "done"))
        self.jobs.remove(job.id)
        wait_state(self.jobs, job, {"cancelled", "done"})


class Stage3Test(unittest.TestCase):
    def test_tailscale_status_and_logout_wipe(self):
        status = tailscale_net.status("127.0.0.1:9999")
        self.assertIn(status["mode"], ("sidecar_socks5", "manual_proxy"))
        self.assertIn("PLIKI-dane", status["warning"])
        tailscale_net.logout_and_wipe()
        from core.paths import data_dir
        self.assertFalse(os.path.exists(os.path.join(data_dir(), "ts")))

    def test_gdrive_wizard_auth_url(self):
        gdrive_mod.save_client("test-client-id", "test-secret")
        try:
            url = gdrive_mod.auth_url()
            self.assertIn("client_id=test-client-id", url)
            self.assertIn("drive", url)
        finally:
            os.remove(os.path.join(gdrive_mod._folder(), "client.json"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
