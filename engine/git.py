"""Runs git in a repository. Its output is read as UTF-8 and paths come
back unquoted, so a non-ASCII name reads as itself on every system."""

import subprocess
from dataclasses import dataclass

from core import Stop


@dataclass
class GitResult:
    output: list
    error: list
    code: int


def _lines(data):
    text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if text.endswith("\n"):
        text = text[:-1]
    return text.split("\n") if text else []


def run_git(root, *args):
    """Never raises on a non-zero exit, so each caller decides what an exit
    code means."""
    completed = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotepath=false", *args],
        stdin=subprocess.DEVNULL, capture_output=True)
    return GitResult(_lines(completed.stdout), _lines(completed.stderr), completed.returncode)


def check_git(root, *args):
    """The same, for a call whose failure leaves the engine nothing to do but
    stop and show git's error."""
    result = run_git(root, *args)
    if result.code:
        raise Stop(f"git {' '.join(args)} failed: {' '.join(result.error)}")
    return result
