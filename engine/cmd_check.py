"""check <file>: a record against its template and the rules across the
records of its change. Each error with its file and line, then the count."""

import os

from core import Stop, display_path
from records import record_errors
from repository import repository_root


def run(args):
    if len(args) != 1 or not args[0]:
        raise Stop("usage: audectra-change check <file>")
    root = repository_root()
    path = os.path.abspath(args[0])
    if not os.path.isfile(path):
        raise Stop(f"no such file: {args[0]}")
    errors = sorted(record_errors(path), key=lambda error: error.line)
    shown = display_path(root, path)
    output = [f"{shown}:{error.line}: {error.message}" if error.line else f"{shown}: {error.message}"
              for error in errors]
    output.append(f"{shown}: {len(errors)} error{'' if len(errors) == 1 else 's'}")
    return output, 1 if errors else 0
