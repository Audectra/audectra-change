"""What every command shares: a stop with an exit code, the plugin's root,
and paths shown the same on every system."""

import os

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Stop(Exception):
    """Ends the call with a message for the session and an exit code: 2 for
    a usage or environment error, 1 for something that waits for the user."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def join(*parts):
    return os.path.normpath(os.path.join(*parts))


def display_path(root, path):
    return os.path.relpath(path, root).replace("\\", "/")
