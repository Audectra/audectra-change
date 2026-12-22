"""Where the repository and a change's records are."""

import os
from dataclasses import dataclass

from core import Stop, display_path, join
from git import run_git

RECORDS = ".audectra/changes"


def repository_root():
    here = os.getcwd()
    result = run_git(here, "rev-parse", "--show-toplevel")
    if result.code:
        raise Stop(f"not a git repository: {here}")
    return os.path.abspath(result.output[0])


def change_folder_of(path):
    """The change folder a record sits in: the directory right under
    .audectra/changes/ among the record's parents."""
    directory = os.path.dirname(path)
    while True:
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        if parent.replace("\\", "/").endswith(f"/{RECORDS}"):
            return directory
        directory = parent


def current_branch(root):
    result = run_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if result.code:
        raise Stop("HEAD is detached; check out the change branch first")
    return result.output[0]


@dataclass
class Change:
    root: str
    name: str
    folder: str

    @property
    def path(self):
        return display_path(self.root, self.folder)


def open_change(root):
    """The change being built: the records folder named as the current
    branch."""
    name = current_branch(root)
    folder = join(root, RECORDS, name)
    if not os.path.isdir(folder):
        raise Stop(f"no change on branch {name}: there is no {RECORDS}/{name}/")
    return Change(root, name, folder)
