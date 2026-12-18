"""Use the worker's existing exclusive lock as a local liveness signal."""
from contextlib import contextmanager
import fcntl
import os
import time

from app.core.config import cfg


@contextmanager
def worker_lock():
    with (cfg.db.parent / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield lambda: os.utime(lock.fileno())


def worker_active() -> bool:
    try:
        with (cfg.db.parent / "worker.lock").open("r") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                age = time.time() - os.fstat(lock.fileno()).st_mtime
                return 0 <= age < cfg.job_timeout_seconds + 2 * cfg.job_poll_interval_seconds + 10
    except OSError:
        return False
    return False


if __name__ == "__main__":
    raise SystemExit(0 if worker_active() else 1)
