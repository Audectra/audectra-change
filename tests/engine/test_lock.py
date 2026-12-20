import subprocess
import sys
import time

from helpers import PLUGIN_ROOT, RepositoryCase, git

sys.path.insert(0, str(PLUGIN_ROOT / "engine"))
from core import Stop  # noqa: E402
from lock import engine_lock  # noqa: E402

HOLDER = """
import sys, time
sys.path.insert(0, sys.argv[1])
from lock import engine_lock
with engine_lock(sys.argv[2]):
    print("held", flush=True)
    time.sleep(60)
"""


class LockTests(RepositoryCase):

    def test_engine_lock_held_by_another_call_stops_naming_the_lock(self):
        # Arrange
        with engine_lock(str(self.repository)):

            # Act
            with self.assertRaises(Stop) as stopped:
                with engine_lock(str(self.repository), timeout=1):
                    pass

        # Assert
        self.assertIn("audectra-change.lock", str(stopped.exception))
        self.assertEqual(stopped.exception.code, 2)

    def test_engine_lock_holder_killed_leaves_no_lock(self):
        # Arrange
        holder = subprocess.Popen([sys.executable, "-c", HOLDER, str(PLUGIN_ROOT / "engine"), str(self.repository)],
                                  stdout=subprocess.PIPE)
        self.assertEqual(holder.stdout.readline().strip(), b"held")
        holder.kill()
        holder.wait()
        holder.stdout.close()

        # Act
        started = time.monotonic()
        with engine_lock(str(self.repository), timeout=5):
            waited = time.monotonic() - started

        # Assert
        self.assertLess(waited, 1)
