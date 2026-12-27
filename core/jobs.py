"""Kolejka operacji FIFO: kopiuj/przenieś/kasuj między dowolnymi providerami.

Pauza, usuwanie z kolejki, konflikty nazw (nadpisz/pomiń/zmień nazwę/
zastosuj do wszystkich), postęp %, prędkość i ETA, dziennik operacji.
Błąd jednego zadania nie zatrzymuje reszty kolejki.
"""
import os
import threading
import time
import uuid
from dataclasses import dataclass, field

from core import journal

CHUNK = 256 * 1024


@dataclass
class Job:
    op: str
    sources: list
    dest_provider: str = ""
    dest_dir: str = ""
    trash: bool = True
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    state: str = "queued"
    done_bytes: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    eta: float = 0.0
    error: str = ""
    conflict: dict = field(default_factory=dict)
    created: float = field(default_factory=time.time)
    _pause: threading.Event = field(default_factory=threading.Event, repr=False)
    _cancel: threading.Event = field(default_factory=threading.Event, repr=False)
    _conflict_event: threading.Event = field(default_factory=threading.Event, repr=False)
    _conflict_action: str = ""
    _apply_all: bool = False
    _policy: str = ""

    def to_dict(self):
        data = {k: getattr(self, k) for k in (
            "id", "op", "sources", "dest_provider", "dest_dir", "trash",
            "state", "done_bytes", "total_bytes", "speed", "eta", "error",
            "conflict", "created")}
        data["percent"] = round(100 * self.done_bytes / self.total_bytes) \
            if self.total_bytes else (100 if self.state == "done" else 0)
        return data


