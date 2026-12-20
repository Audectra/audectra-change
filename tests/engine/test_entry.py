import io
import sys
from contextlib import redirect_stderr, redirect_stdout
from unittest import TestCase, mock

from helpers import PLUGIN_ROOT

sys.path.insert(0, str(PLUGIN_ROOT / "engine"))
import main  # noqa: E402


def broken(args):
    raise KeyError("a field the log lacks")


class EntryTests(TestCase):

    # No real input is known to raise, so the entry is called in process.
    def test_main_error_the_engine_did_not_raise_exits_two_with_a_traceback(self):
        # Arrange
        stderr = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")

        # Act
        with mock.patch.dict(main.COMMANDS, {"status": broken}), redirect_stderr(stderr), redirect_stdout(stdout):
            code = main.main(["status"])
        stderr.seek(0)

        # Assert
        self.assertEqual(code, 2)
        self.assertIn("Traceback", stderr.read())
