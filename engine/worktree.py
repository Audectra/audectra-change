"""The engine's worktrees live under .worktrees/ in the repository, which
git is told to ignore once, in the repository's own exclude file."""

import os
import re
import shutil

from core import join
from git import check_git, run_git
from text import write_text


def add_worktree_exclude(root):
    relative = check_git(root, "rev-parse", "--git-path", "info/exclude").output[0]
    path = join(root, relative)
    text = ""
    if os.path.isfile(path):
        with open(path, "rb") as file:
            text = file.read().decode("utf-8-sig", errors="replace")
    if ".worktrees/" in re.split(r"\r?\n", text):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if text and not text.endswith("\n"):
        text += "\n"
    write_text(path, text + ".worktrees/\n")


def remove_worktree(root, path):
    """Removes a worktree the engine made. One it cannot remove is left, and
    its path returned: on Windows a process holding a file in it, or its
    working directory there, prevents the removal. What git leaves is
    deleted without following a link or a junction, so what one points to,
    such as a node_modules a setup linked from the checkout, survives."""
    if os.path.lexists(path):
        run_git(root, "worktree", "remove", "--force", path)
        if os.path.lexists(path):
            shutil.rmtree(path, ignore_errors=True)
    run_git(root, "worktree", "prune")
    return path if os.path.lexists(path) else None