class JobManager:
    def __init__(self, providers: dict):
        self.providers = providers
        self.jobs = []
        self._lock = threading.Lock()
        self._wake = threading.Event()
        threading.Thread(target=self._worker, daemon=True).start()

    def add(self, op, sources, dest_provider="", dest_dir="", trash=True):
        job = Job(op=op, sources=sources, dest_provider=dest_provider,
                  dest_dir=dest_dir, trash=trash)
        job.total_bytes = sum(self._source_size(s) for s in sources)
        with self._lock:
            self.jobs.append(job)
        self._wake.set()
        return job

    def list(self):
        with self._lock:
            return [j.to_dict() for j in self.jobs[-30:]]

    def get(self, job_id):
        with self._lock:
            return next((j for j in self.jobs if j.id == job_id), None)

    def pause(self, job_id, paused=True):
        job = self.get(job_id)
        if not job:
            return False
        if paused:
            job._pause.set()
            if job.state in ("queued", "running"):
                job.state = "paused"
        else:
            job._pause.clear()
            if job.state == "paused":
                job.state = "queued"
            self._wake.set()
        return True

    def remove(self, job_id):
        job = self.get(job_id)
        if not job:
            return False
        job._cancel.set()
        job._pause.clear()
        job._conflict_event.set()
        if job.state in ("queued", "paused", "waiting_conflict"):
            job.state = "cancelled"
        self._wake.set()
        return True

    def resolve_conflict(self, job_id, action, apply_all=False):
        job = self.get(job_id)
        if not job or job.state != "waiting_conflict":
            return False
        job._conflict_action = action
        job._apply_all = apply_all
        if apply_all:
            job._policy = action
        job._conflict_event.set()
        return True

    def _worker(self):
        while True:
            job = None
            with self._lock:
                for candidate in self.jobs:
                    if candidate.state == "queued":
                        job = candidate
                        job.state = "running"
                        break
            if job is None:
                self._wake.wait(1.0)
                self._wake.clear()
                continue
            try:
                self._run(job)
                if job._cancel.is_set():
                    job.state = "cancelled"
                else:
                    job.state = "done"
                    job.done_bytes = max(job.done_bytes, job.total_bytes)
                journal.log(job.op, self._src_label(job),
                            f"{job.dest_provider}:{job.dest_dir}", job.state)
            except Exception as exc:
                job.state = "error"
                job.error = str(exc)
                journal.log(job.op, self._src_label(job),
                            f"{job.dest_provider}:{job.dest_dir}", "error", str(exc))
            job.eta = 0

    @staticmethod
    def _src_label(job):
        return "; ".join(f"{s['provider']}:{s['path']}" for s in job.sources)

    def _source_size(self, source):
        if not source.get("is_dir"):
            return int(source.get("size") or 0)
        provider = self.providers.get(source["provider"])
        if provider is None:
            return 0
        total, stack = 0, [source["path"]]
        while stack:
            current = stack.pop()
            try:
                for entry in provider.list_dir(current):
                    if entry.is_dir:
                        stack.append(entry.path)
                    else:
                        total += entry.size
            except Exception:
                continue
        return total

    def _wait_if_paused(self, job):
        while job._pause.is_set() and not job._cancel.is_set():
            job.state = "paused"
            time.sleep(0.15)
        if job.state == "paused" and not job._cancel.is_set():
            job.state = "running"

    def _run(self, job):
        for source in job.sources:
            if job._cancel.is_set():
                return
            self._wait_if_paused(job)
            if job.op == "delete":
                self._delete(job, source)
            elif job.op in ("copy", "move"):
                self._copy(job, source, job.dest_dir)
                if job.op == "move" and not job._cancel.is_set():
                    self._delete(job, source, permanent=True)
            else:
                raise ValueError(f"Nieznana operacja: {job.op}")

    def _delete(self, job, source, permanent=False):
        provider = self.providers[source["provider"]]
        if job.trash and not permanent and provider.supports_trash():
            provider.trash(source["path"])
        else:
            provider.delete(source["path"])
        if job.op == "delete":
            job.done_bytes += int(source.get("size") or 0)

    def _conflict(self, job, name, dst):
        if job._policy:
            return job._policy
        job.conflict = {"name": name, "dst": dst}
        job.state = "waiting_conflict"
        job._conflict_event.clear()
        job._conflict_event.wait()
        job.conflict = {}
        if job._cancel.is_set():
            return "skip"
        job.state = "running"
        return job._conflict_action or "skip"

    def _copy(self, job, source, dest_dir):
        src_provider = self.providers[source["provider"]]
        dst_provider = self.providers[job.dest_provider]
        name = source["name"]
        dst = dst_provider.join(dest_dir, name)
        if dst_provider.exists(dst):
            action = self._conflict(job, name, dst)
            if action == "skip":
                job.done_bytes += self._source_size(source)
                return
            if action == "rename":
                stem, ext = os.path.splitext(name)
                n = 2
                while dst_provider.exists(dst):
                    name = f"{stem} ({n}){ext}"
                    dst = dst_provider.join(dest_dir, name)
                    n += 1
            elif action == "overwrite" and not source["is_dir"]:
                dst_provider.delete(dst)
        if source["is_dir"]:
            if not dst_provider.exists(dst):
                dst_provider.mkdir(dst)
            for entry in src_provider.list_dir(source["path"]):
                if job._cancel.is_set():
                    return
                child = {"provider": source["provider"], "path": entry.path,
                         "name": entry.name, "is_dir": entry.is_dir,
                         "size": entry.size}
                self._copy(job, child, dst)
            return
        self._copy_file(job, src_provider, source, dst_provider, dst)

    def _copy_file(self, job, src_provider, source, dst_provider, dst):
        started = time.time()
        start_done = job.done_bytes
        with src_provider.open_read(source["path"]) as reader, \
                dst_provider.open_write(dst, source.get("size")) as writer:
            while True:
                if job._cancel.is_set():
                    return
                self._wait_if_paused(job)
                chunk = reader.read(CHUNK)
                if not chunk:
                    break
                writer.write(chunk)
                job.done_bytes += len(chunk)
                elapsed = max(time.time() - started, 0.01)
                job.speed = (job.done_bytes - start_done) / elapsed
                remaining = max(job.total_bytes - job.done_bytes, 0)
                job.eta = remaining / job.speed if job.speed else 0
