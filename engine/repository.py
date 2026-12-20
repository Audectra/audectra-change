"""Where the repository and a change folder are."""

import os
import re
from dataclasses import dataclass

from core import Stop, display_path, join
from git import check_git, run_git

KEBAB = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def repository_root():
    here = os.getcwd()
    result = run_git(here, "rev-parse", "--show-toplevel")
    if result.code:
        raise Stop(f"not a git repository: {here}")
    return os.path.abspath(result.output[0])


def change_folder_of(path):
    """The change folder a record sits in: the directory right under
    docs/changes/ among the record's parents."""
    directory = os.path.dirname(path)
    while True:
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        if os.path.basename(parent) == "changes" and os.path.basename(os.path.dirname(parent)) == "docs":
            return directory
        directory = parent


def current_branch(root):
    result = run_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if result.code:
        raise Stop("HEAD is detached; check out the change branch first")
    return result.output[0]


def head_commit(root):
    return check_git(root, "rev-parse", "HEAD").output[0]


@dataclass
class Change:
    root: str
    name: str
    folder: str

    @property
    def path(self):
        return display_path(self.root, self.folder)


def folders_named(root, name):
    """The folders docs/changes/<yyyy-mm-dd>-<name>/."""
    changes = join(root, "docs/changes")
    if not os.path.isdir(changes):
        return []
    pattern = re.compile(r"\d{4}-\d{2}-\d{2}-" + re.escape(name))
    return [entry for entry in sorted(os.listdir(changes))
            if pattern.fullmatch(entry) and os.path.isdir(join(changes, entry))]


def find_open_change(root):
    """The open change: the folder whose name is the current branch, or
    nothing."""
    name = current_branch(root)
    folders = folders_named(root, name)
    if len(folders) > 1:
        raise Stop(f"more than one change folder for {name}: {', '.join(folders)}")
    if folders:
        return Change(root, name, join(root, "docs/changes", folders[0]))
    return None


def open_change(root):
    change = find_open_change(root)
    if not change:
        name = current_branch(root)
        raise Stop(f"no change on branch {name}: docs/changes/ has no <date>-{name} folder")
    return change


def change_value(change, key):
    """A frontmatter value of the change's change.md, or nothing before it
    is written."""
    from records import read_record
    path = join(change.folder, "change.md")
    if os.path.isfile(path):
        return read_record(path).frontmatter.get(key)
    return None
