"""Where the repository and a change's records are."""

import os
import re
from dataclasses import dataclass

from core import Stop, join
from git import run_git
from records import RECORDS, read_record

DATED = re.compile(r"[0-9]{8}-.+")


def repository_root():
    here = os.getcwd()
    result = run_git(here, "rev-parse", "--show-toplevel")
    if result.code:
        raise Stop(f"not a git repository: {here}")
    return os.path.abspath(result.output[0])


def current_branch(root):
    result = run_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if result.code:
        raise Stop("HEAD is detached; check out the change branch first")
    return result.output[0]


@dataclass
class Change:
    """name is its folder's; branch is where its work goes."""
    root: str
    name: str
    branch: str
    folder: str


def branch_of(folder):
    """The branch the change's spec names. A spec that names none is on the
    branch named as its folder, as before folders were dated."""
    spec = join(folder, "spec.md")
    named = read_record(spec).frontmatter.get("branch") if os.path.isfile(spec) else None
    return named or os.path.basename(folder)


def open_change(root):
    """The change being built: the one whose spec names the current branch,
    and the newest of them where a branch name was used again."""
    branch = current_branch(root)
    records = join(root, RECORDS)
    names = os.listdir(records) if os.path.isdir(records) else []
    found = [name for name in names
             if os.path.isdir(join(records, name)) and branch_of(join(records, name)) == branch]
    if not found:
        raise Stop(f"no change on branch {branch}: no spec.md under {RECORDS}/ names it")
    name = max(found, key=lambda name: (bool(DATED.fullmatch(name)), name))
    return Change(root, name, branch, join(records, name))
