"""The engine's worktrees live under worktrees/ in the change's folder,
which git ignores with the rest of the records."""

import os
import shutil

from core import join
from git import run_git


def worktree_path(change, name):
    return join(change.folder, "worktrees", name)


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
