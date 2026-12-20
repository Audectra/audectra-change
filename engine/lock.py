"""One call at a time per repository: next and log hold the lock for the
whole call, reads included, and done for its log write. The lock is one the
operating system holds on an open file and frees when its holder is killed,
never a file whose existence is the lock, so a killed call leaves nothing
behind."""

import os
import time
from contextlib import contextmanager

from core import Stop, join
from git import check_git

if os.name == "nt":
    import msvcrt

    def _try_lock(fd):
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
else:
    import fcntl

    def _try_lock(fd):
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def engine_lock(root, timeout=60):
    git_directory = check_git(root, "rev-parse", "--git-common-dir").output[0]
    path = join(root, git_directory, "audectra-change.lock")
    fd = os.open(path, os.O_RDWR | os.O_CREAT)
    try:
        deadline = time.monotonic() + timeout
        while True:
            try:
                _try_lock(fd)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise Stop(f"another call has held the lock {path} for {timeout} s")
                time.sleep(0.1)
        yield
    finally:
        # Closing the file frees the lock with it.
        os.close(fd)
